import pytest
from unittest.mock import patch

from google_workspace_mcp.security import (
    check_document_allowed,
    check_recipients_allowed,
    AuthorizationError,
)


def test_document_allowed_when_env_unset():
    with patch.dict('os.environ', {}, clear=True):
        check_document_allowed("any_doc_id")  # no raise


def test_document_allowed_when_in_allowlist():
    with patch.dict('os.environ', {"ALLOWED_DOCUMENT_IDS": "doc_1, doc_2"}, clear=True):
        check_document_allowed("doc_2")  # no raise


def test_document_rejected_when_not_in_allowlist():
    with patch.dict('os.environ', {"ALLOWED_DOCUMENT_IDS": "doc_1, doc_2"}, clear=True):
        with pytest.raises(AuthorizationError, match="not in ALLOWED_DOCUMENT_IDS"):
            check_document_allowed("doc_3")


def test_recipients_allowed_when_env_unset():
    with patch.dict('os.environ', {}, clear=True):
        check_recipients_allowed(["anyone@example.com"], None, ["cc@example.com"])  # no raise


def test_recipients_allowed_when_all_in_allowlist():
    with patch.dict('os.environ', {"ALLOWED_RECIPIENT_EMAILS": "a@example.com,b@example.com"}, clear=True):
        check_recipients_allowed(["a@example.com"], ["b@example.com"], None)  # no raise


def test_recipients_rejected_when_to_not_in_allowlist():
    with patch.dict('os.environ', {"ALLOWED_RECIPIENT_EMAILS": "a@example.com"}, clear=True):
        with pytest.raises(AuthorizationError, match="not in ALLOWED_RECIPIENT_EMAILS"):
            check_recipients_allowed(["attacker@evil.com"], None, None)


def test_recipients_rejected_when_smuggled_via_bcc():
    # Ensures cc/bcc can't be used to bypass a to-only allowlist check
    with patch.dict('os.environ', {"ALLOWED_RECIPIENT_EMAILS": "a@example.com"}, clear=True):
        with pytest.raises(AuthorizationError, match="not in ALLOWED_RECIPIENT_EMAILS"):
            check_recipients_allowed(["a@example.com"], None, ["attacker@evil.com"])
