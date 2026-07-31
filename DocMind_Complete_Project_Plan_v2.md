# DocMind: Case File Investigation Reasoning System
## Complete Functional Plan + Technical Implementation Plan (v2.1 — with Persistence, API, Auth, LLM Failover, Build Prompts, Setup Files, Demo Script)

Supersedes: DocMind_Complete_Project_Plan.md (v1)

---

## PART A — FUNCTIONAL PLAN

### 1. Project Overview

**Title:** DocMind — An Intelligent Document Reasoning System for Case File Investigation
**Type:** Individual Project (AI Subject, Semester VI)

**Core idea, unchanged from v1:** Upload case documents (police report + witness statements, as text, PDF, or scanned image) → system extracts facts using an LLM → checks for contradictions using rules → scores suspects by suspicion level → answers natural-language questions about the case.

**What's new in v2:** The AI core is unchanged. What's added is a stable shell around it — persistent storage, a real backend API, user accounts, and automatic failover between LLM providers — so the project reads as a small but properly engineered system rather than a single script.

**What makes it "AI" (still the center of gravity):** An LLM (Gemini, with Ollama as automatic failover) does the reading/understanding/answering. Your own Python code does the reasoning — rules, contradiction checks, scoring, explanation. OCR handles documents that aren't already digital text. This separation between a perception layer (LLM) and a reasoning layer (your code) is the intellectual content of the project and should lead the report. Everything described in Sections 11–14 below (database, API, auth, failover) is infrastructure in service of that core — it should be framed in the report as supporting engineering, not as the AI contribution itself.

---

### 2. Syllabus Mapping (put this table in your report)

| Feature in DocMind | Syllabus Unit | Concept demonstrated |
|---|---|---|
| OCR + text preprocessing (Tesseract, NLTK) | Unit 9 | NLP preprocessing |
| Fact extraction from documents (LLM) | Unit 9 | NLP application |
| Facts stored as structured records (name, role, time, claim) | Unit 4 | Knowledge Representation |
| If-then contradiction rules | Unit 4 / 5 | Inference, forward chaining |
| Suspicion point-scoring system | Unit 6 | Reasoning under uncertainty (simplified probabilistic reasoning) |
| Overall system behavior (facts + rules + explanation → conclusion) | Unit 10 | Expert Systems |
| Natural-language Q&A over case facts | Unit 9 | NLP application |

**Be upfront in your report:** the scoring is a simplified point-system inspired by probabilistic reasoning, not full Bayesian math. Also be upfront that the database, API, authentication, and LLM failover are software-engineering additions with no syllabus-unit mapping of their own — they exist to make the AI core demoable and persistent, not to earn additional AI credit. Naming this boundary explicitly reads as engineering judgement to an evaluator; blurring it invites the question "which part of this is actually AI?"

---

### 3. Functional Scope

**Unchanged from v1 (the AI core):**
1. Upload/select case documents — plain text, or scanned/photographed (image/PDF) via OCR
2. OCR converts any non-text input into raw text before extraction
3. Extract structured facts per document via one LLM call each → JSON: `{name, role, claimed_time, claimed_location, statement_summary}`
4. Run contradiction rules across the facts (plain Python `if` logic)
5. Compute a suspicion score per suspect (point system)
6. Display: extracted facts table, contradictions found, suspicion scores, ranked suspect list
7. Q&A box: user types a question → facts + question sent to the LLM → natural-language answer with reasoning

**New in v2 (the stable shell):**
8. User accounts — sign up, log in; each user's cases are private to them
9. Cases persist — a case and its facts/contradictions/scores are saved to a database, not recomputed every time the app opens
10. A FastAPI backend owns all logic and data; the Streamlit app becomes a thin client that talks to it over HTTP
11. If the Gemini API fails or rate-limits mid-request, the system automatically retries the same call against a local Ollama model — no manual switch, no restart

Still explicitly excluded: vector search / RAG, model fine-tuning, multi-tenant admin features, password reset flows, social login.

---

## PART B — TECHNICAL PLAN

### 4. Technical Architecture

