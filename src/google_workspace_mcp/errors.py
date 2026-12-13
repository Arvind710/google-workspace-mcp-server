from googleapiclient.errors import HttpError

class AuthenticationError(Exception):
    """Raised when authentication fails or is missing."""
    pass

class GoogleAPIError(Exception):
    """General Google API error with a descriptive message."""
    pass

def format_api_error(error: HttpError) -> str:
    """Map Google HttpError to a descriptive, agent-friendly message."""
    status = error.resp.status
    message = error.reason

    if status == 401:
        return "Authentication Error: Credentials are invalid or expired. Re-run auth setup."
    elif status == 403:
        return "Permission Denied: Insufficient scopes or the target resource is not shared with this account."
    elif status == 404:
        return "Invalid Document ID: No document found for the given ID."
    elif status == 429:
        return "Gmail API Quota Exceeded: Retry after a short delay."
    
    return f"Google API Error ({status}): {message}"
