"""
OSF preprint sources.

The parent class for preprint servers hosted on OSF (osf.io), such as SocArXiv.
They share one API, api.osf.io/v2, so a subclass supplies only its provider id
and category taxonomy.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import date, datetime, time, timedelta, timezone
from typing import List, Optional, Tuple
from urllib.parse import urlencode

import httpx

from .base import PaperEntry, PreprintSource
from .rxiv import _EASTERN, _yesterday_et
from .settings import USER_AGENT

_API_ROOT = "https://api.osf.io/v2"
_SITE = "https://osf.io"
# OSF's file renderer, which draws the PDF viewer on a preprint's page
_MFR = "https://mfr.osf.io"

logger = logging.getLogger(__name__)


class OsfPreprintSource(PreprintSource):
    """Fetch new papers from an OSF preprint provider; subclasses supply its data."""

    _provider: str

    @property
    def request_delay_seconds(self) -> float:
        # A self-imposed gap, as for the bioRxiv API; a day usually takes one request
        return 3.0

    def landing_url(self, source_id: str) -> str:
        return f"{_SITE}/preprints/{self._provider}/{source_id}"

    async def fetch_latest(self, categories: List[str]) -> List[PaperEntry]:
        """Fetch the papers published yesterday (Eastern Time)."""
        return await self.fetch_by_date(_yesterday_et(), categories)

    async def fetch_by_date(
        self,
        target_date,
        categories: List[str],
    ) -> List[PaperEntry]:
        """Fetch the first versions published on *target_date* (Eastern Time) in *categories*.

        The API filters by provider and publication time but not by version,
        so revisions are dropped here, along with papers outside *categories*.
        Embedded authors stop at 10 per paper, so longer lists are fetched in full.
        Any HTTP error raises instead of returning a partial list.
        """
        wanted = set(categories)
        start, end = _utc_window(target_date)

        logger.info(f"\nFetching {self.label} papers published on {target_date:%Y-%m-%d} (ET)")
        logger.info(f"  Categories: {categories}")

        params = {
            "filter[provider]": self._provider,
            "filter[date_published][gte]": start,
            "filter[date_published][lt]": end,
            "page[size]": 100,
            "embed": "bibliographic_contributors",
        }
        entries: List[PaperEntry] = []
        async with httpx.AsyncClient(timeout=30, headers={"User-Agent": USER_AGENT}) as client:
            records = await self._get_all(client, f"{_API_ROOT}/preprints/", params)
            for record in records:
                entry = _entry_from_record(record, self._provider, self.name)
                if entry is None or not wanted & set(entry.categories):
                    continue
                contributors = record["embeds"]["bibliographic_contributors"]
                if contributors["links"]["meta"]["total"] > len(contributors["data"]):
                    await asyncio.sleep(self.request_delay_seconds)
                    url = f"{_API_ROOT}/preprints/{record['id']}/bibliographic_contributors/"
                    everyone = await self._get_all(client, url, {"page[size]": 100})
                    entry.authors = _author_names(everyone)
                entries.append(entry)

        logger.info(f"  Total: {len(entries)} new papers")
        return entries

    async def _get_all(self, client: httpx.AsyncClient, url: str, params: dict) -> list:
        """Collect the items on every page of *url*, following the API's next links."""
        items: list = []
        while url:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            page = resp.json()
            items += page["data"]
            # The next link already carries the query, so params are sent only once.
            url, params = page["links"]["next"], None
            if url:
                await asyncio.sleep(self.request_delay_seconds)
        return items


def _utc_window(day: date) -> Tuple[str, str]:
    """Start and end of *day* in Eastern Time, as text for the API's UTC time filter."""
    start = datetime.combine(day, time(), _EASTERN)
    end = datetime.combine(day + timedelta(days=1), time(), _EASTERN)
    return _utc_text(start), _utc_text(end)


def _utc_text(moment: datetime) -> str:
    """*moment* in UTC, written without an offset, as OSF writes its times."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def _pdf_url(file_id: str) -> str:
    """Link to an OSF file as a PDF, converted by OSF's file renderer if it isn't one.

    About 1 in 5 SocArXiv papers is uploaded as a Word file. The renderer converts
    it to PDF, as the viewer on the paper's page does, and returns a PDF unchanged.
    """
    # The file link has its own query, so it is encoded as one value of the renderer's.
    file_url = f"{_SITE}/download/{file_id}/?direct&mode=render"
    return f"{_MFR}/export?{urlencode({'url': file_url, 'format': 'pdf'})}"


def _author_names(contributors: list) -> List[str]:
    """Names of the users in a contributors list, in author order."""
    return [c["embeds"]["users"]["data"]["attributes"]["full_name"] for c in contributors]


def _entry_from_record(record: dict, provider: str, source: str) -> Optional[PaperEntry]:
    """Convert one API record into a PaperEntry, or None unless it is version 1.

    Only version 1 is a new paper, as in the other sources.
    """
    attrs = record["attributes"]
    if attrs["version"] != 1:
        return None

    # Each version has its own id ("abc12_v2"); the bare id resolves to the newest one.
    guid = record["id"].rsplit("_v", 1)[0]

    # date_published is UTC without an offset. Papers reach the daily run
    # the day after (Eastern Time), so date them with that day, as for bioRxiv.
    published = datetime.fromisoformat(attrs["date_published"]).replace(tzinfo=timezone.utc)
    posted = published.astimezone(_EASTERN).date()
    run_day = posted + timedelta(days=1)

    file = (record["relationships"].get("primary_file") or {}).get("data")
    return PaperEntry(
        source_id=guid,
        title=attrs["title"].strip(),
        abstract=(attrs.get("description") or "").strip(),
        url=f"{_SITE}/preprints/{provider}/{guid}",
        pdf_url=_pdf_url(file["id"]) if file else "",
        authors=_author_names(record["embeds"]["bibliographic_contributors"]["data"]),
        # The subjects the author chose: the last of each path. A path stops at a parent
        # only if the author chose nothing below it, so "Sociology (general)" matches
        # only the papers filed under Sociology itself.
        categories=list(dict.fromkeys(path[-1]["id"] for path in attrs["subjects"])),
        published=datetime.combine(run_day, time(), _EASTERN).isoformat(),
        source=source,
        # published is shifted to the run day, so keep the posting day too, as for bioRxiv.
        metadata={"posted": posted.isoformat()},
    )
