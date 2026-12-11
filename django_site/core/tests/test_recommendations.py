"""Tests for _query_profile_recommendations and recommendations_view."""

import json
import os
from datetime import date, datetime, timezone
from unittest.mock import patch

from django.db import connection
from django.test import TestCase
from preprint_sources import all_source_names, get_source

from core.models import (
    Corpus,
    PBUser,
    Paper,
    Profile,
    Recommendation,
    RecommendationRun,
    Summary,
)
from core.views import _get_or_create_user_corpus, _query_profile_recommendations


def _make_paper(
    source_id,
    title,
    submitted_date=None,
    categories=None,
    authors=None,
    abstract="",
    source="arxiv",
):
    """Create a Paper (sha256 left null; metadata drives categories/authors)."""
    return Paper.objects.create(
        source_id=source_id,
        title=title,
        abstract=abstract,
        submitted_date=submitted_date,
        metadata={"categories": categories or [], "authors": authors or []},
        source=source,
    )


class _RecTestBase(TestCase):
    """Shared fixtures: a user, a reference corpus, and run/rec helpers."""

    def setUp(self):
        self.user = PBUser.objects.create_user(email="rec@example.com", password="SecurePass123!")
        # Every run needs a reference (arXiv) corpus; its name intentionally
        # does NOT match the user_<pk>_profile_<pk> pattern the query scans.
        self.ref = Corpus.objects.create(user=self.user, name="ref_arxiv")

    def _run_for(self, profile, total=10, created_at=None):
        corpus = _get_or_create_user_corpus(self.user, profile)
        run = RecommendationRun.objects.create(
            user=self.user,
            user_corpus=corpus,
            ref_corpus=self.ref,
            profile=profile,
            total_papers_fetched=total,
        )
        if created_at:
            # auto_now_add ignores a value passed to create()
            RecommendationRun.objects.filter(pk=run.pk).update(created_at=created_at)
            run.refresh_from_db()
        return run

    def _rec(self, run, paper, score, rank=1):
        return Recommendation.objects.create(
            run=run,
            profile=run.profile,
            paper=paper,
            score=score,
            rank=rank,
        )


