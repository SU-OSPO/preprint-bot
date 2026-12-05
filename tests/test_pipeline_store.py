# test_pipeline_store.py
"""Unit tests for store_fetched_papers: only unprocessed papers are worked on."""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src" / "preprint_bot"))

from preprint_bot.pipeline import store_fetched_papers  # noqa: E402
from preprint_sources import PaperEntry  # noqa: E402


def _entry(source_id):
    return PaperEntry(
        source_id=source_id,
        title=source_id,
        abstract="",
        url="",
        pdf_url=f"https://arxiv.org/pdf/{source_id}.pdf",
        authors=[],
        categories=[],
        published="",
        source="arxiv",
    )


def _api(existing, sections):
    """API client stub: *existing* maps source_id -> id; *sections* maps id -> rows."""
    api = AsyncMock()
    api.get_or_create_user.return_value = {"id": 1, "email": "system@example.com"}
    api.get_or_create_corpus.return_value = {"id": 7, "name": "arxiv_papers"}
    api.get_paper_by_source_id.side_effect = lambda sid, src: (
        {"id": existing[sid]} if sid in existing else None
    )
    api.get_sections_by_paper.side_effect = lambda pid: sections.get(pid, [])
    new_ids = iter(range(100, 200))
    api.create_paper.side_effect = lambda **kw: {"id": next(new_ids)}
    return api


async def _store(api, entries):
    with (
        patch("preprint_bot.pipeline.download_pdfs", return_value={}) as dl,
        patch("preprint_bot.pipeline._parse_and_store_sections", new_callable=AsyncMock) as parse,
    ):
        result = await store_fetched_papers(api, entries)
    return result, dl, parse


class TestOnlyUnprocessedPapers:
    @pytest.mark.asyncio
    async def test_existing_parsed_papers_are_not_redone(self):
        api = _api(existing={"old": 1}, sections={1: [{"id": 9}]})
        (_, paper_ids, pending_ids, stored), dl, parse = await _store(
            api, [_entry("old"), _entry("new")]
        )
        assert paper_ids == {1, 100}
        assert pending_ids == {100}
        assert stored == 1
        assert [p["source_id"] for p in dl.call_args.args[0]] == ["new"]
        assert parse.call_args.args[2] == {100}

    @pytest.mark.asyncio
    async def test_stored_but_unparsed_paper_is_resumed(self):
        # An earlier run stored "old" and stopped before parsing it.
        api = _api(existing={"old": 1}, sections={})
        (_, _, pending_ids, stored), dl, parse = await _store(api, [_entry("old")])
        assert pending_ids == {1}
        assert stored == 0
        assert [p["source_id"] for p in dl.call_args.args[0]] == ["old"]
        assert parse.call_args.args[2] == {1}

    @pytest.mark.asyncio
    async def test_nothing_to_do_when_all_papers_processed(self):
        api = _api(existing={"a": 1, "b": 2}, sections={1: [{"id": 9}], 2: [{"id": 8}]})
        (_, paper_ids, pending_ids, _), dl, parse = await _store(api, [_entry("a"), _entry("b")])
        assert paper_ids == {1, 2}
        assert pending_ids == set()
        dl.assert_not_called()
        parse.assert_not_called()


class TestResumedParseFindsPdf:
    @pytest.mark.asyncio
    async def test_legacy_pdf_path_falls_back_to_current_name(self, tmp_path):
        # Row stored before filenames carried the source; its old file is gone
        # and the resumed download wrote the current name instead.
        from preprint_bot.pipeline import _parse_and_store_sections

        (tmp_path / "arxiv_2401.00001.pdf").write_bytes(b"%PDF")
        api = AsyncMock()
        api.get_papers_by_corpus.return_value = [
            {
                "id": 1,
                "source": "arxiv",
                "source_id": "2401.00001",
                "pdf_path": str(tmp_path / "2401.00001.pdf"),
            }
        ]
        with (
            patch("preprint_bot.pipeline.PDF_DIR", tmp_path),
            patch(
                "preprint_bot.pipeline.extract_grobid_sections",
                return_value={"sections": [{"header": "Intro", "text": "x"}]},
            ) as grobid,
        ):
            await _parse_and_store_sections(api, 7, {1})
        assert grobid.call_args.args[0] == tmp_path / "arxiv_2401.00001.pdf"
        api.create_section.assert_awaited_once()
        api.get_papers_by_corpus.assert_awaited_once_with(7, paper_ids={1})


