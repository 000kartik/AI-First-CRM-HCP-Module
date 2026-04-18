# AI-First CRM — HCP Log Interaction Module

## Project Overview
A modern, AI-powered CRM module for pharmaceutical field sales reps to log and analyze interactions with Healthcare Professionals (HCPs). Features dual-mode logging (structured form + AI chat), intelligent entity extraction, sentiment analysis, and actionable follow-up suggestions.

### Architecture Diagram
```
flowchart TD
  subgraph Frontend (React + Vite)
    UI[LogInteractionScreen]
    Store[Redux Toolkit Store]
    API[api.js / agentApi.js]
  end
  subgraph Backend (FastAPI)
    APIEndpoints[REST API Endpoints]
    Agent[LangGraph Agent]
    DB[PostgreSQL 15+]
    Alembic[Alembic Migrations]
    LLM[Groq API (gemma2-9b-it, llama-3-70b)]
  end
  UI -->|Axios| API
  API -->|HTTP| APIEndpoints
  APIEndpoints -->|async| Agent
  Agent -->|asyncpg| DB
  Agent -->|HTTP| LLM
  Alembic --> DB
```

## Prerequisites
- Node.js 18+
- Python 3.11+
- PostgreSQL 15+

## Setup Instructions
### 1. Clone the repository
```
git clone <repo-url>
cd AI-First CRM HCP Module
```

### 2. PostgreSQL Setup
```
# Create database and user
psql -U postgres
CREATE DATABASE crm_db;
CREATE USER "user" WITH PASSWORD 'password';
GRANT ALL PRIVILEGES ON DATABASE crm_db TO "user";
```

### 3. Backend Setup
```
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env  # or edit .env with your values
alembic upgrade head
uvicorn main:app --reload
```

### 4. Frontend Setup
```
cd frontend
npm install
cp .env.example .env  # or edit .env with your values
npm run dev
```

