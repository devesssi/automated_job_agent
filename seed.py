import asyncio
from db.setup import init_db, seed_database

CANDIDATE_PROFILE = {
    "first_name": "Devesh",
    "last_name": "Tiwari",
    "email": "tiwaridevesh745@gmail.com",
    "phone": "+918169587125",
    "linkedin_url": "https://www.linkedin.com/in/deveshtiwari12",
    "github_url": "https://github.com/devesssi",
    "portfolio_url": "https://deveshtiwari.me",
    "summary": "AI/ML Software Engineer specializing in Reinforcement Learning, autonomous agents, and deep technical engineering. Monad Web3 Hackathon 2nd Prize Winner.",
    "education": [
        {"degree": "engineer", "school": "mumbai", "discipline": "Computer Science" ,"start_year": "2020", "end_year": "2024"}
    ],
    "work_history": [
        {
            "title": "Project Lead & ML Engineer",      
            "company": "Personal/Hackathon Projects", 
            "start_date": "2023-01", 
            "end_date": "Present", 
            "description": "Architected a self-healing DevOps sandbox using Reinforcement Learning, engineered a 'mini-claude' custom memory layer, and built a Meta PyTorch OpenEnv Hackathon submission. Achieved 2nd Prize ($500) at the Monad Web3 hackathon."
        }
    ],
    "base_skills": "Python, Machine Learning, Reinforcement Learning, LangChain, Playwright, PyTorch, OpenEnv, Web3"
}

CUSTOM_ANSWERS = {
    "visa_sponsorship": "No, I am fully authorized to work.",
    "clearance": "No active clearance.",
    "salary_expectations": "$150,000",
    "notice_period": "2 weeks",
    "gender": "Male",
    "race": "Asian",
    "country": "India",
    "residence": "India",
    "veteran_status": "i am not a protected veteran",
    "disability_status": "No, I do not have a disability"
}

async def run_seed():
    print("Initializing Database...")
    await init_db()
    
    print(f"Seeding Candidate Profile with Real Data: {CANDIDATE_PROFILE['first_name']} {CANDIDATE_PROFILE['last_name']}...")
    await seed_database(CANDIDATE_PROFILE, CUSTOM_ANSWERS)
    print("Seeding Complete!")

if __name__ == "__main__":
    asyncio.run(run_seed())
