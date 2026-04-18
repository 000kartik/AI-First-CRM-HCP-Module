from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List, Optional
from database import get_db
from models.hcp import HCP
from schemas.hcp import HCPOut, HCPCreate
from services.interaction_insights import fetch_hcp_context
import uuid

router = APIRouter(prefix="/api/hcps", tags=["HCPs"])

@router.get("/", response_model=List[HCPOut])
async def list_hcps(q: Optional[str] = Query(None), db: AsyncSession = Depends(get_db)):
    stmt = select(HCP)
    if q:
        stmt = stmt.where(
            (HCP.full_name.ilike(f"%{q}%")) |
            (HCP.specialty.ilike(f"%{q}%")) |
            (HCP.city.ilike(f"%{q}%")) |
            (HCP.hospital_clinic.ilike(f"%{q}%"))
        )
    result = await db.execute(stmt)
    return result.scalars().all()

@router.get("/context/{id}")
async def get_hcp_context(id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    context = await fetch_hcp_context(db, {"hcp_id": str(id)})
    if not context.get("hcp_found"):
        raise HTTPException(status_code=404, detail="HCP context not found")
    return context

@router.get("/{id}", response_model=HCPOut)
async def get_hcp(id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    hcp = await db.get(HCP, id)
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp

@router.post("/", response_model=HCPOut)
async def create_hcp(hcp: HCPCreate, db: AsyncSession = Depends(get_db)):
    new_hcp = HCP(**hcp.model_dump())
    db.add(new_hcp)
    await db.commit()
    await db.refresh(new_hcp)
    return new_hcp
