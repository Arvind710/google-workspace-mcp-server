import pytest
from unittest.mock import patch, MagicMock
from google_workspace_mcp.docs_tools import append_to_doc
from googleapiclient.errors import HttpError

def test_append_to_doc(mock_auth):
    with patch('google_workspace_mcp.docs_tools.build') as mock_build:
        mock_service = MagicMock()
        mock_build.return_value = mock_service
        
        mock_service.documents.return_value.batchUpdate.return_value.execute.return_value = {
            "documentId": "doc_123",
            "replies": [{"insertText": "rev_abc"}]
        }
        
        res = append_to_doc("doc_123", "New content")
        
        assert res["document_id"] == "doc_123"
        assert res["revision_id"] == "rev_abc"
        
        mock_service.documents.return_value.batchUpdate.assert_called_once()
        args, kwargs = mock_service.documents.return_value.batchUpdate.call_args
        assert kwargs["documentId"] == "doc_123"
        assert kwargs["body"]["requests"][0]["insertText"]["text"] == "New content"

def test_append_to_doc_empty_id():
    with pytest.raises(ValueError, match="document_id cannot be empty"):
        append_to_doc("", "New content")
