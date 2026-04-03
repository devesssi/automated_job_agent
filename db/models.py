from sqlalchemy import Column, Integer, String, Text, ForeignKey, JSON
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String)
    linkedin_url = Column(String)
    github_url = Column(String)
    portfolio_url = Column(String)
    summary = Column(Text)
    
    # Store complex data as JSON
    education = Column(JSON, default=list)
    work_history = Column(JSON, default=list)
    base_skills = Column(Text)

    custom_answers = relationship("CustomAnswer", back_populates="candidate", cascade="all, delete-orphan")

class CustomAnswer(Base):
    __tablename__ = "custom_answers"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    question_key = Column(String, nullable=False)
    answer_value = Column(String, nullable=False)

    candidate = relationship("Candidate", back_populates="custom_answers")
