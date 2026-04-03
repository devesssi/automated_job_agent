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
    from db.crud import create_candidate, add_custom_answer
    from sqlalchemy import delete
    from .models import Candidate
    
    async with AsyncSessionLocal() as session:
        async with session.begin():
            # OVERWRITE STRATEGY: Delete existing candidate to ensure fresh data
            email = profile_data.get("email")
            stmt = delete(Candidate).where(Candidate.email == email)
            await session.execute(stmt)
            
            # Create fresh candidate
            candidate = await create_candidate(session, profile_data)
            
            for key, value in custom_answers_data.items():
                await add_custom_answer(session, candidate.id, key, value)
            
            print(f"Candidate {candidate.email} re-seeded successfully with latest seed.py edits.")

if __name__ == "__main__":
    asyncio.run(init_db())
    print("Database initialised.")
