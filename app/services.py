from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import ActivityAuditHint, ContactActivityEvent, Lead, User


def evaluate_attribution(event_id: int, db: Session) -> dict:
    event = (
        db.query(ContactActivityEvent)
        .filter(ContactActivityEvent.id == event_id)
        .first()
    )
    if not event:
        return {
            "error": "Event not found"
        }

    lead = (
        db.query(Lead)
        .filter(Lead.id == event.lead_id)
        .first()
    )
    if not lead:
        return {
            "error": "Lead not found"
        }

    external_lead_id = lead.external_lead_id
    assigned_user = lead.assigned_user
    assigned_user_id = assigned_user.external_user_id if assigned_user else None

    if event.actor_user_id:
        return {
            "external_event_id": event.external_event_id,
            "external_lead_id": external_lead_id,
            "activity_type": event.activity_type,
            "assigned_user_id": assigned_user_id,
            "attribution_status": "resolved",
            "attributed_user_id": event.actor_user_id,
            "reason": "actor_user_id was present in the event payload",
            "evidence": []
        }

    event_time = event.occurred_at or datetime.utcnow()

    hints = (
        db.query(ActivityAuditHint)
        .filter(ActivityAuditHint.lead_id == lead.id)
        .all()
    )

    nearby_hints = []
    for hint in hints:
        if hint.hint_timestamp is None:
            continue

        time_diff = abs((hint.hint_timestamp - event_time).total_seconds())
        if time_diff <= 180:
            nearby_hints.append(hint)

    strong_hints = [hint for hint in nearby_hints if hint.confidence >= 0.8]

    unique_user_ids = {
        hint.hint_user.external_user_id
        for hint in strong_hints
        if hint.hint_user is not None
    }

    if len(unique_user_ids) == 1:
        matched_user_id = next(iter(unique_user_ids))
        evidence = [
            {
                "hint_type": hint.hint_type,
                "hint_user_id": hint.hint_user.external_user_id if hint.hint_user else None,
                "confidence": hint.confidence
            }
            for hint in strong_hints
        ]
        return {
            "external_event_id": event.external_event_id,
            "external_lead_id": external_lead_id,
            "activity_type": event.activity_type,
            "assigned_user_id": assigned_user_id,
            "attribution_status": "inferred",
            "attributed_user_id": matched_user_id,
            "reason": "Matched a single strong audit hint near the event timestamp",
            "evidence": evidence
        }

    if len(unique_user_ids) > 1:
        evidence = [
            {
                "hint_type": hint.hint_type,
                "hint_user_id": hint.hint_user.external_user_id if hint.hint_user else None,
                "confidence": hint.confidence
            }
            for hint in strong_hints
        ]
        return {
            "external_event_id": event.external_event_id,
            "external_lead_id": external_lead_id,
            "activity_type": event.activity_type,
            "assigned_user_id": assigned_user_id,
            "attribution_status": "conflicted",
            "attributed_user_id": None,
            "reason": "Multiple strong audit hints point to different users",
            "evidence": evidence
        }

    if assigned_user_id:
        return {
            "external_event_id": event.external_event_id,
            "external_lead_id": external_lead_id,
            "activity_type": event.activity_type,
            "assigned_user_id": assigned_user_id,
            "attribution_status": "fallback_to_owner",
            "attributed_user_id": assigned_user_id,
            "reason": "No strong audit hint found, fell back to assigned lead owner",
            "evidence": []
        }

    return {
        "external_event_id": event.external_event_id,
        "external_lead_id": external_lead_id,
        "activity_type": event.activity_type,
        "assigned_user_id": None,
        "attribution_status": "unknown",
        "attributed_user_id": None,
        "reason": "No actor_user_id, no strong audit hint, and no assigned owner available",
        "evidence": []
    }


def get_unresolved_events(db: Session) -> list[dict]:
    events = db.query(ContactActivityEvent).all()
    unresolved = []

    for event in events:
        result = evaluate_attribution(event.id, db)

        if result.get("attribution_status") in {"unknown", "conflicted"}:
            unresolved.append(
                {
                    "external_event_id": result["external_event_id"],
                    "external_lead_id": result["external_lead_id"],
                    "activity_type": result["activity_type"],
                    "attribution_status": result["attribution_status"],
                    "reason": result["reason"],
                }
            )

    return unresolved