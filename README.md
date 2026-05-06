# headless-ida-mcp-comment-helper

A reference plugin for [headless-ida-mcp-server](https://github.com/RainbowXie/headless-ida-mcp-server) — agent-callable helpers that read, list, search, and bulk-clear `[mcp]`-marked comments on IDA functions and instructions.

This repo is the worked example for the fork's plugin contract. Open it side-by-side with:

- [Plugin contract spec](https://github.com/RainbowXie/headless-ida-mcp-server/blob/main/openspec/specs/mcp-plugin-contract/spec.md)
- [Plugin adaptation guide (中文)](https://github.com/RainbowXie/headless-ida-mcp-server/blob/main/docs/plugin-adaptation-guide.md)

If you are writing your own plugin, the layout below is the entire shape — `pyproject.toml` + `comment_helper/` + `tests/` is enough.

## What this plugin does

Four agent-callable tools over IDA's standard comment APIs (`ida_funcs.set_func_cmt` / `ida_bytes.set_cmt` etc.):

| Tool | Capability tier | Purpose |
|------|-----------------|---------|
| `comment_helper__add_comment(ea, text)` | `kind:write` (auto-undoable) | Attach a `[mcp]`-prefixed comment to a function start or arbitrary instruction. |
| `comment_helper__find_comments(pattern, limit=100)` | `kind:read` | Substring-search every `[mcp]`-owned comment. |
| `comment_helper__list_my_comments(limit=200)` | `kind:read` | List all `[mcp]`-owned comments. |
| `comment_helper__clear_all_my_comments()` | `kind:unsafe` (NOT auto-undone) | Bulk-delete every `[mcp]`-owned comment. Destructive. |

Comments are marked with a literal `[mcp]` prefix on write so list/search/clear know which comments belong to this plugin. Pre-existing IDA comments are never touched.

## Why this exists

The fork ships a plugin contract (`mcp_manifest.py`) but no end-to-end working third-party example. This repo plugs that gap. Plugin authors copying the layout get:

- **Right packaging** — entry-point group `headless_ida_mcp.plugins` is registered, so the fork picks the plugin up automatically once the package is `pip install`-ed into the same venv.
- **Right separation** — `api.py` (typed Python facade, lazy IDA imports) is split from `mcp_manifest.py` (declarative description). The same `api.py` is usable by other tooling without going through MCP.
- **Right typing** — `Annotated[type, "description"]` on every parameter so the fork's `inspect.signature` + JSON Schema synthesis produces useful argument docs for the agent.
- **Right error model** — handlers raise `headless_ida_mcp_server.plugins.ToolError(code, message)`, which the wrapper converts to the structured string `error: <code>: <message>`.
- **Right capability tiers** — every tool carries exactly one `kind:read` / `kind:write` / `kind:unsafe` tag. `kind:write` triggers auto-undo around the call; `kind:unsafe` is allowed to mutate without undo and is documented as such.
- **IDA-free import** — `mcp_manifest.py` does not import `ida_*` at module top, so the manifest is scannable from any venv (the fork's `plugins()` discovery loop runs IDA-free). All `ida_*` imports happen inside `api.py` function bodies.

## Layout

```
headless-ida-mcp-comment-helper/
├── README.md                   # this file
├── LICENSE                     # MIT
├── pyproject.toml              # PEP 621 + entry_points
├── comment_helper/
│   ├── __init__.py             # __version__
│   ├── api.py                  # 4 typed Python functions
│   └── mcp_manifest.py         # PLUGIN dict + TOOLS list
└── tests/
    └── test_manifest.py        # IDA-free import + manifest schema checks
```

Five Python source files. That is the whole contract.

## Install

Two paths — pick one. Path A is recommended.

### Path A — `pip install` into the fork's venv (recommended)

```bash
git clone https://github.com/RainbowXie/headless-ida-mcp-comment-helper.git
cd headless-ida-mcp-comment-helper
pip install -e .         # using fork's venv
```

The package's entry point in `[project.entry-points."headless_ida_mcp.plugins"]` makes the fork's plugin loader find it automatically.

### Path B — drop directory + set `IDA_MCP_PLUGIN_PATHS`

If you don't want to publish to PyPI / pip-install, the fork also scans plugin directories:

```bash
export IDA_MCP_PLUGIN_PATHS=/abs/path/to/headless-ida-mcp-comment-helper
# or copy the comment_helper/ folder into ~/.idapro/plugins/
```

The fork detects `mcp_manifest.py` in each directory under those paths.

## Use it from an agent

End-to-end agent flow with the fork's MCP server:

```jsonc
// 1. Discover available plugins (IDA-free metadata)
call_tool("plugins")
// → {plugins: [{name: "comment_helper", description: "...", enabled: false, tools: 4}, ...]}

// 2. Peek at a plugin's tools without installing them into the session
call_tool("plugin_tools", {"name": "comment_helper"})
// → [{name: "comment_helper__add_comment", description: "...", inputSchema: {...}}, ...]

// 3. Opt this session into the plugin
call_tool("enable_plugin", {"name": "comment_helper"})
// → {ok: true, plugin: "comment_helper", added: ["comment_helper__add_comment", ...]}
// (server emits notifications/tools/list_changed)

// 4. Use the tools (now visible in list_tools())
call_tool("comment_helper__add_comment", {"ea": 0x1400012f0, "text": "main loop"})
// → {ea: 5368713968, kind: "function", comment: "[mcp] main loop"}

call_tool("comment_helper__find_comments", {"pattern": "loop"})
// → {matches: [{ea: 5368713968, kind: "function", comment: "[mcp] main loop"}], count: 1}

// 5. (optional) Disable when done
call_tool("disable_plugin", {"name": "comment_helper"})
```

`kind:write` triggers the fork's auto-undo: a snapshot is taken before `add_comment` runs, so a follow-up `undo()` reverts that single edit cleanly.

`kind:unsafe` (`clear_all_my_comments`) skips auto-undo because IDA's undo cannot recover a bulk comment delete, and pretending otherwise is misleading. Tool description warns the agent.

### `ToolError` example

If you call `add_comment` with an address IDA refuses to write:

```jsonc
call_tool("comment_helper__add_comment", {"ea": 0x0, "text": "won't stick"})
// → "error: -2: failed to set instruction comment at 0x0"
```

The string format is the contract: `error: <code>: <message>`. Anything else (a `KeyError`, a segfault wrapper, etc.) becomes `error: <ExcType>: <message>` plus a server-side stderr traceback.

## Tests

```bash
pip install pytest
pytest tests/
```

The tests run **without idalib** — they only validate the manifest schema (Plugin block complete, 4 tools, all three kinds present, handlers callable, no `ida_*` leak at top level). This is the same gate the fork's discovery loop relies on.

## Apply this pattern to your plugin

1. Copy this repo's structure.
2. Rename `comment_helper/` to your package name; update `pyproject.toml` `[project].name`, the `entry_points` key, and `[tool.setuptools.packages.find].include`.
3. Replace `api.py` with your typed functions (lazy `ida_*` imports inside each function body, `Annotated[T, "doc"]` on every parameter).
4. Update `mcp_manifest.py`'s `PLUGIN` block + `TOOLS` list. One `kind:` tag per tool.
5. Reuse `tests/test_manifest.py` as-is — only the imports and counts change.
6. `pip install -e .` into the fork's venv. The fork's `plugins()` should now list your plugin.

That's it. No subclassing, no service registration, no GUI hooks.

## License

MIT — see `LICENSE`.
