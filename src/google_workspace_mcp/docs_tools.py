from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from .auth import get_credentials
from .errors import format_api_error
from .security import check_document_allowed
from .docs_format import to_requests

_FORMATS = ("plain", "markdown")


def _check_format(fmt: str) -> None:
    if fmt not in _FORMATS:
        raise ValueError(f"format must be one of {_FORMATS}")

def append_to_doc(document_id: str, content: str, format: str = "plain") -> dict:
    if not document_id:
        raise ValueError("document_id cannot be empty")
    _check_format(format)
    check_document_allowed(document_id)

    try:
        creds = get_credentials()
        service = build('docs', 'v1', credentials=creds)
        
        if format == "markdown":
            doc = service.documents().get(documentId=document_id, fields="body/content/endIndex").execute()
            end = doc["body"]["content"][-1]["endIndex"] - 1
            requests = to_requests(content, end)
        else:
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

def insert_top_of_doc(document_id: str, content: str, format: str = "plain") -> dict:
    if not document_id:
        raise ValueError("document_id cannot be empty")
    _check_format(format)
    check_document_allowed(document_id)

    try:
        creds = get_credentials()
        service = build('docs', 'v1', credentials=creds)
        
        if format == "markdown":
            requests = to_requests(content, 1)
        else:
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


def _para_text(el: dict) -> str:
    return "".join(e.get("textRun", {}).get("content", "") for e in el["paragraph"].get("elements", []))


def _is_divider(el: dict) -> bool:
    border = el["paragraph"].get("paragraphStyle", {}).get("borderBottom", {})
    return border.get("width", {}).get("magnitude", 0) > 0 and not _para_text(el).strip()


def find_section(content: list, heading: str) -> tuple[int, int] | None:
    """(startIndex, endIndex) of the section that starts at the paragraph whose text
    is exactly `heading` and ends after the next divider (an empty paragraph with a
    bottom border, as `---` renders), or at the next paragraph with the same
    heading style if no divider follows. None if the heading isn't there."""
    paras = [el for el in content if "paragraph" in el]
    start_i = next((i for i, el in enumerate(paras) if _para_text(el).strip() == heading.strip()), None)
    if start_i is None:
        return None
    style = paras[start_i]["paragraph"].get("paragraphStyle", {}).get("namedStyleType")
    for el in paras[start_i + 1:]:
        if _is_divider(el):
            return paras[start_i]["startIndex"], el["endIndex"]
        if style and el["paragraph"].get("paragraphStyle", {}).get("namedStyleType") == style:
            return paras[start_i]["startIndex"], el["startIndex"]
    return paras[start_i]["startIndex"], paras[-1]["endIndex"] - 1  # to the end (the last newline stays)


def replace_section_in_doc(document_id: str, heading: str, content: str, format: str = "plain") -> dict:
    """Replace one section (e.g. a week's entry) in place: delete it and insert
    `content` where it was. Raises if the heading isn't found, so a caller never
    silently adds a duplicate."""
    if not document_id:
        raise ValueError("document_id cannot be empty")
    if not heading.strip():
        raise ValueError("heading cannot be empty")
    _check_format(format)
    check_document_allowed(document_id)

    try:
        creds = get_credentials()
        service = build('docs', 'v1', credentials=creds)
        doc = service.documents().get(
            documentId=document_id,
            fields="body/content(startIndex,endIndex,paragraph(elements/textRun/content,"
                   "paragraphStyle(namedStyleType,borderBottom)))",
        ).execute()
        span = find_section(doc["body"]["content"], heading)
        if span is None:
            raise ValueError(f"Section not found: {heading!r}")
        start, end = span
        requests = [{"deleteContentRange": {"range": {"startIndex": start, "endIndex": end}}}]
        if format == "markdown":
            requests += to_requests(content, start)
        else:
            requests.append({"insertText": {"location": {"index": start}, "text": content}})
        result = service.documents().batchUpdate(documentId=document_id, body={"requests": requests}).execute()
        return {
            "document_id": result.get("documentId"),
            "replaced": {"start": start, "end": end},
            "message": "Section replaced successfully.",
        }
    except HttpError as e:
        raise RuntimeError(format_api_error(e))
