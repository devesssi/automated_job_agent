from pydantic import BaseModel, Field
from typing import List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from core.config import settings
import os

class TailoredDocuments(BaseModel):
    cover_letter_body: str = Field(description="A professional, 3-paragraph cover letter.")
    resume_summary: str = Field(description="A 2-3 sentence professional summary tailored to the JD.")
    highlighted_projects: List[str] = Field(description="The top 3 projects/experiences from the candidate database that best match the JD.")

class InferredField(BaseModel):
    field_id: str = Field(description="The original field id string from the unresolved fields map.")
    inferred_value: str = Field(description="The inferred string value, or 'REQUIRES_HITL'.")

class FormFieldInference(BaseModel):
    fields: List[InferredField]

def batch_infer_form_fields(candidate_profile: dict, unresolved_fields: list) -> dict:
    llm = get_llm()
    if not llm:
        print("WARNING: Mocking Batched LLM Fallback mapping.")
        mock_map = {}
        for f in unresolved_fields:
            lbl = str(f.get("label", "")).lower()
            if "captcha" in lbl or "sensitive" in lbl:
                mock_map[f["id"]] = "REQUIRES_HITL"
            else:
                mock_map[f["id"]] = "[MOCKED_INFERRED_ANSWER]"
        return mock_map
        
    system_instruction = (
        "You are an expert ATS form filler. Match the candidate profile data to the unresolved form fields. "
        "Each field may contain 'options' (valid choices) and 'section' (contextual heading). "
        "1. CRITICAL: If 'options' are provided (e.g., ['+91', '+1']), you MUST pick the string from that list that matches the candidate. "
        "   - Example: If candidate is from India and options are codes, return '+91'. "
        "2. SECTIONAL CONTEXT: Use 'section' to distinguish between similar fields (e.g., candidate's 'City' vs Emergency Contact's 'City'). "
        "3. NOISE FILTERING: Map Chatbots, Cookie Banners, Search boxes to 'IGNORE_SYSTEM_NOISE'. "
        "4. ALREADY FILLED: If a field already has the correct value in 'current_value', map it to 'SKIP_ALREADY_FILLED'. "
        "5. SENSITIVE: SSN or CAPTCHA = 'REQUIRES_HITL'."
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_instruction),
        ("human", "Candidate Profile:\n{candidate_profile}\n\nUnresolved Fields:\n{unresolved_fields}\n\nGenerate inferences.")
    ])
    
    structured_llm = llm.with_structured_output(FormFieldInference, method="function_calling")
    chain = prompt | structured_llm
    
    result = chain.invoke({
        "candidate_profile": str(candidate_profile),
        "unresolved_fields": str(unresolved_fields)
    })
    
    return {item.field_id: item.inferred_value for item in result.fields}

def get_llm():
    api_key = settings.openai_api_key or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("WARNING: No OpenAI API Key found in settings/env. Mocking LLM response for local testing.")
        return None
    # Swappable to any local or hosted model!
    return ChatOpenAI(model="gpt-3.5-turbo", temperature=0, openai_api_key=api_key)

def get_tailoring_prompt():
    system_instruction = (
        "You are an expert career strategist. Your job is to match the candidate's actual experience to the job description. "
        "YOU MUST NOT HALLUCINATE. Do not invent skills, years of experience, or job titles that do not exist in the candidate_profile. "
        "MANDATORY: You must always include the candidate's 'base_skills' in the 'Core Technical Skills' section. Do not summarize them; list the specific technologies (e.g., PyTorch, LangChain)."
        "If the JD requires a skill the candidate lacks, do not mention it; instead, heavily emphasize the highly technical, adjacent projects they have actually built."
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_instruction),
        ("human", "Candidate Profile:\n{candidate_profile}\n\nJob Description:\n{job_description}\n\nGenerate the tailored documents.")
    ])
    return prompt

def generate_tailored_docs(candidate_profile: dict, job_description: str) -> TailoredDocuments:
    llm = get_llm()
    if not llm:
        # Return a mocked deterministic pydantic object so our pipeline can still be tested without API keys
        return TailoredDocuments(
            cover_letter_body="Dear Hiring Manager,\n\nI am thrilled to apply for the AI Engineer position. With robust experience building autonomous LangGraph agents and deploying backend infrastructure, I see strong alignment with the needs described in your JD.\n\nMy background in crafting efficient, context-aware LLM pipelines directly translates to your goal of automating workflow tasks. I thrive in building systems that handle deterministic data extraction and stateful orchestration.\n\nI am eager to contribute my skills to your engineering team. Thank you for considering my application.\n\nSincerely,\nAlex Sterling",
            resume_summary="AI/ML Engineer with deep expertise in Python, LangChain, and stateful agent orchestrations via LangGraph. Proven track record of shipping scalable intelligent infrastructures.",
            highlighted_projects=[
                "Architected async LangGraph orchestrations and custom scraping LLM pipelines.",
                "Developed backend APIs using FastAPI and PostgreSQL handling 5k+ rps."
            ]
        )
        
    structured_llm = llm.with_structured_output(TailoredDocuments, method="function_calling")
    chain = get_tailoring_prompt() | structured_llm
    
    return chain.invoke({
        "candidate_profile": str(candidate_profile),
        "job_description": job_description
    })
