# Public MCP Config Corpus

Real, publicly published MCP client configuration files collected for regression checking with `predict-then-compile audit-mcp`.

## Layout

Each entry lives in its own folder under `corpus/<client>/<short-name>/`:

- `config.json`: the published config file (kept as published, with any secrets redacted to `<redacted>`).
- `source.json`: metadata recording `source_url`, `license`, `client`, and `notes`.

Only add configs from public sources with a license that allows redistribution. Never commit live secrets.

## Entries

| Path | Client | License | Source | Notes |
| --- | --- | --- | --- | --- |
| `claude-code/modelcontextprotocol-servers` | `claude-code` | Apache-2.0 (transitioning from MIT) | [modelcontextprotocol/servers/.mcp.json](https://github.com/modelcontextprotocol/servers/blob/main/.mcp.json) | Remote HTTP docs server |
| `claude-code/microsoft-vscode` | `claude-code` | MIT | [microsoft/vscode/.mcp.json](https://github.com/microsoft/vscode/blob/19202fa5a840df09446f3f1804fb5ecf3e6a9d9e/.mcp.json) | Tab-indented, `npm exec` stdio launcher |
| `claude-code/microsoft-playwright` | `claude-code` | Apache-2.0 | [microsoft/playwright/examples/todomvc/.mcp.json](https://github.com/microsoft/playwright/blob/caf60ae7e953a04aca123fe2a356d2b2d7a81c00/examples/todomvc/.mcp.json) | `npx` launcher without `type` field |
| `claude-code/anthropics-data-plugin` | `claude-code` | Apache-2.0 | [anthropics/knowledge-work-plugins/data/.mcp.json](https://github.com/anthropics/knowledge-work-plugins/blob/cda82fc853026cda5cfac488ea6d931cf5c89859/data/.mcp.json) | Multiple HTTP servers with blank URL placeholders |
| `vscode/microsoft-aspire` | `vscode` | MIT | [microsoft/aspire/.mcp.json](https://github.com/microsoft/aspire/blob/b693ef67adf1b241147aed366d585e53315979ce/.mcp.json) | VS Code `servers` + `inputs` shape, `dnx` stdio + HTTP |

## Validation

Run the corpus check script from the repository root:

```bash
python scripts/check_corpus.py
```

The script verifies every entry has `source_url` and `license`, parses each config as JSON or JSONC, runs `audit-mcp`'s loader and assessment with the default policy, and prints one line per file.
