"""Tests for OsfPreprintSource fetching, run through SocarxivSource, with the network mocked."""

from datetime import date
from unittest.mock import ANY, AsyncMock, Mock, call, patch

import httpx
import pytest

from preprint_sources.osf_preprints import OsfPreprintSource
from preprint_sources.socarxiv import SocarxivSource

PREPRINTS = "https://api.osf.io/v2/preprints/"


def _contributors(count, total=None):
    return {
        "data": [
            {"embeds": {"users": {"data": {"attributes": {"full_name": f"Author {i}"}}}}}
            for i in range(count)
        ],
        "links": {"meta": {"total": count if total is None else total}},
    }


def _record(guid, version=1, subject="child", contributors=None, path=None):
    return {
        "id": f"{guid}_v{version}",
        "attributes": {
            "version": version,
            "title": "T",
            "description": "",
            "date_published": "2026-11-24T15:00:00.000000",
            "subjects": [[{"id": s, "text": "S"} for s in path or [subject]]],
        },
        "relationships": {"primary_file": {"data": {"id": "f", "type": "files"}}},
        "embeds": {"bibliographic_contributors": contributors or _contributors(1)},
    }


def _response(url, data, next_url=None):
    return httpx.Response(
        200,
        json={"data": data, "links": {"next": next_url}},
        request=httpx.Request("GET", url),
    )


@patch("preprint_sources.osf_preprints.asyncio.sleep", new_callable=AsyncMock)
@patch.object(OsfPreprintSource, "_get_all", new_callable=AsyncMock)
class TestFetchByDate:
    async def test_requests_one_eastern_day_of_the_provider(self, mock_get_all, _mock_sleep):
        mock_get_all.return_value = []
        await SocarxivSource().fetch_by_date(date(2026, 11, 24), ["child"])
        mock_get_all.assert_awaited_once_with(
            ANY,
            PREPRINTS,
            {
                "filter[provider]": "socarxiv",
                "filter[date_published][gte]": "2026-11-24T05:00:00",
                "filter[date_published][lt]": "2026-11-25T05:00:00",
                "page[size]": 100,
                "embed": "bibliographic_contributors",
            },
        )

    async def test_revisions_and_other_subjects_are_dropped(self, mock_get_all, _mock_sleep):
        """Both dropped papers have over 10 authors, so one request shows none was refetched."""
        many = _contributors(10, total=12)
        mock_get_all.return_value = [
            _record("keep"),
            _record("revised", version=2, contributors=many),
            _record("elsewhere", subject="other", contributors=many),
        ]
        out = await SocarxivSource().fetch_by_date(date(2026, 11, 24), ["child"])
        assert [e.source_id for e in out] == ["keep"]
        assert mock_get_all.await_count == 1

    async def test_parent_matches_only_papers_filed_under_it_alone(self, mock_get_all, _mock_sleep):
        """Following "Sociology (general)" brings papers filed under Sociology, not below it."""
        mock_get_all.return_value = [
            _record("general", path=["sbs", "sociology"]),
            _record("below", path=["sbs", "sociology", "migration"]),
        ]
        out = await SocarxivSource().fetch_by_date(date(2026, 11, 24), ["sociology"])
        assert [e.source_id for e in out] == ["general"]

    async def test_more_than_ten_authors_are_fetched_in_full(self, mock_get_all, mock_sleep):
        everyone = _contributors(12)["data"]
        mock_get_all.side_effect = [
            [_record("big", contributors=_contributors(10, total=12))],
            everyone,
        ]
        out = await SocarxivSource().fetch_by_date(date(2026, 11, 24), ["child"])
        assert out[0].authors == [f"Author {i}" for i in range(12)]
        assert mock_get_all.await_args_list[1] == call(
            ANY, f"{PREPRINTS}big_v1/bibliographic_contributors/", {"page[size]": 100}
        )
        mock_sleep.assert_awaited_once_with(3.0)

    async def test_ten_authors_need_no_extra_request(self, mock_get_all, _mock_sleep):
        """The API embeds up to 10 authors per paper, so a list of exactly 10 is complete."""
        mock_get_all.return_value = [_record("ten", contributors=_contributors(10))]
        out = await SocarxivSource().fetch_by_date(date(2026, 11, 24), ["child"])
        assert len(out[0].authors) == 10
        assert mock_get_all.await_count == 1


@patch("preprint_sources.osf_preprints.asyncio.sleep", new_callable=AsyncMock)
class TestGetAll:
    async def test_follows_next_links_to_the_last_page(self, mock_sleep):
        next_url = f"{PREPRINTS}?page=2"
        client = Mock()
        client.get = AsyncMock(
            side_effect=[
                _response(PREPRINTS, ["a", "b"], next_url=next_url),
                _response(next_url, ["c"]),
            ]
        )
        items = await SocarxivSource()._get_all(client, PREPRINTS, {"page[size]": 100})
        assert items == ["a", "b", "c"]
        assert client.get.await_args_list == [
            call(PREPRINTS, params={"page[size]": 100}),
            call(next_url, params=None),
        ]
        mock_sleep.assert_awaited_once_with(3.0)

    async def test_error_on_a_later_page_raises(self, _mock_sleep):
        next_url = f"{PREPRINTS}?page=2"
        client = Mock()
        client.get = AsyncMock(
            side_effect=[
                _response(PREPRINTS, ["a"], next_url=next_url),
                httpx.Response(502, request=httpx.Request("GET", next_url)),
            ]
        )
        with pytest.raises(httpx.HTTPStatusError):
            await SocarxivSource()._get_all(client, PREPRINTS, {})
