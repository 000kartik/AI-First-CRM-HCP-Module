import uuid
from datetime import date, time
import asyncio
from backend.database import AsyncSessionLocal
from backend.models.hcp import HCP
from backend.models.interaction import Interaction, InteractionTypeEnum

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