class QueryProfileRecommendationsTests(_RecTestBase):
    """_query_profile_recommendations: scoping, dedup, serialization, empties."""

    def test_single_profile_returns_only_that_profiles_recs(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        pb = Profile.objects.create(
            user=self.user, name="B", source_categories={"arxiv": ["cs.LG"]}
        )
        self._rec(self._run_for(pa), _make_paper("2301.00001", "Paper A"), 0.8)
        self._rec(self._run_for(pb), _make_paper("2301.00002", "Paper B"), 0.7)
        aids = {r["source_id"] for r in _query_profile_recommendations(self.user, pa)}
        self.assertEqual(aids, {"2301.00001"})

    def test_all_profiles_aggregates_across_corpora(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        pb = Profile.objects.create(
            user=self.user, name="B", source_categories={"arxiv": ["cs.LG"]}
        )
        self._rec(self._run_for(pa), _make_paper("2301.00001", "Paper A"), 0.8)
        self._rec(self._run_for(pb), _make_paper("2301.00002", "Paper B"), 0.7)
        aids = {r["source_id"] for r in _query_profile_recommendations(self.user, None)}
        self.assertEqual(aids, {"2301.00001", "2301.00002"})

    def test_dedup_keeps_highest_score_across_runs(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        d = datetime(2023, 6, 15, tzinfo=timezone.utc)
        # Two Paper rows sharing an source_id, recommended in two different runs.
        self._rec(self._run_for(pa), _make_paper("2301.00001", "Low", submitted_date=d), 0.5)
        self._rec(self._run_for(pa), _make_paper("2301.00001", "High", submitted_date=d), 0.9)
        results = _query_profile_recommendations(self.user, pa)
        self.assertEqual(len(results), 1)
        self.assertAlmostEqual(results[0]["score"], 0.9)
        self.assertEqual(results[0]["title"], "High")

    def test_dedup_is_per_source_not_per_id(self):
        """The same id on two servers must yield two recommendations.

        Ids are only unique within a source, so keying dedup on the id alone
        would let the higher-scoring paper hide the other entirely. Paper.source
        is not DB-constrained to the registry, so "biorxiv" stands in here for
        any second server the deployment might enable.
        """
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        d = datetime(2023, 6, 15, tzinfo=timezone.utc)
        run = self._run_for(pa)
        self._rec(run, _make_paper("2301.00001", "From arXiv", submitted_date=d), 0.9, rank=1)
        self._rec(
            run,
            _make_paper("2301.00001", "From elsewhere", submitted_date=d, source="biorxiv"),
            0.5,
            rank=2,
        )
        results = _query_profile_recommendations(self.user, pa)
        self.assertEqual(len(results), 2)
        self.assertEqual(
            {(r["source"], r["title"]) for r in results},
            {("arxiv", "From arXiv"), ("biorxiv", "From elsewhere")},
        )

    def test_paper_without_date_has_no_paper_date(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        self._rec(self._run_for(pa), _make_paper("2301.00001", "No Date", submitted_date=None), 0.5)
        r = _query_profile_recommendations(self.user, pa)[0]
        self.assertIsNone(r["paper_date_str"])
        # Still dated by when it was received.
        self.assertIsNotNone(r["received_date"])

    def test_paper_with_date_is_formatted(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        dated = _make_paper(
            "2301.00001", "Dated", submitted_date=datetime(2023, 6, 15, tzinfo=timezone.utc)
        )
        self._rec(self._run_for(pa), dated, 0.5)
        r = _query_profile_recommendations(self.user, pa)[0]
        self.assertEqual(r["paper_date_str"], "15 June 2023")
        self.assertEqual(r["paper_date_label"], "Announced")

    def test_paper_date_label_follows_source(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        run = self._run_for(pa)
        self._rec(run, _make_paper("1", "bio", source="biorxiv"), 0.9, rank=1)
        self._rec(run, _make_paper("2", "med", source="medrxiv"), 0.8, rank=2)
        self._rec(run, _make_paper("3", "upload", source="user"), 0.7, rank=3)
        labels = {
            r["title"]: r["paper_date_label"] for r in _query_profile_recommendations(self.user, pa)
        }
        self.assertEqual(labels, {"bio": "Posted", "med": "Posted", "upload": "Dated"})

    def test_paper_date_prefers_the_stored_posting_day(self):
        """bioRxiv/medRxiv submitted_date is the day after posting; show metadata["posted"]."""
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        paper = Paper.objects.create(
            source_id="10.1101/x",
            title="bio",
            source="biorxiv",
            submitted_date=datetime(2026, 10, 27, 4, 0, tzinfo=timezone.utc),
            metadata={"posted": "2026-10-26"},
        )
        self._rec(self._run_for(pa), paper, 0.5)
        r = _query_profile_recommendations(self.user, pa)[0]
        self.assertEqual(r["paper_date_str"], "26 October 2026")
        self.assertEqual(r["paper_date_label"], "Posted")

    def test_received_date_is_run_creation_in_local_time(self):
        """Dated by the run, not the paper, using the site's time zone.

        01:30 UTC on 12 Nov is 20:30 on 11 Nov in America/New_York.
        """
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        run = self._run_for(pa, created_at=datetime(2026, 11, 12, 1, 30, tzinfo=timezone.utc))
        paper = _make_paper(
            "2301.00001", "Backfilled", submitted_date=datetime(2026, 11, 3, tzinfo=timezone.utc)
        )
        self._rec(run, paper, 0.5)
        r = _query_profile_recommendations(self.user, pa)[0]
        self.assertEqual(r["received_date"], date(2026, 11, 11))
        self.assertEqual(r["received_str"], "11 November 2026")
        self.assertEqual(r["paper_date_str"], "03 November 2026")

    def test_summary_only_from_abstract_mode(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        run = self._run_for(pa)
        p1 = _make_paper("2301.00001", "Has Summary")
        p2 = _make_paper("2301.00002", "No Abstract Summary")
        Summary.objects.create(paper=p1, mode="abstract", summary_text="A concise summary.")
        # A 'full'-mode summary must NOT be used — only 'abstract'.
        Summary.objects.create(paper=p2, mode="full", summary_text="Full-text summary.")
        self._rec(run, p1, 0.8, rank=1)
        self._rec(run, p2, 0.7, rank=2)
        by_aid = {r["source_id"]: r for r in _query_profile_recommendations(self.user, pa)}
        self.assertEqual(by_aid["2301.00001"]["summary_text"], "A concise summary.")
        self.assertEqual(by_aid["2301.00002"]["summary_text"], "")

    def test_profile_with_no_corpus_returns_empty(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        self.assertEqual(_query_profile_recommendations(self.user, pa), [])

    def test_corpus_with_no_runs_returns_empty(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        _get_or_create_user_corpus(self.user, pa)  # corpus exists, no runs
        self.assertEqual(_query_profile_recommendations(self.user, pa), [])

    def test_run_with_no_recommendations_returns_empty(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        self._run_for(pa)  # run exists, no recs
        self.assertEqual(_query_profile_recommendations(self.user, pa), [])

    def test_all_profiles_no_corpora_returns_empty(self):
        Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )  # no corpus
        self.assertEqual(_query_profile_recommendations(self.user, None), [])

    def test_user_isolation(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        self._rec(self._run_for(pa), _make_paper("2301.00001", "Mine"), 0.8)
        # Another user with their own profile/run/recommendation.
        other = PBUser.objects.create_user(email="other@example.com", password="SecurePass123!")
        other_ref = Corpus.objects.create(user=other, name="ref_arxiv")
        other_p = Profile.objects.create(
            user=other, name="OB", source_categories={"arxiv": ["cs.LG"]}
        )
        other_run = RecommendationRun.objects.create(
            user=other,
            user_corpus=_get_or_create_user_corpus(other, other_p),
            ref_corpus=other_ref,
            profile=other_p,
            total_papers_fetched=5,
        )
        Recommendation.objects.create(
            run=other_run,
            profile=other_p,
            paper=_make_paper("2301.99999", "Theirs"),
            score=0.9,
            rank=1,
        )
        aids = {r["source_id"] for r in _query_profile_recommendations(self.user, None)}
        self.assertEqual(aids, {"2301.00001"})


class RecommendationsViewTests(_RecTestBase):
    """recommendations_view: recs_json / filter_sources_json, empty states."""

    def setUp(self):
        super().setUp()
        self.client.login(username="rec@example.com", password="SecurePass123!")

    def test_requires_login(self):
        self.client.logout()
        resp = self.client.get("/recommendations/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/auth/login/", resp.url)

    def test_no_profiles_returns_empty_json(self):
        resp = self.client.get("/recommendations/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(json.loads(resp.context["recs_json"]), [])
        # The no-profiles branch never renders the filter script block.
        self.assertNotIn("filter_sources_json", resp.context)

    def test_recs_json_has_expected_fields(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        paper = _make_paper(
            "2301.00001",
            "A Paper",
            submitted_date=datetime(2023, 6, 15, tzinfo=timezone.utc),
            categories=["cs.AI"],
            authors=["Jane Doe"],
            abstract="An abstract.",
        )
        Summary.objects.create(paper=paper, mode="abstract", summary_text="A summary.")
        self._rec(self._run_for(pa), paper, 0.85)
        recs = json.loads(self.client.get("/recommendations/").context["recs_json"])
        self.assertEqual(len(recs), 1)
        r = recs[0]
        for field in (
            "title",
            "score",
            "source_id",
            "received_iso",
            "received_str",
            "paper_date_str",
            "paper_date_label",
            "abstract",
            "summary_text",
            "categories",
        ):
            self.assertIn(field, r)
        self.assertEqual(r["source_id"], "2301.00001")
        self.assertAlmostEqual(r["score"], 0.85)
        self.assertEqual(r["paper_date_str"], "15 June 2023")
        self.assertEqual(r["paper_date_label"], "Announced")
        self.assertEqual(r["abstract"], "An abstract.")
        self.assertEqual(r["summary_text"], "A summary.")
        self.assertEqual(r["categories"], ["cs.AI"])
        self.assertNotIn("received_date", r)  # stripped during serialization

    def test_today_is_the_site_date(self):
        """Quick date presets count back from the same local date as received_iso."""
        Profile.objects.create(user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]})
        # 01:30 UTC on 12 Nov is still 11 Nov in America/New_York.
        with patch(
            "django.utils.timezone.now",
            return_value=datetime(2026, 11, 12, 1, 30, tzinfo=timezone.utc),
        ):
            resp = self.client.get("/recommendations/")
        self.assertEqual(resp.context["today_iso"], "2026-11-11")
        self.assertContains(resp, "const TODAY = '2026-11-11';")

    def test_recs_json_received_date_serialization(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        run = self._run_for(pa, created_at=datetime(2026, 11, 12, 15, 0, tzinfo=timezone.utc))
        self._rec(run, _make_paper("2301.00001", "No Date", submitted_date=None), 0.5)
        r = json.loads(self.client.get("/recommendations/").context["recs_json"])[0]
        self.assertEqual(r["received_iso"], "2026-11-12")
        self.assertEqual(r["received_str"], "12 November 2026")
        self.assertIsNone(r["paper_date_str"])

    def _filter_sources(self, url="/recommendations/"):
        return json.loads(self.client.get(url).context["filter_sources_json"])

    def test_filter_sources_union_all_profiles(self):
        Profile.objects.create(user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]})
        Profile.objects.create(
            user=self.user, name="B", source_categories={"arxiv": ["cs.LG", "math.CO"]}
        )
        groups = self._filter_sources()
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["name"], "arxiv")
        self.assertEqual(groups[0]["label"], "arXiv")
        self.assertEqual(
            [c["code"] for c in groups[0]["categories"]],
            ["cs.AI", "cs.LG", "math.CO"],
        )
        # Each pill carries its own source's label, so the JS needs no lookup.
        self.assertIn("cs.AI", groups[0]["categories"][0]["label"])

    def test_filter_sources_scoped_to_selected_profile(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        Profile.objects.create(
            user=self.user, name="B", source_categories={"arxiv": ["cs.LG", "math.CO"]}
        )
        groups = self._filter_sources(f"/recommendations/?profile={pa.pk}")
        self.assertEqual([c["code"] for c in groups[0]["categories"]], ["cs.AI"])

    def test_filter_sources_grouped_per_source(self):
        """Codes are grouped by server, and a shared code appears under each."""
        Profile.objects.create(
            user=self.user,
            name="A",
            source_categories={"arxiv": ["cs.AI"], "biorxiv": ["cs.AI", "neuro"]},
        )
        groups = {g["name"]: [c["code"] for c in g["categories"]] for g in self._filter_sources()}
        self.assertEqual(groups, {"arxiv": ["cs.AI"], "biorxiv": ["cs.AI", "neuro"]})

    def test_filter_sources_empty_without_selections(self):
        Profile.objects.create(user=self.user, name="A", source_categories={})
        self.assertEqual(self._filter_sources(), [])

    def test_source_labels_follow_enabled_count_not_results(self):
        """Filter pills are named per enabled source, not per source in use."""
        Profile.objects.create(user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]})
        self.assertFalse(self.client.get("/recommendations/").context["show_source_labels"])
        with patch("core.sources.enabled_names", return_value=["arxiv", "biorxiv"]):
            resp = self.client.get("/recommendations/")
        self.assertTrue(resp.context["show_source_labels"])

    def test_paper_tags_name_every_code_as_label_for_does(self):
        """A parent's id is also its (general) leaf's value; tags use label_for's name."""
        Profile.objects.create(user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]})
        names = all_source_names()
        with patch.dict(os.environ, {"PREPRINT_ENABLED_SOURCES": ",".join(names)}):
            resp = self.client.get("/recommendations/")
        labels = json.loads(resp.context["code_to_label_json"])
        self.assertEqual(sorted(labels), sorted(names))
        for name in names:
            src = get_source(name)
            for code, label in labels[name].items():
                self.assertEqual(label, src.label_for(code), f"{name}:{code}")

    def test_tags_show_only_the_subjects_the_author_chose(self):
        """Categories keep every subject on every path for matching; tags drop the implied ones."""
        education = "5a8c80f6c698300375c76d4e"  # a path that stops at a parent
        sbs = "5a8c80f7c698300375c76d84"  # Social and Behavioral Sciences
        sociology = "5a8c80fac698300375c76e20"
        migration = "5a8c80fac698300375c76e22"  # International Migration, under Sociology
        cats = [education, sbs, sociology, migration]
        profile = Profile.objects.create(
            user=self.user, name="A", source_categories={"socarxiv": [sociology]}
        )
        paper = _make_paper("6h3fz", "P", categories=cats, source="socarxiv")
        self._rec(self._run_for(profile), paper, 0.8)
        with patch.dict(os.environ, {"PREPRINT_ENABLED_SOURCES": "arxiv,socarxiv"}):
            resp = self.client.get("/recommendations/")
        (rec,) = json.loads(resp.context["recs_json"])
        self.assertEqual(rec["tag_codes"], [education, migration])
        self.assertEqual(rec["categories"], cats)

    def test_socarxiv_parent_is_named_general_on_tags_and_pills(self):
        """A paper filed under Sociology alone is tagged, and filtered, as "Sociology (general)"."""
        sociology = "5a8c80fac698300375c76e20"
        Profile.objects.create(
            user=self.user, name="A", source_categories={"socarxiv": [sociology]}
        )
        with patch.dict(os.environ, {"PREPRINT_ENABLED_SOURCES": "arxiv,socarxiv"}):
            resp = self.client.get("/recommendations/")
        tag_labels = json.loads(resp.context["code_to_label_json"])["socarxiv"]
        self.assertEqual(tag_labels[sociology], "Sociology (general)")
        [pills] = json.loads(resp.context["filter_sources_json"])
        self.assertEqual(pills["categories"], [{"code": sociology, "label": "Sociology (general)"}])

    def test_tags_keep_every_arxiv_code(self):
        """arXiv papers carry no parent codes, so nothing is dropped."""
        profile = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        paper = _make_paper("2301.00001", "P", categories=["cs.AI", "math.ST"])
        self._rec(self._run_for(profile), paper, 0.8)
        (rec,) = json.loads(self.client.get("/recommendations/").context["recs_json"])
        self.assertEqual(rec["tag_codes"], ["cs.AI", "math.ST"])

    def test_selected_profile_filters_recs(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        pb = Profile.objects.create(
            user=self.user, name="B", source_categories={"arxiv": ["cs.LG"]}
        )
        self._rec(self._run_for(pa), _make_paper("2301.00001", "A"), 0.8)
        self._rec(self._run_for(pb), _make_paper("2301.00002", "B"), 0.7)
        recs = json.loads(
            self.client.get(f"/recommendations/?profile={pa.pk}").context["recs_json"]
        )
        self.assertEqual({r["source_id"] for r in recs}, {"2301.00001"})


class RecommendationAddToProfileTests(_RecTestBase):
    """recommendation_add_to_profile_view: link a recommended paper to a corpus."""

    def setUp(self):
        super().setUp()
        self.client.login(username="rec@example.com", password="SecurePass123!")
        self.profile = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )

    def _add(self, profile_id, paper_id):
        return self.client.post(
            f"/recommendations/add/{profile_id}/{paper_id}/",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

    def _recommend(self, paper):
        """Recommend `paper` to self.user so the view's was_recommended check passes."""
        return self._rec(self._run_for(self.profile), paper, 0.8)

    def test_add_recommended_paper_links_to_corpus(self):
        paper = _make_paper("2301.00001", "Rec Paper")
        self._recommend(paper)
        resp = self._add(self.profile.pk, paper.pk)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertFalse(data["already_linked"])
        self.assertEqual(data["paper"]["source_id"], "2301.00001")
        corpus = _get_or_create_user_corpus(self.user, self.profile)
        self.assertTrue(paper.corpora.filter(pk=corpus.pk).exists())

    def test_add_already_linked_is_idempotent(self):
        paper = _make_paper("2301.00001", "Rec Paper")
        self._recommend(paper)
        paper.corpora.add(_get_or_create_user_corpus(self.user, self.profile))
        resp = self._add(self.profile.pk, paper.pk)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertTrue(data["already_linked"])

    def test_add_paper_not_recommended_to_user_404(self):
        # Paper recommended only to a different user -> not addable by this user.
        other = PBUser.objects.create_user(email="other@example.com", password="SecurePass123!")
        other_ref = Corpus.objects.create(user=other, name="ref_arxiv")
        other_p = Profile.objects.create(
            user=other, name="OB", source_categories={"arxiv": ["cs.LG"]}
        )
        other_run = RecommendationRun.objects.create(
            user=other,
            user_corpus=_get_or_create_user_corpus(other, other_p),
            ref_corpus=other_ref,
            profile=other_p,
            total_papers_fetched=1,
        )
        paper = _make_paper("2301.00001", "Theirs")
        Recommendation.objects.create(
            run=other_run, profile=other_p, paper=paper, score=0.9, rank=1
        )
        resp = self._add(self.profile.pk, paper.pk)
        self.assertEqual(resp.status_code, 404)
        self.assertFalse(resp.json()["ok"])

    def test_add_nonexistent_paper_404(self):
        resp = self._add(self.profile.pk, 999999)
        self.assertEqual(resp.status_code, 404)

    def test_add_other_users_profile_404(self):
        paper = _make_paper("2301.00001", "Rec Paper")
        self._recommend(paper)
        other = PBUser.objects.create_user(email="other2@example.com", password="SecurePass123!")
        other_p = Profile.objects.create(
            user=other, name="OP", source_categories={"arxiv": ["cs.AI"]}
        )
        resp = self._add(other_p.pk, paper.pk)
        self.assertEqual(resp.status_code, 404)

    def test_add_requires_post(self):
        resp = self.client.get(f"/recommendations/add/{self.profile.pk}/1/")
        self.assertEqual(resp.status_code, 405)

    def test_add_requires_login(self):
        self.client.logout()
        paper = _make_paper("2301.00001", "Rec Paper")
        resp = self._add(self.profile.pk, paper.pk)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/auth/login/", resp.url)


class LegacyNaiveTimestampTests(_RecTestBase):
    """Databases first created from the pre-Django schema store run times without a time zone."""

    def setUp(self):
        super().setUp()
        # Recreate the legacy column type; the test's transaction rolls it back.
        with connection.cursor() as cur:
            cur.execute(
                "ALTER TABLE recommendation_runs ALTER COLUMN created_at"
                " TYPE timestamp USING created_at AT TIME ZONE 'America/New_York'"
            )

    def test_naive_created_at_is_read_as_local_time(self):
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        run = self._run_for(pa)
        # 23:30 Eastern on 5 Nov, stored as wall-clock time; in UTC it is already 6 Nov.
        with connection.cursor() as cur:
            cur.execute(
                "UPDATE recommendation_runs SET created_at = '2026-11-05 23:30' WHERE id = %s",
                [run.pk],
            )
        self._rec(run, _make_paper("2301.00001", "Legacy"), 0.5)
        r = _query_profile_recommendations(self.user, pa)[0]
        self.assertEqual(r["received_date"], date(2026, 11, 5))

    def test_dashboard_renders(self):
        self.client.login(username="rec@example.com", password="SecurePass123!")
        pa = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )
        self._rec(self._run_for(pa), _make_paper("2301.00001", "Legacy"), 0.5)
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["today_count"], 1)


class DashboardLatestTests(_RecTestBase):
    """dashboard_view: "Latest Recommendations" is the most recent received date."""

    def setUp(self):
        super().setUp()
        self.client.login(username="rec@example.com", password="SecurePass123!")
        self.profile = Profile.objects.create(
            user=self.user, name="A", source_categories={"arxiv": ["cs.AI"]}
        )

    def test_backfilled_papers_show_on_the_day_they_arrive(self):
        nightly = self._run_for(
            self.profile, created_at=datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
        )
        backfill = self._run_for(
            self.profile, created_at=datetime(2026, 11, 12, 12, 0, tzinfo=timezone.utc)
        )
        # The nightly paper is dated later than the backfilled ones.
        self._rec(
            nightly,
            _make_paper("1", "Nightly", submitted_date=datetime(2026, 11, 10, tzinfo=timezone.utc)),
            0.9,
        )
        self._rec(
            backfill,
            _make_paper("2", "Old A", submitted_date=datetime(2026, 11, 3, tzinfo=timezone.utc)),
            0.4,
            rank=1,
        )
        self._rec(
            backfill,
            _make_paper("3", "Old B", submitted_date=datetime(2026, 11, 2, tzinfo=timezone.utc)),
            0.6,
            rank=2,
        )
        resp = self.client.get("/")
        self.assertEqual([r["title"] for r in resp.context["today_recs"]], ["Old B", "Old A"])
        self.assertEqual(resp.context["today_count"], 2)
        self.assertEqual(resp.context["total_recs"], 3)
        self.assertContains(resp, "Announced 03 November 2026")

    def test_no_recommendations(self):
        resp = self.client.get("/")
        self.assertEqual(resp.context["today_recs"], [])


class RecommendationCreateProfileTests(_RecTestBase):
    """recommendation_create_profile_view: create a new profile with a recommended paper."""

    def setUp(self):
        super().setUp()
        self.client.login(username="rec@example.com", password="SecurePass123!")

    def _create_profile(self, paper_id, name="New Profile"):
        return self.client.post(
            f"/recommendations/create-profile/{paper_id}/",
            {"name": name},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

    def test_create_profile_with_recommended_paper(self):
        pa = Profile.objects.create(
            user=self.user, name="Existing", source_categories={"arxiv": ["cs.AI"]}
        )
        paper = _make_paper("2301.00001", "Rec Paper", categories=["cs.AI"])
        self._rec(self._run_for(pa), paper, 0.8)

        resp = self._create_profile(paper.pk, name="Brand New Profile")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["profile"]["name"], "Brand New Profile")
        self.assertEqual(data["paper"]["source_id"], "2301.00001")

        # Verify profile and corpus link were created
        profile = Profile.objects.get(pk=data["profile"]["id"])
        self.assertEqual(profile.user, self.user)
        self.assertEqual(profile.source_categories, {"arxiv": ["cs.AI"]})
        corpus = _get_or_create_user_corpus(self.user, profile)
        self.assertTrue(paper.corpora.filter(pk=corpus.pk).exists())

    def test_create_profile_paper_not_recommended_404(self):
        paper = _make_paper("2301.00001", "Not Rec")
        resp = self._create_profile(paper.pk, name="New Profile")
        self.assertEqual(resp.status_code, 404)
        self.assertFalse(resp.json()["ok"])

    def test_create_profile_duplicate_name_400(self):
        pa = Profile.objects.create(
            user=self.user, name="Existing", source_categories={"arxiv": ["cs.AI"]}
        )
        paper = _make_paper("2301.00001", "Rec Paper")
        self._rec(self._run_for(pa), paper, 0.8)

        # Try creating with duplicate name "Existing"
        resp = self._create_profile(paper.pk, name="Existing")
        self.assertEqual(resp.status_code, 400)
        data = resp.json()
        self.assertFalse(data["ok"])
        self.assertIn("already exists", data["error"])

    def test_create_profile_empty_name_400(self):
        pa = Profile.objects.create(
            user=self.user, name="Existing", source_categories={"arxiv": ["cs.AI"]}
        )
        paper = _make_paper("2301.00001", "Rec Paper")
        self._rec(self._run_for(pa), paper, 0.8)

        resp = self._create_profile(paper.pk, name="   ")
        self.assertEqual(resp.status_code, 400)
        data = resp.json()
        self.assertFalse(data["ok"])
        self.assertIn("required", data["error"])

    def test_create_profile_requires_post(self):
        paper = _make_paper("2301.00001", "Rec Paper")
        resp = self.client.get(f"/recommendations/create-profile/{paper.pk}/")
        self.assertEqual(resp.status_code, 405)

    def test_create_profile_requires_login(self):
        self.client.logout()
        paper = _make_paper("2301.00001", "Rec Paper")
        resp = self._create_profile(paper.pk, name="New Profile")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/auth/login/", resp.url)
