import json
import re
from copy import deepcopy
from datetime import datetime
from fastapi import APIRouter
from sqlalchemy import func, or_, select
from schemas.agent import AgentChatRequest, AgentChatResponse
from agent.tools import get_groq_client
from config import settings
from database import AsyncSessionLocal
from models.hcp import HCP
from services.interaction_insights import (
    analyze_compliance_risk,
    build_interaction_summary,
    fetch_hcp_context,
    generate_follow_up_recommendations,
)

router = APIRouter(prefix="/api/agent", tags=["Agent"])

GROQ_MODEL = settings.GROQ_MODEL
INTERACTION_TYPES = {"Meeting", "Call", "Email", "Conference", "Virtual"}
SENTIMENTS = {"Positive", "Neutral", "Negative"}


def parse_json_content(content):
    if not content:
        return None

    try:
        return json.loads(content)
    except Exception:
        pass

    fenced_match = re.search(r"```json\s*(\{.*?\})\s*```", content, re.DOTALL)
    if fenced_match:
        try:
            return json.loads(fenced_match.group(1))
        except Exception:
            pass

    object_match = re.search(r"(\{.*\})", content, re.DOTALL)
    if object_match:
        try:
            return json.loads(object_match.group(1))
        except Exception:
            return None

    return None


def coerce_materials(materials):
    if not isinstance(materials, list):
        return []

    normalized = []
    for item in materials:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not name:
            continue
        normalized.append(
            {
                "name": str(name).strip(),
                "type": str(item.get("type") or "General").strip(),
            }
        )
    return normalized


def coerce_samples(samples):
    if not isinstance(samples, list):
        return []

    normalized = []
    for item in samples:
        if not isinstance(item, dict):
            continue
        product = item.get("product")
        if not product:
            continue
        quantity = item.get("quantity", 1)
        try:
            quantity = int(quantity)
        except Exception:
            quantity = 1
        normalized.append({"product": str(product).strip(), "quantity": max(1, quantity)})
    return normalized


def normalize_prefill_payload(raw_data):
    if not isinstance(raw_data, dict):
        return {}

    prefill = {}

    interaction_type = raw_data.get("interaction_type")
    if interaction_type in INTERACTION_TYPES:
        prefill["interaction_type"] = interaction_type

    sentiment = raw_data.get("sentiment")
    if sentiment in SENTIMENTS:
        prefill["sentiment"] = sentiment

    if raw_data.get("date"):
        prefill["date"] = raw_data["date"]
    if raw_data.get("time"):
        prefill["time"] = raw_data["time"]
    if raw_data.get("attendees"):
        prefill["attendees"] = raw_data["attendees"]
    if raw_data.get("topics_discussed"):
        prefill["topics_discussed"] = raw_data["topics_discussed"]
    if raw_data.get("outcomes"):
        prefill["outcomes"] = raw_data["outcomes"]
    if raw_data.get("follow_up_actions"):
        prefill["follow_up_actions"] = raw_data["follow_up_actions"]

    materials = coerce_materials(raw_data.get("materials_shared"))
    if materials:
        prefill["materials_shared"] = materials

    samples = coerce_samples(raw_data.get("samples_distributed"))
    if samples:
        prefill["samples_distributed"] = samples

    hcp_name = raw_data.get("hcp_name")
    if hcp_name:
        prefill["hcp_name"] = str(hcp_name).strip()

    return prefill


def summarize_current_interaction(current_interaction, selected_hcp):
    if not isinstance(current_interaction, dict):
        current_interaction = {}

    summary = deepcopy(current_interaction)
    if selected_hcp and selected_hcp.get("full_name"):
        summary["hcp_name"] = selected_hcp["full_name"]
    return summary


async def resolve_hcp(hcp_name):
    if not hcp_name:
        return None

    async with AsyncSessionLocal() as session:
        normalized_name = hcp_name.strip().lower()
        stmt = select(HCP).where(
            or_(
                func.lower(HCP.full_name) == normalized_name,
                HCP.full_name.ilike(f"%{hcp_name.strip()}%"),
            )
        )
        result = await session.execute(stmt)
        hcp = result.scalars().first()

        if not hcp:
            return None

        return {
            "id": str(hcp.id),
            "full_name": hcp.full_name,
            "specialty": hcp.specialty,
            "hospital_clinic": hcp.hospital_clinic,
            "city": hcp.city,
            "email": hcp.email,
            "phone": hcp.phone,
        }


