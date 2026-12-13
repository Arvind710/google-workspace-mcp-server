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


def _p(start, end, text, style="NORMAL_TEXT", divider=False):
    ps = {"namedStyleType": style}
    if divider:
        ps["borderBottom"] = {"width": {"magnitude": 1, "unit": "PT"}}
    return {"startIndex": start, "endIndex": end,
            "paragraph": {"elements": [{"textRun": {"content": text}}], "paragraphStyle": ps}}


DOC = [
    {"startIndex": 0, "endIndex": 1, "sectionBreak": {}},
    _p(1, 30, "App Review Pulse — 2026-W50\n", "HEADING_1"),
    _p(30, 60, "This week text\n"),
    _p(60, 61, "\n", divider=True),
    _p(61, 90, "App Review Pulse — 2026-W49\n", "HEADING_1"),
    _p(90, 120, "Older text\n"),
]


def test_find_section_heading_to_divider():
    from google_workspace_mcp.docs_tools import find_section
    assert find_section(DOC, "App Review Pulse — 2026-W50") == (1, 61)
    # No divider after the last entry: ends before the document's final newline
    assert find_section(DOC, "App Review Pulse — 2026-W49") == (61, 119)
    assert find_section(DOC, "App Review Pulse — 2026-W40") is None


def test_replace_section_deletes_then_inserts(mock_auth):
    from google_workspace_mcp.docs_tools import replace_section_in_doc
    with patch('google_workspace_mcp.docs_tools.build') as mock_build:
        docs = mock_build.return_value.documents.return_value
        docs.get.return_value.execute.return_value = {"body": {"content": DOC}}
        docs.batchUpdate.return_value.execute.return_value = {"documentId": "doc_123"}
        res = replace_section_in_doc("doc_123", "App Review Pulse — 2026-W50", "New entry\n")
        reqs = docs.batchUpdate.call_args.kwargs["body"]["requests"]
        assert reqs[0] == {"deleteContentRange": {"range": {"startIndex": 1, "endIndex": 61}}}
        assert reqs[1]["insertText"]["location"]["index"] == 1
        assert res["replaced"] == {"start": 1, "end": 61}


def test_replace_section_missing_heading_raises(mock_auth):
    from google_workspace_mcp.docs_tools import replace_section_in_doc
    with patch('google_workspace_mcp.docs_tools.build') as mock_build:
        mock_build.return_value.documents.return_value.get.return_value.execute.return_value = {"body": {"content": DOC}}
        with pytest.raises(ValueError, match="Section not found"):
            replace_section_in_doc("doc_123", "App Review Pulse — 2026-W01", "x")
