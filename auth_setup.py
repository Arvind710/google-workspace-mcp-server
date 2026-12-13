import sys
import os

# Ensure src is in the python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from google_workspace_mcp.auth import get_credentials

if __name__ == "__main__":
    print("Starting Google OAuth 2.0 authentication flow...")
    print("If a browser window doesn't open automatically, look for the URL below.")
    get_credentials()
    print("Authentication successful! token.json has been saved.")
