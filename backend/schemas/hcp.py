from pydantic import BaseModel, EmailStr, Field
from typing import Optional
import uuid
from datetime import datetime

class HCPBase(BaseModel):
    full_name: str
    specialty: Optional[str] = None
    hospital_clinic: Optional[str] = None
    city: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None

class HCPCreate(HCPBase):
    full_name: str

class HCPOut(HCPBase):
    id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True
