# Autonomous AI Job Application Agent

**An autonomous, multi-agent AI system orchestrated via LangGraph that intelligently navigates Applicant Tracking Systems (ATS), dynamically tailors Resumes & Cover Letters, and fills edge-case application forms using a robust inference engine.**

## System Architecture (The "Why")

This project was built to address the unreliability of purely deterministic scraping vs. the high rate-limits of pure LLM agents by seamlessly delegating tasks across an optimized State Machine.

* **Cyclic StateGraph Orchestration:**
  The core architecture utilizes LangGraph to wrap complex components into a cyclic, resilient pipeline navigating conditional state transitions: `Planning -> Document Generation -> DOM Extract -> Form Mapping -> HITL Feedback -> Retry` execution paths.

* **Deterministic Extraction & DOM Minification:**
  Instead of flooding LLM context windows with unstructured metadata, this system employs layered isolation. For platforms like **Lever**, it hunts the raw `HTML` `<script>` tags for injected JSON payloads (e.g., `window._initialState`), ripping out the structured job schema deterministically. As a fallback, a BeautifulSoup minifier destructively strips noisy styling (`<svg>`, `<style>`, javascript tags) retaining highly compressed semantic `<form>` and input tag wrappers.

* **Form Intelligence Engine (3-Step Precedence):**
  To avoid expensive recursive LLM calls for standard inputs, form handling invokes a smart precedence chain:
  1. *Fuzzy / Exact Check*: Scans database profile logic using normalized keys (e.g., `frm_cnd_fname_22` -> `first_name`).
  2. *Custom Answers Cache*: Interrogates pre-recorded ATS mapping keys (Visa Sponsorship, specific notice periods).
  3. *Batched LLM Fallback*: Transmits all remaining unresolved edge-case fields dynamically into a single instruction query formatting a structured Pydantic object, completely bypassing rate-limit timeouts.

* **Async Human-in-the-Loop (HITL):**
  A production-capable system handles CAPTCHAs safely. When manual resolution is required (e.g., sensitive info limits crossed), the LangGraph loop halts on an `aioconsole` node running a strict 30-second `asyncio.wait_for` countdown. By utilizing explicit async event loop handlers, this prevents Chromium headless browser resources from memory locking while waiting for explicit user inputs; implicitly un-serviced items are systematically flagged into the "Backlog."

## LLM Abstraction Strategy

**Important Note:** To guarantee high-fidelity DOM parsing precision and reduce hallucinations for this MVP rollout, the generation logic leans on hosted frontier models (e.g., *Claude 3.5 Sonnet / GPT-4o*). However, **EVERY LLM programmatic invocation is explicitly abstracted via LangChain wrapper templates**. This ensures a frictionless drop-in replacement to localized models (e.g., *Llama-3 via Ollama*) to reduce massive server scaling costs and strictly maintain candidate PII data privacy natively.

## Demo & Execution

- **Repository:** [[GitHub Repository PlaceHolder](https://github.com/devesssi/automated_job_agent)]
- **Recording:** [Loom Demo Screen Recording Placeholder]

### Setup Instructions
1. Initialize the Python packages and explicit Playwright engine binaries:
   ```bash
   pip install -r requirements.txt
   playwright install
   ```
2. Establish your runtime `.env`:
   ```bash
   OPENAI_API_KEY=your_key_here
   ```
3. Initialize the Candidate Local Seed Database:
   ```bash
   python seed.py
   ```
   > *Note:* The SQL database is deliberately pre-seeded with a comprehensive technical candidate profile. This profile leverages advanced architectural achievements (e.g., architecting a self-healing RL DevOps Sandbox, spinning up LangGraph states) so the Document generation nodes can dynamically emphasize these competencies against respective JDs.

4. Run the end-to-end framework test validation natively:
   ```bash
   python main.py
   ```
