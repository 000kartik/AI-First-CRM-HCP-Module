from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class AgentChatRequest(BaseModel):
    messages: List[Dict[str, Any]]
    currentInteraction: Optional[Dict[str, Any]] = None
    selectedHcp: Optional[Dict[str, Any]] = None
    # Each message: {role: 'user'|'assistant', content: str}

class AgentChatResponse(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    message: Optional[str] = None
    error: Optional[str] = None
    extractedData: Optional[Dict[str, Any]] = None
    suggestedFollowUps: Optional[List[Dict[str, str]]] = None
    hcpContext: Optional[Dict[str, Any]] = None
    complianceReview: Optional[Dict[str, Any]] = None
    recommendedActions: Optional[List[Dict[str, Any]]] = None
