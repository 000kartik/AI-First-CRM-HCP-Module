import json
import re
import uuid
from collections import Counter
from typing import Any, Dict, List, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from groq import Groq
from models.hcp import HCP
from models.interaction import Interaction
from schemas.interaction import InteractionOut

GROQ_MODEL = settings.GROQ_MODEL
GROQ_FOLLOWUP_MODEL = settings.GROQ_FOLLOWUP_MODEL

RISK_KEYWORDS = {
    "Adverse Event": ["side effect", "adverse event", "reaction", "hospitalized", "hospitalised", "rash", "pain", "toxicity"],
    "Product Complaint": ["broken", "defect", "damaged", "complaint", "quality issue", "leak", "packaging issue"],
    "Off-label Discussion": ["off-label", "unapproved use", "not indicated", "outside label"],
    "Recall Issue": ["recall", "withdrawn batch", "batch issue", "contamination"],
}


def get_groq_client():
    return Groq(api_key=settings.GROQ_API_KEY)


def parse_json_content(content: Optional[str]):
    if not content:
        return None
    try:
        return json.loads(content)
    except Exception:
        pass
    fenced = re.search(r"```json\s*(\[.*?\]|\{.*?\})\s*```", content, re.DOTALL)
    if fenced:
        try:
            return json.loads(fenced.group(1))
        except Exception:
            pass
    raw = re.search(r"(\[.*\]|\{.*\})", content, re.DOTALL)
    if raw:
        try:
            return json.loads(raw.group(1))
        except Exception:
            return None
    return None


def _extract_products_from_interaction(interaction: Dict[str, Any]) -> List[str]:
    products = []
    for sample in interaction.get("samples_distributed") or []:
        if sample.get("product"):
            products.append(sample["product"])
    for material in interaction.get("materials_shared") or []:
        if material.get("name"):
            products.append(material["name"])
    topics = interaction.get("topics_discussed") or ""
    candidates = re.findall(r"\b[A-Z][A-Za-z0-9\-]+(?:\s+[A-Z][A-Za-z0-9\-]+)?\b", topics)
    products.extend(candidates[:4])
    seen = []
    for item in products:
        normalized = item.strip()
        if normalized and normalized not in seen:
            seen.append(normalized)
    return seen


