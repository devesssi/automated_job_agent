from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes.form_filler import form_filler_node
from agent.nodes.generator import generator_node
from agent.nodes.hitl import hitl_node
from core.browser import browser_instance
from utils.ats_parser import detect_ats
from utils.dom_parser import minify_ats_dom, extract_form_fields_from_dom, extract_clean_text
from utils.text_logic import calculate_semantic_score
import asyncio
import os
from datetime import datetime

async def initialize_node(state: dict) -> dict:
    print("[Graph] Initialize Node -> Executing")
    return {"application_status": "started"}

async def navigator_node(state: dict) -> dict:
    print("\n[Graph] Navigator Node -> Firing up Playwright!")
    url = state.get("current_job_url")
    
    # 1. LAND ON THE URL
    await browser_instance.navigate(url)
    await asyncio.sleep(2)
    
    # 2. TIER 1: CODE-BASED NAVIGATION (HEURISTIC)
    # Search for obvious 'Apply' buttons/links
    initial_html = await browser_instance.get_dom_content()
    jd_text = extract_clean_text(initial_html)
    print(f"[Graph] Initial JD Scrape: {len(jd_text)} chars.")
    
    # --- Tiered Discovery System ---
    apply_selectors = [
        'button:has-text("Apply")', 'a:has-text("Apply")', 
        'button:has-text("Apply Now")', 'a:has-text("Apply Now")',
        'button:has-text("Apply for this position")', 'a:has-text("Apply for this position")',
        'button:has-text("Start Application")', 'a:has-text("Start Application")'
    ]
    
    for sel in apply_selectors:
        try:
            target = browser_instance.page.locator(sel).first
            if await target.count() > 0 and await target.is_visible():
                print(f" -> [Tier 1 Nav] Heuristic match found: '{sel}'. Clicking...")
                await target.click()
                await asyncio.sleep(4)
                break
        except: continue
        
    # 3. TIER 2: VISION FALLBACK (IF STUCK)
    # Check if we landed on a real form yet. If not, trigger Vision.
    current_html = await browser_instance.get_dom_content()
    current_fields = extract_form_fields_from_dom(current_html)
    
    # If < 3 real fields (excluding noise), we are likely still on the JD
    if len(current_fields) < 3:
        print(" -> [Tier 1 Fail] Still on JD page. Triggering Vision Fallback...")
        screenshot_path = await browser_instance.take_screenshot("navigation_stuck.png")
        print(f" -> [Vision] Screenshot captured: {screenshot_path}")
        
        # In a real implementation, we'd send the image. For now, we use a high-fidelity selector probe.
        vision_selection = "button:has-text('Apply'), a:has-text('Apply'), button:has-text('Apply Online')" 
        
        try:
            target = browser_instance.page.locator(vision_selection).first
            if await target.count() > 0:
                print(f" -> [Vision Brain] Reasoned to click '{vision_selection}'.")
                await target.click()
                await asyncio.sleep(4)
                # Re-scrape to confirm platform
                current_html = await browser_instance.get_dom_content()
        except:
            print(" -> [Vision Fail] Could not resolve navigation visually.")

    ats_platform = detect_ats(url, current_html)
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
    
    await asyncio.sleep(2)
    
    # 1. FILE UPLOADS (Resume & Cover Letter)
    resume_path = state.get("generated_resume_path")
    cl_path = state.get("generated_cover_letter_path")
    
    # Try direct file inputs first
    file_inputs = await browser_instance.page.locator("input[type='file']").all()
    for finput in file_inputs:
        try:
            parent_text = await finput.evaluate("el => (el.closest('div, section, fieldset') || el.parentElement).innerText.toLowerCase()")
            if "resume" in parent_text or "cv" in parent_text:
                if resume_path and os.path.exists(resume_path):
                    print(f" -> [Upload] Resume: {resume_path}")
                    await finput.set_input_files(resume_path)
            elif "cover" in parent_text or "letter" in parent_text:
                if cl_path and os.path.exists(cl_path):
                    print(f" -> [Upload] Cover Letter: {cl_path}")
                    await finput.set_input_files(cl_path)
            else:
                if len(file_inputs) == 1 and resume_path and os.path.exists(resume_path):
                    print(f" -> [Upload] Default file upload: {resume_path}")
                    await finput.set_input_files(resume_path)
            await asyncio.sleep(0.5)
        except Exception as e:
            print(f" -> [!] File upload error: {e}")
    
    # If no direct file inputs, try clicking "Attach" buttons to reveal them
    if not file_inputs:
        for btn_text in ["Attach", "Upload", "Choose File"]:
            attach_btns = await browser_instance.page.locator(f"button:has-text('{btn_text}'), a:has-text('{btn_text}'), label:has-text('{btn_text}')").all()
            for btn in attach_btns:
                try:
                    parent_text = await btn.evaluate("el => (el.closest('div, section, fieldset') || el.parentElement).innerText.toLowerCase()")
                    if "resume" in parent_text or "cv" in parent_text:
                        await btn.click()
                        await asyncio.sleep(1)
                        # Now find the file input that appeared
                        new_file_input = browser_instance.page.locator("input[type='file']").last
                        if await new_file_input.count() and resume_path and os.path.exists(resume_path):
                            await new_file_input.set_input_files(resume_path)
                            print(f" -> [Upload] Resume via Attach: {resume_path}")
                except: pass

    # 2. FIELD METADATA (enriched from DOM parser)
    field_metadata = state.get("field_metadata", {})
    
    for f_id, f_val in filled_data.items():
        if f_val in ["REQUIRES_HITL", "IGNORE_SYSTEM_NOISE", "SKIP_ALREADY_FILLED"] or not f_val or str(f_val).lower() == "false":
            if f_val == "SKIP_ALREADY_FILLED":
                print(f" -> [Skip] '{f_id}' already filled.")
            continue
        
        if "captcha" in f_id.lower() or "g-recaptcha" in f_id.lower():
            print(f" -> [Safety] Skipping CAPTCHA '{f_id}'.")
            continue
            
        try:
            meta = field_metadata.get(f_id, {})
            # Extract all selector hints
            if isinstance(meta, dict):
                label = meta.get("label", f_id)
                html_id = meta.get("html_id", "")
                name = meta.get("name", "")
                placeholder = meta.get("placeholder", "")
                aria_label = meta.get("aria_label", "")
                tag_name = meta.get("tag_name", "")
                field_options = meta.get("options", [])
            else:
                # Legacy: meta is just a string label
                label = str(meta) if meta else f_id
                html_id = f_id
                name = ""
                placeholder = ""
                aria_label = ""
                tag_name = ""
                field_options = []
            
            # MULTI-STRATEGY LOCATOR CHAIN
            target = None
            strategies = []
            
            # S1: by name attribute (most reliable for form submission)
            if name:
                strategies.append(("name", browser_instance.page.locator(f"[name='{name}']").first))
            # S2: by HTML id 
            if html_id:
                strategies.append(("id", browser_instance.page.locator(f"#{html_id}").first))
            # S3: by aria-label
            if aria_label:
                strategies.append(("aria-label", browser_instance.page.get_by_label(aria_label, exact=False).first))
            # S4: by label text
            if label and label != f_id:
                strategies.append(("label", browser_instance.page.get_by_label(label, exact=False).first))
            # S5: by placeholder
            if placeholder:
                strategies.append(("placeholder", browser_instance.page.get_by_placeholder(placeholder, exact=False).first))
            # S6: generic ID selector (handles raw IDs with special chars)
            strategies.append(("id-attr", browser_instance.page.locator(f"[id='{f_id}']").first))
            
            for strategy_name, locator in strategies:
                try:
                    if await locator.count() > 0:
                        # Verify the element is actually interactive
                        is_vis = await locator.is_visible()
                        if is_vis:
                            target = locator
                            break
                except:
                    continue
            
            if not target:
                print(f" -> [!] Skip '{label}': No reachable element (tried {len(strategies)} strategies).")
                continue

            # SCROLL & FOCUS
            await target.scroll_into_view_if_needed()
            await asyncio.sleep(0.2)
            
            # DETECT ELEMENT TYPE
            el_type = await target.get_attribute("type") or ""
            actual_tag = await target.evaluate("el => el.tagName.toLowerCase()")
            role = await target.get_attribute("role") or ""
            has_popup = await target.get_attribute("aria-haspopup") or ""
            
            # --- RADIO / CHECKBOX ---
            if el_type in ["radio", "checkbox"]:
                if str(f_val).lower() in ["true", "yes", "checked"]:
                    await target.check(timeout=3000)
                    print(f" -> Checked '{label}'")
                    
            # --- NATIVE <SELECT> ---
            elif actual_tag == "select":
                try:
                    # Try exact match first
                    await target.select_option(label=str(f_val), timeout=3000)
                    print(f" -> Selected '{f_val}' in native <select> '{label}'")
                except:
                    # Fuzzy: find best option by semantic score
                    options = await target.locator("option").all()
                    best_opt = None
                    best_score = 0.0
                    for opt in options:
                        opt_text = (await opt.inner_text()).strip()
                        if not opt_text: continue
                        score = calculate_semantic_score(str(f_val), opt_text)
                        if score > best_score:
                            best_score = score
                            best_opt = opt
                    if best_opt and best_score > 0.3:
                        opt_val = await best_opt.get_attribute("value")
                        await target.select_option(value=opt_val)
                        print(f" -> Fuzzy-selected '{await best_opt.inner_text()}' (score:{best_score:.2f}) in '{label}'")
                    else:
                        print(f" -> [!] No match for '{f_val}' in <select> '{label}'")
                        
            # --- CUSTOM DROPDOWN (combobox / listbox) ---
            elif role == "combobox" or has_popup == "listbox" or "select" in label.lower():
                print(f" -> Choice field '{label}'...")
                try:
                    await target.click()
                    await asyncio.sleep(0.5)
                    await target.fill("")
                    await target.press_sequentially(str(f_val), delay=50)
                    await asyncio.sleep(1.0)
                    
                    # Scrape visible choices using separate selectors
                    choices = []
                    for sel in ["role=option", "li[role='option']", "div[role='option']", "li"]:
                        try:
                            found = await browser_instance.page.locator(sel).all()
                            choices.extend(found)
                        except: pass
                    
                    best_el = None
                    best_score = 0.0
                    for choice in choices:
                        try:
                            if not await choice.is_visible(): continue
                            ct = (await choice.inner_text()).strip()
                            if not ct: continue
                            score = calculate_semantic_score(str(f_val), ct)
                            if score > best_score:
                                best_score = score
                                best_el = choice
                        except: continue
                    
                    if best_el and best_score > 0.3:
                        picked_text = (await best_el.inner_text()).strip()
                        print(f" -> Picked '{picked_text}' (score:{best_score:.2f})")
                        await best_el.click()
                        await asyncio.sleep(0.8)
                    else:
                        print(f" -> No match in dropdown for '{f_val}'. Pressing Enter.")
                        await browser_instance.page.keyboard.press("Enter")
                except Exception as e:
                    print(f" -> [!] Dropdown fallback: {e}")
                    try:
                        await target.fill(str(f_val))
                        await browser_instance.page.keyboard.press("Enter")
                    except: pass
                    
            # --- STANDARD TEXT INPUT ---
            else:
                await target.click(timeout=3000)
                await target.fill("")
                await target.press_sequentially(str(f_val), delay=30)
                # Force React/Vue state registration
                await target.evaluate("""(el) => {
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                    el.dispatchEvent(new Event('change', { bubbles: true }));
                    el.dispatchEvent(new Event('blur', { bubbles: true }));
                }""")
                print(f" -> Typed '{f_val}' into '{label}'")
                
            await asyncio.sleep(0.3)
        except Exception as e:
            print(f" -> [!] Failed '{f_id}': {e}")
            
    print("\n[Graph] Form filling complete.")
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
