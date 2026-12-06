"""Unit tests for the pure OSF helpers: the UTC time window and record conversion."""

from datetime import date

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
        pdf_url="https://osf.io/download/file1/",
        authors=["Ann Lee", "Bo Chen"],
        categories=["parent", "child"],
        published="2026-11-25T00:00:00-05:00",
        source="socarxiv",
        metadata={"posted": "2026-11-24T15:00:00.000000"},
    )


def test_revision_is_skipped():
    assert _entry_from_record(_record(version=2), "socarxiv", "socarxiv") is None


def test_evening_post_is_dated_by_its_eastern_day():
    """00:52 UTC on Nov 30 is still Nov 29 in New York, so the paper is dated Nov 30, not Dec 1."""
    entry = _entry_from_record(
        _record(date_published="2026-11-30T00:52:36.817038"), "socarxiv", "socarxiv"
    )
    assert entry.published == "2026-11-30T00:00:00-05:00"
    assert entry.metadata["posted"] == "2026-11-30T00:52:36.817038"


def test_categories_hold_every_subject_on_every_path_once():
    """A parent's (all) leaf must match the papers labeled with its children."""
    record = _record(subjects=[[PARENT, CHILD], [PARENT, OTHER]])
    assert _entry_from_record(record, "socarxiv", "socarxiv").categories == [
        "parent",
        "child",
        "other",
    ]
