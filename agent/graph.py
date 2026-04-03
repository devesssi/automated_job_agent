from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes.form_filler import form_filler_node
from agent.nodes.generator import generator_node
from agent.nodes.hitl import hitl_node
from core.browser import browser_instance
from utils.ats_parser import detect_ats
from utils.dom_parser import minify_ats_dom, extract_form_fields_from_dom, extract_clean_text
import asyncio
import os

async def initialize_node(state: dict) -> dict:
    print("[Graph] Initialize Node -> Executing")
    return {"application_status": "started"}

async def navigator_node(state: dict) -> dict:
    print("\n[Graph] Navigator Node -> Firing up Playwright!")
    url = state.get("current_job_url")
    
    if "ashbyhq.com" in url and "/application" in url:
        parent_url = url.split("/application")[0]
        print(f"[Graph] Ashby detected. Backtracking to parent URL for JD context: {parent_url}")
        await browser_instance.navigate(parent_url)
        await asyncio.sleep(2)
        parent_html = await browser_instance.get_dom_content()
        jd_text = extract_clean_text(parent_html)
        print(f"[Graph] JD Extracted ({len(jd_text)} chars). Returning to application...")
        # Navigate back to the application page
        await browser_instance.navigate(url)
    else:
        await browser_instance.navigate(url)
        # Attempt to scrape JD from current page immediately (Pure Text)
        await asyncio.sleep(2)
        initial_html = await browser_instance.get_dom_content()
        jd_text = extract_clean_text(initial_html)
        print(f"[Graph] Initial JD Scrape: {len(jd_text)} chars.")
    
    # --- Intent-Based Discovery ---
    # Prioritize 'Apply' buttons over 'Newsletter/Update' inputs
    try:
        # 1. Look for 'Dominant' CTA Buttons FIRST
        dominant_candidates = [
            'button:has-text("Apply for this position")',
            'a:has-text("Apply for this position")',
            'button:has-text("Apply Now")',
            'a:has-text("Apply Now")',
            'button:has-text("Start Application")'
        ]
        
        found_dominant = False
        for selector in dominant_candidates:
            btn = browser_instance.page.locator(selector).first
            if await btn.count() > 0:
                print(f"[Graph] Dominant Intent Detected: '{selector}'. Prioritizing discovery...")
                await btn.click()
                await asyncio.sleep(3)
                found_dominant = True
                break
        
        # 2. If no dominant CTA, check input count
        input_count = await browser_instance.page.locator("input, select, textarea").count()
        if not found_dominant and input_count == 0:
            print("[Graph] No dominant CTA or inputs. Searching for fallback discovery cues...")
            fallback_candidates = [
                'button:has-text("Apply")', 
                'a:has-text("Apply")', 
                'button:has-text("Interested")',
                'button:has-text("I\'m interested")',
                'a:has-text("I\'m interested")'
            ]
            for selector in fallback_candidates:
                btn = browser_instance.page.locator(selector).first
                if await btn.count() > 0:
                    print(f" -> Found fallback candidate: '{selector}'. Clicking...")
                    await btn.click()
                    await asyncio.sleep(3)
                    break
        elif not found_dominant:
             print(f"[Graph] Proceeding as Form with {input_count} inputs.")
    except Exception as e:
        print(f"[Graph] Discovery error: {e}")
    
    # Adding precise waiting for React/Late-loading applications
    try:
        await browser_instance.page.wait_for_selector('input', timeout=10000)
    except Exception:
        pass
        
    await asyncio.sleep(1)
    
    html = await browser_instance.get_dom_content()
    ats_platform = detect_ats(url, html)
    print(f"[Graph] Platform detected: {ats_platform}")
    
    return {"ats_platform_detected": ats_platform, "job_description": jd_text}

async def form_extraction_node(state: dict) -> dict:
    print("\n[Graph] Form Extraction Node -> Snapping Page Elements")
    html = await browser_instance.get_dom_content()
    
    fields = extract_form_fields_from_dom(html)
    print(f"[Graph] Captured {len(fields)} distinct input targets from the active DOM.")
    return {"form_fields_remaining": fields}

