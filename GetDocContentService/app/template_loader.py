import pyodbc 
from  typing import Dict
from app.exceptions import TemplateNotFoundError
from app.db import execute_query

from app.logging_config import get_logger
from app.models import KmehrTemplate

logger = get_logger()

def load_templates(conn: pyodbc.Connection) -> Dict[str, str]:
    cursor = conn.cursor()

    try:
        rows = execute_query(
            conn, 
            "SELECT [transaction] ,[template_xml] FROM [EtlDB].[config].[kmehr_message]"
        )

        if not rows or len(rows)==0:
            raise TemplateNotFoundError("Geen KMEHR templates gevonden in primuz.kmehr_templates")

        templates = {}

        for row in rows: 
            template = KmehrTemplate(
                transaction=row.transaction,
                template_xml=row.template_xml
            )

            templates[template.transaction] = template.template_xml
            logger.debug(
                f"Template geladen: {template.transaction}"
                f"({len(template.template_xml)} chars)"
            )
            logger.info(f"{len(templates)} KMEHR templates geladen uit database")
            return templates
    except pyodbc.Error as e:
        logger.error(f"Database fout bij laden templates: {e}")
        raise