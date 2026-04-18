import uuid
from sqlalchemy import (
    Column, String, DateTime, Enum, ForeignKey, Date, Time, JSON, Text
)
from sqlalchemy.sql import func
from database import Base, GUID
import enum

class InteractionTypeEnum(str, enum.Enum):
    Meeting = "Meeting"
    Call = "Call"
    Email = "Email"
    Conference = "Conference"
    Virtual = "Virtual"

class SentimentEnum(str, enum.Enum):
    Positive = "Positive"
    Neutral = "Neutral"
    Negative = "Negative"

class LoggedViaEnum(str, enum.Enum):
    form = "form"
    chat = "chat"

class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4, unique=True, nullable=False)
    hcp_id = Column(GUID(), ForeignKey("hcps.id"), nullable=False)
    interaction_type = Column(Enum(InteractionTypeEnum), nullable=False)
    date = Column(Date, nullable=False)
    time = Column(Time, nullable=False)
    attendees = Column(JSON)
    topics_discussed = Column(Text)
    materials_shared = Column(JSON)
    samples_distributed = Column(JSON)
    sentiment = Column(Enum(SentimentEnum))
    outcomes = Column(Text)
    follow_up_actions = Column(Text)
    ai_suggested_follow_ups = Column(JSON)
    hcp_context_snapshot = Column(JSON)
    compliance_review = Column(JSON)
    ai_summary = Column(Text)
    logged_via = Column(Enum(LoggedViaEnum), default=LoggedViaEnum.form)
    created_by = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