async def submit_node(state: dict) -> dict:
    print("\n[Graph] Robot is typing into the Browser UI...")
    filled_data = state.get("filled_form_data", {})
    
    # Wait for the document to be interactive
    await asyncio.sleep(2)
    
    # 1. Handle Multi-PDF Uploads (Resume & Cover Letter)
    resume_path = state.get("generated_resume_path")
    cl_path = state.get("generated_cover_letter_path")
    
    file_inputs = await browser_instance.page.locator("input[type='file']").all()
    for finput in file_inputs:
        try:
            # Check for label/context to distinguish Resume vs Cover Letter
            parent_text = await finput.evaluate("el => el.parentElement.innerText.toLowerCase()")
            
            if "resume" in parent_text or "cv" in parent_text:
                if resume_path and os.path.exists(resume_path):
                    print(f"[Graph] Uploading Resume: {resume_path}")
                    await finput.set_input_files(resume_path)
                    print(" -> Resume Uploaded Successfully!")
            elif "cover" in parent_text or "letter" in parent_text:
                if cl_path and os.path.exists(cl_path):
                    print(f"[Graph] Uploading Cover Letter: {cl_path}")
                    await finput.set_input_files(cl_path)
                    print(" -> Cover Letter Uploaded Successfully!")
            else:
                # Default to resume if only one unknown upload exists
                if len(file_inputs) == 1 and resume_path and os.path.exists(resume_path):
                     await finput.set_input_files(resume_path)
            
            await asyncio.sleep(0.5)
        except Exception as e:
            print(f" -> [!] File upload handling failed: {e}")
    
    field_metadata = state.get("field_metadata", {})
    
    for f_id, f_val in filled_data.items():
        if f_val == "REQUIRES_HITL" or not f_val or str(f_val).lower() == "false":
            continue
        
        # 2. CAPTCHA SAFETY BYPASS
        if "captcha" in f_id.lower() or "g-recaptcha" in f_id.lower():
            print(f" -> [Safety] Skipping CAPTCHA field '{f_id}'. Please solve manually.")
            continue
            
        try:
            # First Principles Targeting: Human-Centric Selectors
            label = field_metadata.get(f_id, "")
            
            # 1. Try Label
            target = browser_instance.page.get_by_label(label, exact=False).first
            
            # 2. Try Placeholder fallback
            if not await target.count():
                target = browser_instance.page.get_by_placeholder(label, exact=False).first
                
            # 3. Try ID fallback (UUIDs)
            if not await target.count():
                target = browser_instance.page.locator(f"[id='{f_id}']").first
                
            if not await target.count():
                print(f" -> [!] Skip '{f_id}': No reachable element.")
                continue

            # Scroll and Focus
            await target.scroll_into_view_if_needed()
            await target.click(timeout=3000)
            await asyncio.sleep(0.1)
            
            el_type = await target.get_attribute("type")
            tag_name = await target.evaluate("el => el.tagName.toLowerCase()")
            
            if el_type in ["radio", "checkbox"]:
                if str(f_val).lower() in ["true", "yes", "checked"]:
                    await target.check(timeout=3000)
                    print(f" -> Successfully Checked Radio/Box '{label}'")
            elif tag_name == "select":
                # FIRST PRINCIPLES: Fuzzy Dropdown Matching
                try:
                    # Get all available options text
                    options = await target.locator("option").all_inner_texts()
                    best_match = None
                    for opt in options:
                        if str(f_val).lower() == opt.strip().lower():
                            best_match = opt
                            break
                    
                    if best_match:
                        await target.select_option(label=best_match, timeout=3000)
                        print(f" -> Fuzzy Matched and Selected Option '{best_match}' in '{label}'")
                    else:
                        await target.select_option(label=str(f_val), timeout=3000)
                        print(f" -> Selected Option (Direct) '{f_val}' in '{label}'")
                except Exception as select_err:
                    print(f" -> [!] Direct select failed for '{label}': {select_err}. Trying value-based...")
                    try:
                        await target.select_option(value=str(f_val), timeout=3000)
                    except:
                        print(f" -> [!] Dropdown '{label}' remains unselected (Manual Intervention suggested).")
            else:
                # FIRST PRINCIPLES: Sequential Keypresses for React State
                await target.fill("") # Clear first
                await target.press_sequentially(str(f_val), delay=30)
                print(f" -> Successfully typed into '{label}'")
                
            await asyncio.sleep(0.3)
        except Exception as e:
            print(f" -> [!] Browser targeting failed for {f_id}: {e}")
            
    print("\n[Graph] Application Entry Dispatched successfully. Remaining for Manual Submit.")
    print(" >>> LOOK AT YOUR BROWSER NOW! IT IS FILLED. <<<")
    
    # Check for skipped captchas or unknowns to warn the user
    has_skip = any("captcha" in str(k).lower() for k in filled_data.keys()) or any(v == "USER_SOLVED_IN_BROWSER" for v in filled_data.values())
    if has_skip:
        print("\n" + "#"*60)
        print(" ### ACTION REQUIRED: Solve the CAPTCHA in the browser! ###")
        print(" ### Then click the 'Submit' button manually.           ###")
        print("#"*60 + "\n")
        
    # Hold the browser open for 30 seconds so you can verify!
    await asyncio.sleep(30)
    return {"application_status": "submitted"}

# --- CONDITIONAL EDGES ---
def route_after_filler(state: dict) -> str:
    status = state.get("application_status", "")
    if status == "hitl_required":
        return "HITL"
    return "Submit"

def route_after_hitl(state: dict) -> str:
    status = state.get("application_status", "")
    if status == "backlog":
        return "END"
    # If the user provided input, it's now integrated. Go straight to Submit 
    # to avoid redundant FormFiller LLM batches.
    return "Submit"

def build_graph():
    workflow = StateGraph(AgentState)
    
    # 1. Add core nodes
    workflow.add_node("Initialize", initialize_node)
    workflow.add_node("Navigator", navigator_node)
    workflow.add_node("Generator", generator_node)
    workflow.add_node("FormExtraction", form_extraction_node)
    workflow.add_node("FormFiller", form_filler_node)
    workflow.add_node("HITL", hitl_node)
    workflow.add_node("Submit", submit_node)
    
    # 2. Add linear structural edges
    workflow.set_entry_point("Initialize")
    workflow.add_edge("Initialize", "Navigator")
    workflow.add_edge("Navigator", "Generator")
    workflow.add_edge("Generator", "FormExtraction")
    workflow.add_edge("FormExtraction", "FormFiller")
    
    # 3. Add conditional router edges (The Stateful Brain logic)
    workflow.add_conditional_edges(
        "FormFiller",
        route_after_filler,
        {
            "HITL": "HITL",
            "Submit": "Submit"
        }
    )
    
    workflow.add_conditional_edges(
        "HITL",
        route_after_hitl,
        {
            "END": END,
            "Submit": "Submit"
        }
    )
    
    workflow.add_edge("Submit", END)
    
    # 4. Compile into an optimized runnable App
    app = workflow.compile()
    return app
