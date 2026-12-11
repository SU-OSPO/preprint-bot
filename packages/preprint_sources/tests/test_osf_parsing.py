"""Unit tests for the pure OSF helpers: the UTC time window and record conversion."""

from datetime import date
from urllib.parse import parse_qs, urlsplit

from preprint_sources.base import PaperEntry
from preprint_sources.osf_preprints import _entry_from_record, _utc_window

PARENT = {"id": "parent", "text": "Social and Behavioral Sciences"}
CHILD = {"id": "child", "text": "Sociology"}
OTHER = {"id": "other", "text": "Economics"}


def _contributor(name):
    return {"embeds": {"users": {"data": {"attributes": {"full_name": name}}}}}


def _record(**attributes):
    """An API record shaped like a real SocArXiv one (values made up)."""
    record = {
        "id": "h5vp7_v1",
        "attributes": {
            "version": 1,
            "title": " A Title ",
            "description": " Body. ",
            "date_published": "2026-11-24T15:00:00.000000",
            "subjects": [[PARENT, CHILD]],
        },
        "relationships": {"primary_file": {"data": {"id": "file1", "type": "files"}}},
        "embeds": {
            "bibliographic_contributors": {
                "data": [_contributor("Ann Lee"), _contributor("Bo Chen")],
                "links": {"meta": {"total": 2}},
            }
        },
    }
    record["attributes"].update(attributes)
    return record


def test_window_is_the_eastern_day_in_utc():
    assert _utc_window(date(2026, 11, 24)) == ("2026-11-24T05:00:00", "2026-11-25T05:00:00")
    assert _utc_window(date(2026, 7, 14)) == ("2026-07-14T04:00:00", "2026-07-15T04:00:00")


def test_window_spans_25_hours_when_clocks_fall_back():
    """Daylight saving time ends on 2026-11-01, so that Eastern day lasts 25 hours."""
    assert _utc_window(date(2026, 11, 1)) == ("2026-11-01T04:00:00", "2026-11-02T05:00:00")


def test_entry_from_first_version():
    assert _entry_from_record(_record(), "socarxiv", "socarxiv") == PaperEntry(
        source_id="h5vp7",
        title="A Title",
        abstract="Body.",
        url="https://osf.io/preprints/socarxiv/h5vp7",
        pdf_url=(
            "https://mfr.osf.io/export"
            "?url=https%3A%2F%2Fosf.io%2Fdownload%2Ffile1%2F%3Fdirect%26mode%3Drender&format=pdf"
        ),
        authors=["Ann Lee", "Bo Chen"],
        categories=["child"],
        published="2026-11-25T00:00:00-05:00",
        source="socarxiv",
        metadata={"posted": "2026-11-24"},
    )


def test_pdf_url_asks_the_file_renderer_for_a_pdf():
    """OSF's renderer converts a Word upload to PDF; it must get the whole file link as one value."""
    pdf_url = _entry_from_record(_record(), "socarxiv", "socarxiv").pdf_url
    parts = urlsplit(pdf_url)
    assert (parts.scheme, parts.netloc, parts.path) == ("https", "mfr.osf.io", "/export")
    assert parse_qs(parts.query, keep_blank_values=True) == {
        "url": ["https://osf.io/download/file1/?direct&mode=render"],
        "format": ["pdf"],
    }


def test_paper_without_a_file_has_no_pdf_url():
    record = _record()
    record["relationships"] = {"primary_file": {"data": None}}
    assert _entry_from_record(record, "socarxiv", "socarxiv").pdf_url == ""


def test_revision_is_skipped():
    assert _entry_from_record(_record(version=2), "socarxiv", "socarxiv") is None


def test_evening_post_is_dated_by_its_eastern_day():
    """00:52 UTC on Nov 30 is still Nov 29 in New York: posted Nov 29, dated with the Nov 30 run."""
    entry = _entry_from_record(
        _record(date_published="2026-11-30T00:52:36.817038"), "socarxiv", "socarxiv"
    )
    assert entry.published == "2026-11-30T00:00:00-05:00"
    assert entry.metadata["posted"] == "2026-11-29"


def test_categories_hold_the_last_subject_of_each_path():
    """The parents above a chosen subject are left out, so their (general) rows don't match it."""
    record = _record(subjects=[[PARENT, CHILD], [PARENT, OTHER]])
    assert _entry_from_record(record, "socarxiv", "socarxiv").categories == ["child", "other"]


def test_a_path_that_stops_at_a_parent_gives_the_parent():
    """A paper filed under a parent alone is what that parent's (general) row matches."""
    record = _record(subjects=[[PARENT], [OTHER]])
    assert _entry_from_record(record, "socarxiv", "socarxiv").categories == ["parent", "other"]
