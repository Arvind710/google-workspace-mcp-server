import pytest
from unittest.mock import MagicMock, patch

@pytest.fixture(autouse=True)
def _isolate_allowlist_env(monkeypatch):
    """
    Prevent a developer's real .env (loaded via auth.py's load_dotenv() at
    import time) from leaking ALLOWED_DOCUMENT_IDS / ALLOWED_RECIPIENT_EMAILS
    into tests that use fake IDs/addresses and don't expect any allowlist
    to be active. test_security.py sets these explicitly per-test via its
    own patch.dict(..., clear=True), so it's unaffected by this fixture.
    """
    monkeypatch.delenv("ALLOWED_DOCUMENT_IDS", raising=False)
    monkeypatch.delenv("ALLOWED_RECIPIENT_EMAILS", raising=False)

@pytest.fixture
def mock_credentials():
    creds = MagicMock()
    creds.valid = True
    return creds

@pytest.fixture
def mock_auth(mock_credentials):
    with patch('google_workspace_mcp.gmail_tools.get_credentials', return_value=mock_credentials), \
         patch('google_workspace_mcp.docs_tools.get_credentials', return_value=mock_credentials):
        yield mock_credentials
