import uuid
from sqlalchemy import Column, String, DateTime
from sqlalchemy.sql import func
from database import Base, GUID

class User(Base):
    __tablename__ = "users"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4, unique=True, nullable=False)
    name = Column(String(255))
    email = Column(String(255), unique=True)
    role = Column(String(50))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
