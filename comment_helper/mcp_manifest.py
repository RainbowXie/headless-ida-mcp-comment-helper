"""mcp_manifest — comment-helper plugin contract entry.

Loaded by headless-ida-mcp-server through entry_points / Path B. Top
level imports must stay IDA-free so manifest scan works in any venv.
"""
from comment_helper import __version__, api


PLUGIN = {
    "name": "comment_helper",
    "description": (
        "Agent-callable comment helper. Add / list / search / bulk-clear "
        "[mcp]-marked comments on functions and instructions. Reference "
        "implementation of the headless-ida-mcp-server plugin contract."
    ),
    "version": __version__,
    "categories": ["annotation", "demo"],
}


TOOLS = [
    {
        "name": "add_comment",
        "handler": api.add_comment,
        "description": (
            "Attach a comment to an address. Prepends [mcp] marker so the "
            "plugin can locate its own comments later. Targets function "
            "comment when ea == fn.start_ea, otherwise instruction comment. "
            "Returns {ea, kind, comment}."
        ),
        "tags": ["kind:write"],
    },
    {
        "name": "find_comments",
        "handler": api.find_comments,
        "description": (
            "Search all [mcp]-owned comments (function + instruction) for a "
            "substring pattern. Returns {matches: [{ea, kind, comment}], count}."
        ),
        "tags": ["kind:read"],
        "timeout": 60,
    },
    {
        "name": "list_my_comments",
        "handler": api.list_my_comments,
        "description": (
            "List every comment this plugin owns. Convenience wrapper around "
            "find_comments(pattern='')."
        ),
        "tags": ["kind:read"],
        "timeout": 60,
    },
    {
        "name": "clear_all_my_comments",
        "handler": api.clear_all_my_comments,
        "description": (
            "Bulk-delete every [mcp]-owned comment. UNRECOVERABLE — ida_undo "
            "cannot revert a bulk comment delete cleanly. Returns {removed: N}."
        ),
        "tags": ["kind:unsafe"],
        "timeout": 120,
    },
]
