"""Tools for searching and retrieving scholarly works from OpenAlex."""

from urllib.parse import quote

from mcp.server.fastmcp import FastMCP
from mcp.shared.exceptions import McpError
from mcp.types import INTERNAL_ERROR, ErrorData

from ..client import OpenAlexClient
from ..exceptions import OpenAlexAPIError
from ..formatters import format_work, format_works_list


async def search_works(
    client: OpenAlexClient,
    query: str = "",
    filters: str = "",
    sort: str = "relevance_score:desc",
    per_page: int = 10,
    page: int = 1,
    cursor: str | None = None,
) -> dict:
    """Search scholarly works. Shared by the MCP tool and the CLI.

    - query: Free-text search (title + abstract). Leave empty to use filters only.
    - filters: Comma-separated OpenAlex filter expressions.
      Examples: 'publication_year:>2020', 'type:article', 'institutions.id:I97018004',
                'open_access.is_oa:true', 'cited_by_count:>100', 'language:en'
    - sort: Sort order. Options: 'cited_by_count:desc', 'publication_date:desc',
            'relevance_score:desc' (only with query), 'cited_by_count:asc'
    - per_page: Results per page (1-200, default 10)
    - page: Page number for pagination (default 1)
    - cursor: Cursor token for deep pagination ('*' starts a scroll). OpenAlex
      rejects cursor and page together, so passing one drops the other.
    """
    per_page = max(1, min(200, per_page))
    params: dict = {"per_page": per_page}
    if cursor:
        params["cursor"] = cursor
    else:
        params["page"] = page
    if query:
        params["search"] = query
    if filters:
        params["filter"] = filters
    params["sort"] = _effective_sort(sort, query)
    raw = await client.request("/works", params)
    return format_works_list(raw, query=query or filters)


_RELEVANCE = "relevance_score"
_FILTER_ONLY_SORT = "cited_by_count:desc"

# External-ID namespaces OpenAlex resolves on /works/<namespace>:<id>.
_WORK_NAMESPACES = ("pmid", "pmcid", "mag")
_DOI_PREFIXES = ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi:")


def _effective_sort(sort: str, query: str) -> str:
    """Pick a sort OpenAlex will accept for this request.

    ``relevance_score`` only exists when there is a ``search`` (the bundled
    filter reference says so), yet it is the default of both the MCP tool and
    ``openalex search-works``. A filters-only call therefore asked for a sort
    the API cannot apply. Without a query, fall back to most-cited first.
    """
    if not query and (not sort or sort.startswith(_RELEVANCE)):
        return _FILTER_ONLY_SORT
    return sort or f"{_RELEVANCE}:desc"


def _work_path(identifier: str) -> str:
    ident = identifier.strip()

    if ident.startswith("https://openalex.org/"):
        ident = ident.rsplit("/", 1)[-1]
    if ident[:1] in ("W", "w") and ident[1:].isdigit():
        return f"/works/W{ident[1:]}"

    namespace, sep, value = ident.partition(":")
    if sep and namespace.lower() in _WORK_NAMESPACES:
        return f"/works/{namespace.lower()}:{value.strip()}"

    lowered = ident.lower()
    for prefix in _DOI_PREFIXES:
        if lowered.startswith(prefix):
            ident = ident[len(prefix):].strip()
            break
    # Anything else is treated as a bare DOI.
    return f"/works/https://doi.org/{quote(ident, safe='/:@!$&()*+,;=')}"


async def get_work(client: OpenAlexClient, identifier: str) -> dict:
    """Retrieve full metadata for a single scholarly work. Shared by the MCP tool and the CLI.

    - identifier: OpenAlex ID ('W2741809807'), DOI ('10.1038/s41586-021-03819-2' or full URL),
                  or PubMed ID ('pmid:34512593')
    """
    raw = await client.request(_work_path(identifier))
    return format_work(raw)


def register_works_tools(mcp: FastMCP, client: OpenAlexClient) -> None:

    @mcp.tool(
        name="openalex_search_works",
        description=(
            "Search scholarly works (articles, books, datasets, preprints, theses) in OpenAlex. "
            "Use 'query' for full-text keyword search. Use 'filters' to narrow by year, type, "
            "institution, open access, citation count, etc. "
            "Filter syntax: 'publication_year:2020-2024,type:article,open_access.is_oa:true'. "
            "Sort options: 'cited_by_count:desc', 'publication_date:desc', 'relevance_score:desc'. "
            "Returns title, DOI, authors, year, citation count, open-access status."
        ),
    )
    async def openalex_search_works(
        query: str = "",
        filters: str = "",
        sort: str = "relevance_score:desc",
        per_page: int = 10,
        page: int = 1,
    ) -> dict:
        """
        Parameters:
        - query: Free-text search (title + abstract). Leave empty to use filters only.
        - filters: Comma-separated OpenAlex filter expressions.
          Examples: 'publication_year:>2020', 'type:article', 'institutions.id:I97018004',
                    'open_access.is_oa:true', 'cited_by_count:>100', 'language:en'
        - sort: Sort order. Options: 'cited_by_count:desc', 'publication_date:desc',
                'relevance_score:desc' (only with query), 'cited_by_count:asc'
        - per_page: Results per page (1–200, default 10)
        - page: Page number for pagination (default 1)
        """
        try:
            return await search_works(client, query, filters, sort, per_page, page)
        except OpenAlexAPIError as exc:
            raise McpError(ErrorData(code=INTERNAL_ERROR, message=str(exc))) from exc

    @mcp.tool(
        name="openalex_get_work",
        description=(
            "Retrieve full metadata for a single scholarly work. Accepts an OpenAlex ID (W-number), "
            "DOI (bare '10.x/y', 'doi:10.x/y' or full URL), PubMed ID ('pmid:12345678'), "
            "PubMed Central ID ('pmcid:PMC1234567') or MAG ID ('mag:2741809807'). "
            "Returns title, abstract, all authors with affiliations, topics, citation count, "
            "open-access URL, referenced works count, and more."
        ),
    )
    async def openalex_get_work(identifier: str) -> dict:
        """
        Parameters:
        - identifier: One of:
            - OpenAlex ID: 'W2741809807' or 'https://openalex.org/W2741809807'
            - DOI: '10.1038/s41586-021-03819-2' or 'https://doi.org/10.1038/...'
            - PubMed ID: 'pmid:34512593'
        """
        try:
            return await get_work(client, identifier)
        except OpenAlexAPIError as exc:
            raise McpError(ErrorData(code=INTERNAL_ERROR, message=str(exc))) from exc
