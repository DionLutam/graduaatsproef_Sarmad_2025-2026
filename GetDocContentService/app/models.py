from dataclasses import dataclass
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime 
import json 
from app.exceptions import PayloadInvalidError, PayloadValidationError

#BaseClass is de ingebowde basis class van pydantic voor validatie en type check
class QueueTask(BaseModel):
    task_id: int
    task_type: Optional[str]
    payload: Optional[str]
    id_meta: Optional[int] = None
    status: Optional[int]
    priority: Optional[int]
    retry_status: Optional[int] = None
    status_info: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def get_payload_dict(self):
        return json.loads(self.payload) #zet de payload om in een dictionary 


class Payload (BaseModel):
    pat_id : str
    doc_id:  str


class KmehrTemplate(BaseModel):
    transaction: str
    id:Optional[int] = None
    template_xml: Optional[str] 
    created_at_: Optional[datetime] = None
    updated_at_: Optional[datetime] = None


class DocumentContent(BaseModel): #auto-increment properties enkel meegeven als het uitlezen is en niet wegschrijven
    document_meta_id: int
    raw_content:Optional[str]
    mime_type:Optional[str]
    kmehr_xml:Optional[str]
    text_plain: Optional[str]
    text_nlp: Optional[str]
    source_system:Optional[str]

def parse_queue_task_from_row(row) -> QueueTask:
    return QueueTask(
        task_id=row.task_id,
        task_type=row.task_type,
        payload=row.payload,
        status=row.status,
        priority=row.priority,
        id_meta=row._id if hasattr(row, '_id') else None,
        retry_status=row.retry_status if hasattr(row, 'retry_status') else None, #if statement voor het geval dat ik SELECT auery gebruik met niet alle kolommen van tabel
        status_info=row.status_info if hasattr(row, 'status_info') else None,
        created_at=row.created_at if hasattr(row, 'created_at') else None,
        updated_at=row.updated_at if hasattr(row, 'updated_at') else None,
    )

def parse_payload_from_json(json_string: str) -> Payload:
    try:
        data = json.loads(json_string)
        return Payload(**data) #** is voor dictionary unpacking, zet dict om in keywords
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise PayloadInvalidError(f"invalid Payload JSON: {str(e)}") from e

def validate_payload(payload: Payload) -> None:
    if not payload.pat_id or not payload.pat_id.strip():
        raise PayloadValidationError("pat_id is leeg of None")
    if not payload.doc_id or not payload.doc_id.strip():
        raise PayloadValidationError("doc_id is leeg of None")
