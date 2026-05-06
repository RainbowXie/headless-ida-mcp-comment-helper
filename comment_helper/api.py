"""comment_helper.api — typed facade for agent / headless idalib usage.

GUI-decoupled. No PyQt5 / PySide / debug-library imports at module top.
All IDA SDK imports are lazy, performed inside function bodies, so this
module is importable without idalib bootstrapped.
"""
from typing import Annotated


_COMMENT_PREFIX = "[mcp]"  # marker so plugin can locate "its own" comments


def add_comment(
    ea: Annotated[int, "Effective address (function start or arbitrary instruction)"],
    text: Annotated[str, "Comment body. Server prepends '[mcp] ' marker so list/clear can find it"],
) -> dict:
    """Attach a comment to `ea`. If the address is the start of a function, sets the function comment; otherwise sets an instruction comment."""
    import ida_funcs
    import ida_bytes

    fn = ida_funcs.get_func(ea)
    annotated = f"{_COMMENT_PREFIX} {text}"
    if fn and fn.start_ea == ea:
        ok = ida_funcs.set_func_cmt(fn, annotated, False)
        kind = "function"
    else:
        ok = ida_bytes.set_cmt(ea, annotated, False)
        kind = "instruction"
    if not ok:
        from headless_ida_mcp_server.plugins import ToolError
        raise ToolError(-2, f"failed to set {kind} comment at {ea:#x}")
    return {"ea": ea, "kind": kind, "comment": annotated}


def find_comments(
    pattern: Annotated[str, "Substring pattern (case-sensitive). Empty string matches all."],
    limit: Annotated[int, "Max matches to return"] = 100,
) -> dict:
    """Search all comments (function + instruction) attached by this plugin (those carrying the [mcp] marker) for `pattern`. Returns {matches: [{ea, kind, comment}, ...], count}."""
    import idautils
    import ida_funcs
    import ida_bytes
    import idaapi

    matches: list[dict] = []
    # Function comments
    for fn_ea in idautils.Functions():
        fn = ida_funcs.get_func(fn_ea)
        if fn is None:
            continue
        cmt = ida_funcs.get_func_cmt(fn, False)
        if cmt and _COMMENT_PREFIX in cmt and pattern in cmt:
            matches.append({"ea": fn_ea, "kind": "function", "comment": cmt})
            if len(matches) >= limit:
                break
    # Instruction comments — iterate all heads as a coarse but robust scan
    if len(matches) < limit:
        seg = idaapi.get_first_seg()
        while seg and len(matches) < limit:
            for ea in idautils.Heads(seg.start_ea, seg.end_ea):
                cmt = ida_bytes.get_cmt(ea, False)
                if cmt and _COMMENT_PREFIX in cmt and pattern in cmt:
                    # Skip ones that are also function-comment dups
                    if any(m["ea"] == ea for m in matches):
                        continue
                    matches.append({"ea": ea, "kind": "instruction", "comment": cmt})
                    if len(matches) >= limit:
                        break
            seg = idaapi.get_next_seg(seg.end_ea)
    return {"matches": matches, "count": len(matches)}


def list_my_comments(
    limit: Annotated[int, "Max comments to return"] = 200,
) -> dict:
    """List every comment this plugin owns (those carrying the [mcp] marker). Same return shape as find_comments but no pattern filter."""
    return find_comments("", limit=limit)


def clear_all_my_comments() -> dict:
    """Bulk-delete every plugin-owned comment (those carrying the [mcp] marker). DESTRUCTIVE — `ida_undo` cannot recover bulk comment deletes cleanly. Returns {removed: N}."""
    import idautils
    import ida_funcs
    import ida_bytes
    import idaapi

    removed = 0
    for fn_ea in idautils.Functions():
        fn = ida_funcs.get_func(fn_ea)
        if fn is None:
            continue
        cmt = ida_funcs.get_func_cmt(fn, False)
        if cmt and _COMMENT_PREFIX in cmt:
            ida_funcs.set_func_cmt(fn, "", False)
            removed += 1
    seg = idaapi.get_first_seg()
    while seg:
        for ea in idautils.Heads(seg.start_ea, seg.end_ea):
            cmt = ida_bytes.get_cmt(ea, False)
            if cmt and _COMMENT_PREFIX in cmt:
                ida_bytes.set_cmt(ea, "", False)
                removed += 1
        seg = idaapi.get_next_seg(seg.end_ea)
    return {"removed": removed}
