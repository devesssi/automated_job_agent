# Autonomous AI Job Application Agent - Architecture & Workflow

## Repository Structure

```text
e:/programs2/assignment_proj/
├── README.md               # Staff-level engineering overview
├── summary.md              # End-to-end technical documentation
├── main.py                 # Application entry point & StateGraph runner
├── seed.py                 # Database seeder (Candidate profile + EEOC answers)
├── requirements.txt        # System dependencies
├── .env                    # Secrets (OPENAI_API_KEY)
├── agent/                  # LangGraph State Machine logic
│   ├── graph.py            # Node orchestration & Conditional routing
│   ├── state.py            # TypedDict defining application state
│   └── nodes/              # Functional units (Nodes)
│       ├── generator.py    # Resume/Cover Letter tailoring
│       ├── form_filler.py  # Field mapping intelligence
│       └── hitl.py         # Async Human-in-the-loop countdown
├── core/                   # Core system utilities
│   ├── browser.py          # Playwright instance manager
│   ├── llm.py              # LangChain & OpenAI integration
│   └── config.py           # Pydantic environment management
├── db/                     # Data persistence layer
│   ├── models.py           # SQLAlchemy schemas
│   ├── crud.py             # Async database operations
│   └── setup.py            # SQLite engine initialization
└── utils/                  # Helper functions
    ├── dom_parser.py       # HTML minification & Radio context stitching
    └── ats_parser.py       # ATS platform detection (Greenhouse/Lever/Ashby)
```

## How Components Connect

The system is built as a **Stateful Directed Acyclic Graph (DAG)** with a cyclic loop for Human-in-the-Loop (HITL) retry logic.

1. **State Persistence**: Every node receives the `AgentState` object, performs an operation, and returns an update. This allows the browser context and candidate profile to persist throughout the session without losing data.
2. **Global Browser Instance**: We use a persistent `BrowserManager` singleton in `core/browser.py`. This ensures that once the page is navigated by the `NavigatorNode`, the `FormExtractionNode` and `SubmitNode` are interacting with the exact same live session.
3. **Database Integration**: The `main.py` script loads the candidate profile and custom answers (like your Gender/Race preferences) from the SQLite database at startup, injecting them into the graph's initial memory.

## End-to-End Workflow

1. **Scraping (Navigator Node)**:
   - Playwright opens a visible browser and navigates to the Ashby/Lever/Greenhouse URL.
   - It waits for React components to render and captures the raw HTML.
2. **Context Tuning (Generator Node)**:
   - The LLM parses the Job Description and your profile to generate a tailored `.md` resume in your local temp folder.
3. **Intelligence Mapping (Form Filler Node)**:
   - The `utils/dom_parser.py` extracts all form inputs.
   - For radio buttons, it crawls the DOM to find the parent "Question" header, creating labels like `"Pronouns (He/Him/His)"`.
   - The `FormFillerNode` uses a 3-step precedence:
     1. Exact Match against the profile.
     2. Fuzzy Match against `custom_answers` in the DB.
     3. Batched LLM Fallback: Sends all remaining fields to OpenAI to infer which radio buttons to click.
4. **HITL Override (HITL Node)**:
   - If the AI is unsure (e.g. a complex CAPTCHA), it halts on the `hitl.py` node.
   - It displays a 30-second async terminal countdown. 
   - If you provide input, it loops back to the Form Filler. If you timeout, it safely moves the job to the `backlog` file and closes.
5. **Execution (Submit Node)**:
   - The final node iterates over the mapping and instructs Playwright to physically `type()` into textboxes or `check()` radio buttons on your screen.
   - It leaves the browser open for you to perform a final review and click "Submit".
