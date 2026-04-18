import os
import uuid
from typing import Any, Dict, List, Optional
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, func
from langchain_core.tools import tool
from langchain_core.tools import ToolException
from groq import Groq
from config import settings
from models.hcp import HCP
from models.interaction import Interaction, InteractionTypeEnum, SentimentEnum, LoggedViaEnum
from schemas.interaction import InteractionOut
from database import AsyncSessionLocal
from services.interaction_insights import (
    analyze_compliance_risk,
    build_interaction_summary,
    fetch_hcp_context,
    generate_follow_up_recommendations,
)

GROQ_API_KEY = settings.GROQ_API_KEY
GROQ_MODEL = settings.GROQ_MODEL
GROQ_FOLLOWUP_MODEL = settings.GROQ_FOLLOWUP_MODEL

def get_groq_client():
    return Groq(api_key=GROQ_API_KEY)

def coerce_interaction_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    payload = dict(data)

    if payload.get("interaction_type") in InteractionTypeEnum._value2member_map_:
        payload["interaction_type"] = InteractionTypeEnum(payload["interaction_type"])
    if payload.get("sentiment") in SentimentEnum._value2member_map_:
        payload["sentiment"] = SentimentEnum(payload["sentiment"])

    return payload

# TOOL 1: log_interaction_tool
@tool("log_interaction_tool")
async def log_interaction_tool(input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Log an HCP interaction from natural language or partial JSON. Extracts entities, persists to DB, returns confirmation.
    """
    async with AsyncSessionLocal() as session:
        try:
            # 1. Use LLM to extract fields
            client = get_groq_client()
            prompt = f"""
You are an expert CRM assistant. Extract the following fields from the text or JSON below:
- HCP name, interaction type, date, time, topics discussed, materials shared, samples distributed, outcomes, follow-up actions.
Return a JSON matching this schema:
{{
  "hcp_name": str,
  "interaction_type": str,
  "date": str (YYYY-MM-DD),
  "time": str (HH:MM),
  "attendees": [str],
  "topics_discussed": str,
  "materials_shared": [{{"name": str, "type": str}}],
  "samples_distributed": [{{"product": str, "quantity": int}}],
  "outcomes": str,
  "follow_up_actions": str
}}
Text/JSON: {input.get('text') or input}
"""
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "system", "content": prompt}],
                max_tokens=1024,
                temperature=0.2,
            )
            import json
            try:
                data = json.loads(response.choices[0].message.content)
            except Exception:
                raise ToolException("Could not extract structured data. Please clarify your input.")
            # 2. Find HCP by name
            hcp = await session.execute(select(HCP).where(func.lower(HCP.full_name) == data["hcp_name"].lower()))
            hcp_obj = hcp.scalar_one_or_none()
            if not hcp_obj:
                raise ToolException(f"HCP '{data['hcp_name']}' not found. Please select or create the HCP first.")
            # 3. Create Interaction
            interaction = Interaction(
                id=uuid.uuid4(),
                hcp_id=hcp_obj.id,
                interaction_type=InteractionTypeEnum(data["interaction_type"]),
                date=data["date"],
                time=data["time"],
                attendees=data.get("attendees", []),
                topics_discussed=data.get("topics_discussed"),
                materials_shared=data.get("materials_shared", []),
                samples_distributed=data.get("samples_distributed", []),
                outcomes=data.get("outcomes"),
                follow_up_actions=data.get("follow_up_actions"),
                logged_via=LoggedViaEnum.chat if input.get("logged_via") == "chat" else LoggedViaEnum.form,
                created_by=input.get("created_by"),
            )
            session.add(interaction)
            await session.commit()
            await session.refresh(interaction)
            return {"success": True, "interaction_id": str(interaction.id), "data": InteractionOut.model_validate(interaction).model_dump(), "message": "Interaction logged successfully."}
        except ToolException as e:
            return {"success": False, "error": str(e), "message": str(e)}
        except Exception as e:
            return {"success": False, "error": str(e), "message": "Failed to log interaction."}

# TOOL 2: edit_interaction_tool
@tool("edit_interaction_tool")
async def edit_interaction_tool(input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Edit an existing interaction. Input: interaction_id + fields to modify (natural language or JSON).
    """
    async with AsyncSessionLocal() as session:
        try:
            interaction_id = input.get("interaction_id")
            if not interaction_id:
                raise ToolException("interaction_id is required.")
            interaction = await session.get(Interaction, uuid.UUID(interaction_id))
            if not interaction:
                raise ToolException("Interaction not found.")
            # Use LLM to understand changes
            client = get_groq_client()
            prompt = f"""
You are an expert CRM assistant. Given the current interaction and the user's update request, return a JSON with only the fields to update and their new values.
Current: {InteractionOut.model_validate(interaction).model_dump()}
Update Request: {input.get('update')}
"""
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "system", "content": prompt}],
                max_tokens=512,
                temperature=0.2,
            )
            import json
            try:
                changes = json.loads(response.choices[0].message.content)
            except Exception:
                raise ToolException("Could not parse update fields. Please clarify your request.")
            changes = coerce_interaction_payload(changes)
            for k, v in changes.items():
                setattr(interaction, k, v)
            await session.commit()
            await session.refresh(interaction)
            return {"success": True, "data": InteractionOut.model_validate(interaction).model_dump(), "message": "Interaction updated."}
        except ToolException as e:
            return {"success": False, "error": str(e), "message": str(e)}
        except Exception as e:
            return {"success": False, "error": str(e), "message": "Failed to update interaction."}

