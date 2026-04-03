from typing import TypedDict, List, Optional

class AgentState(TypedDict):
    current_job_url: str
    job_description: Optional[str]
    candidate_profile: Optional[dict]
    generated_resume_path: Optional[str]
    generated_cover_letter_path: Optional[str]
    ats_platform_detected: Optional[str]
    application_status: str # "started", "filling", "hitl_required", "submitted", "backlog"
    form_fields_remaining: List[dict]
    filled_form_data: dict
    field_metadata: dict # Persistent store for labels
