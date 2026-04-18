from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, select, func, text
from routes.hcp_routes import router as hcp_router
from routes.interaction_routes import router as interaction_router
from routes.agent_routes import router as agent_router
from database import AsyncSessionLocal, Base, engine
from models.hcp import HCP
from models.interaction import Interaction
from models.user import User
import uuid


def ensure_interaction_metadata_columns(sync_conn):
    inspector = inspect(sync_conn)
    columns = {column["name"] for column in inspector.get_columns("interactions")}
    statements = []

    if "hcp_context_snapshot" not in columns:
        statements.append("ALTER TABLE interactions ADD COLUMN hcp_context_snapshot JSON")
    if "compliance_review" not in columns:
        statements.append("ALTER TABLE interactions ADD COLUMN compliance_review JSON")

    for statement in statements:
        sync_conn.execute(text(statement))

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(ensure_interaction_metadata_columns)

    async with AsyncSessionLocal() as session:
        hcp_count = await session.scalar(select(func.count()).select_from(HCP))
        if not hcp_count:
            session.add_all(
                [
                    HCP(
                        id=uuid.uuid4(),
                        full_name="Dr. Alice Smith",
                        specialty="Cardiology",
                        hospital_clinic="City Hospital",
                        city="New York",
                        email="alice.smith@hospital.com",
                        phone="555-1234",
                    ),
                    HCP(
                        id=uuid.uuid4(),
                        full_name="Dr. Bob Lee",
                        specialty="Oncology",
                        hospital_clinic="Metro Clinic",
                        city="Boston",
                        email="bob.lee@clinic.com",
                        phone="555-5678",
                    ),
                    HCP(
                        id=uuid.uuid4(),
                        full_name="Dr. Carol White",
                        specialty="Pediatrics",
                        hospital_clinic="Children's Health",
                        city="Chicago",
                        email="carol.white@childhealth.com",
                        phone="555-8765",
                    ),
                ]
            )
            await session.commit()
    yield

app = FastAPI(title="AI-First CRM HCP Log Interaction Module", lifespan=lifespan)

# Enable CORS for frontend
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(hcp_router)
app.include_router(interaction_router)
app.include_router(agent_router)

@app.get("/")
def root():
    return {"success": True, "message": "AI-First CRM HCP Log Interaction Module API running."}
