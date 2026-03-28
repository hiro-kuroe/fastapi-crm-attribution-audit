from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db, init_db
from app.models import ActivityAuditHint, ContactActivityEvent, Lead, User
from app.schemas import (
    ActivityAuditHintCreate,
    AttributionResultOut,
    ContactActivityEventCreate,
    UnresolvedItemOut,
)
from app.services import evaluate_attribution, get_unresolved_events


app = FastAPI(title="CRM Attribution Audit API")


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def read_root():
    return {"message": "CRM Attribution Audit API is running"}


@app.post("/events/contact-activity")
def create_contact_activity_event(
    payload: ContactActivityEventCreate,
    db: Session = Depends(get_db),
):
    lead = db.query(Lead).filter(
        Lead.external_lead_id == payload.external_lead_id
    ).first()

    if not lead:
        owner = None
        if payload.assigned_user_id_snapshot:
            owner = db.query(User).filter(
                User.external_user_id == payload.assigned_user_id_snapshot
            ).first()

            if not owner:
                owner = User(
                    external_user_id=payload.assigned_user_id_snapshot,
                    name=payload.assigned_user_id_snapshot,
                    role="sales_rep",
                )
                db.add(owner)
                db.commit()
                db.refresh(owner)

        lead = Lead(
            external_lead_id=payload.external_lead_id,
            assigned_user_id=owner.id if owner else None,
        )
        db.add(lead)
        db.commit()
        db.refresh(lead)

    existing_event = db.query(ContactActivityEvent).filter(
        ContactActivityEvent.external_event_id == payload.external_event_id
    ).first()
    if existing_event:
        raise HTTPException(status_code=400, detail="external_event_id already exists")

    event = ContactActivityEvent(
        external_event_id=payload.external_event_id,
        lead_id=lead.id,
        activity_type=payload.activity_type,
        occurred_at=payload.occurred_at or datetime.utcnow(),
        assigned_user_id_snapshot=payload.assigned_user_id_snapshot,
        actor_user_id=payload.actor_user_id,
        source=payload.source,
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    return {
        "message": "contact activity event created",
        "event_id": event.id,
        "external_event_id": event.external_event_id,
    }


@app.post("/audit-hints")
def create_audit_hint(
    payload: ActivityAuditHintCreate,
    db: Session = Depends(get_db),
):
    lead = db.query(Lead).filter(
        Lead.external_lead_id == payload.external_lead_id
    ).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    hint_user = None
    if payload.external_hint_user_id:
        hint_user = db.query(User).filter(
            User.external_user_id == payload.external_hint_user_id
        ).first()

        if not hint_user:
            hint_user = User(
                external_user_id=payload.external_hint_user_id,
                name=payload.external_hint_user_id,
                role="sales_rep",
            )
            db.add(hint_user)
            db.commit()
            db.refresh(hint_user)

    hint = ActivityAuditHint(
        lead_id=lead.id,
        hint_type=payload.hint_type,
        hint_user_id=hint_user.id if hint_user else None,
        hint_timestamp=payload.hint_timestamp or datetime.utcnow(),
        confidence=payload.confidence,
    )

    db.add(hint)
    db.commit()
    db.refresh(hint)

    return {
        "message": "audit hint created",
        "hint_id": hint.id,
    }


@app.get(
    "/audit/attribution/{external_event_id}",
    response_model=AttributionResultOut,
)
def get_attribution_result(
    external_event_id: str,
    db: Session = Depends(get_db),
):
    event = db.query(ContactActivityEvent).filter(
        ContactActivityEvent.external_event_id == external_event_id
    ).first()

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    result = evaluate_attribution(event.id, db)

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result


@app.get(
    "/audit/unresolved",
    response_model=list[UnresolvedItemOut],
)
def list_unresolved_events(
    db: Session = Depends(get_db),
):
    return get_unresolved_events(db)