```
docmind/
├── data/
│   ├── police_report.txt
│   ├── witness_statement_1.txt
│   ├── witness_statement_2.txt
│   └── alibi_log.txt
├── backend/
│   ├── main.py                # FastAPI app, route registration
│   ├── config.py              # DB_URL, JWT_SECRET, GEMINI_API_KEY, OLLAMA_MODEL
│   ├── db.py                  # SQLAlchemy engine + session factory
│   ├── models.py              # ORM: User, Case, Document, Fact, Contradiction, SuspicionScore
│   ├── schemas.py             # Pydantic request/response models
│   ├── auth.py                # password hashing, JWT issue/verify, get_current_user dependency
│   ├── ocr.py                 # extract_text_from_file(): image/PDF -> raw text (Tesseract)
│   ├── llm_client.py          # call_llm(): tries Gemini, falls back to Ollama automatically
│   ├── extractor.py           # extract_facts(): raw text -> structured JSON facts, via llm_client
│   ├── rules.py               # find_contradictions(): plain Python checks over facts
│   ├── scoring.py             # compute_suspicion_scores(): point system
│   ├── qa.py                  # answer_question(): facts+question -> answer, via llm_client
│   └── routes/
│       ├── auth_routes.py     # /auth/signup, /auth/login
│       └── case_routes.py     # /cases, /cases/{id}/documents, /extract, /analyze, /ask
├── frontend/
│   └── app.py                 # Streamlit UI — calls backend via `requests`, holds JWT in session_state
├── docmind.db                 # SQLite file (swappable for Postgres by changing DB_URL)
├── requirements.txt
└── README.md
```

**Stack:**
- Python 3.11+
- **Backend:** FastAPI + Uvicorn
- **Database:** SQLite via SQLAlchemy (zero setup; one connection-string change to move to Postgres later)
- **Auth:** `passlib[bcrypt]` for password hashing, `python-jose` for JWT
- **Frontend:** Streamlit, acting purely as an HTTP client to the backend (no direct DB or LLM calls from the frontend)
- **OCR:** `pytesseract` + `Pillow` for images, `pdf2image` for PDFs
- **LLM backends:** `google-generativeai` (Gemini, primary) and `ollama` Python package (local, automatic fallback)
- `python-dotenv` for secrets (`GEMINI_API_KEY`, `JWT_SECRET`)

**Data flow:**
```
User signs up / logs in (frontend) → POST /auth/login → JWT stored in session_state
   ↓
User creates a case → POST /cases (JWT attached) → Case row created, owned by user
   ↓
User uploads documents → POST /cases/{id}/documents
   ↓ (ocr.py runs only if the file isn't already plain text)
Raw text stored on Document row
   ↓
POST /cases/{id}/extract
   ↓ (extractor.py → llm_client.call_llm() → tries Gemini, falls back to Ollama on failure)
Structured facts → stored as Fact rows
   ↓
POST /cases/{id}/analyze
   ↓ (rules.py → contradictions; scoring.py → suspicion scores)
Contradiction + SuspicionScore rows stored
   ↓
GET /cases/{id}/results → frontend renders facts table, contradictions, ranked scores
   ↓
User asks a question → POST /cases/{id}/ask → qa.py (same llm_client fallback) → answer returned, not stored
```

---

### 5. Data Model

**Database tables (SQLAlchemy models):**

```python
class User(Base):
    id: int (PK)
    username: str (unique)
    hashed_password: str
    created_at: datetime

class Case(Base):
    id: int (PK)
    owner_id: int (FK -> User.id)
    title: str
    created_at: datetime

class Document(Base):
    id: int (PK)
    case_id: int (FK -> Case.id)
    filename: str
    raw_text: str
    source_type: str        # "txt" or "ocr"

class Fact(Base):
    id: int (PK)
    case_id: int (FK -> Case.id)
    document_id: int (FK -> Document.id)
    name: str
    role: str
    claimed_time: str
    claimed_location: str
    notes: str
    corroborated_by_witness: bool

class Contradiction(Base):
    id: int (PK)
    case_id: int (FK -> Case.id)
    person: str
    conflict: str
    severity: str

class SuspicionScore(Base):
    id: int (PK)
    case_id: int (FK -> Case.id)
    name: str
    score: int
    reasons: str        # JSON-encoded list of strings
```

