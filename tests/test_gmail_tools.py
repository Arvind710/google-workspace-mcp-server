import pytest
import base64
from unittest.mock import patch, MagicMock
from google_workspace_mcp.gmail_tools import _create_message, create_draft, send_email
from googleapiclient.errors import HttpError

def test_create_message_plain():
    res = _create_message(["test@example.com"], "Subject", "Body", ["cc@example.com"], ["bcc@example.com"])
    assert "raw" in res
    
    # decode back
    raw_bytes = base64.urlsafe_b64decode(res["raw"])
    text = raw_bytes.decode()
    assert "To: test@example.com" in text
    assert "Cc: cc@example.com" in text
    assert "Bcc: bcc@example.com" in text
    assert "Subject: Subject" in text
    assert "Content-Type: text/plain" in text

def test_create_message_html():
    res = _create_message(["test@example.com"], "Subject", "<html><body>HTML Body</body></html>")
    raw_bytes = base64.urlsafe_b64decode(res["raw"])
    text = raw_bytes.decode()
    assert "Content-Type: text/html" in text

def test_create_draft(mock_auth):
    with patch('google_workspace_mcp.gmail_tools.build') as mock_build:
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        mock_service.users.return_value.drafts.return_value.create.return_value.execute.return_value = {"id": "draft_123"}
        
        res = create_draft(["test@example.com"], "Sub", "Body")
        
        assert res["draft_id"] == "draft_123"
        mock_service.users.return_value.drafts.return_value.create.assert_called_once()

def test_send_email(mock_auth):
    with patch('google_workspace_mcp.gmail_tools.build') as mock_build:
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        mock_service.users.return_value.messages.return_value.send.return_value.execute.return_value = {"id": "msg_123"}
        
        res = send_email(["test@example.com"], "Sub", "Body")
        
        assert res["message_id"] == "msg_123"
        mock_service.users.return_value.messages.return_value.send.assert_called_once()

def test_api_error_mapping(mock_auth):
    with patch('google_workspace_mcp.gmail_tools.build') as mock_build:
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        mock_resp = MagicMock()
        mock_resp.status = 403
        error = HttpError(resp=mock_resp, content=b"Forbidden")
        error.reason = "Forbidden"
        mock_service.users.return_value.drafts.return_value.create.return_value.execute.side_effect = error
        
        with pytest.raises(RuntimeError, match="Permission Denied"):
            create_draft(["test@example.com"], "Sub", "Body")
