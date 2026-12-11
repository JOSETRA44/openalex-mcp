from .aggregate import VALID_GROUP_FIELDS, InvalidGroupByError, aggregate_works, register_aggregate_tools
from .authors import get_author, register_authors_tools, search_authors
from .institutions import get_institution, register_institutions_tools, search_institutions
from .sources import get_source, register_sources_tools, search_sources
from .works import get_work, register_works_tools, search_works

__all__ = [
    "register_works_tools",
    "register_authors_tools",
    "register_institutions_tools",
    "register_sources_tools",
    "register_aggregate_tools",
    # Core tool functions — shared by the MCP server and the CLI.
    "search_works",
    "get_work",
    "search_authors",
    "get_author",
    "search_institutions",
    "get_institution",
    "search_sources",
    "get_source",
    "aggregate_works",
    "InvalidGroupByError",
    "VALID_GROUP_FIELDS",
]