# TOOL 3: search_hcp_tool
@tool("search_hcp_tool")
async def search_hcp_tool(input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Search HCPs by partial name, specialty, city, or hospital. Returns matches and interaction count.
    """
    async with AsyncSessionLocal() as session:
        try:
            q = input.get("q", "")
            if not q:
                raise ToolException("Search query is required.")
            stmt = select(HCP).where(
                or_(
                    HCP.full_name.ilike(f"%{q}%"),
                    HCP.specialty.ilike(f"%{q}%"),
                    HCP.city.ilike(f"%{q}%"),
                    HCP.hospital_clinic.ilike(f"%{q}%")
                )
            )
            results = (await session.execute(stmt)).scalars().all()
            if not results:
                # Suggest similar names using LLM
                client = get_groq_client()
                prompt = f"Suggest similar HCP names for: {q}"
                response = client.chat.completions.create(
                    model=GROQ_MODEL,
                    messages=[{"role": "system", "content": prompt}],
                    max_tokens=128,
                    temperature=0.2,
                )
                return {"success": False, "data": [], "message": "No results found.", "suggestions": response.choices[0].message.content}
            # For each HCP, count interactions
            hcp_list = []
            for hcp in results:
                count = (await session.execute(select(func.count()).select_from(Interaction).where(Interaction.hcp_id == hcp.id))).scalar()
                hcp_list.append({
                    "id": str(hcp.id),
                    "full_name": hcp.full_name,
                    "specialty": hcp.specialty,
                    "hospital_clinic": hcp.hospital_clinic,
                    "city": hcp.city,
                    "email": hcp.email,
                    "phone": hcp.phone,
                    "interaction_count": count
                })
            return {"success": True, "data": hcp_list, "message": "HCP search results."}
        except ToolException as e:
            return {"success": False, "error": str(e), "message": str(e)}
        except Exception as e:
            return {"success": False, "error": str(e), "message": "Failed to search HCPs."}

# TOOL 4: suggest_follow_up_tool
@tool("suggest_follow_up_tool")
async def suggest_follow_up_tool(input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Suggest 3 actionable follow-up tasks for an interaction. Input: interaction_id or interaction_data.
    """
    async with AsyncSessionLocal() as session:
        try:
            client = get_groq_client()
            if "interaction_id" in input:
                interaction = await session.get(Interaction, uuid.UUID(input["interaction_id"]))
                if not interaction:
                    raise ToolException("Interaction not found.")
                context = InteractionOut.model_validate(interaction).model_dump()
            else:
                context = input.get("interaction_data")
            prompt = f"""
You are a pharmaceutical sales coach. Based on this HCP interaction, suggest 3 specific, actionable follow-up tasks with timelines relevant to life sciences field sales. Return as a JSON list: [{{"action": str, "timeline": str, "priority": str}}]
Interaction: {context}
"""
            response = client.chat.completions.create(
                model=GROQ_FOLLOWUP_MODEL,
                messages=[{"role": "system", "content": prompt}],
                max_tokens=256,
                temperature=0.2,
            )
            import json
            try:
                suggestions = json.loads(response.choices[0].message.content)
            except Exception:
                raise ToolException("Could not parse follow-up suggestions.")
            # Store in DB if interaction_id
            if "interaction_id" in input and interaction:
                interaction.ai_suggested_follow_ups = suggestions
                await session.commit()
            return {"success": True, "data": suggestions, "message": "AI follow-up suggestions generated."}
        except ToolException as e:
            return {"success": False, "error": str(e), "message": str(e)}
        except Exception as e:
            return {"success": False, "error": str(e), "message": "Failed to suggest follow-ups."}

# TOOL 5: analyze_sentiment_tool
@tool("analyze_sentiment_tool")
async def analyze_sentiment_tool(input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyze sentiment from topics_discussed and outcomes. Returns enum and justification. Updates DB if interaction_id.
    """
    async with AsyncSessionLocal() as session:
        try:
            topics = input.get("topics_discussed", "")
            outcomes = input.get("outcomes", "")
            prompt = f"""
Analyze the HCP's sentiment from this interaction summary. Return ONLY one of: Positive, Neutral, Negative with a 1-sentence justification.
Topics: {topics}
Outcomes: {outcomes}
"""
            client = get_groq_client()
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "system", "content": prompt}],
                max_tokens=64,
                temperature=0.2,
            )
            content = response.choices[0].message.content
            import re
            match = re.search(r"(Positive|Neutral|Negative)", content, re.IGNORECASE)
            sentiment = match.group(1).capitalize() if match else "Neutral"
            justification = content
            # Update DB if interaction_id
            if "interaction_id" in input:
                interaction = await session.get(Interaction, uuid.UUID(input["interaction_id"]))
                if interaction:
                    interaction.sentiment = SentimentEnum(sentiment)
                    await session.commit()
            return {"success": True, "sentiment": sentiment, "justification": justification, "message": "Sentiment analyzed."}
        except Exception as e:
            return {"success": False, "error": str(e), "message": "Failed to analyze sentiment."}


@tool("fetch_hcp_context_tool")
async def fetch_hcp_context_tool(input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fetch structured HCP context including profile, recent interactions, products discussed, and pending follow-ups.
    """
    async with AsyncSessionLocal() as session:
        try:
            context = await fetch_hcp_context(session, input)
            return {"success": True, "data": context, "message": "HCP context fetched."}
        except Exception as e:
            return {
                "success": False,
                "data": {
                    "hcp_found": False,
                    "hcp_profile": None,
                    "recent_interactions": [],
                    "products_discussed": [],
                    "pending_followups": [],
                    "sentiment_summary": "Unable to fetch HCP context safely.",
                    "context_reference": "Fallback response returned.",
                },
                "error": str(e),
                "message": "Failed to fetch HCP context.",
            }


@tool("compliance_risk_flagging_tool")
async def compliance_risk_flagging_tool(input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Detect compliance-sensitive content such as adverse events, product complaints, off-label use, or recall issues.
    """
    try:
        summary_text = input.get("summary_text") or build_interaction_summary(input.get("interaction_data") or {})
        review = await analyze_compliance_risk(summary_text)
        return {"success": True, "data": review, "message": "Compliance review completed."}
    except Exception as e:
        return {
            "success": False,
            "data": {
                "risk_detected": False,
                "severity": "Low",
                "flags": [],
                "recommended_escalation": "No escalation needed",
                "explanation": "A safe fallback response was returned because the compliance review failed.",
            },
            "error": str(e),
            "message": "Failed to analyze compliance risk.",
        }


@tool("smart_follow_up_recommendation_tool")
async def smart_follow_up_recommendation_tool(input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate structured next-best-action recommendations using interaction details, HCP context, and compliance review.
    """
    try:
        payload = await generate_follow_up_recommendations(
            interaction_data=input.get("interaction_data") or {},
            hcp_context=input.get("hcp_context") or {},
            compliance_review=input.get("compliance_review") or {},
        )
        return {"success": True, "data": payload, "message": "Recommended actions generated."}
    except Exception as e:
        return {
            "success": False,
            "data": {"recommended_actions": []},
            "error": str(e),
            "message": "Failed to generate recommended actions.",
        }
