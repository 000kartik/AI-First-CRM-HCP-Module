from typing import TypedDict, List, Dict, Any, Optional
from langchain_core.messages import BaseMessage
from langchain_core.messages import HumanMessage, AIMessage

class AgentState(TypedDict, total=False):
    messages: List[BaseMessage]  # langchain messages
    hcp_data: Dict[str, Any]
    interaction_data: Dict[str, Any]
    current_tool: str
    tool_result: Dict[str, Any]
    hcp_context: Dict[str, Any]
    compliance_review: Dict[str, Any]
    recommended_actions: List[Dict[str, Any]]
    ai_response: str
    sentiment: str
    suggested_follow_ups: List[str]
    is_complete: bool
    error: Optional[str]
