import re
from typing import List, Dict, Any
from core.llm import batch_infer_form_fields

def normalize_key(key: str) -> str:
    """Lowercases and removes non-alphanumeric characters for key normalization."""
    if not key: 
        return ""
    return re.sub(r'[^a-z0-9]', '', str(key).lower())

def fuzzy_match_key(normalized_field_key: str, profile_keys: List[str]) -> str | None:
    """Implement basic fuzzy matching against known static keys and profile keys."""
    if "first" in normalized_field_key and "name" in normalized_field_key:
        return "first_name"
    if "last" in normalized_field_key and "name" in normalized_field_key:
        return "last_name"
    if "mail" in normalized_field_key:
        return "email"
    if "phone" in normalized_field_key:
        return "phone"
    if "linkedin" in normalized_field_key:
        return "linkedin_url"
    if "website" in normalized_field_key or "portfolio" in normalized_field_key:
        return "portfolio_url"
    
    for k in profile_keys:
        if normalize_key(k) == normalized_field_key:
            return k
    return None

async def form_filler_node(state: dict) -> dict:
    form_fields = state.get("form_fields_remaining", [])
    candidate_profile = state.get("candidate_profile", {})
    custom_answers = candidate_profile.get("custom_answers", {})
    
    profile_keys = list(candidate_profile.keys())
    
    filled_fields = {}
    unresolved_fields = []
    field_metadata = state.get("field_metadata", {})
    
    print(f"\n[Node: Form Filler] Starting Step 1 & 2 Map extraction for {len(form_fields)} fields...")
    for field in form_fields:
        f_id = field.get("id", "")
        f_label = field.get("label", "")
        
        # Save FULL field metadata for the submit_node's multi-strategy locator
        field_metadata[f_id] = {
            "label": f_label,
            "name": field.get("name", ""),
            "html_id": field.get("html_id", ""),
            "placeholder": field.get("placeholder", ""),
            "aria_label": field.get("aria_label", ""),
            "tag_name": field.get("tag_name", ""),
            "options": field.get("options", []),
            "type": field.get("type", ""),
        }
        
        # Combined normalization heuristic to detect semantics
        norm_key = normalize_key(f_label) + normalize_key(f_id)
        
        # Step 1: Base profile Exact/Fuzzy
        matched_base_key = fuzzy_match_key(norm_key, profile_keys)
        if matched_base_key and matched_base_key in candidate_profile and not isinstance(candidate_profile[matched_base_key], (list, dict)):
            filled_fields[f_id] = str(candidate_profile[matched_base_key])
            continue
            
        # Step 2: Custom Answers Cache
        custom_keys = list(custom_answers.keys())
        matched_custom = fuzzy_match_key(norm_key, custom_keys)
        if matched_custom and matched_custom in custom_answers:
            filled_fields[f_id] = custom_answers[matched_custom]
            continue
            
        unresolved_fields.append(field)
    
    # Step 3: Batched LLM Fallback
    application_status = state.get("application_status", "started")
    
    if unresolved_fields:
        print(f"[Node: Form Filler] {len(unresolved_fields)} unresolved fields. Calling Step 3 LLM fallback batch...")
        inferred_dict = batch_infer_form_fields(candidate_profile, unresolved_fields)
        
        for f_id, f_val in inferred_dict.items():
            filled_fields[f_id] = f_val
            if f_val == "REQUIRES_HITL":
                print(f"[Node: Form Filler] ! Field '{f_id}' requires HITL intervention !")
                application_status = "hitl_required"
    else:
         print("[Node: Form Filler] All fields mapped successfully via Step 1 & 2 Deterministic mapping.")
        
    return {
        "form_fields_remaining": [], 
        "filled_form_data": filled_fields, 
        "application_status": application_status,
        "field_metadata": field_metadata
    }
