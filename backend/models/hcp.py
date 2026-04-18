import uuid
from sqlalchemy import Column, String, DateTime
from sqlalchemy.sql import func
from database import Base, GUID

class HCP(Base):
    __tablename__ = "hcps"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4, unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    specialty = Column(String(100))
    hospital_clinic = Column(String(255))
    city = Column(String(100))
    email = Column(String(255), unique=True)
    phone = Column(String(30))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
