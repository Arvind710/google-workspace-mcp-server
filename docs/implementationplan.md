# MCP Server for Google Workspace Integration — Implementation Plan

Build a Python-based MCP server that exposes Gmail (draft & send) and Google Docs (append content) capabilities to any MCP-compatible AI agent, using the official `mcp` Python SDK (FastMCP) and Google API client libraries.

## Decisions Made

- **Authentication**: OAuth 2.0
- **Transport Mode**: SSE (Server-Sent Events) for remote hosting support.
- **Email Body**: Auto-detects HTML vs Plain Text.
- **Scope Granularity**: `gmail.compose` and `gmail.send` will be used.

---

## Proposed Changes

### Project Structure

```
google-workspace-mcp/
├── pyproject.toml              # Project metadata & dependencies (uv / pip)
├── README.md                   # Setup & usage instructions
├── mcp.json                    # Example MCP client config snippet
├── .env.example                # Template for required env vars
├── src/
│   └── google_workspace_mcp/
│       ├── __init__.py
│       ├── server.py           # FastMCP server entry-point & tool definitions
│       ├── auth.py             # Google OAuth2 credential management
│       ├── gmail_tools.py      # Gmail draft & send logic
│       ├── docs_tools.py       # Google Docs append logic
│       └── errors.py           # Custom error types & descriptive error messages
└── tests/
    ├── conftest.py
    ├── test_gmail_tools.py
    ├── test_docs_tools.py
    └── test_auth.py
```

---

### Phase 0 — Project Bootstrap

#### [NEW] [pyproject.toml](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/pyproject.toml)

- Define project metadata, Python `>=3.10` requirement.
- Core dependencies:
  - `mcp[cli]` (official MCP Python SDK / FastMCP, with CLI for SSE)
  - `google-api-python-client`
  - `google-auth-oauthlib` (OAuth 2.0 desktop flow)
  - `python-dotenv`
- Dev dependencies: `pytest`, `pytest-asyncio`.

#### [NEW] [.env.example](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/.env.example)

```env
# === OAuth 2.0 ===
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_TOKEN_PATH=token.json        # auto-created after first auth
```

---

### Phase 1 — Authentication Module

#### [NEW] [src/google_workspace_mcp/auth.py](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/src/google_workspace_mcp/auth.py)

Implements a `get_credentials()` function that:

- Loads cached `token.json`; if expired, auto-refreshes; if missing, launches browser-based consent flow via `google-auth-oauthlib`.
- **Scopes requested**:
  - `https://www.googleapis.com/auth/gmail.compose`
  - `https://www.googleapis.com/auth/gmail.send`
  - `https://www.googleapis.com/auth/documents`
- Raises a clear `AuthenticationError` (from `errors.py`) with actionable messages on failure.
- Token refresh is handled transparently before every API call.

---

### Phase 2 — Error Handling

#### [NEW] [src/google_workspace_mcp/errors.py](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/src/google_workspace_mcp/errors.py)

Define structured error helpers that convert Google API `HttpError` exceptions into descriptive, agent-friendly messages:

| Google Error | Mapped Message |
|---|---|
| `401 Unauthorized` | `"Authentication Error: Credentials are invalid or expired. Re-run auth setup."` |
| `403 Forbidden` | `"Permission Denied: Insufficient scopes or the target resource is not shared with this account."` |
| `404 Not Found` | `"Invalid Document ID: No document found for the given ID."` |
| `429 Too Many Requests` | `"Gmail API Quota Exceeded: Retry after a short delay."` |
| Generic | `"Google API Error ({status}): {message}"` |

Each error is returned as a JSON-structured `content` block with `is_error=True` so the MCP client can reason about recovery.

---

### Phase 3 — Gmail Tools

#### [NEW] [src/google_workspace_mcp/gmail_tools.py](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/src/google_workspace_mcp/gmail_tools.py)

Two internal functions consumed by the server tool definitions:

##### `create_draft(to, subject, body, cc=None, bcc=None) → dict`
1. Build a MIME `EmailMessage` with `To`, `Cc`, `Bcc`, `Subject`, and body.
2. **Auto-detect HTML vs Plain Text**: If `body` contains HTML tags, set content subtype to `html`, otherwise `plain`.
3. Base64url-encode the raw message.
4. Call `gmail.users().drafts().create(userId="me", body={"message": {"raw": encoded}})`.
5. Return `{"draft_id": ..., "message": "Draft created successfully."}`.

##### `send_email(to, subject, body, cc=None, bcc=None) → dict`
1. Build MIME message (same as draft, with auto-detecting HTML).
2. Call `gmail.users().messages().send(userId="me", body={"raw": encoded})`.
3. Return `{"message_id": ..., "message": "Email sent successfully."}`.

Both functions:
- Accept `to` as `list[str]`, validate each address.
- Wrap Google API errors using the `errors.py` handler.

---

### Phase 4 — Google Docs Tools

