"""What the tool functions actually ask OpenAlex for.

The formatters are tested against canned responses elsewhere; this file pins
down the other half — the path and query string each tool builds — because a
wrong request fails only against the live API, never in a hermetic test run.
"""

from __future__ import annotations

import pytest

from openalex_mcp.tools import get_source, get_work, search_works
from openalex_mcp.tools.sources import _source_path
from openalex_mcp.tools.works import _work_path

EMPTY_LIST = {"meta": {"count": 0, "page": 1, "per_page": 10}, "results": []}


async def _sent_params(recording_transport, make_client, **kwargs) -> dict[str, str]:
    transport = recording_transport(EMPTY_LIST)
    async with make_client(transport) as client:
        await search_works(client, **kwargs)
    return dict(transport.calls[0].params)


# ─── search_works sort ───────────────────────────────────────────────────────
# relevance_score only exists alongside a search; the bundled filter reference
# says so. It is also the default sort of the MCP tool and the CLI, so a
# filters-only call must not forward it.


async def test_a_filters_only_search_does_not_send_a_relevance_sort(recording_transport, make_client):
    params = await _sent_params(recording_transport, make_client, filters="publication_year:2024")
    assert params["sort"] == "cited_by_count:desc"
    assert "search" not in params


async def test_an_explicit_relevance_sort_without_a_query_falls_back(recording_transport, make_client):
    params = await _sent_params(
        recording_transport, make_client, filters="type:article", sort="relevance_score:desc"
    )
    assert params["sort"] == "cited_by_count:desc"


async def test_a_query_keeps_the_default_relevance_sort(recording_transport, make_client):
    params = await _sent_params(recording_transport, make_client, query="graph neural networks")
    assert params["search"] == "graph neural networks"
    assert params["sort"] == "relevance_score:desc"


async def test_an_explicit_sort_is_honoured_without_a_query(recording_transport, make_client):
    params = await _sent_params(
        recording_transport, make_client, filters="type:article", sort="publication_date:desc"
    )
    assert params["sort"] == "publication_date:desc"


async def test_an_empty_sort_with_a_query_is_never_sent_blank(recording_transport, make_client):
    params = await _sent_params(recording_transport, make_client, query="x", sort="")
    assert params["sort"] == "relevance_score:desc"


async def test_per_page_is_clamped_to_the_api_maximum(recording_transport, make_client):
    params = await _sent_params(recording_transport, make_client, query="x", per_page=5000)
    assert params["per_page"] == "200"


# ─── get_work identifiers ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("identifier", "path"),
    [
        ("W2741809807", "/works/W2741809807"),
        ("w2741809807", "/works/W2741809807"),
        ("https://openalex.org/W2741809807", "/works/W2741809807"),
        ("10.1038/s41586-021-03819-2", "/works/https://doi.org/10.1038/s41586-021-03819-2"),
        ("doi:10.1038/s41586-021-03819-2", "/works/https://doi.org/10.1038/s41586-021-03819-2"),
        ("https://doi.org/10.1038/s41586-021-03819-2", "/works/https://doi.org/10.1038/s41586-021-03819-2"),
        ("https://dx.doi.org/10.1038/s41586-021-03819-2", "/works/https://doi.org/10.1038/s41586-021-03819-2"),
        ("  10.1038/s41586-021-03819-2  ", "/works/https://doi.org/10.1038/s41586-021-03819-2"),
        ("pmid:34512593", "/works/pmid:34512593"),
        ("PMID:34512593", "/works/pmid:34512593"),
        ("pmcid:PMC8371605", "/works/pmcid:PMC8371605"),
        ("mag:2741809807", "/works/mag:2741809807"),
    ],
)
def test_work_identifiers_resolve_to_the_right_path(identifier: str, path: str) -> None:
    assert _work_path(identifier) == path


async def test_get_work_requests_the_resolved_path(recording_transport, make_client):
    transport = recording_transport({"id": "https://openalex.org/W1", "title": "T"})
    async with make_client(transport) as client:
        await get_work(client, "doi:10.1000/xyz")
    assert transport.calls[0].path == "/works/https://doi.org/10.1000/xyz"


# ─── get_source identifiers ──────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("identifier", "path"),
    [
        ("S137773608", "/sources/S137773608"),
        ("https://openalex.org/S137773608", "/sources/S137773608"),
        ("0028-0836", "/sources/issn:0028-0836"),
        # The ISSN check character can be X. These were sent as /sources/<raw>
        # before, which OpenAlex answers with 404.
        ("0002-953X", "/sources/issn:0002-953X"),
        ("0002-953x", "/sources/issn:0002-953X"),
    ],
)
def test_source_identifiers_resolve_to_the_right_path(identifier: str, path: str) -> None:
    assert _source_path(identifier) == path


async def test_get_source_requests_an_issn_ending_in_x(recording_transport, make_client):
    transport = recording_transport({"id": "https://openalex.org/S1", "display_name": "J"})
    async with make_client(transport) as client:
        await get_source(client, "0002-953X")
    assert transport.calls[0].path == "/sources/issn:0002-953X"