async def fetch_hcp_context(session: AsyncSession, identifier: Dict[str, Any]) -> Dict[str, Any]:
    try:
        stmt = select(HCP)
        hcp_id = identifier.get("hcp_id") or identifier.get("id")
        if hcp_id:
            try:
                stmt = stmt.where(HCP.id == uuid.UUID(str(hcp_id)))
            except Exception:
                stmt = stmt.where(HCP.id == hcp_id)
        else:
            name = identifier.get("name") or identifier.get("hcp_name")
            specialty = identifier.get("specialty")
            city = identifier.get("city")
            hospital = identifier.get("hospital") or identifier.get("hospital_clinic")
            filters = []
            if name:
                filters.append(HCP.full_name.ilike(f"%{name}%"))
            if specialty:
                filters.append(HCP.specialty.ilike(f"%{specialty}%"))
            if city:
                filters.append(HCP.city.ilike(f"%{city}%"))
            if hospital:
                filters.append(HCP.hospital_clinic.ilike(f"%{hospital}%"))
            if filters:
                stmt = stmt.where(or_(*filters))

        result = await session.execute(stmt.limit(1))
        hcp = result.scalars().first()
        if not hcp:
            return {
                "hcp_found": False,
                "hcp_profile": None,
                "recent_interactions": [],
                "products_discussed": [],
                "pending_followups": [],
                "sentiment_summary": "No HCP context found.",
                "context_reference": "Safe fallback: HCP was not found in the database.",
            }

        interaction_stmt = (
            select(Interaction)
            .where(Interaction.hcp_id == hcp.id)
            .order_by(Interaction.date.desc(), Interaction.updated_at.desc())
            .limit(5)
        )
        interactions = (await session.execute(interaction_stmt)).scalars().all()
        interaction_dicts = [InteractionOut.model_validate(item).model_dump(mode="json") for item in interactions]

        product_counter = Counter()
        pending_followups = []
        sentiments = []
        for interaction in interaction_dicts:
            for product in _extract_products_from_interaction(interaction):
                product_counter[product] += 1
            if interaction.get("follow_up_actions"):
                pending_followups.append(interaction["follow_up_actions"])
            if interaction.get("ai_suggested_follow_ups"):
                for action in interaction["ai_suggested_follow_ups"]:
                    if action.get("action"):
                        pending_followups.append(action["action"])
            if interaction.get("sentiment"):
                sentiments.append(interaction["sentiment"])

        if sentiments:
            sentiment_summary = f"Recent sentiment trend: {', '.join(sentiments[:5])}."
        else:
            sentiment_summary = "No prior sentiment data available."

        recent_interactions = [
            {
                "id": interaction["id"],
                "date": interaction.get("date"),
                "interaction_type": interaction.get("interaction_type"),
                "sentiment": interaction.get("sentiment"),
                "topics_discussed": interaction.get("topics_discussed"),
                "follow_up_actions": interaction.get("follow_up_actions"),
            }
            for interaction in interaction_dicts
        ]

        return {
            "hcp_found": True,
            "hcp_profile": {
                "id": str(hcp.id),
                "name": hcp.full_name,
                "specialty": hcp.specialty,
                "city": hcp.city,
                "hospital": hcp.hospital_clinic,
            },
            "recent_interactions": recent_interactions,
            "products_discussed": [item for item, _ in product_counter.most_common(5)],
            "pending_followups": pending_followups[:5],
            "sentiment_summary": sentiment_summary,
            "context_reference": f"Derived from {len(interaction_dicts)} stored interaction(s).",
        }
    except Exception as exc:
        return {
            "hcp_found": False,
            "hcp_profile": None,
            "recent_interactions": [],
            "products_discussed": [],
            "pending_followups": [],
            "sentiment_summary": "Unable to fetch HCP context safely.",
            "context_reference": f"Fallback used due to error: {exc}",
        }


async def analyze_compliance_risk(summary_text: str) -> Dict[str, Any]:
    normalized = (summary_text or "").lower()
    keyword_flags = []
    for flag_type, keywords in RISK_KEYWORDS.items():
        matches = [keyword for keyword in keywords if keyword in normalized]
        if matches:
            keyword_flags.append(
                {
                    "type": flag_type,
                    "message": f"Detected possible {flag_type.lower()} language: {', '.join(matches[:2])}.",
                    "confidence": "rule-based",
                }
            )

    client = get_groq_client()
    prompt = f"""
Review this HCP interaction summary for compliance-sensitive content.
Check for:
- adverse event mentions
- product complaints
- off-label discussion
- recall-related issues
- suspicious or incomplete risk content

Return ONLY valid JSON:
{{
  "risk_detected": boolean,
  "severity": "Low" | "Medium" | "High",
  "flags": [{{"type": string, "message": string, "confidence": string}}],
  "recommended_escalation": string | null,
  "explanation": string
}}
If uncertain, be cautious and explain the uncertainty.
Summary: {summary_text}
"""
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "system", "content": prompt}],
            max_tokens=320,
            temperature=0.1,
        )
        parsed = parse_json_content(response.choices[0].message.content) or {}
    except Exception:
        parsed = {}

    llm_flags = parsed.get("flags") if isinstance(parsed.get("flags"), list) else []
    merged_flags = keyword_flags + llm_flags
    severity = parsed.get("severity") or ("High" if keyword_flags else "Low")
    risk_detected = bool(parsed.get("risk_detected") or merged_flags)
    return {
        "risk_detected": risk_detected,
        "severity": severity if severity in {"Low", "Medium", "High"} else "Low",
        "flags": merged_flags,
        "recommended_escalation": parsed.get("recommended_escalation")
        or ("Needs QA / Pharmacovigilance review" if risk_detected else "No escalation needed"),
        "explanation": parsed.get("explanation")
        or ("Keyword-based safety screening detected potential issues." if keyword_flags else "No material compliance signals were detected."),
    }


