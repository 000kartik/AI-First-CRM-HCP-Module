from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import uuid
from datetime import datetime, date as dt_date, time

class MaterialShared(BaseModel):
    name: str
    type: str

class SampleDistributed(BaseModel):
    product: str
    quantity: int

class FollowUpSuggestion(BaseModel):
    action: str
    timeline: Optional[str] = None
    priority: Optional[str] = None
    reason: Optional[str] = None

class ComplianceFlag(BaseModel):
    type: str
    message: str
    confidence: Optional[str] = None

class ComplianceReview(BaseModel):
    risk_detected: bool = False
    severity: str = "Low"
    flags: List[ComplianceFlag] = Field(default_factory=list)
    recommended_escalation: Optional[str] = None
    explanation: Optional[str] = None

class HCPProfileSummary(BaseModel):
    id: str
    name: str
    specialty: Optional[str] = None
    city: Optional[str] = None
    hospital: Optional[str] = None

class HCPInteractionSummary(BaseModel):
    id: str
    date: Optional[dt_date] = None
    interaction_type: Optional[str] = None
    sentiment: Optional[str] = None
    topics_discussed: Optional[str] = None
    follow_up_actions: Optional[str] = None

class HCPContextSnapshot(BaseModel):
    hcp_found: bool = False
    hcp_profile: Optional[HCPProfileSummary] = None
    recent_interactions: List[HCPInteractionSummary] = Field(default_factory=list)
    products_discussed: List[str] = Field(default_factory=list)
    pending_followups: List[str] = Field(default_factory=list)
    sentiment_summary: str = "No prior sentiment data available."
    context_reference: Optional[str] = None

class InteractionBase(BaseModel):
    hcp_id: uuid.UUID
    interaction_type: str
    date: dt_date
    time: time
    attendees: Optional[List[str]] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[List[MaterialShared]] = None
    samples_distributed: Optional[List[SampleDistributed]] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_suggested_follow_ups: Optional[List[FollowUpSuggestion]] = None
    hcp_context_snapshot: Optional[HCPContextSnapshot] = None
    compliance_review: Optional[ComplianceReview] = None
    ai_summary: Optional[str] = None
    logged_via: Optional[str] = "form"
    created_by: Optional[str] = None

class InteractionCreate(InteractionBase):
    pass

class InteractionUpdate(BaseModel):
    interaction_type: Optional[str] = None
    date: Optional[dt_date] = None
    time: Optional[time] = None
    attendees: Optional[List[str]] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[List[MaterialShared]] = None
    samples_distributed: Optional[List[SampleDistributed]] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_suggested_follow_ups: Optional[List[FollowUpSuggestion]] = None
    hcp_context_snapshot: Optional[HCPContextSnapshot] = None
    compliance_review: Optional[ComplianceReview] = None
    ai_summary: Optional[str] = None
    logged_via: Optional[str] = None
    created_by: Optional[str] = None

class InteractionOut(InteractionBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