#### [NEW] [src/google_workspace_mcp/docs_tools.py](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/src/google_workspace_mcp/docs_tools.py)

##### `append_to_doc(document_id, content) → dict`
1. Validate `document_id` is non-empty.
2. Build a `batchUpdate` request using `insertText` with `endOfSegmentLocation` (empty `segmentId`), which reliably appends to the document body without manual index calculation.
3. Call `docs.documents().batchUpdate(documentId=document_id, body={"requests": requests})`.
4. Return `{"document_id": ..., "revision_id": ..., "message": "Content appended successfully."}`.

---

### Phase 5 — MCP Server Entry Point (FastMCP)

#### [NEW] [src/google_workspace_mcp/server.py](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/src/google_workspace_mcp/server.py)

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Google Workspace MCP Server")
```

Register three tools using `@mcp.tool()` decorators:

| Tool Name | Description | Inputs | Output |
|---|---|---|---|
| `gmail_draft_email` | Create a draft email in Gmail | `to: list[str]`, `subject: str`, `body: str`, `cc: list[str] = []`, `bcc: list[str] = []` | Draft ID + success message |
| `gmail_send_email` | Compose and send an email via Gmail | Same as draft | Message ID + confirmation |
| `google_docs_append` | Append text content to a Google Doc | `document_id: str`, `content: str` | Revision ID + confirmation |

Each tool:
- Has a clear docstring that serves as the tool description for the LLM.
- Delegates to the corresponding function in `gmail_tools.py` / `docs_tools.py`.
- Catches and returns errors via `errors.py` with `is_error=True`.
- Contains **zero** agent-specific or prompt-specific logic (fully generic wrappers).

Entry point at bottom:
```python
if __name__ == "__main__":
    # Configure FastMCP to use SSE transport for remote hosting
    mcp.run(transport="sse", port=8000)
```

---

### Phase 6 — Documentation & Config

#### [NEW] [README.md](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/README.md)

Contents:
1. **Overview** — what the server does and which tools it exposes.
2. **Prerequisites** — Python 3.10+, `uv` (recommended) or `pip`.
3. **Google Cloud Console Setup** — step-by-step:
   - Create project → Enable Gmail API & Docs API.
   - Configure OAuth consent screen (External, add test users).
   - Create OAuth Client ID (Desktop) → download `credentials.json`.
4. **Installation** — `uv sync` or `pip install -e .`.
5. **Environment Variables** — reference `.env.example`.
6. **Running the Server** — `python -m google_workspace_mcp.server` or `uv run ...` (runs on `http://localhost:8000/sse` by default).
7. **Testing with MCP Inspector** — `npx -y @modelcontextprotocol/inspector ...`.

---

### Phase 7 — Tests

#### [NEW] [tests/test_auth.py](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/tests/test_auth.py)
- Test credential loading from cached token.
- Test graceful error when credentials file is missing.

#### [NEW] [tests/test_gmail_tools.py](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/tests/test_gmail_tools.py)
- Unit-test MIME message construction (correct headers, base64 encoding, HTML detection).
- Mock `gmail.users().drafts().create()` → verify returned draft ID.
- Mock `gmail.users().messages().send()` → verify returned message ID.
- Test error mapping for `HttpError(403)`, `HttpError(429)`.

#### [NEW] [tests/test_docs_tools.py](file:///Users/arvindchaudhary/Downloads/Google%20Workspace%20MCP%20server/tests/test_docs_tools.py)
- Mock `docs.documents().batchUpdate()` → verify `insertText` request structure.
- Test error mapping for `HttpError(404)` (invalid doc ID).

---

## Verification Plan

### Automated Tests

```bash
# Run all unit tests
uv run pytest tests/ -v
```

### Manual Verification

1. **MCP Inspector**: Launch the server with the MCP Inspector to interactively invoke each tool and verify JSON schema, inputs, and outputs:
   ```bash
   npx -y @modelcontextprotocol/inspector --url http://localhost:8000/sse
   ```
2. **Gmail draft tool**: Create a draft, verify it appears in Gmail Drafts folder.
3. **Gmail send tool**: Send a test email to yourself, verify receipt.
4. **Docs append tool**: Append text to a test Google Doc, verify content appears at the end.
5. **Error scenarios**: Test with an invalid document ID, expired token, and missing credentials to confirm descriptive error messages are returned.

---

## Implementation Order Summary

| Phase | Deliverable | Est. Effort |
|---|---|---|
| 0 | Project bootstrap (`pyproject.toml`, `.env.example`, directory structure) | ~15 min |
| 1 | Auth module (`auth.py`) | ~30 min |
| 2 | Error handling (`errors.py`) | ~15 min |
| 3 | Gmail tools (`gmail_tools.py`) | ~30 min |
| 4 | Docs tools (`docs_tools.py`) | ~20 min |
| 5 | MCP server entry point (`server.py`) | ~20 min |
| 6 | README | ~20 min |
| 7 | Unit tests | ~30 min |
| **Total** | | **~3 hours** |
