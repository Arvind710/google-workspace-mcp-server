"""One-time Google sign-in for the MCP server; optionally creates the target Doc.

    python auth_setup.py                      # sign in, write token.json
    python auth_setup.py --create-doc "Title" # also create a Doc this app owns

The server's Docs scope is drive.file: it can only write to Docs it created
itself. A Doc made in the Google Docs UI is invisible to it. So create the
target Doc here, then put the printed ID in ALLOWED_DOCUMENT_IDS (and your
agent's config).
"""
import argparse
import os
import sys

# Ensure src is in the python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from googleapiclient.discovery import build  # noqa: E402

from google_workspace_mcp.auth import get_credentials  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--create-doc", metavar="TITLE", help="Create a Google Doc owned by this app")
    args = parser.parse_args()

    print("Starting Google OAuth 2.0 authentication flow...")
    print("If a browser window doesn't open automatically, look for the URL below.")
    creds = get_credentials()
    print("Authentication successful! token.json has been saved.")

    if args.create_doc:
        doc = build("docs", "v1", credentials=creds).documents().create(body={"title": args.create_doc}).execute()
        doc_id = doc["documentId"]
        print(f"\nCreated Doc: {args.create_doc}")
        print(f"  ID:  {doc_id}")
        print(f"  URL: https://docs.google.com/document/d/{doc_id}/edit")
        print("Set this ID as ALLOWED_DOCUMENT_IDS for the server and GOOGLE_DOC_ID for the agent.")


if __name__ == "__main__":
    main()
