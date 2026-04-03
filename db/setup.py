import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from .models import Base
from core.config import settings

engine = create_async_engine(settings.db_url, echo=False)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def seed_database(profile_data: dict, custom_answers_data: dict):
    from db.crud import get_candidate_by_email, create_candidate, add_custom_answer
    async with AsyncSessionLocal() as session:
        async with session.begin():
            # Attempt to create candidate
            candidate = await get_candidate_by_email(session, profile_data.get("email"))
            if not candidate:
                candidate = await create_candidate(session, profile_data)
                
                for key, value in custom_answers_data.items():
                    await add_custom_answer(session, candidate.id, key, value)
                print(f"Candidate {candidate.email} created and seeded successfully.")
            else:
                print(f"Candidate {candidate.email} already exists.")

if __name__ == "__main__":
    asyncio.run(init_db())
    print("Database initialised.")
