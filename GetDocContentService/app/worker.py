from __future__ import annotations

import signal
import time
from typing import Dict, Optional

import pyodbc

from app.config import get_settings
from app.debug import _preview, save_debug_response
from app.logging_config import get_logger, setup_logging

from app.db import get_connection, execute_query, execute_non_query, transaction as db_transaction
from app.models import parse_payload_from_json, validate_payload
from app.template_loader import load_templates
from app.kmehr_builder import fill_template
from app.mirth_client import send_to_mirth
from app.kmehr_parser import extract_document_content

from app.exceptions import (
    DatabaseError,
    KmehrParserError,
    MirthConnectionError,
    MirthHTTPError,
    MirthTimeoutError,
    MirthURLNotConfiguredError,
    TemplateInvalidError,
    TemplateNotFoundError,
    PayloadInvalidError,
    PayloadValidationError,
    MirthClientError,
    KmehrXMLInvalidError,
    KmehrContentNotFoundError,
    KmehrBase64InvalidError,
)
from app.text_extract import extract_text_from_base64

logger = get_logger()
SHUTDOWN = False

STATUS_PENDING = 1
STATUS_INPROGRESS = 2
STATUS_COMPLETED = 3
STATUS_FAILED = 92


def _truncate(msg: str, max_len: int = 4000) -> str:
    return (msg or "").strip()[:max_len]


def _on_signal(sig, frame):
    global SHUTDOWN
    SHUTDOWN = True


def _is_connection_alive(conn: pyodbc.Connection) -> bool:
    try:
        rows = execute_query(conn, "SELECT 1")
        return bool(rows)
    except Exception:
        return False


def _connect_with_backoff(max_delay: float = 10.0) -> pyodbc.Connection:
    delay = 1.0
    while not SHUTDOWN:
        try:
            t0 = time.perf_counter()
            conn = get_connection()
            dt = time.perf_counter() - t0
            logger.info(f"DB connected in {dt:.3f}s")
            return conn
        except Exception as e:
            logger.error(f"DB connect failed: {e} (retry in {delay:.1f}s)")
            time.sleep(delay)
            delay = min(delay * 2, max_delay)
    raise RuntimeError("Shutdown requested while connecting to DB")


CLAIM_TASK_SQL = f"""
UPDATE primuz.document_tasks_queue
SET status = {STATUS_INPROGRESS}
OUTPUT inserted.task_id, inserted.task_type, inserted.payload,
       inserted._id, inserted.created_at, inserted.updated_at
WHERE task_id = (
    SELECT TOP (1) task_id
    FROM primuz.document_tasks_queue
    WITH (ROWLOCK, READPAST, UPDLOCK)
    WHERE status = {STATUS_PENDING}
    ORDER BY priority ASC, task_id ASC
);
"""


