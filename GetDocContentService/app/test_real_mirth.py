from __future__ import annotations
from app.logging_config import setup_logging, get_logger
from app.config import get_settings
from app.db import get_connection
from app.template_loader import load_templates
from app.models import Payload
from app.kmehr_builder import fill_template
from app.mirth_client import send_to_mirth
from xml.etree import ElementTree as ET
import html
from time import perf_counter

from app.kmehr_parser import extract_document_content

logger = get_logger()

def main() -> None:
    setup_logging()
    settings = get_settings()

    # 1) DB-conn + templates (zoals worker)
    t0 = perf_counter()
    conn = get_connection()
    t1 = perf_counter()
    templates = load_templates(conn)
    conn.close()

    tasktype = "primuz.transactiondetail"  # moet bestaan in kmehrtemplates + MIRTHURLSJSON
    template_xml = templates[tasktype]

    # 2) ECHTE payload invullen (patid/docid die je nu wilt testen)
    payload = Payload(pat_id="0113017997", doc_id="0_A_72394760_1")

    t2 = perf_counter()
    filled_kmehr = fill_template(template_xml, payload)
    logger.info("KMEHR gevuld, lengte=%d chars", len(filled_kmehr))

    # 3) ECHTE call naar Mirth via mirthclient
    try:
        t3 = perf_counter()
        response = send_to_mirth(tasktype, filled_kmehr)
        print("=== Mirth call OK ===")
        print(f"Response length: {len(response)}")
        print(response[:2000])  # eerste stuk tonen
    except Exception as e:
        print("=== Mirth call FAILED ===")
        print(repr(e))
    t4 = perf_counter()
    
    soap_response = response
    b64, mime, kmehr_xml = extract_document_content(soap_response)

    # 4) base64 + mimetype extraheren
    print("mimetype:", mime)
    print("base64 length:", len(b64) if b64 else None)
    print("base64 preview:", (b64 or "")[:80])

    print("connect db:", t1-t0)
    print("load templates:", t2-t1)
    print("fill:", t3-t2)
    print("mirth call:", t4-t3)
    print("total:", t4-t0)

if __name__ == "__main__":
    main()
