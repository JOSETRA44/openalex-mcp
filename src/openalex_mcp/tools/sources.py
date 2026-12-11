"""Tools for searching journals, conferences, and other publication sources in OpenAlex."""

import re

from mcp.server.fastmcp import FastMCP
from mcp.shared.exceptions import McpError
from mcp.types import INTERNAL_ERROR, ErrorData

from ..client import OpenAlexClient
from ..exceptions import OpenAlexAPIError
from ..formatters import format_source, format_sources_list

# ISSN: four digits, hyphen, three digits and a check character that is a digit
# or X (e.g. 0002-953X). Plenty of real journals end in X.
_ISSN = re.compile(r"\d{4}-\d{3}[\dX]", re.IGNORECASE)


async def search_sources(
    client: OpenAlexClient,
    query: str = "",
    filters: str = "",
    source_type: str = "",
    is_oa: bool | None = None,
    per_page: int = 10,
    cursor: str | None = None,
) -> dict:
    """Search journals, conference proceedings, and repositories. Shared by the MCP tool and the CLI.

    - query: Name search (e.g. 'Nature', 'PLOS ONE', 'NeurIPS')
    - filters: Additional comma-separated filter expressions
    - source_type: 'journal', 'repository', 'conference', 'book series', 'ebook platform'
    - is_oa: True to show only open-access sources
    - per_page: Results per page (1-200, default 10)
    - cursor: Cursor token for deep pagination ('*' starts a scroll)
    """
    per_page = max(1, min(200, per_page))
    params: dict = {"per_page": per_page}
    if cursor:
        params["cursor"] = cursor
    if query:
        params["search"] = query
    filter_parts = []
    if filters:
        filter_parts.append(filters)
    if source_type:
        filter_parts.append(f"type:{source_type}")
    if is_oa is not None:
        filter_parts.append(f"is_oa:{'true' if is_oa else 'false'}")
    if filter_parts:
        params["filter"] = ",".join(filter_parts)
    raw = await client.request("/sources", params)
    return format_sources_list(raw, query=query)


def _source_path(source_id: str) -> str:
    ident = source_id.strip()
    if ident.startswith("https://openalex.org/"):
        ident = ident.rsplit("/", 1)[-1]

    if ident.startswith("S") and ident[1:].isdigit():
        return f"/sources/{ident}"
    if _ISSN.fullmatch(ident):
        return f"/sources/issn:{ident.upper()}"
    return f"/sources/{ident}"


async def get_source(client: OpenAlexClient, source_id: str) -> dict:
    """Get full details for a journal, conference, or repository. Shared by the MCP tool and the CLI.

    - source_id: OpenAlex ID ('S2764455111'), ISSN ('1476-4687'),
                 or full URL ('https://openalex.org/S2764455111')
    """
    raw = await client.request(_source_path(source_id))
    return format_source(raw)


def register_sources_tools(mcp: FastMCP, client: OpenAlexClient) -> None:

    @mcp.tool(
        name="openalex_search_sources",
        description=(
            "Search journals, conference proceedings, repositories, and other publication venues "
            "in OpenAlex. Returns ISSN, publisher, open-access status, h-index, works count, "
            "and citation count. Use the returned 'openalex_id' in work filters: "
            "'primary_location.source.id:{id}'"
        ),
    )
    async def openalex_search_sources(
        query: str = "",
        filters: str = "",
        source_type: str = "",
        is_oa: bool | None = None,
        per_page: int = 10,
    ) -> dict:
        """
        Parameters:
        - query: Name search (e.g. 'Nature', 'PLOS ONE', 'NeurIPS')
        - filters: Additional comma-separated filter expressions
        - source_type: 'journal', 'repository', 'conference', 'book series', 'ebook platform'
        - is_oa: True to show only open-access sources
        - per_page: Results per page (1–200, default 10)
        """
        try:
            return await search_sources(client, query, filters, source_type, is_oa, per_page)
        except OpenAlexAPIError as exc:
            raise McpError(ErrorData(code=INTERNAL_ERROR, message=str(exc))) from exc

    @mcp.tool(
        name="openalex_get_source",
        description=(
            "Get full details for a journal, conference, or repository: ISSN, publisher, "
            "open-access status, DOAJ listing, total works, citations, h-index, i10-index, "
            "and top research topics. Accepts OpenAlex Source ID (S-number) or ISSN."
        ),
    )
    async def openalex_get_source(source_id: str) -> dict:
        """
        Parameters:
        - source_id: OpenAlex ID ('S2764455111'), ISSN ('1476-4687'),
                     or full URL ('https://openalex.org/S2764455111')
        """
        try:
            return await get_source(client, source_id)
        except OpenAlexAPIError as exc:
            raise McpError(ErrorData(code=INTERNAL_ERROR, message=str(exc))) from exc
