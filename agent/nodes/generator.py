import os
from core.llm import generate_tailored_docs, TailoredDocuments
from utils.pdf_utils import generate_pdf

async def generator_node(state: dict) -> dict:
    """
    LangGraph Node: Document Generator
    Executes the LLM workflow and template assembly for both Resume and Cover Letter.
    """
    job_description = state.get("job_description", "")
    candidate_profile = state.get("candidate_profile", {})
    
    print("\n[Node: Generator] Instantiating LLM for tailored documents...")
    tailored_docs = generate_tailored_docs(candidate_profile, job_description)
    
    output_dir = os.path.join(os.getcwd(), "output")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    # --- Generate Resume PDF ---
    resume_md = f"# {candidate_profile.get('first_name', '')} {candidate_profile.get('last_name', '')}\n"
    resume_md += f"Email: {candidate_profile.get('email', '')} | Phone: {candidate_profile.get('phone', '')} | [LinkedIn]({candidate_profile.get('linkedin_url', '')})\n\n"
    resume_md += f"## Professional Summary\n{tailored_docs.resume_summary}\n\n"
    resume_md += "## Highlighted Experiences\n"
    for proj in tailored_docs.highlighted_projects:
        resume_md += f"- {proj}\n"
    resume_md += f"\n## Core Technical Skills\n{candidate_profile.get('base_skills', '')}\n"
    
    resume_path = os.path.join(output_dir, "resume.pdf")
    await generate_pdf(resume_md, resume_path)
    
    # --- Generate Cover Letter PDF ---
    cl_md = f"# {candidate_profile.get('first_name', '')} {candidate_profile.get('last_name', '')}\n"
    cl_md += f"Email: {candidate_profile.get('email', '')} | Phone: {candidate_profile.get('phone', '')}\n\n"
    cl_md += f"## Cover Letter\n\n{tailored_docs.cover_letter_body}\n"
    
    cl_path = os.path.join(output_dir, "cover_letter.pdf")
    await generate_pdf(cl_md, cl_path)
    
    # Return updated state elements
    return {
        "generated_resume_path": resume_path,
        "generated_cover_letter_path": cl_path 
    }
