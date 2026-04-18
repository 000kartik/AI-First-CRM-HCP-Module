from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List, Optional
from database import get_db
from models.interaction import Interaction
from schemas.interaction import InteractionOut, InteractionCreate, InteractionUpdate
from services.interaction_insights import (
    analyze_compliance_risk,
    build_interaction_summary,
    fetch_hcp_context,
    generate_follow_up_recommendations,
)
import uuid
from datetime import date

router = APIRouter(prefix="/api/interactions", tags=["Interactions"])


async def enrich_interaction(db: AsyncSession, interaction: Interaction):
    interaction_payload = InteractionOut.model_validate(interaction).model_dump(mode="json")
    hcp_context = await fetch_hcp_context(db, {"hcp_id": str(interaction.hcp_id)})
    compliance_review = await analyze_compliance_risk(build_interaction_summary(interaction_payload))
    recommendations = await generate_follow_up_recommendations(
        interaction_payload,
        hcp_context,
        compliance_review,
    )
    return {
        "hcp_context": hcp_context,
        "compliance_review": compliance_review,
        "recommended_actions": recommendations.get("recommended_actions", []),
    }

@router.get("/", response_model=List[InteractionOut])
async def list_interactions(
    hcp_id: Optional[uuid.UUID] = Query(None),
    date_: Optional[date] = Query(None, alias="date"),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Interaction)
    if hcp_id:
        stmt = stmt.where(Interaction.hcp_id == hcp_id)
    if date_:
        stmt = stmt.where(Interaction.date == date_)
    result = await db.execute(stmt)
    return result.scalars().all()

@router.get("/{id}", response_model=InteractionOut)
async def get_interaction(id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    interaction = await db.get(Interaction, id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction

@router.post("/", response_model=InteractionOut)
async def create_interaction(interaction: InteractionCreate, db: AsyncSession = Depends(get_db)):
    new_interaction = Interaction(**interaction.model_dump())
    db.add(new_interaction)
    await db.commit()
    await db.refresh(new_interaction)
    enrichment = await enrich_interaction(db, new_interaction)
    new_interaction.hcp_context_snapshot = enrichment.get("hcp_context", {})
    new_interaction.compliance_review = enrichment.get("compliance_review", {})
    if enrichment.get("recommended_actions"):
        new_interaction.ai_suggested_follow_ups = enrichment.get("recommended_actions")
    await db.commit()
    await db.refresh(new_interaction)
    return new_interaction

@router.put("/{id}", response_model=InteractionOut)
async def update_interaction(id: uuid.UUID, update: InteractionUpdate, db: AsyncSession = Depends(get_db)):
    interaction = await db.get(Interaction, id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    for k, v in update.model_dump(exclude_unset=True).items():
        setattr(interaction, k, v)
    await db.commit()
    await db.refresh(interaction)
    enrichment = await enrich_interaction(db, interaction)
    interaction.hcp_context_snapshot = enrichment.get("hcp_context", {})
    interaction.compliance_review = enrichment.get("compliance_review", {})
    if enrichment.get("recommended_actions"):
        interaction.ai_suggested_follow_ups = enrichment.get("recommended_actions")
    await db.commit()
    await db.refresh(interaction)
    return interaction

@router.delete("/{id}")
async def delete_interaction(id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    interaction = await db.get(Interaction, id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    # Soft delete: set outcomes to indicate deletion (or add a deleted flag if needed)
    interaction.outcomes = (interaction.outcomes or "") + " [DELETED]"
    await db.commit()
    return {"success": True, "message": "Interaction soft deleted."}
