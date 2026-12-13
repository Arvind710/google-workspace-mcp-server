import hmac
import os
from mcp.server.fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from .gmail_tools import create_draft, send_email
from .docs_tools import append_to_doc, insert_top_of_doc, replace_section_in_doc

# Initialize FastMCP Server
# host/port must be set in the constructor for MCP SDK v1.28.x
port = int(os.environ.get("PORT", 8000))
mcp = FastMCP(
    "Google Workspace MCP Server",
    host="0.0.0.0",
    port=port
)

@mcp.tool()
def gmail_draft_email(to: list[str], subject: str, body: str, cc: list[str] | None = None, bcc: list[str] | None = None) -> dict:
    """
    Create a draft email in Gmail.
    
    Args:
        to: List of recipient email addresses.
        subject: The subject of the email.
        body: The body of the email. Supports plain text or HTML.
        cc: Optional list of CC email addresses.
        bcc: Optional list of BCC email addresses.
        
    Returns:
        dict: A dictionary containing the draft_id and a success message.
    """
    return create_draft(to, subject, body, cc, bcc)

# SECURITY NOTE: gmail_send_email has been disabled.
# If your MCP_API_KEY is ever leaked, attackers could send emails directly from your account.
# It is highly recommended to use gmail_draft_email instead, so you can manually review and send.
# 
# @mcp.tool()
# def gmail_send_email(to: list[str], subject: str, body: str, cc: list[str] | None = None, bcc: list[str] | None = None) -> dict:
#     """
#     Compose and send an email via Gmail.
#     
#     Args:
#         to: List of recipient email addresses.
#         subject: The subject of the email.
#         body: The body of the email. Supports plain text or HTML.
#         cc: Optional list of CC email addresses.
#         bcc: Optional list of BCC email addresses.
#         
#     Returns:
#         dict: A dictionary containing the message_id and a confirmation message.
#     """
#     return send_email(to, subject, body, cc, bcc)

@mcp.tool()
def google_docs_append(document_id: str, content: str, format: str = "plain") -> dict:
    """
    Append text content to a Google Doc.
    
    Args:
        document_id: The ID of the Google Document (found in the URL).
        content: The text content to append.
        format: "plain" (default) inserts the text as is. "markdown" renders
            # headings, - and 1. lists, > quotes, --- dividers and **bold**/*italic*
            as real Docs formatting.
        
    Returns:
        dict: A dictionary containing the document_id, revision_id, and confirmation message.
    """
    return append_to_doc(document_id, content, format)

@mcp.tool()
def google_docs_insert_top(document_id: str, content: str, format: str = "plain") -> dict:
    """
    Insert text content at the top of a Google Doc (index 1).
    
    Args:
        document_id: The ID of the Google Document (found in the URL).
        content: The text content to insert.
        format: "plain" (default) inserts the text as is. "markdown" renders
            # headings, - and 1. lists, > quotes, --- dividers and **bold**/*italic*
            as real Docs formatting.
        
    Returns:
        dict: A dictionary containing the document_id, revision_id, and confirmation message.
    """
    return insert_top_of_doc(document_id, content, format)

@mcp.tool()
def google_docs_replace_section(document_id: str, heading: str, content: str, format: str = "plain") -> dict:
    """
    Replace one section of a Google Doc in place, e.g. an updated weekly entry.

    The section starts at the paragraph whose text is exactly `heading` and ends
    after the next divider (`---`), or before the next heading of the same level.
    Fails if the heading isn't found, so it never adds a duplicate.

    Args:
        document_id: The ID of the Google Document (found in the URL).
        heading: The exact text of the section's heading, without '#'.
        content: The new section, including its heading.
        format: "plain" (default) or "markdown" (see google_docs_append).

    Returns:
        dict: The document_id, the replaced index range, and a confirmation message.
    """
    return replace_section_in_doc(document_id, heading, content, format)


class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        expected_key = os.environ.get("MCP_API_KEY")

        # For local testing and security, we require the key to be set
        if not expected_key:
            return JSONResponse(
                {"error": "Server misconfiguration: MCP_API_KEY not set"},
                status_code=500
            )

        # Constant-time comparison to avoid leaking key info via response timing
        auth_header = request.headers.get("Authorization") or ""
        if not hmac.compare_digest(auth_header, f"Bearer {expected_key}"):
            return JSONResponse({"error": "Unauthorized"}, status_code=401)

        return await call_next(request)


if __name__ == "__main__":
    import uvicorn

    # streamable_http_app is the underlying Starlette app
    app = mcp.streamable_http_app()
    app.add_middleware(APIKeyMiddleware)

    uvicorn.run(app, host="0.0.0.0", port=port)
