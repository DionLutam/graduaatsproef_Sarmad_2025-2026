import base64
from typing import Optional
from io import BytesIO
from pypdf import PdfReader  

def extract_text_from_base64(content_b64: str, mime_type: str) -> Optional[str]:

    raw = base64.b64decode(content_b64)

    if mime_type == "application/pdf":

        reader = PdfReader(BytesIO(raw))
        parts = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        text = "\n".join(parts).strip()
        return text or None

    #fallback
    return None
