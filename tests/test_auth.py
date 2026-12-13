import pytest
import os
from unittest.mock import patch, mock_open, MagicMock
from google_workspace_mcp.auth import get_credentials
from google_workspace_mcp.errors import AuthenticationError

def test_get_credentials_missing_env():
    with patch('os.path.exists', return_value=False), \
         patch.dict('os.environ', {}, clear=True):
        with pytest.raises(AuthenticationError, match="Missing GOOGLE_CLIENT_ID"):
            get_credentials()

def test_get_credentials_from_file():
    mock_file = mock_open(read_data='{"token": "dummy"}')
    with patch('os.path.exists', return_value=True), \
         patch('google_workspace_mcp.auth.Credentials.from_authorized_user_file') as mock_from_file:
        
        mock_creds = MagicMock()
        mock_creds.valid = True
        mock_from_file.return_value = mock_creds
        
        creds = get_credentials()
        assert creds == mock_creds