async def generate_follow_up_recommendations(
    interaction_data: Dict[str, Any],
    hcp_context: Dict[str, Any],
    compliance_review: Dict[str, Any],
) -> Dict[str, Any]:
    recommendations: List[Dict[str, Any]] = []
    sentiment = interaction_data.get("sentiment")
    outcomes = (interaction_data.get("outcomes") or "").lower()
    topics = interaction_data.get("topics_discussed") or ""
    products = _extract_products_from_interaction(interaction_data)

    if products:
        recommendations.append(
            {
                "action": f"Send {products[0]} efficacy brochure",
                "priority": "High" if sentiment == "Positive" else "Medium",
                "reason": "The interaction referenced product-specific discussion.",
                "timeline": "Within 2 days",
            }
        )
    if "follow" in outcomes or "trial" in outcomes or "interested" in outcomes:
        recommendations.append(
            {
                "action": "Schedule follow-up in 7 days",
                "priority": "High",
                "reason": "The HCP showed continued interest or requested next steps.",
                "timeline": "7 days",
            }
        )
    if compliance_review.get("risk_detected"):
        recommendations.append(
            {
                "action": "Escalate flagged content for compliance review",
                "priority": "High",
                "reason": compliance_review.get("recommended_escalation") or "Potential compliance-sensitive content was identified.",
                "timeline": "Immediately",
            }
        )

    client = get_groq_client()
    prompt = f"""
You are generating structured next-best-action recommendations for a pharma CRM workflow.
Current interaction: {interaction_data}
HCP context: {hcp_context}
Compliance review: {compliance_review}
Existing rule-based recommendations: {recommendations}

Return ONLY valid JSON:
{{
  "recommended_actions": [
    {{
      "action": string,
      "priority": "High" | "Medium" | "Low",
      "reason": string,
      "timeline": string | null
    }}
  ]
}}
Keep it deterministic, actionable, and concise. Avoid duplicates.
"""
    try:
        response = client.chat.completions.create(
            model=GROQ_FOLLOWUP_MODEL,
            messages=[{"role": "system", "content": prompt}],
            max_tokens=360,
            temperature=0.1,
        )
        parsed = parse_json_content(response.choices[0].message.content) or {}
        llm_actions = parsed.get("recommended_actions") if isinstance(parsed.get("recommended_actions"), list) else []
    except Exception:
        llm_actions = []

    merged = []
    for item in recommendations + llm_actions:
        action = item.get("action") if isinstance(item, dict) else None
        if not action:
            continue
        if any(existing["action"] == action for existing in merged):
            continue
        merged.append(
            {
                "action": action,
                "priority": item.get("priority", "Medium"),
                "reason": item.get("reason", "Recommended based on interaction context."),
                "timeline": item.get("timeline"),
            }
        )

    if not merged:
        merged.append(
            {
                "action": "No action needed",
                "priority": "Low",
                "reason": "The interaction did not indicate a clear next step.",
                "timeline": None,
            }
        )

    return {"recommended_actions": merged}


def build_interaction_summary(interaction_data: Dict[str, Any]) -> str:
    parts = [
        interaction_data.get("topics_discussed"),
        interaction_data.get("outcomes"),
        interaction_data.get("follow_up_actions"),
    ]
    for sample in interaction_data.get("samples_distributed") or []:
        if sample.get("product"):
            parts.append(f"Sample distributed: {sample['product']}")
    for material in interaction_data.get("materials_shared") or []:
        if material.get("name"):
            parts.append(f"Material shared: {material['name']}")
    return ". ".join(part for part in parts if part)
