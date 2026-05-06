"""Manifest schema validation. Runs in any venv — no idalib required."""
import sys


def test_manifest_loadable_without_ida():
    from comment_helper import mcp_manifest  # noqa: F401

    ida_modules = [m for m in sys.modules if m.startswith(("ida_", "idaapi", "idc", "idautils"))]
    assert ida_modules == [], f"top-level IDA leak: {ida_modules}"


def test_plugin_block_complete():
    from comment_helper import mcp_manifest as m

    assert m.PLUGIN["name"] == "comment_helper"
    assert m.PLUGIN["description"]
    assert m.PLUGIN["version"]
    assert isinstance(m.PLUGIN["categories"], list)


def test_tools_count_and_shape():
    from comment_helper import mcp_manifest as m

    assert len(m.TOOLS) == 4
    seen_kinds = []
    for t in m.TOOLS:
        assert t["name"]
        assert callable(t["handler"])
        assert t["description"]
        kinds = [tag for tag in t["tags"] if tag.startswith("kind:")]
        assert len(kinds) == 1
        seen_kinds.append(kinds[0])
    # demonstrates all three kind tiers
    assert "kind:read" in seen_kinds
    assert "kind:write" in seen_kinds
    assert "kind:unsafe" in seen_kinds


def test_version_consistency():
    from comment_helper import __version__, mcp_manifest

    assert mcp_manifest.PLUGIN["version"] == __version__


def test_each_handler_callable():
    from comment_helper import api, mcp_manifest

    expected = {
        api.add_comment,
        api.find_comments,
        api.list_my_comments,
        api.clear_all_my_comments,
    }
    actual = {t["handler"] for t in mcp_manifest.TOOLS}
    assert actual == expected
