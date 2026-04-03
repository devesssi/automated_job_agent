from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from .models import Candidate, CustomAnswer

async def get_candidate_by_email(session: AsyncSession, email: str) -> Candidate | None:
    stmt = select(Candidate).options(selectinload(Candidate.custom_answers)).where(Candidate.email == email)
    result = await session.execute(stmt)
    return result.scalars().first()

async def create_candidate(session: AsyncSession, candidate_data: dict) -> Candidate:
    candidate = Candidate(**candidate_data)
    session.add(candidate)
    await session.flush()
    return candidate

async def add_custom_answer(session: AsyncSession, candidate_id: int, question_key: str, answer_value: str) -> CustomAnswer:
    answer = CustomAnswer(
        candidate_id=candidate_id, 
        question_key=question_key, 
        answer_value=answer_value
    )
    session.add(answer)
    await session.flush()
    return answer
