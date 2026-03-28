from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class ContactActivityEventCreate(BaseModel):
    external_event_id: str
    external_lead_id: str
    activity_type: str
    occurred_at: Optional[datetime] = None
    assigned_user_id_snapshot: Optional[str] = None
    actor_user_id: Optional[str] = None
    source: str = "crm_event"


class ActivityAuditHintCreate(BaseModel):
    external_lead_id: str
    hint_type: str
    external_hint_user_id: Optional[str] = None
    hint_timestamp: Optional[datetime] = None
    confidence: float = 0.5


class EvidenceOut(BaseModel):
    hint_type: str
    hint_user_id: Optional[str] = None
    confidence: float


class AttributionResultOut(BaseModel):
    external_event_id: str
    external_lead_id: str
    activity_type: str
    assigned_user_id: Optional[str] = None
    attribution_status: str
    attributed_user_id: Optional[str] = None
    reason: str
    evidence: List[EvidenceOut] = []


class UnresolvedItemOut(BaseModel):
    external_event_id: str
    external_lead_id: str
    activity_type: str
    attribution_status: str
    reason: str