## Environment Variables
| File         | Key              | Description                                 |
|--------------|------------------|---------------------------------------------|
| backend/.env | DATABASE_URL     | PostgreSQL connection string                |
| backend/.env | GROQ_API_KEY     | Groq API key for LLM access                 |
| backend/.env | SECRET_KEY       | FastAPI secret key                          |
| backend/.env | ENVIRONMENT      | development/production                      |
| frontend/.env| VITE_API_BASE_URL| Backend API base URL (e.g. http://localhost:8000) |

## API Endpoints Reference
| Method | Path                   | Description                                 |
|--------|------------------------|---------------------------------------------|
| GET    | /api/hcps              | List all HCPs (search: ?q=)                 |
| GET    | /api/hcps/{id}         | Get single HCP                              |
| POST   | /api/hcps              | Create HCP                                  |
| GET    | /api/interactions      | List interactions (filter: hcp_id, date)    |
| GET    | /api/interactions/{id} | Get single interaction                      |
| POST   | /api/interactions      | Create interaction (form-based)             |
| PUT    | /api/interactions/{id} | Update/edit interaction                     |
| DELETE | /api/interactions/{id} | Soft delete interaction                     |
| POST   | /api/agent/chat        | Main AI agent endpoint (chat-based logging) |

## LangGraph Agent Architecture
```
flowchart TD
  Start --> Router
  Router -->|log| LogNode --> SentimentNode --> FollowupNode --> Responder --> End
  Router -->|edit| EditNode --> Responder --> End
  Router -->|search| SearchNode --> Responder --> End
  Router -->|followup| FollowupNode --> Responder --> End
  Router -->|sentiment| SentimentNode --> Responder --> End
  Router -->|unknown| Responder --> End
```

## The 5 Tools (Input/Output Examples)
| Tool Name              | Input Example | Output Example |
|------------------------|---------------|---------------|
| log_interaction_tool   | { text: "Met Dr. Smith..." } | { success: true, interaction_id: "...", data: {...} } |
| edit_interaction_tool  | { interaction_id: "...", update: "Change sentiment to positive" } | { success: true, data: {...} } |
| search_hcp_tool        | { q: "Smith" } | { success: true, data: [{...}] } |
| suggest_follow_up_tool | { interaction_id: "..." } | { success: true, data: [{action, timeline, priority}] } |
| analyze_sentiment_tool | { topics_discussed: "...", outcomes: "..." } | { success: true, sentiment: "Positive", justification: "..." } |

## Dual-Mode Interaction (Form + Chat)
- **AI Chat**: User types a natural message, agent extracts data, pre-fills the form, and suggests follow-ups.
- **Structured Form**: User can review/edit all fields, add materials/samples, and submit.
- **Both modes are always visible and synchronized.**

## Folder Structure
```
backend/
  main.py
  config.py
  database.py
  models/
  schemas/
  routes/
  agent/
  alembic/
frontend/
  src/
    main.jsx
    App.jsx
    store/
    services/
    components/
    styles/
```

---

## Optional: Docker Compose for PostgreSQL
```
version: '3.8'
services:
  db:
    image: postgres:15
    restart: always
    environment:
      POSTGRES_DB: crm_db
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
volumes:
  pgdata:
```

## Seed Script: backend/seed.py
```python
import uuid
from datetime import datetime, date, time
from backend.database import AsyncSessionLocal
from backend.models.hcp import HCP
from backend.models.interaction import Interaction, InteractionTypeEnum
import asyncio

async def seed():
    async with AsyncSessionLocal() as session:
        hcps = [
            HCP(id=uuid.uuid4(), full_name="Dr. Alice Smith", specialty="Cardiology", hospital_clinic="City Hospital", city="New York", email="alice.smith@hospital.com", phone="555-1234"),
            HCP(id=uuid.uuid4(), full_name="Dr. Bob Lee", specialty="Oncology", hospital_clinic="Metro Clinic", city="Boston", email="bob.lee@clinic.com", phone="555-5678"),
            HCP(id=uuid.uuid4(), full_name="Dr. Carol White", specialty="Pediatrics", hospital_clinic="Children's Health", city="Chicago", email="carol.white@childhealth.com", phone="555-8765"),
            HCP(id=uuid.uuid4(), full_name="Dr. David Kim", specialty="Neurology", hospital_clinic="Neuro Center", city="San Francisco", email="david.kim@neuro.com", phone="555-4321"),
            HCP(id=uuid.uuid4(), full_name="Dr. Eva Green", specialty="Dermatology", hospital_clinic="Skin Clinic", city="Seattle", email="eva.green@skinclinic.com", phone="555-2468"),
        ]
        session.add_all(hcps)
        await session.commit()
        interactions = [
            Interaction(id=uuid.uuid4(), hcp_id=hcps[0].id, interaction_type=InteractionTypeEnum.Meeting, date=date.today(), time=time(10,0), attendees=["Rep A"], topics_discussed="Discussed new product.", materials_shared=[], samples_distributed=[], sentiment="Positive", outcomes="Agreed to trial.", follow_up_actions="Send more info.", created_by="Rep A"),
            Interaction(id=uuid.uuid4(), hcp_id=hcps[1].id, interaction_type=InteractionTypeEnum.Call, date=date.today(), time=time(14,30), attendees=["Rep B"], topics_discussed="Follow-up call.", materials_shared=[], samples_distributed=[], sentiment="Neutral", outcomes="Requested samples.", follow_up_actions="Deliver samples.", created_by="Rep B"),
            Interaction(id=uuid.uuid4(), hcp_id=hcps[2].id, interaction_type=InteractionTypeEnum.Email, date=date.today(), time=time(9,15), attendees=["Rep C"], topics_discussed="Sent product brochure.", materials_shared=[], samples_distributed=[], sentiment="Positive", outcomes="Interested in meeting.", follow_up_actions="Schedule meeting.", created_by="Rep C"),
        ]
        session.add_all(interactions)
        await session.commit()

if __name__ == "__main__":
    asyncio.run(seed())
```
