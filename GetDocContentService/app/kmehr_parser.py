# app/kmehr_parser.py

import re
import html
import base64
from typing import Tuple
from xml.etree import ElementTree as ET

from app.exceptions import (
    KmehrXMLInvalidError,
    KmehrContentNotFoundError,
    KmehrBase64InvalidError,
)

KMEHR_NS = "http://www.health.fgov.be/telematics/kmehr/schema"
NS = {"k": KMEHR_NS}


def normalize_response_text(response_text: str) -> str:
    """
    Normaliseert Mirth response zodat we echte XML krijgen.
    """
    if response_text is None:
        raise KmehrXMLInvalidError("Response is None")

    txt = response_text.strip()

    # Situatie B: XML tags zijn escaped (bv. &lt;kmehrmessage&gt;)
    if "&lt;" in txt and "&gt;" in txt:
        txt = html.unescape(txt)

    return txt

def extract_kmehr_message(response_text: str) -> str:
    txt = normalize_response_text(response_text)

    # 1) Probeer SOAP <return> te vinden
    try:
        root = ET.fromstring(txt)
        ret = root.find(".//{*}return")
    except ET.ParseError:
        # txt is geen XML (of al plain); ga door naar regex fallback
        pass

    # 2) Als txt nu al exact kmehrmessage is
    if "<kmehrmessage" in txt and "</kmehrmessage>" in txt:
        m = re.search(r"(<kmehrmessage\b.*?</kmehrmessage>)", txt, flags=re.DOTALL)
        if m:
            return m.group(1)

    if "<kmehrmessage" in txt:
        return txt

    raise KmehrXMLInvalidError("Geen <kmehrmessage> gevonden in response")



def _clean_base64(s: str) -> str:
    # base64 kan nieuwe regels bevatten
    return re.sub(r"\s+", "", s or "")


def extract_document_content(mirth_response_text: str) -> Tuple[str, str, str]:
    """
    Returns: (base64_content, mime_type, kmehr_xml)
    """
    kmehr_xml = extract_kmehr_message(mirth_response_text)

    try:
        root = ET.fromstring(kmehr_xml)
    except ET.ParseError as e:
        raise KmehrXMLInvalidError(f"KMEHR XML parsing failed: {e}") from e

    lnk = root.find(".//k:lnk[@TYPE='multimedia']", NS)
    if lnk is None:
        lnk = root.find(".//lnk[@TYPE='multimedia']")

    if lnk is None or lnk.text is None or not lnk.text.strip():
        raise KmehrContentNotFoundError("Geen <lnk TYPE='multimedia'> content gevonden in KMEHR")

    mime = lnk.get("MEDIATYPE", "application/octet-stream")
    b64 = _clean_base64(lnk.text)

    try:
        base64.b64decode(b64, validate=True)
    except Exception as e:
        raise KmehrBase64InvalidError(f"Invalid base64 content: {e}") from e

    return b64, mime, kmehr_xml