**LLM response shapes are unchanged from v1** — the extraction JSON, contradiction record, and suspicion score record keep the same fields described in v1; they're just now persisted as rows instead of held in memory for one Streamlit session.

---

### 6. OCR (unchanged from v1)

Recommendation stands: **Tesseract via `pytesseract`**, free and local, no billing setup. Scope guidance also stands — build and test the core pipeline on plain `.txt` files first; OCR is scheduled after the pipeline works and demoed on one scanned sample document.

```python
# ocr.py
def extract_text_from_file(uploaded_file) -> str:
    # .txt: read and return directly
    # .png/.jpg: pytesseract.image_to_string(Image.open(...))
    # .pdf: pdf2image.convert_from_bytes() -> OCR each page -> join
    ...
```

---

### 7. Rule Set (unchanged from v1)

1. If claimed time conflicts with a logged/witnessed time → contradiction (+3 suspicion)
2. If person has a stated motive on file → +1 suspicion
3. If no witness statement corroborates their claim → +1 suspicion
4. If person had direct access relevant to the incident → +1 suspicion
5. If a witness statement directly contradicts another witness statement → flag both as unreliable
6. If person's claim is fully corroborated by an independent witness → −2 suspicion

---

### 8. Database Layer

Use SQLite through SQLAlchemy — no server to install, single file on disk, upgradeable later by changing one connection string to point at Postgres.

```python
# db.py
DATABASE_URL = "sqlite:///./docmind.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

Every case becomes persistent and scoped to its owning user. Re-opening the app shows past cases instead of re-running extraction each time — this also removes the "no multi-case support" limitation noted in v1.

---

### 9. FastAPI Backend

```
POST /auth/signup                  {username, password} -> 201
POST /auth/login                   {username, password} -> {access_token}

POST /cases                        (auth) {title} -> Case
GET  /cases                        (auth) -> list of current user's cases

POST /cases/{id}/documents         (auth) upload file -> runs OCR if needed, stores Document
POST /cases/{id}/extract           (auth) -> runs extractor on all docs in the case, stores Facts
POST /cases/{id}/analyze           (auth) -> runs rules.py + scoring.py, stores Contradictions + Scores
GET  /cases/{id}/results           (auth) -> {facts, contradictions, scores}
POST /cases/{id}/ask               (auth) {question} -> {answer}
```

Every route except signup/login depends on `get_current_user`, which decodes the JWT from the `Authorization: Bearer <token>` header and rejects the request if it's missing, expired, or invalid. Case routes additionally check that `case.owner_id == current_user.id` before returning or modifying anything, so one user can never see another's cases.

Streamlit's `app.py` calls these with the `requests` library, attaching the token stored in `st.session_state` after login.

---

### 10. Authentication

Deliberately minimal — username/password only, no OAuth, no password reset flow (out of scope for a course project, and not worth the build time it would take).

```python
# auth.py
def hash_password(password: str) -> str          # bcrypt via passlib
def verify_password(password: str, hashed: str) -> bool
def create_access_token(user_id: int) -> str      # JWT, short expiry (e.g. 24h)
def get_current_user(token: str = Depends(oauth2_scheme)) -> User
```

Frontend flow: signup/login form → on success, store the returned token in `st.session_state["token"]` → every subsequent backend call sends `Authorization: Bearer {token}` → logout just clears the session state key.

---

### 11. LLM Client with Automatic Failover

This replaces v1's static `LLM_BACKEND = "gemini"` config flag. Instead of a manual switch the user has to flip, failover happens automatically inside a single function that both `extractor.py` and `qa.py` call:

```python
# llm_client.py
def call_llm(prompt: str) -> str:
    try:
        return call_gemini(prompt)
    except (GeminiRateLimitError, GeminiAPIError, TimeoutError) as e:
        log.warning(f"Gemini call failed ({e}); falling back to Ollama")
        try:
            return call_ollama(prompt)
        except Exception as e2:
            log.error(f"Ollama fallback also failed: {e2}")
            raise LLMUnavailableError("Both Gemini and Ollama failed") from e2
