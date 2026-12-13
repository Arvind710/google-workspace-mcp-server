import os


class AuthorizationError(Exception):
    """Raised when a request targets a resource outside the configured allowlist."""
    pass


def _parse_allowlist(env_var: str) -> set[str] | None:
    """Returns None if the allowlist env var is unset (= no restriction, backward compatible)."""
    raw = os.getenv(env_var)
    if not raw:
        return None
    return {item.strip() for item in raw.split(",") if item.strip()}


def check_document_allowed(document_id: str) -> None:
    """
    If ALLOWED_DOCUMENT_IDS is set, restrict writes to that comma-separated allowlist.
    Unset = unrestricted (matches prior behavior).
    """
    allowed = _parse_allowlist("ALLOWED_DOCUMENT_IDS")
    if allowed is not None and document_id not in allowed:
        raise AuthorizationError(
            f"Document '{document_id}' is not in ALLOWED_DOCUMENT_IDS."
        )


def check_recipients_allowed(*recipient_lists: list[str] | None) -> None:
    """
    If ALLOWED_RECIPIENT_EMAILS is set, restrict every address across all given
    recipient lists (to/cc/bcc) to that comma-separated allowlist — checking all
    three prevents smuggling an unauthorized address in via cc/bcc.
    Unset = unrestricted (matches prior behavior).
    """
    allowed = _parse_allowlist("ALLOWED_RECIPIENT_EMAILS")
    if allowed is None:
        return
    for recipients in recipient_lists:
        if not recipients:
            continue
        for addr in recipients:
            if addr not in allowed:
                raise AuthorizationError(
                    f"Recipient '{addr}' is not in ALLOWED_RECIPIENT_EMAILS."
                )