def claim_next_task(conn: pyodbc.Connection) -> Optional[dict]:
    cur = conn.cursor()
    try:
        cur.execute(CLAIM_TASK_SQL)
        row = cur.fetchone()
        conn.commit()
        if not row:
            return None

        return {
            "task_id": row.task_id,
            "task_type": row.task_type,
            "payload": row.payload,
            "_id": row._id,
            "created_at": row.created_at,
            "updated_at": row.updated_at,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def fail_task(conn: pyodbc.Connection, task_id: int, message: str) -> None:
    sql = f"""
    UPDATE primuz.document_tasks_queue
    SET status = {STATUS_FAILED},
        status_info = ?
    WHERE task_id = ?;
    """
    execute_non_query(conn, sql, (_truncate(message), task_id))
    conn.commit()


def complete_task(conn: pyodbc.Connection, task_id: int) -> None:
    sql = f"""
    UPDATE primuz.document_tasks_queue
    SET status = {STATUS_COMPLETED}
    WHERE task_id = ?;
    """
    execute_non_query(conn, sql, (task_id,))
    


def insert_content(
    conn: pyodbc.Connection,
    task_id: int,
    kmehr_content: dict,
    source_system: str,
) -> None:
    raw_b64 = kmehr_content["base64"]
    mime_type = kmehr_content["mediatype"]
    kmehr_xml = kmehr_content["kmehr_xml"]

    text_plain = extract_text_from_base64(raw_b64, mime_type) or ""
    sql = """
    INSERT INTO primuz.document_content
        (document_meta_id, raw_content, mime_type, kmehr_xml,text_plain, _created_at, _updated_at, _source_system)
    VALUES
        (?, ?, ?, ?,?, SYSUTCDATETIME(), SYSUTCDATETIME(), ?);
    """
    execute_non_query(
        conn,
        sql,
        (
            task_id,
            kmehr_content["base64"],
            kmehr_content["mediatype"],
            kmehr_content["kmehr_xml"],
            text_plain,
            source_system,
        ),
    )
    


def _safe_fail(conn: pyodbc.Connection, task_id: int, message: str) -> None:
    try:
        fail_task(conn, task_id, message)
    except Exception as e:
        logger.critical(f"Task {task_id}: kon FAILED niet opslaan: {e}")


def process_task(task: dict, conn, templates: dict, settings) -> bool:
    """
    Fix: job-level try/except. Deze functie mag de worker-loop niet killen. [file:101]
    """
    task_id = int(task["task_id"])
    task_type = task["task_type"]
    payload_json = task["payload"]

    logger.info(f"Task {task_id}: start (task_type={task_type})")
    try:
        # 1) Payload parsen/valideren
        payload = parse_payload_from_json(payload_json)
        validate_payload(payload)

        # 2) Template ophalen
        template_xml = templates.get(task_type)
        if not template_xml:
            raise TemplateNotFoundError(f"Template niet gevonden voor tasktype '{task_type}'")

        # 3) KMEHR request bouwen
        try:
            kmehr_request = fill_template(template_xml, payload)
        except Exception as e:
            raise TemplateInvalidError(f"filltemplate faalde: {e}") from e

        # 4) Mirth call
        kmehr_response = send_to_mirth(task_type, kmehr_request, settings)

        # 5) Content uit response halen
        base64content, mimetype, kmehrxml = extract_document_content(kmehr_response)

        if not base64content:
            raise KmehrParserError("Geen embedded document content gevonden in KMEHR response")

        # 6) Atomisch opslaan + completen
        with db_transaction(conn):
            insert_content(
                conn=conn,
                task_id=task_id,
                kmehr_content={
                    "base64": base64content,
                    "mediatype": mimetype or "application/octet-stream",
                    "kmehr_xml": kmehrxml,
                },
                source_system=settings.worker_name,   # juiste config veldnaam
            )
            complete_task(conn, task_id)
            logger.info(f"Task {task_id}: completed (mime={mimetype})")

        return True

    except (PayloadInvalidError, PayloadValidationError, TemplateNotFoundError, TemplateInvalidError) as e:
        logger.error(f"Task {task_id}: failed input/template: {e}")
        _safe_fail(conn, task_id, str(e))
        return False

    except (MirthTimeoutError, MirthConnectionError, MirthURLNotConfiguredError, MirthClientError, MirthHTTPError) as e:
        logger.error(f"Task {task_id}: failed mirth: {e}")
        _safe_fail(conn, task_id, f"Mirth error: {e}")
        return False

    except (KmehrParserError) as e:
        fp = save_debug_response(task_id, task_type, kmehr_response)
        logger.error(f"Task {task_id}: {e} | response saved to {fp} | preview={_preview(kmehr_response)}")
        _safe_fail(conn, task_id, f"KMEHR parse error: {e}")
        
        return False

    except DatabaseError:

        raise

    except Exception as e:
        logger.exception(f"Task {task_id}: unexpected crash: {e}")
        _safe_fail(conn, task_id, f"Unexpected error: {e}")
        return False


def run_worker() -> None:
    settings = get_settings()
    poll_interval = getattr(settings, "worker_poll_interval", 1)

    logger.info("Worker starting")
    logger.info(f"Workername: {settings.worker_name}")

    conn = _connect_with_backoff()
    templates = load_templates(conn)
    logger.info(f"Templates loaded: {len(templates)}")

    while not SHUTDOWN:
        # Reconnect alleen als nodig
        if not _is_connection_alive(conn):
            logger.warning("DB connection not alive. Reconnecting...")
            try:
                try:
                    conn.close()
                except Exception:
                    pass
                conn = _connect_with_backoff()
                templates = load_templates(conn)
                logger.info(f"Reconnected. Templates loaded: {len(templates)}")
            except Exception as e:
                logger.critical(f"Reconnect failed: {e}")
                time.sleep(5)
                continue

        try:
            logger.debug("Polling for next task...")
            task = claim_next_task(conn)
            if not task:
                logger.debug("No pending task found; sleeping...")
                time.sleep(poll_interval)
                continue
            logger.info(f"Claimed task_id={task['task_id']} task_type={task['task_type']}")
            process_task(task, conn, templates, settings)

        except pyodbc.Error as e:
            # connection-level issues => volgende loop reconnect check
            logger.error(f"pyodbc error in worker loop: {e}")
            time.sleep(2)

        except Exception as e:
            logger.exception(f"Unexpected worker loop error: {e}")
            time.sleep(2)
    logger.warning("Shutdown requested, stopping worker...")
    logger.info("Worker stopping...")
    try:
        conn.close()
    except Exception:
        pass
    logger.info("Worker stopped")


if __name__ == "__main__":
    setup_logging()
    signal.signal(signal.SIGINT, _on_signal)
    signal.signal(signal.SIGTERM, _on_signal)
    run_worker()
