import asyncio
import aioconsole

async def hitl_node(state: dict) -> dict:
    """Asynchronous Human-in-The-Loop (HITL) Node."""
    print("\n" + "!"*40)
    print("--- HUMAN-IN-THE-LOOP REQUIRED ---")
    
    filled_fields = state.get("filled_form_data", {})
    field_metadata = state.get("field_metadata", {})
    
    # Identify which field(s) require intervention
    hitl_keys = [k for k, v in filled_fields.items() if v == "REQUIRES_HITL"]
    
    if not hitl_keys:
        print("[HITL] Warning: HITL node triggered but no fields marked REQUIRES_HITL. Marking Ready.")
        return {"application_status": "ready_to_submit"}
        
    print(f"[HITL] Remaining fields demanding input: {hitl_keys}")
    
    application_status = state.get("application_status", "hitl_required")
    
    for key in hitl_keys:
        try:
            human_label = field_metadata.get(key, "").lower()
            
            # --- CAPTCHA BYPASS: No terminal input for widgets ---
            if "captcha" in key.lower() or "captcha" in human_label:
                print(f"\n[Browser Action] Detected CAPTCHA/Verification widget on page.")
                print(f" -> Please solve the widget in the open browser window.")
                # We mark it as 'SKIP' but leave it in filled_fields as a marker if needed
                filled_fields[key] = "USER_SOLVED_IN_BROWSER"
                application_status = "ready_to_submit"
                continue

            print(f"\n[!] ACTION REQUIRED (30 seconds timeout)")
            display_text = f"{human_label}" if human_label else key
            
            # Non-blocking async input
            answer = await asyncio.wait_for(
                aioconsole.ainput(f"Please provide value for: '{display_text}'\n> "), 
                timeout=30.0
            )
            
            if answer.strip():
                filled_fields[key] = answer.strip()
                application_status = "ready_to_submit" 
                print(f"[HITL] Accepted! Resuming pipeline...")
            else:
                # --- RESILIENCE: Skip instead of Fail ---
                print(f"[HITL] Field '{key}' skipped by user. Continuing...")
                filled_fields[key] = None # Mark as skipped
                application_status = "ready_to_submit"
                continue
                
        except asyncio.TimeoutError:
            print(f"\n\033[91m[TIMEOUT] No input received after 30 seconds for '{key}'. Sending job to Backlog.\033[0m")
            application_status = "backlog"
            break
            
    # We return the mutated state
    return {"filled_form_data": filled_fields, "application_status": application_status}
