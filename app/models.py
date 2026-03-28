from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import declarative_base, relationship


Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    external_user_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)

    assigned_leads = relationship("Lead", back_populates="assigned_user")
    audit_hints = relationship("ActivityAuditHint", back_populates="hint_user")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    external_lead_id = Column(String, unique=True, index=True, nullable=False)
    assigned_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    assigned_user = relationship("User", back_populates="assigned_leads")
    contact_events = relationship("ContactActivityEvent", back_populates="lead")
    audit_hints = relationship("ActivityAuditHint", back_populates="lead")


class ContactActivityEvent(Base):
    __tablename__ = "contact_activity_events"

    id = Column(Integer, primary_key=True, index=True)
    external_event_id = Column(String, unique=True, index=True, nullable=False)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)

    activity_type = Column(String, nullable=False)
    occurred_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    assigned_user_id_snapshot = Column(String, nullable=True)
    actor_user_id = Column(String, nullable=True)
    source = Column(String, nullable=False, default="crm_event")

    lead = relationship("Lead", back_populates="contact_events")


class ActivityAuditHint(Base):
    __tablename__ = "activity_audit_hints"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)

    hint_type = Column(String, nullable=False)
    hint_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    hint_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    confidence = Column(Float, nullable=False, default=0.5)

    lead = relationship("Lead", back_populates="audit_hints")
    hint_user = relationship("User", back_populates="audit_hints")