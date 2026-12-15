# Official Google MCP bridge

`google-mcp-bridge.py` exposes one official Google-hosted Workspace MCP endpoint
over stdio, using the existing `google-workspace-mcp` OAuth credential file.
DSH and opencode use this bridge to reach the official servers.

Usage:

```bash
python3 scripts/google-mcp-bridge.py https://gmailmcp.googleapis.com/mcp/v1self
python3 scripts/google-mcp-bridge.py https://calendarmcp.googleapis.com/mcp/v1self
python3 scripts/google-mcp-bridge.py https://drivemcp.googleapis.com/mcp/v1self
```

The bridge selects the single authorized-user JSON under
`~/.local/share/google-workspace-mcp/credentials/`. When more than one account
exists, set `GOOGLE_OAUTH_CREDENTIALS` to the file to use.

## Endpoint choice

- **`/mcp/v1self`** — use this with DSH and opencode. It exposes 25 Gmail tools,
  8 Calendar tools and 12 Drive tools. It omits tools that require MCP form
  elicitation: Gmail send/reply/forward and sensitive label actions; Calendar
  delete; Drive share, comment reply/resolve, shared-drive listing, request
  access and revision upload.
- **`/mcp/v1`** — exposes the full 30 Gmail / 9 Calendar / 18 Drive tools, but
  sensitive actions expect MCP form elicitation. DSH's MCP client advertises
  no elicitation capability and opencode's has not been verified, so do not
  wire `v1` into either client until elicitation (or an equivalent local
  approval mechanism) is implemented.

## Status

Tested 2026-12-15 with the MCP SDK and stdio against Gmail, Calendar and Drive
using the existing OAuth credentials. Gmail `list_labels`, Calendar
`list_calendars` and Drive `list_recent_files` succeeded. It is wired into the
DSH web profile and the opencode config as `google-gmail`, `google-calendar`
and `google-drive`, all on the `v1self` endpoints. The bridge is fork-local and
must never be upstreamed:
it is tied to this machine's OAuth credential layout and to the migration from
this fork to Google's servers.