```

This is a genuine improvement over v1's design, not just an added feature: it protects a live demo or evaluation session against exactly the failure mode v1's own plan warned about — free-tier Gemini rate limits hitting mid-demo. Requires `ollama pull llama3.2:3b` run locally ahead of time so the fallback model is actually available offline.

State plainly in the report: output quality between the two backends is not identical (a 3B local model is materially weaker at producing clean JSON than Gemini Flash), so the fallback is a resilience mechanism, not a claim that the two are interchangeable.

---

### 12. Hour-by-Hour Build Plan (revised — this is now a 2-day build)

The original v1 plan fit in one day because it was a single Streamlit script. Adding a database, API, auth, and failover is a genuine second layer of work; budgeting it as one day understates it. If you only have one day, see the cut-line guidance at the end of this section.

**Day 1 — the AI core (matches v1, unchanged)**

| Hr | Task |
|---|---|
| 1 | Project skeleton, sample documents finalized |
| 2 | `extractor.py` (Gemini only for now) — test until extraction is reliable on all sample docs |
| 3 | `rules.py` — the 6 contradiction rules over the combined facts list |
| 4 | `scoring.py` — suspicion point system |
| 5 | `qa.py` — Q&A against Gemini |
| 6-7 | Everything wired together and working end-to-end as a single Streamlit script (no DB/API/auth yet) — this checkpoint should be fully demoable on its own |

**Day 2 — the stable shell**

| Hr | Task | Cut line if behind |
|---|---|---|
| 8 | `models.py` + `db.py` — define tables, verify they create correctly | — |
| 9 | `main.py` + case routes — wrap extractor/rules/scoring behind `/cases/{id}/extract` and `/analyze`; test with a REST client (curl/Postman) before touching the frontend | — |
| 10 | `auth.py` + auth routes — signup/login, JWT issuing, protect case routes with `get_current_user` | Drop auth; run single-user, no login screen |
| 11 | Rewrite `frontend/app.py` to call the backend over HTTP instead of importing modules directly; wire login/signup screens | If auth was cut, skip the login screen but still convert to calling the API over HTTP |
| 12 | `llm_client.py` — wrap Gemini + Ollama fallback, swap `extractor.py`/`qa.py` to use it, force a Gemini failure to confirm fallback actually fires | Skip Ollama entirely; keep Gemini-only, note it as a documented limitation |
| 13 | OCR wiring (as in v1, one scanned sample doc) | Drop OCR |
| 14 | End-to-end test: signup → login → create case → upload docs → extract → analyze → view results → ask a question → log out → log back in → case still there | — |
| 15 | Syllabus-mapping section, demo script, rehearsal | — |

**Hard rule:** if you're forced back to one day, build Day 1 in full — that's the part carrying the AI-syllabus credit — and treat DB → API → auth → failover as an ordered stretch list, stopping wherever the clock runs out. Never cut from Day 1 to make room for Day 2 items.

---

### 13. Testing Checklist

**AI core (from v1, unchanged)**
- [ ] Each document extracts sensible facts (no garbled JSON, no missing fields)
- [ ] At least one contradiction is correctly detected (the built-in time conflict)
- [ ] Suspicion scores make logical sense given the reasons listed
- [ ] Q&A gives a coherent answer referencing actual facts

**Database**
- [ ] Restarting the backend process does not lose any case, fact, contradiction, or score
- [ ] Two different users cannot see each other's cases (verify by ID-guessing one user's case ID while logged in as the other)

**API**
- [ ] Every case route returns 401 without a valid token
- [ ] `/cases/{id}/extract` and `/analyze` are idempotent — re-running them doesn't duplicate rows

**Auth**
- [ ] Signup rejects a duplicate username
- [ ] Login with a wrong password fails cleanly (no stack trace)
- [ ] An expired token is rejected, not silently accepted

**LLM failover**
- [ ] Deliberately break the Gemini key (e.g. set it to garbage) and confirm the call transparently falls back to Ollama and still returns usable facts
- [ ] Confirm normal operation (Gemini working) never touches Ollama — check logs

**System**
- [ ] Fresh clone, `pip install -r requirements.txt`, `uvicorn backend.main:app` + `streamlit run frontend/app.py` — works with no manual steps beyond setting `GEMINI_API_KEY` and pulling the Ollama model

---

### 15. Setup Files

**`requirements.txt`**
```
fastapi
uvicorn[standard]
sqlalchemy
passlib[bcrypt]
python-jose[cryptography]
python-multipart
python-dotenv
requests
streamlit
google-generativeai
ollama
pytesseract
Pillow
pdf2image
```

**`.env`** (backend root, never commit this file)
```
GEMINI_API_KEY=your_gemini_key_here
JWT_SECRET=some_long_random_string
DATABASE_URL=sqlite:///./docmind.db
OLLAMA_MODEL=llama3.2:3b
```

**CORS note:** because the frontend (Streamlit, e.g. `localhost:8501`) and backend (FastAPI, e.g. `localhost:8000`) are now separate processes on different ports, the backend must explicitly allow the frontend's origin or every request from Streamlit will be silently blocked by the browser. Add this in `main.py`:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_methods=["*"],
    allow_headers=["*"],
)
```
This is easy to forget and shows up as a confusing, silent failure (requests just don't arrive) rather than a clear error — worth testing this specifically in Hour 9 rather than discovering it later.

**Migrations note:** for a course project scale, `Base.metadata.create_all(engine)` run once at backend startup is sufficient — no need for Alembic migrations. Mention this as a deliberate simplicity choice in the report if asked, not an oversight.

---

### 16. Build Prompts (continuing from v1's Prompts 1–9)

v1 already has Prompts 1–7 (skeleton, config, extractor, rules, scoring, Q&A, wiring) and Prompts 8–9 (OCR, Ollama static switch). These four replace/extend Prompts 8–9 for the v2 architecture and add the new backend pieces.

**Prompt 10 — Database models:**
```
Create backend/db.py with a SQLAlchemy engine pointed at DATABASE_URL from config.py (default
"sqlite:///./docmind.db"), a SessionLocal sessionmaker, and a get_db() dependency generator.
Create backend/models.py with SQLAlchemy ORM models: User (id, username unique, hashed_password,
created_at), Case (id, owner_id FK->User, title, created_at), Document (id, case_id FK->Case,
filename, raw_text, source_type), Fact (id, case_id FK->Case, document_id FK->Document, name, role,
claimed_time, claimed_location, notes, corroborated_by_witness bool), Contradiction (id, case_id
FK->Case, person, conflict, severity), SuspicionScore (id, case_id FK->Case, name, score,
reasons text storing JSON). Add a function init_db() that calls Base.metadata.create_all().
```

**Prompt 11 — Auth:**
```
Create backend/auth.py with: hash_password(password) and verify_password(password, hashed) using
passlib's CryptContext with bcrypt; create_access_token(user_id) returning a JWT (python-jose,
HS256, JWT_SECRET from config.py, 24-hour expiry); and get_current_user(token: str =
Depends(oauth2_scheme)) that decodes the token, loads the User from the database via get_db(),
and raises HTTPException(401) if the token is missing, expired, or the user doesn't exist.
Create backend/routes/auth_routes.py with POST /auth/signup (rejects duplicate usernames with 400)
and POST /auth/login (verifies password, returns {"access_token": ...} or 401 on failure).
```

**Prompt 12 — FastAPI case routes:**
```
Create backend/routes/case_routes.py with a FastAPI router protected by get_current_user on every
route:
- POST /cases: create a Case owned by current_user, body {title}
- GET /cases: list current_user's cases
- POST /cases/{id}/documents: accept a file upload, run ocr.extract_text_from_file() if not .txt,
  store as a Document row
- POST /cases/{id}/extract: for every Document in the case, call extractor.extract_facts(),
  store results as Fact rows (clear existing Facts for the case first, so re-running doesn't duplicate)
- POST /cases/{id}/analyze: load all Facts for the case, call rules.find_contradictions() and
  scoring.compute_suspicion_scores(), store as Contradiction and SuspicionScore rows (clearing
  existing ones first)
- GET /cases/{id}/results: return {facts, contradictions, scores} as JSON
- POST /cases/{id}/ask: body {question}, call qa.answer_question() with the case's facts/
  contradictions/scores as context, return {"answer": ...}
Every route must verify case.owner_id == current_user.id and return 404 if not, before doing
anything else. Create backend/main.py that creates the FastAPI app, adds CORS middleware allowing
http://localhost:8501, calls db.init_db() on startup, and includes both routers.
```

**Prompt 13 — LLM client with failover, and frontend rewrite:**
```
Create backend/llm_client.py with call_llm(prompt: str) -> str that tries a Gemini call first
(google-generativeai SDK, model gemini-1.5-flash, GEMINI_API_KEY from config.py) and, if it raises
any exception, logs a warning and retries the same prompt against a local Ollama model (ollama
package, model from OLLAMA_MODEL in config.py). If both fail, raise a clear LLMUnavailableError.
Update extractor.py and qa.py to call llm_client.call_llm() instead of calling Gemini directly.

Rewrite frontend/app.py as a Streamlit app that:
- Shows a login/signup form if no token is in st.session_state
- After login, stores the returned token and shows the main case UI
- Uses the `requests` library to call the backend (base URL from an environment variable or
  hardcoded http://localhost:8000), attaching Authorization: Bearer {token} on every call
- Lets the user create a case, upload documents, trigger extract/analyze, view results as tables,
  and ask questions
- Has a logout button that clears st.session_state
```

---

### 17. Demo Script (5-7 minutes)

Rehearse this exact sequence so the live demo doesn't improvise:

1. **Open with the framing sentence** (from Section 18) — say what's AI and what's infrastructure before touching the keyboard.
2. **Sign up** a fresh user on screen — shows auth is real, not decorative.
3. **Create a case**, upload the 3-4 sample documents (typed `.txt`), including one that's actually a scanned image — point out OCR converting it first.
4. **Run Extract** — narrate that this is one LLM call per document, converting prose into structured facts; show the resulting facts table.
5. **Run Analyze** — show the contradictions panel; read out the planted time contradiction and explain which rule caught it and why.
6. **Show the suspicion ranking** — point at the top suspect's reasons list, tie each point back to a specific rule.
7. **Ask a question** in the Q&A box (e.g. "who had the strongest motive and why?") — show the answer citing actual facts, not generic text.
8. **Trigger the failover live** — this is the strongest engineering beat: briefly show the Gemini key being invalid (or simulate a rate-limit), re-run extract or Q&A, and show it still works via Ollama. Narrate that this is what keeps the system alive if Gemini throttles mid-evaluation.
9. **Log out, log back in** — show the case is still there, proving persistence.
10. **Close** by restating the syllabus mapping table for 15-20 seconds — this is what the evaluator is actually scoring you against.

If time is short, steps 1, 4, 5, 6, 7, and 10 are the non-negotiable core; steps 2, 3, 8, 9 are the "stable shell" proof points to include only if the earlier ones went smoothly.

---

### 18. Report Framing

Opening framing to adapt:

*"DocMind separates an AI reasoning core from the infrastructure that makes it usable and persistent. The core — LLM-based fact extraction, rule-based contradiction detection, a suspicion-scoring reasoning layer, and grounded natural-language Q&A — is where the project's AI-syllabus content lives. Around that core, the system adds a FastAPI backend, a relational database for persistent multi-case storage, JWT-based user authentication, and automatic failover between a cloud LLM (Gemini) and a local model (Ollama) for resilience. These additions are presented as sound software engineering practice, not as additional AI content in themselves — the report is explicit about which parts of the system map to which syllabus units, and which parts exist purely to make the AI core stable and demoable."*

Keep the honesty from v1 about the scoring system (simplified point-system, not full Bayesian math) and extend the same honesty to the new parts: name the auth system as minimal-by-design, name the Ollama fallback as a resilience mechanism rather than an equivalent-quality alternative, and name the DB/API layer as supporting infrastructure rather than AI content.
