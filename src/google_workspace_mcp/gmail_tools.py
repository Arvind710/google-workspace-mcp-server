import base64
from email.message import EmailMessage
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from .auth import get_credentials
from .errors import format_api_error
from .security import check_recipients_allowed

def _create_message(to: list[str], subject: str, body: str, cc: list[str] = None, bcc: list[str] = None) -> dict:
    message = EmailMessage()
    message["To"] = ", ".join(to)
    
    if cc:
        message["Cc"] = ", ".join(cc)
    if bcc:
        message["Bcc"] = ", ".join(bcc)
        
    message["Subject"] = subject
    
    # Auto-detect HTML vs Plain Text
    if "<" in body and ">" in body and ("</" in body or "/>" in body):
        message.set_content(body, subtype="html")
    else:
        message.set_content(body, subtype="plain")
        
    encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
    return {"raw": encoded_message}

def create_draft(to: list[str], subject: str, body: str, cc: list[str] = None, bcc: list[str] = None) -> dict:
    check_recipients_allowed(to, cc, bcc)
    try:
        creds = get_credentials()
        service = build('gmail', 'v1', credentials=creds)
        
        raw_message = _create_message(to, subject, body, cc, bcc)
        draft = service.users().drafts().create(
            userId="me", 
            body={"message": raw_message}
        ).execute()
        
        return {
            "draft_id": draft["id"], 
            "message": "Draft created successfully."
        }
    except HttpError as e:
        raise RuntimeError(format_api_error(e))

def send_email(to: list[str], subject: str, body: str, cc: list[str] = None, bcc: list[str] = None) -> dict:
    check_recipients_allowed(to, cc, bcc)
    try:
        creds = get_credentials()
        service = build('gmail', 'v1', credentials=creds)
        
        raw_message = _create_message(to, subject, body, cc, bcc)
        sent_message = service.users().messages().send(
            userId="me", 
            body=raw_message
        ).execute()
        
        return {
            "message_id": sent_message["id"], 
            "message": "Email sent successfully."
        }
    except HttpError as e:
        raise RuntimeError(format_api_error(e))
