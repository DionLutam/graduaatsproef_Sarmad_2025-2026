from datetime import datetime
from typing import Dict
from app.logging_config import get_logger
from app.models import Payload

logger = get_logger()


def fill_template(template_xml: str, payload: Payload) -> str:

    now = datetime.now()
    
    
    timestamp_value = now.strftime("%Y%m%d%H%M%S%f")[:-3] #de laatste 3 cijfers weglaten om van microsec naar millisec te gaan 
    timestamp = timestamp = f"HEXIA.{timestamp_value}"
    date = now.strftime("%Y-%m-%d")
    time = now.strftime("%H:%M:%S")
    
    
    replacements = {
        "%HEXIA.pat_id%": payload.pat_id,
        "%HEXIA.doc_id%": payload.doc_id,
        "%HEXIA.timestamp%": timestamp,
        "%HEXIA.date%": date,
        "%HEXIA.time%": time,
    }
    
   
    filled_xml = template_xml
    
    #.items() zal een tuple terug geven met key-value pairs 
    for placeholder, value in replacements.items():
        filled_xml = filled_xml.replace(placeholder, value)
    
    logger.debug(f"Template gevuld: patid={payload.pat_id}, docid={payload.doc_id}")
    
    
    if "%HEXIA." in filled_xml:
        remaining = [p.split("%")[0] for p in filled_xml.split("%HEXIA.")[1:]]
        logger.warning(f"Template bevat nog unreplaced placeholders: {remaining[:3]}")
    
    return filled_xml