def get_latest_user_message(messages):
    user_messages = [message.get("content", "") for message in messages if message.get("role") == "user"]
    return user_messages[-1].strip() if user_messages else ""


def has_existing_draft(current_interaction, selected_hcp):
    if selected_hcp:
        return True
    if not isinstance(current_interaction, dict):
        return False
    return any(bool(value) for value in current_interaction.values())


def detect_intent(latest_user_message, current_interaction, selected_hcp):
    if not latest_user_message:
        return "log"

    if not has_existing_draft(current_interaction, selected_hcp):
        return "log"

    client = get_groq_client()
    prompt = f"""
You are deciding whether the user's latest CRM chat message is:
- log: entering fresh interaction details to populate a form
- edit: correcting or changing specific fields in an existing draft form

Current draft form: {summarize_current_interaction(current_interaction, selected_hcp)}
Latest user message: {latest_user_message}

Return ONLY one word: log or edit.
"""
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "system", "content": prompt}],
        max_tokens=8,
        temperature=0.0,
    )
    intent = (response.choices[0].message.content or "").strip().lower()
    return "edit" if intent == "edit" else "log"


async def extract_log_fields(latest_user_message):
    if not latest_user_message:
        return {}

    today = datetime.now().strftime("%Y-%m-%d")
    client = get_groq_client()
    prompt = f"""
Extract structured HCP interaction details from the user's message for a CRM form prefill.
Return ONLY valid JSON with this schema:
{{
  "hcp_name": string | null,
  "interaction_type": "Meeting" | "Call" | "Email" | "Conference" | "Virtual" | null,
  "date": "YYYY-MM-DD" | null,
  "time": "HH:MM" | null,
  "attendees": [string],
  "topics_discussed": string | null,
  "materials_shared": [{{"name": string, "type": string}}],
  "samples_distributed": [{{"product": string, "quantity": number}}],
  "sentiment": "Positive" | "Neutral" | "Negative" | null,
  "outcomes": string | null,
  "follow_up_actions": string | null
}}
Use null or [] when unknown.
If the user says "today", use {today} for the date.
Do not invent details that are not stated or strongly implied.
Message: {latest_user_message}
"""
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "system", "content": prompt}],
        max_tokens=512,
        temperature=0.1,
    )
    parsed = parse_json_content(response.choices[0].message.content)
    return normalize_prefill_payload(parsed)


async def extract_edit_fields(latest_user_message, current_interaction, selected_hcp):
    if not latest_user_message:
        return {}

    client = get_groq_client()
    prompt = f"""
You are editing an existing CRM interaction draft.
Current draft form: {summarize_current_interaction(current_interaction, selected_hcp)}

User correction message: {latest_user_message}

Return ONLY valid JSON containing ONLY the fields that should change.
Allowed keys:
{{
  "hcp_name": string,
  "interaction_type": "Meeting" | "Call" | "Email" | "Conference" | "Virtual",
  "date": "YYYY-MM-DD",
  "time": "HH:MM",
  "attendees": [string],
  "topics_discussed": string,
  "materials_shared": [{{"name": string, "type": string}}],
  "samples_distributed": [{{"product": string, "quantity": number}}],
  "sentiment": "Positive" | "Neutral" | "Negative",
  "outcomes": string,
  "follow_up_actions": string
}}
Do not include unchanged fields.
Do not rewrite the full form.
"""
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "system", "content": prompt}],
        max_tokens=384,
        temperature=0.1,
    )
    parsed = parse_json_content(response.choices[0].message.content)
    return normalize_prefill_payload(parsed)


