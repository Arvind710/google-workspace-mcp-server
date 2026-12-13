import os
import json
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from dotenv import load_dotenv

from .errors import AuthenticationError

load_dotenv()

# Least privilege:
# - drive.file: only Docs this app created (see auth_setup.py --create-doc), never
#   the rest of the account's Docs/Drive, even if the token leaks.
# - gmail.compose: the narrowest Gmail scope that can create drafts. Google bundles
#   sending into it, so sending is disabled in server.py instead.
SCOPES = [
    'https://www.googleapis.com/auth/gmail.compose',
    'https://www.googleapis.com/auth/drive.file',
]

def get_credentials() -> Credentials:
    """
    Retrieves or generates Google API credentials.
    Loads from GOOGLE_TOKEN_PATH (default: token.json) if available.
    Otherwise, starts the OAuth 2.0 flow.
    """
    creds = None
    
    # Check for token in environment variable first (for headless environments like Railway)
    token_json_str = os.getenv("GOOGLE_TOKEN_JSON")
    if token_json_str:
        try:
            token_data = json.loads(token_json_str)
            creds = Credentials.from_authorized_user_info(token_data, SCOPES)
        except json.JSONDecodeError as e:
            raise AuthenticationError(f"Failed to parse GOOGLE_TOKEN_JSON: {e}")
            
    token_path = os.getenv("GOOGLE_TOKEN_PATH", "token.json")
    
    if not creds and os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                raise AuthenticationError(f"Authentication Error: Credentials are invalid or expired. Re-run auth setup. ({e})")
        else:
            client_id = os.getenv("GOOGLE_CLIENT_ID")
            client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
            if not client_id or not client_secret:
                raise AuthenticationError(
                    "Missing GOOGLE_CLIENT_ID or GOOGLE_CLIENT_SECRET in environment variables. Please set them to start OAuth flow."
                )
            
            client_config = {
                "installed": {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            }
            
            try:
                flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
                creds = flow.run_local_server(port=0)
            except Exception as e:
                raise AuthenticationError(f"OAuth flow failed: {e}")
                
        # Save the credentials for the next run
        with open(token_path, "w") as token:
            token.write(creds.to_json())
            
    return creds