class TestPapersByCorpusLookup:
    """Only the requested papers are fetched, never the whole corpus."""

    @staticmethod
    def _client():
        from preprint_bot.api_client import APIClient

        client = APIClient(base_url="http://api")
        sent = []

        async def get(url, params):
            sent.append(params)
            resp = MagicMock()
            resp.json.return_value = [{"id": i} for i in params.get("paper_ids", [0])]
            return resp

        client.client.get = get
        return client, sent

    @pytest.mark.asyncio
    async def test_chunks_long_id_lists(self):
        from preprint_bot.api_client import _EMBED_ID_CHUNK

        client, sent = self._client()
        papers = await client.get_papers_by_corpus(7, paper_ids=set(range(_EMBED_ID_CHUNK + 5)))
        await client.close()
        assert [len(p["paper_ids"]) for p in sent] == [_EMBED_ID_CHUNK, 5]
        assert all(p["corpus_id"] == 7 for p in sent)
        assert len(papers) == _EMBED_ID_CHUNK + 5

    @pytest.mark.asyncio
    async def test_empty_id_set_makes_no_request(self):
        client, sent = self._client()
        assert await client.get_papers_by_corpus(7, paper_ids=set()) == []
        await client.close()
        assert sent == []

    @pytest.mark.asyncio
    async def test_no_ids_fetches_the_corpus(self):
        client, sent = self._client()
        await client.get_papers_by_corpus(7)
        await client.close()
        assert sent == [{"corpus_id": 7}]


class TestSummarySelection:
    """Summary work follows summary state, independent of parsing."""

    @pytest.mark.asyncio
    async def test_selects_only_papers_without_an_abstract_summary(self):
        from preprint_bot.pipeline import _papers_needing_summary

        summaries = {
            1: [],  # parsed by an interrupted run, never summarized -> retried
            2: [{"mode": "abstract"}],  # already summarized -> not redone
            3: [{"mode": "full"}],  # only a different mode -> still needed
        }
        api = AsyncMock()
        api.get_summaries_by_paper.side_effect = lambda pid: summaries[pid]
        assert await _papers_needing_summary(api, {1, 2, 3}) == {1, 3}


class TestParallelParsing:
    """GROBID requests run concurrently, up to GROBID_CONCURRENCY at once."""

    @staticmethod
    def _papers(tmp_path, n):
        rows = []
        for i in range(n):
            pdf = tmp_path / f"arxiv_2401.{i:05d}.pdf"
            pdf.write_bytes(b"%PDF")
            rows.append(
                {"id": i, "source": "arxiv", "source_id": f"2401.{i:05d}", "pdf_path": str(pdf)}
            )
        return rows

    @pytest.mark.asyncio
    async def test_runs_requests_concurrently_up_to_the_cap(self, tmp_path):
        import threading
        import time

        from preprint_bot.pipeline import _parse_and_store_sections

        lock = threading.Lock()
        state = {"now": 0, "peak": 0}

        def slow_grobid(path):
            with lock:
                state["now"] += 1
                state["peak"] = max(state["peak"], state["now"])
            time.sleep(0.05)
            with lock:
                state["now"] -= 1
            return {"sections": [{"header": "Intro", "text": "x"}]}

        rows = self._papers(tmp_path, 8)
        api = AsyncMock()
        api.get_papers_by_corpus.return_value = rows
        with (
            patch("preprint_bot.pipeline.GROBID_CONCURRENCY", 3),
            patch("preprint_bot.pipeline.extract_grobid_sections", side_effect=slow_grobid),
        ):
            await _parse_and_store_sections(api, 7, {r["id"] for r in rows})
        assert state["peak"] == 3
        assert api.create_section.await_count == 8

    @pytest.mark.asyncio
    async def test_one_failing_paper_does_not_stop_the_others(self, tmp_path, capsys):
        from preprint_bot.pipeline import _parse_and_store_sections

        def grobid(path):
            if path.name == "arxiv_2401.00001.pdf":
                raise RuntimeError("500 Server Error")
            return {"sections": [{"header": "Intro", "text": "x"}]}

        rows = self._papers(tmp_path, 3)
        api = AsyncMock()
        api.get_papers_by_corpus.return_value = rows
        with patch("preprint_bot.pipeline.extract_grobid_sections", side_effect=grobid):
            await _parse_and_store_sections(api, 7, {r["id"] for r in rows})
        out = capsys.readouterr().out
        assert "Failed to process 2401.00001" in out
        assert "Parsed 2 papers" in out
        assert api.create_section.await_count == 2
