import asyncio
from agent.graph import build_graph
from db.setup import AsyncSessionLocal
from db.crud import get_candidate_by_email
from core.browser import browser_instance

async def test_orchestrator():
    print("Initializing Phase 5 Testing Workflow (StateGraph Orchestrator & HITL)...")
    
    graph = build_graph()
    
    async with AsyncSessionLocal() as session:
        candidate = await get_candidate_by_email(session, "tiwaridevesh745@gmail.com")
        if not candidate:
             print("Error: Candidate not found. Did you run seed.py?")
             return
             
        candidate_dict = {
            "first_name": candidate.first_name,
            "last_name": candidate.last_name,
            "email": candidate.email,
            "phone": candidate.phone,
            "linkedin_url": candidate.linkedin_url,
            "github_url": candidate.github_url,
            "portfolio_url": candidate.portfolio_url,
            "summary": candidate.summary,
            "base_skills": candidate.base_skills,
            "education": candidate.education,
            "work_history": candidate.work_history,
            "custom_answers": {a.question_key: a.answer_value for a in candidate.custom_answers}
        }
    
    # Dynamic URL Input
    user_url = input("\n🔗 Enter the Job Application URL: ").strip()
    if not user_url.startswith("http"):
        print("Invalid URL. Please include http/https.")
        return

    # True initialization with real-world target
    initial_state = {
        "current_job_url": user_url,
        "candidate_profile": candidate_dict,
        "application_status": "started",
        "form_fields_remaining": [],
        "filled_form_data": {},
        "field_metadata": {},
        "generated_resume_path": None,
        "generated_cover_letter_path": None
    }
    
    print("\n[main] Executing Stateful Graph...")
    
    try:
        final_state = await graph.ainvoke(initial_state)
        
        print("\n" + "="*50)
        print("          FINAL PIPELINE STATE PAYLOAD")
        print("="*50)
        if "filled_form_data" in final_state:
            for k,v in final_state["filled_form_data"].items():
                print(f"{k.ljust(25)} -> {v}")
        print("\n\n############################################################")
        print(" ### ACTION REQUIRED: Solve the CAPTCHA in the browser! ###")
        print(" ### Then click the 'Submit' button manually.           ###")
        print("############################################################")
        
        # Keep process alive so browser doesn't close
        input("\n[STAY-ALIVE] Press Enter to exit when you are done with the application...")
        
    except Exception as e:
        print(f"Execution Failed: {e}")
    finally:
        # Only shutdown if explicitly finished
        print("[Browser] Shutting down...")
        await browser_instance.close()

if __name__ == "__main__":
    asyncio.run(test_orchestrator())
