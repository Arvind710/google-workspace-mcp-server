# Google Workspace MCP Server

An MCP server that exposes Gmail (draft) and Google Docs (append/insert content) capabilities to any MCP-compatible AI agent, over Streamable HTTP with Bearer token auth.

## Tools Exposed
- `gmail_draft_email`: Create a draft email in Gmail.
- `google_docs_append`: Append text content to a Google Doc.
- `google_docs_insert_top`: Insert text content at the top of a Google Doc.

`gmail_send_email` exists in the codebase but is **intentionally disabled** in `server.py` — see the `SECURITY NOTE` there. Only drafting is exposed, so a leaked `MCP_API_KEY` can't be used to actually send mail through this server (the underlying OAuth token's own capabilities are a separate consideration — see Security below).

## Prerequisites
- Python 3.10+
- `uv` (recommended) or `pip`

## Google Cloud Console Setup
1. Create a project in [Google Cloud Console](https://console.cloud.google.com/).
2. Enable the **Gmail API** and **Google Docs API**.
3. Configure the OAuth consent screen (External, add your email to test users).
4. Create OAuth credentials (OAuth client ID) with Application type "Desktop app".
5. Set the client ID and secret in your environment (see Installation) — `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`, not a downloaded `credentials.json` file (unused by this codebase).

## Installation
1. Clone the repository and navigate to the root directory.
2. Install dependencies:
   ```bash
   uv sync
   # or
   pip install -e .
   ```
3. Copy `.env.example` to `.env` and configure it:
   ```bash
   cp .env.example .env
   ```
   Required: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `MCP_API_KEY` (the server returns 500 on every request if this is unset — generate one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`).
   Strongly recommended before exposing the server publicly: `ALLOWED_DOCUMENT_IDS` / `ALLOWED_RECIPIENT_EMAILS` — see `.env.example` for details.

## Permissions (least privilege)

| Scope | Why this one |
|---|---|
| `drive.file` | The server can only write to Docs **it created**. Your other Docs and Drive files stay out of reach, even if the token leaks. |
| `gmail.compose` | The narrowest Gmail scope that can create drafts. Google bundles sending into it, so the send tool is disabled in `server.py`. |

Because of `drive.file`, create the target Doc with this app rather than in the Docs UI:

```bash
python auth_setup.py --create-doc "Weekly Pulse"
```

This signs you in, writes `token.json` and prints the new Doc's ID. Put that ID in `ALLOWED_DOCUMENT_IDS`.

## Running the Server
To start the server over Streamable HTTP:
```bash
python -m google_workspace_mcp.server
```
On first run, it will open your browser to authenticate with Google. Afterwards, it saves `token.json` for subsequent runs (or set `GOOGLE_TOKEN_JSON` directly for headless environments — see `auth.py`).

## Testing with MCP Inspector
```bash
npx -y @modelcontextprotocol/inspector
```
In the Inspector UI, set transport to **Streamable HTTP**, URL to `http://localhost:8000/mcp`, and add an `Authorization: Bearer <your MCP_API_KEY>` header — every route requires it, including this one.

## Security
See the inline comments in `security.py` and `server.py`, and the `SECURITY NOTE` above `gmail_send_email` in `server.py`, for the reasoning behind the auth middleware, resource allowlisting, and disabled send tool.
