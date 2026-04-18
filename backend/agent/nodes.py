from typing import Dict, Any
from agent.tools import (
    compliance_risk_flagging_tool,
    log_interaction_tool,
    edit_interaction_tool,
    fetch_hcp_context_tool,
    search_hcp_tool,
    smart_follow_up_recommendation_tool,
    suggest_follow_up_tool,
    analyze_sentiment_tool,
)
from config import settings
from groq import Groq

GROQ_API_KEY = settings.GROQ_API_KEY
GROQ_MODEL = settings.GROQ_MODEL

def get_groq_client():
    return Groq(api_key=GROQ_API_KEY)

def get_latest_message_content(state: Dict[str, Any]) -> str:
    messages = state.get("messages", [])
    if not messages:
        return ""

    latest_message = messages[-1]
    if hasattr(latest_message, "content"):
        return latest_message.content
    if isinstance(latest_message, dict):
        return latest_message.get("content", "")

    return str(latest_message)

# Router node: classifies intent and sets current_tool
async def router_node(state: Dict[str, Any]) -> Dict[str, Any]:
    user_message = get_latest_message_content(state)
    client = get_groq_client()
    prompt = """
Classify the user's intent for the following message. Return ONLY one of: log, edit, search, followup, sentiment, unknown.
Message: """ + user_message
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "system", "content": prompt}],
        max_tokens=8,
        temperature=0.0,
    )
    intent = response.choices[0].message.content.strip().lower()
    state["current_tool"] = intent if intent in ["log", "edit", "search", "followup", "sentiment"] else "unknown"
    return state

# Log node
async def log_node(state: Dict[str, Any]) -> Dict[str, Any]:
    result = await log_interaction_tool.ainvoke(
        {"input": {"text": get_latest_message_content(state), "logged_via": "chat"}}
    )
    state["tool_result"] = result
    if result.get("success"):
        state["interaction_data"] = result.get("data")
    return state

# Edit node
async def edit_node(state: Dict[str, Any]) -> Dict[str, Any]:
    msg = get_latest_message_content(state)
    interaction_id = state.get("interaction_data", {}).get("id") or ""
    result = await edit_interaction_tool.ainvoke({"input": {"interaction_id": interaction_id, "update": msg}})
    state["tool_result"] = result
    if result.get("success"):
        state["interaction_data"] = result.get("data")
    return state

# Search node
async def search_node(state: Dict[str, Any]) -> Dict[str, Any]:
    msg = get_latest_message_content(state)
    result = await search_hcp_tool.ainvoke({"input": {"q": msg}})
    state["tool_result"] = result
    return state


async def hcp_context_node(state: Dict[str, Any]) -> Dict[str, Any]:
    interaction_data = state.get("interaction_data", {})
    hcp_data = state.get("hcp_data", {})
    lookup_payload = {
        "hcp_id": interaction_data.get("hcp_id") or hcp_data.get("id"),
        "name": hcp_data.get("name") or hcp_data.get("full_name"),
        "hcp_name": interaction_data.get("hcp_name"),
        "specialty": hcp_data.get("specialty"),
        "city": hcp_data.get("city"),
        "hospital": hcp_data.get("hospital") or hcp_data.get("hospital_clinic"),
    }
    result = await fetch_hcp_context_tool.ainvoke({"input": lookup_payload})
    state["tool_result"] = result
    state["hcp_context"] = result.get("data", {})
    return state

# Follow-up node
async def followup_node(state: Dict[str, Any]) -> Dict[str, Any]:
    interaction_id = state.get("interaction_data", {}).get("id")
    interaction_data = state.get("interaction_data")
    input_data = {"interaction_id": interaction_id} if interaction_id else {"interaction_data": interaction_data}
    result = await suggest_follow_up_tool.ainvoke({"input": input_data})
    state["tool_result"] = result
    if result.get("success"):
        state["suggested_follow_ups"] = result.get("data")
    return state

# Sentiment node
async def sentiment_node(state: Dict[str, Any]) -> Dict[str, Any]:
    interaction_data = state.get("interaction_data", {})
    topics = interaction_data.get("topics_discussed", "")
    outcomes = interaction_data.get("outcomes", "")
    input_data = {"topics_discussed": topics, "outcomes": outcomes}
    if "id" in interaction_data:
        input_data["interaction_id"] = interaction_data["id"]
    result = await analyze_sentiment_tool.ainvoke({"input": input_data})
    state["tool_result"] = result
    if result.get("success"):
        state["sentiment"] = result.get("sentiment")
        if state.get("interaction_data"):
            state["interaction_data"]["sentiment"] = result.get("sentiment")
    return state


async def compliance_node(state: Dict[str, Any]) -> Dict[str, Any]:
    result = await compliance_risk_flagging_tool.ainvoke(
        {
            "input": {
                "interaction_data": state.get("interaction_data", {}),
                "summary_text": state.get("interaction_data", {}).get("ai_summary") or "",
            }
        }
    )
    state["tool_result"] = result
    state["compliance_review"] = result.get("data", {})
    return state


async def recommendation_node(state: Dict[str, Any]) -> Dict[str, Any]:
    result = await smart_follow_up_recommendation_tool.ainvoke(
        {
            "input": {
                "interaction_data": state.get("interaction_data", {}),
                "hcp_context": state.get("hcp_context", {}),
                "compliance_review": state.get("compliance_review", {}),
            }
        }
    )
    state["tool_result"] = result
    actions = (result.get("data") or {}).get("recommended_actions", [])
    state["recommended_actions"] = actions
    state["suggested_follow_ups"] = actions
    if state.get("interaction_data") is not None:
        state["interaction_data"]["ai_suggested_follow_ups"] = actions
    return state

# Responder node
async def responder_node(state: Dict[str, Any]) -> Dict[str, Any]:
    # Use LLM to format a user-friendly response
    client = get_groq_client()
    tool_result = state.get("tool_result", {})
    prompt = f"""
You are an AI CRM assistant. Format the following tool result as a concise, user-friendly response for the sales rep.
Do not show raw JSON.
Do not include code blocks.
Do not dump internal tool output.
If something failed, explain it briefly in plain language and tell the user what was or was not captured.
If something succeeded, summarize the important details naturally.
Tool Result: {tool_result}
"""
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "system", "content": prompt}],
        max_tokens=512,
        temperature=0.2,
    )
    state["ai_response"] = response.choices[0].message.content
    state["is_complete"] = True
    return state

# Node registry for LangGraph
nodes = {
    "router": router_node,
    "log_node": log_node,
    "edit_node": edit_node,
    "search_node": search_node,
    "hcp_context_node": hcp_context_node,
    "followup_node": followup_node,
    "sentiment_node": sentiment_node,
    "compliance_node": compliance_node,
    "recommendation_node": recommendation_node,
    "responder": responder_node,
}
