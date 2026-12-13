from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from .auth import get_credentials
from .errors import format_api_error
from .security import check_document_allowed

def append_to_doc(document_id: str, content: str) -> dict:
    if not document_id:
        raise ValueError("document_id cannot be empty")
    check_document_allowed(document_id)

    try:
        creds = get_credentials()
        service = build('docs', 'v1', credentials=creds)
        
        requests = [
            {
                'insertText': {
                    'endOfSegmentLocation': {},
                    'text': content
                }
            }
        ]
        
        result = service.documents().batchUpdate(
            documentId=document_id, 
            body={'requests': requests}
        ).execute()
        
        return {
            "document_id": result.get("documentId"),
            "revision_id": result.get("replies", [{}])[0].get("insertText", {}), # Best effort extraction from replies
            "message": "Content appended successfully."
        }
    except HttpError as e:
        raise RuntimeError(format_api_error(e))

def insert_top_of_doc(document_id: str, content: str) -> dict:
    if not document_id:
        raise ValueError("document_id cannot be empty")
    check_document_allowed(document_id)

    try:
        creds = get_credentials()
        service = build('docs', 'v1', credentials=creds)
        
        requests = [
            {
                'insertText': {
                    'location': {
                        'index': 1
                    },
                    'text': content
                }
            }
        ]
        
        result = service.documents().batchUpdate(
            documentId=document_id, 
            body={'requests': requests}
        ).execute()
        
        return {
            "document_id": result.get("documentId"),
            "revision_id": result.get("replies", [{}])[0].get("insertText", {}),
            "message": "Content inserted at the top successfully."
        }
    except HttpError as e:
        raise RuntimeError(format_api_error(e))