async def attach_hcp_resolution(extracted_data):
    if not extracted_data.get("hcp_name"):
        return extracted_data

    selected_hcp = await resolve_hcp(extracted_data.get("hcp_name"))
    if selected_hcp:
        extracted_data["hcp_id"] = selected_hcp["id"]
        extracted_data["selected_hcp"] = selected_hcp
    return extracted_data


def build_assistant_message(intent, extracted_data):
    if not extracted_data:
        return "I couldn't identify any form fields to update from that message. Please try again with a bit more detail."

    labels = []
    if extracted_data.get("hcp_name"):
        labels.append(f"HCP name set to {extracted_data['hcp_name']}")
    if extracted_data.get("interaction_type"):
        labels.append(f"interaction type set to {extracted_data['interaction_type']}")
    if extracted_data.get("date"):
        labels.append(f"date set to {extracted_data['date']}")
    if extracted_data.get("time"):
        labels.append(f"time set to {extracted_data['time']}")
    if extracted_data.get("sentiment"):
        labels.append(f"sentiment set to {extracted_data['sentiment']}")
    if extracted_data.get("topics_discussed"):
        labels.append("topics discussed updated")
    if extracted_data.get("materials_shared"):
        labels.append("materials shared updated")
    if extracted_data.get("samples_distributed"):
        labels.append("samples distributed updated")
    if extracted_data.get("outcomes"):
        labels.append("outcomes updated")
    if extracted_data.get("follow_up_actions"):
        labels.append("follow-up actions updated")
    if extracted_data.get("attendees"):
        labels.append("attendees updated")

    if intent == "edit":
        if not labels:
            return "I reviewed your correction, but I couldn't find a specific field to change."
        return "I updated the draft: " + ", ".join(labels) + "."

    if not labels:
        return "I reviewed your interaction note, but I couldn't confidently map it to the form yet."
    return "I filled the form with the details I found: " + ", ".join(labels) + "."


@router.post("/chat", response_model=AgentChatResponse)
async def agent_chat(request: AgentChatRequest):
    try:
        normalized_messages = []
        for message in request.messages:
            role = message.get("role")
            content = message.get("content", "")
            normalized_messages.append({"role": role or "user", "content": content})

        latest_user_message = get_latest_user_message(normalized_messages)
        current_interaction = request.currentInteraction or {}
        selected_hcp = request.selectedHcp or None

        intent = detect_intent(latest_user_message, current_interaction, selected_hcp)
        if intent == "edit":
            extracted_data = await extract_edit_fields(latest_user_message, current_interaction, selected_hcp)
        else:
            extracted_data = await extract_log_fields(latest_user_message)

        extracted_data = await attach_hcp_resolution(extracted_data)
        merged_interaction = dict(current_interaction)
        merged_interaction.update(
            {
                key: value
                for key, value in extracted_data.items()
                if key not in {"hcp_name", "selected_hcp"}
            }
        )
        context_identifier = {
            "hcp_id": extracted_data.get("hcp_id") or (selected_hcp or {}).get("id"),
            "name": extracted_data.get("hcp_name") or (selected_hcp or {}).get("full_name"),
        }
        async with AsyncSessionLocal() as session:
            hcp_context = await fetch_hcp_context(session, context_identifier)
        compliance_review = await analyze_compliance_risk(build_interaction_summary(merged_interaction))
        recommendation_payload = await generate_follow_up_recommendations(
            merged_interaction,
            hcp_context,
            compliance_review,
        )
        recommended_actions = recommendation_payload.get("recommended_actions", [])
        message = build_assistant_message(intent, extracted_data)
        data = {
            "intent": intent,
            "ai_response": message,
            "interaction_data": extracted_data,
            "hcp_context": hcp_context,
            "compliance_review": compliance_review,
            "recommended_actions": recommended_actions,
            "suggested_follow_ups": recommended_actions,
        }

        return AgentChatResponse(
            success=True,
            data=data,
            message=message,
            error=None,
            extractedData=extracted_data,
            suggestedFollowUps=recommended_actions,
            hcpContext=hcp_context,
            complianceReview=compliance_review,
            recommendedActions=recommended_actions,
        )
    except Exception as e:
        return AgentChatResponse(success=False, data=None, message=None, error=str(e))
