# DocMind: Case File Investigation Reasoning System
## Part 2: Technical Implementation Plan (v3.1 — AI Agent Execution Blueprint)

---

## 1. AI Coding Agent Execution Directives

> [!IMPORTANT]
> **Instructions for the AI Coding Agent:**
> 1. **Phase-Wise Execution:** Perform implementation phase by phase (Phase 1 through Phase 9) in exact sequential order. Do not skip phases.
> 2. **Verification Gate:** After completing each phase, run the phase verification check before proceeding to the next phase.
> 3. **No Placeholders:** All functions, routes, and UI components must be fully implemented with proper error handling and logging.
> 4. **STOP Before Testing:** After completing Phase 1 through Phase 8 (all code construction), **STOP and ask the user** to provide their `GEMINI_API_KEY` and `OLLAMA_MODEL` values. Update the `.env` file with the user-provided values. Only then proceed to Phase 9 (Testing).
> 5. **Phase 9 Self-Healing Loop:** Run the full `pytest` test suite. If any test fails, analyze the stack trace, fix the code, and re-run until 100% pass rate. Then start the backend + frontend and perform a manual smoke test.
> 6. **Create Multiple Sample Inputs:** Generate 5 realistic sample case documents in `data/` to support a compelling demo.

---

## 2. Directory Structure Blueprint

```
d:/DocMind/
├── data/
│   ├── police_report.txt
│   ├── witness_statement_1.txt
│   ├── witness_statement_2.txt
│   ├── alibi_log.txt
│   └── security_access_log.txt
├── backend/
│   ├── __init__.py
│   ├── config.py              # Settings: DB URL, JWT Secret, API keys
│   ├── db.py                  # SQLAlchemy engine & session factory
│   ├── models.py              # SQLAlchemy ORM models
│   ├── schemas.py             # Pydantic request/response schemas
│   ├── auth.py                # Password hashing, JWT token creation & auth dependency
│   ├── ocr.py                 # Text extraction engine (Tesseract OCR)
│   ├── llm_client.py          # Resilient LLM engine (Gemini + Ollama fallback)
│   ├── knowledge_base.py      # FOL Predicate data structures & Knowledge Base class
│   ├── extractor.py           # Structuring raw text into JSON facts via llm_client
│   ├── rules.py               # Iterative forward-chaining rules engine
│   ├── scoring.py             # Non-monotonic suspicion scoring engine
│   ├── qa.py                  # Context-grounded Q&A engine
│   ├── main.py                # FastAPI entry point, middleware, app startup
│   └── routes/
│       ├── __init__.py
│       ├── auth_routes.py     # /auth/signup, /auth/login
│       └── case_routes.py     # /cases, /documents, /extract, /analyze, /results, /ask
├── frontend/
│   └── app.py                 # Streamlit UI (HTTP Client to FastAPI)
├── tests/
│   ├── __init__.py
│   ├── test_knowledge_base.py # Unit tests for FOL predicate knowledge base
│   ├── test_rules.py          # Unit tests for iterative forward chaining engine
│   ├── test_scoring.py        # Unit tests for non-monotonic scoring engine
│   ├── test_extractor.py      # Unit tests for JSON parse error handling
│   ├── test_llm_client.py     # Unit tests for LLM fallback handling
│   └── test_api_routes.py     # Integration tests for FastAPI endpoints
├── .env                       # Environment config (user provides keys before testing)
├── docmind.db                 # SQLite database (generated on first run)
├── requirements.txt
└── README.md
```

---

## 3. Tech Stack & Environment Specification

* **Language:** Python 3.11+
* **Backend Framework:** FastAPI + Uvicorn
* **Database & ORM:** SQLite via SQLAlchemy
* **Authentication:** `passlib[bcrypt]` for password hashing, `python-jose` for JWT tokens
* **Frontend Framework:** Streamlit (pure HTTP client via `requests`)
* **OCR Tools:** `pytesseract`, `Pillow`, `pdf2image`
* **LLM Integrations:** `google-generativeai` (Cloud Gemini Flash) + `ollama` (Local fallback)
* **Environment Configuration:** `python-dotenv`
* **Testing Engine:** `pytest`, `httpx`

---

## 4. Phase-Wise Implementation Breakdown

---

### PHASE 1: Infrastructure, Virtual Environment & Config

> [!IMPORTANT]
> **FIRST STEP — Create a Python Virtual Environment.**
> All Python dependencies MUST be installed inside a virtual environment, NOT globally.
> The agent must create the venv, activate it, and install `requirements.txt` inside it before writing any other code.

#### 1.0 Create Virtual Environment & Install Dependencies

Run these commands in order from the project root (`d:/DocMind/`):

```bash
# Step 1: Create a Python virtual environment named "venv" inside the project
python -m venv venv

# Step 2: Activate the virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Windows (CMD):
# venv\Scripts\activate.bat
# On Linux/Mac:
# source venv/bin/activate

# Step 3: Verify activation (should show the venv Python path)
python --version
where python

# Step 4: Install all project dependencies inside the venv
pip install -r requirements.txt
```

> [!WARNING]
> **Every subsequent command** (`pytest`, `uvicorn`, `streamlit`, etc.) in ALL remaining phases must be run **inside this activated virtual environment**. If the terminal session resets, re-activate the venv with `.\venv\Scripts\Activate.ps1` before running any command.

#### 1.1 `requirements.txt`
```text
fastapi>=0.100.0
uvicorn[standard]>=0.22.0
sqlalchemy>=2.0.0
passlib[bcrypt]>=1.7.4
python-jose[cryptography]>=3.3.0
python-multipart>=0.0.6
python-dotenv>=1.0.0
requests>=2.31.0
streamlit>=1.25.0
google-generativeai>=0.3.0
ollama>=0.1.0
pytesseract>=0.3.10
Pillow>=9.5.0
pdf2image>=1.16.3
pytest>=7.4.0
httpx>=0.24.1
```

#### 1.2 `.env`

> [!IMPORTANT]
> Leave `GEMINI_API_KEY` and `OLLAMA_MODEL` **empty**. The user will provide these values after all code is written and before the testing phase begins.

```ini
GEMINI_API_KEY=
OLLAMA_MODEL=
JWT_SECRET=docmind_secret_key_sem6_ai_project_2026
DATABASE_URL=sqlite:///./docmind.db
```

#### 1.3 `backend/__init__.py`
```python
# DocMind Backend Package
```

#### 1.4 `backend/config.py`
```python
import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
JWT_SECRET = os.getenv("JWT_SECRET", "default_secret_key")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./docmind.db")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours
```

* **Phase 1 Verification Gate:** Verify venv is active (`where python` shows venv path), all pip packages installed without errors, and `python -c "from backend.config import GEMINI_API_KEY; print('Config OK')"` runs successfully.

---

### PHASE 2: Database Layer & Data Models

#### 2.1 `backend/db.py`
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from backend.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from backend.models import User, Case, Document, Fact, Contradiction, SuspicionScore
    Base.metadata.create_all(bind=engine)
```

#### 2.2 `backend/models.py`
```python
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.db import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    cases = relationship("Case", back_populates="owner")

class Case(Base):
    __tablename__ = "cases"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    owner = relationship("User", back_populates="cases")
    documents = relationship("Document", back_populates="case", cascade="all, delete-orphan")
    facts = relationship("Fact", back_populates="case", cascade="all, delete-orphan")
    contradictions = relationship("Contradiction", back_populates="case", cascade="all, delete-orphan")
    suspicion_scores = relationship("SuspicionScore", back_populates="case", cascade="all, delete-orphan")

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    filename = Column(String, nullable=False)
    raw_text = Column(Text, nullable=False)
    source_type = Column(String, nullable=False)  # "txt" or "ocr"
    case = relationship("Case", back_populates="documents")

class Fact(Base):
    __tablename__ = "facts"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    claimed_time = Column(String, nullable=True)
    claimed_location = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    corroborated_by_witness = Column(Boolean, default=False)
    case = relationship("Case", back_populates="facts")

class Contradiction(Base):
    __tablename__ = "contradictions"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    person = Column(String, nullable=False)
    conflict = Column(Text, nullable=False)
    severity = Column(String, default="HIGH")
    case = relationship("Case", back_populates="contradictions")

class SuspicionScore(Base):
    __tablename__ = "suspicion_scores"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    name = Column(String, nullable=False)
    score = Column(Integer, default=0)
    reasons = Column(Text, nullable=False)  # JSON-encoded list of reason strings
    case = relationship("Case", back_populates="suspicion_scores")
```

#### 2.3 `backend/schemas.py`
```python
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    created_at: datetime
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class CaseCreate(BaseModel):
    title: str

class CaseResponse(BaseModel):
    id: int
    owner_id: int
    title: str
    created_at: datetime
    class Config:
        from_attributes = True

class FactSchema(BaseModel):
    name: str
    role: str
    claimed_time: Optional[str] = None
    claimed_location: Optional[str] = None
    notes: Optional[str] = None
    corroborated_by_witness: bool = False

class ContradictionSchema(BaseModel):
    person: str
    conflict: str
    severity: str = "HIGH"

class SuspicionScoreSchema(BaseModel):
    name: str
    score: int
    reasons: List[str]

class QuestionRequest(BaseModel):
    question: str

class QAResponse(BaseModel):
    answer: str
```

* **Phase 2 Verification Gate:** Run `python -c "from backend.db import init_db; init_db(); print('DB OK')"` and verify `docmind.db` file is created.

---

### PHASE 3: Auth & Security Engine

#### 3.1 `backend/auth.py`
```python
from datetime import datetime, timedelta
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from backend.config import JWT_SECRET, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from backend.db import get_db
from backend.models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(user_id: int) -> str:
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {"sub": str(user_id), "exp": expire}
    return jwt.encode(to_encode, JWT_SECRET, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user
```

#### 3.2 `backend/routes/__init__.py`
```python
# DocMind Routes Package
```

#### 3.3 `backend/routes/auth_routes.py`
```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.db import get_db
from backend.models import User
from backend.schemas import UserCreate, UserResponse, Token
from backend.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup(user_in: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == user_in.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already registered")
    user = User(username=user_in.username, hashed_password=hash_password(user_in.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.post("/login", response_model=Token)
def login(user_in: UserCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == user_in.username).first()
    if not user or not verify_password(user_in.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_access_token(user_id=user.id)
    return {"access_token": token, "token_type": "bearer"}
```

* **Phase 3 Verification Gate:** Write a quick test script that calls signup + login and verifies a JWT token is returned.

---

### PHASE 4: AI Core — FOL Knowledge Base, Perception & Symbolic Logic

This is the most critical phase — it contains all the AI-syllabus modules.

#### 4.1 `backend/knowledge_base.py` — Formal FOL Predicate Knowledge Representation (Unit 4)
```python
"""
Formal First-Order Logic (FOL) Predicate Knowledge Representation.
Satisfies Unit 4: Knowledge Representation & Logical Agents.

Predicates represent domain assertions:
  ClaimedLocation(Person, Location, Time)
  HasMotive(Person, MotiveDescription)
  Corroborated(Person, WitnessName)
  HasAccess(Person, AccessType)
  Unreliable(Person)           -- derived by inference
  HighRisk(Person)             -- derived by inference
  Uncorroborated(Person)       -- derived by inference
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Predicate:
    """A single FOL predicate representing a domain assertion."""
    predicate_type: str        # e.g. "ClaimedLocation", "HasMotive", "Unreliable"
    subject: str               # The primary entity (person name)
    arguments: Dict[str, Any]  # Additional typed arguments
    source: str = "extracted"  # "extracted" = from LLM, "derived" = from inference engine
    
    def __eq__(self, other):
        if not isinstance(other, Predicate):
            return False
        return (self.predicate_type == other.predicate_type and
                self.subject == other.subject and
                self.arguments == other.arguments)
    
    def __hash__(self):
        return hash((self.predicate_type, self.subject, str(sorted(self.arguments.items()))))
    
    def __repr__(self):
        args = ", ".join(f'{k}="{v}"' for k, v in self.arguments.items())
        return f'{self.predicate_type}("{self.subject}", {args})'


class KnowledgeBase:
    """
    A queryable collection of FOL predicates.
    Supports adding new predicates, querying by type/subject, 
    and checking for existence of specific predicate patterns.
    """
    def __init__(self):
        self.predicates: List[Predicate] = []
        self._predicate_set: set = set()  # for O(1) duplicate checking
    
    def add(self, predicate: Predicate) -> bool:
        """Add a predicate. Returns True if it was new (not a duplicate)."""
        if predicate in self._predicate_set:
            return False
        self.predicates.append(predicate)
        self._predicate_set.add(predicate)
        return True
    
    def query(self, predicate_type: str, subject: Optional[str] = None) -> List[Predicate]:
        """Query predicates by type and optionally by subject."""
        results = [p for p in self.predicates if p.predicate_type == predicate_type]
        if subject:
            results = [p for p in results if p.subject.lower() == subject.lower()]
        return results
    
    def exists(self, predicate_type: str, subject: str) -> bool:
        """Check if a predicate of given type exists for a subject."""
        return any(
            p.predicate_type == predicate_type and p.subject.lower() == subject.lower()
            for p in self.predicates
        )
    
    def get_derived(self) -> List[Predicate]:
        """Return only predicates that were derived by inference (not extracted)."""
        return [p for p in self.predicates if p.source == "derived"]
    
    def get_all_subjects(self) -> List[str]:
        """Return unique list of all subjects in the knowledge base."""
        seen = set()
        result = []
        for p in self.predicates:
            if p.subject not in seen:
                seen.add(p.subject)
                result.append(p.subject)
        return result
    
    def size(self) -> int:
        return len(self.predicates)


def facts_to_predicates(facts: List[Dict[str, Any]]) -> KnowledgeBase:
    """
    Convert raw extracted fact dicts into formal FOL predicates 
    and populate a KnowledgeBase.
    """
    kb = KnowledgeBase()
    
    for f in facts:
        person = f.get("name", "Unknown")
        role = f.get("role", "Witness")
        
        # Predicate: Role assignment
        kb.add(Predicate("Role", person, {"role": role}, source="extracted"))
        
        # Predicate: Claimed location at time
        if f.get("claimed_time") and f.get("claimed_location"):
            kb.add(Predicate("ClaimedLocation", person, {
                "location": f["claimed_location"],
                "time": f["claimed_time"]
            }, source="extracted"))
        
        # Predicate: Has motive
        notes = (f.get("notes") or "").lower()
        motive_keywords = ["motive", "debt", "argument", "grudge", "revenge", "financial", "stole"]
        if any(kw in notes for kw in motive_keywords):
            kb.add(Predicate("HasMotive", person, {"description": f.get("notes", "")}, source="extracted"))
        
        # Predicate: Has access
        access_keywords = ["key", "access", "keycard", "badge", "entry", "password"]
        if any(kw in notes for kw in access_keywords):
            kb.add(Predicate("HasAccess", person, {"description": f.get("notes", "")}, source="extracted"))
        
        # Predicate: Corroborated
        if f.get("corroborated_by_witness") is True:
            kb.add(Predicate("Corroborated", person, {}, source="extracted"))
    
    return kb
```

#### 4.2 `backend/ocr.py`
```python
import os
import io
import logging
from PIL import Image

logger = logging.getLogger("DocMind-OCR")

def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    """Extract text from uploaded file. Plain text returned directly; images/PDFs go through OCR."""
    ext = os.path.splitext(filename)[1].lower()
    
    if ext in [".txt", ".log"]:
        return file_bytes.decode("utf-8", errors="ignore")

    if ext in [".png", ".jpg", ".jpeg"]:
        import pytesseract
        image = Image.open(io.BytesIO(file_bytes))
        text = pytesseract.image_to_string(image)
        logger.info(f"OCR extracted {len(text)} chars from image {filename}")
        return text

    if ext == ".pdf":
        import pytesseract
        from pdf2image import convert_from_bytes
        images = convert_from_bytes(file_bytes)
        text_pages = [pytesseract.image_to_string(img) for img in images]
        combined = "\n--- PAGE BREAK ---\n".join(text_pages)
        logger.info(f"OCR extracted {len(combined)} chars from {len(images)} PDF pages in {filename}")
        return combined

    raise ValueError(f"Unsupported file format: {ext}")
```

#### 4.3 `backend/llm_client.py`
```python
import logging
from backend.config import GEMINI_API_KEY, OLLAMA_MODEL

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DocMind-LLM")


class LLMUnavailableError(RuntimeError):
    """Raised when both primary Gemini and fallback Ollama LLMs are unavailable."""
    pass


def call_llm(prompt: str) -> str:
    """
    Resilient LLM call with automatic failover.
    Tries Google Gemini first; falls back to local Ollama on any failure.
    """
    # Attempt 1: Google Gemini (primary)
    if GEMINI_API_KEY and GEMINI_API_KEY.strip():
        try:
            import google.generativeai as genai
            genai.configure(api_key=GEMINI_API_KEY)
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(prompt)
            if response and response.text:
                logger.info("LLM response received from Gemini (primary)")
                return response.text
        except Exception as e:
            logger.warning(f"Primary Gemini API failed: {e}. Initiating Ollama fallback.")

    # Attempt 2: Local Ollama (fallback)
    ollama_model = OLLAMA_MODEL if OLLAMA_MODEL and OLLAMA_MODEL.strip() else "llama3.2:3b"
    try:
        import ollama
        response = ollama.chat(
            model=ollama_model,
            messages=[{"role": "user", "content": prompt}]
        )
        logger.info("LLM response received from Ollama (fallback)")
        return response["message"]["content"]
    except Exception as e2:
        logger.error(f"Local Ollama fallback also failed: {e2}")
        raise LLMUnavailableError(
            "Both primary Gemini and local Ollama LLMs are unavailable. "
            "Ensure GEMINI_API_KEY is set in .env or Ollama is running locally."
        ) from e2
```

#### 4.4 `backend/extractor.py` — (Bug 1 Fixed: added missing logger)
```python
import json
import re
import logging
from typing import List, Dict, Any
from backend.llm_client import call_llm

logger = logging.getLogger("DocMind-Extractor")

EXTRACTION_PROMPT_TEMPLATE = """
You are an expert criminal investigation AI parser. Analyze the following document text and extract all key entities and factual claims.

Return ONLY a valid JSON array of objects. Do not include markdown code block formatting or any commentary outside the JSON.
Each object must have these exact keys:
- "name": String (Person's full name)
- "role": String (one of: "Suspect", "Witness", or "Victim")
- "claimed_time": String or null (Timestamp or time range mentioned for this person)
- "claimed_location": String or null (Location claimed or observed for this person)
- "notes": String (Summary of their statement, motive, alibi, or key claims)
- "corroborated_by_witness": Boolean (true if another independent person/source corroborates this claim in the document, else false)

Extract ALL persons mentioned. If a person is mentioned multiple times at different times/locations, create separate entries.

Document Content:
---
{document_text}
---
"""


def extract_facts(document_text: str) -> List[Dict[str, Any]]:
    """Extract structured facts from document text using the LLM."""
    prompt = EXTRACTION_PROMPT_TEMPLATE.format(document_text=document_text)
    raw_response = call_llm(prompt)

    # Clean markdown code fences if present
    cleaned = re.sub(r"```json\s*", "", raw_response)
    cleaned = re.sub(r"```\s*", "", cleaned).strip()

    try:
        facts = json.loads(cleaned)
        if isinstance(facts, list):
            logger.info(f"Successfully extracted {len(facts)} facts from document")
            return facts
        else:
            logger.warning(f"LLM returned non-list JSON: {type(facts)}")
            return []
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM JSON extraction: {e}. Raw response: {raw_response[:500]}")
        return []
```

#### 4.5 `backend/rules.py` — Iterative Forward Chaining Engine (Improvement 1 + 3)
```python
"""
Iterative Forward-Chaining Production Rules Engine.
Satisfies Unit 4 & Unit 5 (Forward Chaining Logic).

Rules fire in a loop until FIXPOINT — no new facts or contradictions can be derived.
Derived facts (e.g., Unreliable, HighRisk) feed back as inputs for subsequent iterations.
"""
import logging
from typing import List, Dict, Any
from backend.knowledge_base import KnowledgeBase, Predicate, facts_to_predicates

logger = logging.getLogger("DocMind-Rules")

MAX_ITERATIONS = 10  # Safety cap to prevent infinite loops


def find_contradictions(facts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Run iterative forward chaining over extracted facts.
    
    Returns:
        dict with keys:
        - "contradictions": list of contradiction dicts
        - "derived_facts": list of derived predicate descriptions
        - "iterations": number of inference iterations until fixpoint
        - "kb": the final KnowledgeBase object (for scoring)
    """
    kb = facts_to_predicates(facts)
    contradictions = []
    contradiction_set = set()  # dedup contradictions
    iteration = 0

    changed = True
    while changed and iteration < MAX_ITERATIONS:
        changed = False
        iteration += 1
        logger.info(f"Forward chaining iteration {iteration}, KB size: {kb.size()}")

        # ------ RULE 1: Time-Location Contradiction ------
        # IF ClaimedLocation(P, L1, T) AND ClaimedLocation(P, L2, T) AND L1 != L2
        # THEN Contradiction(P, "time-location conflict")
        all_locations = kb.query("ClaimedLocation")
        persons_locs = {}
        for pred in all_locations:
            person = pred.subject
            if person not in persons_locs:
                persons_locs[person] = []
            persons_locs[person].append(pred)

        for person, loc_preds in persons_locs.items():
            for i in range(len(loc_preds)):
                for j in range(i + 1, len(loc_preds)):
                    t1 = loc_preds[i].arguments.get("time", "").lower()
                    t2 = loc_preds[j].arguments.get("time", "").lower()
                    l1 = loc_preds[i].arguments.get("location", "").lower()
                    l2 = loc_preds[j].arguments.get("location", "").lower()

                    if t1 and t2 and t1 == t2 and l1 != l2:
                        conflict_key = (person, t1, l1, l2)
                        if conflict_key not in contradiction_set:
                            contradiction_set.add(conflict_key)
                            contradictions.append({
                                "person": person,
                                "conflict": f"Conflicting location claims at time '{loc_preds[i].arguments['time']}': "
                                            f"stated at both '{loc_preds[i].arguments['location']}' and '{loc_preds[j].arguments['location']}'.",
                                "severity": "CRITICAL"
                            })
                            changed = True

        # ------ RULE 2: Witness Cross-Contradiction → Derived Unreliable ------
        # IF two different persons both have ClaimedLocation for a THIRD person at same time but different locations
        # THEN Unreliable(both witnesses)
        for f1 in facts:
            for f2 in facts:
                if f1.get("name") != f2.get("name") and f1.get("role") != f2.get("role"):
                    t1 = (f1.get("claimed_time") or "").lower()
                    t2 = (f2.get("claimed_time") or "").lower()
                    if t1 and t2 and t1 == t2:
                        n1_in_f2 = f1.get("name", "").lower() in (f2.get("notes") or "").lower()
                        if n1_in_f2:
                            loc1 = (f1.get("claimed_location") or "").lower()
                            if loc1 and loc1 not in (f2.get("notes") or "").lower():
                                conflict_key2 = ("cross", f1.get("name"), f2.get("name"))
                                if conflict_key2 not in contradiction_set:
                                    contradiction_set.add(conflict_key2)
                                    contradictions.append({
                                        "person": f1.get("name"),
                                        "conflict": f"Witness {f2.get('name')}'s statement conflicts with "
                                                    f"{f1.get('name')}'s claimed location at {f1.get('claimed_time')}.",
                                        "severity": "HIGH"
                                    })
                                    # DERIVED FACT: Flag conflicting witness as potentially unreliable
                                    if kb.add(Predicate("Unreliable", f2.get("name"), 
                                              {"reason": f"Contradicts {f1.get('name')}'s statement"}, source="derived")):
                                        changed = True
                                        logger.info(f"DERIVED: Unreliable({f2.get('name')})")

        # ------ RULE 3: Uncorroborated Alibi → Derived Uncorroborated ------
        # IF Role(P, "Suspect") AND NOT Corroborated(P)
        # THEN Uncorroborated(P)
        for pred in kb.query("Role"):
            if pred.arguments.get("role", "").lower() == "suspect":
                person = pred.subject
                if not kb.exists("Corroborated", person) and not kb.exists("Uncorroborated", person):
                    if kb.add(Predicate("Uncorroborated", person, {}, source="derived")):
                        changed = True
                        logger.info(f"DERIVED: Uncorroborated({person})")

        # ------ RULE 4: Motive + Access → Derived HighRisk ------
        # IF HasMotive(P, _) AND HasAccess(P, _)
        # THEN HighRisk(P)
        for pred in kb.query("HasMotive"):
            person = pred.subject
            if kb.exists("HasAccess", person) and not kb.exists("HighRisk", person):
                if kb.add(Predicate("HighRisk", person, 
                          {"reason": "Has both motive and direct access"}, source="derived")):
                    changed = True
                    logger.info(f"DERIVED: HighRisk({person})")

        # ------ RULE 5: Unreliable Corroboration Discount ------
        # IF Corroborated(P) AND the corroborating witness is Unreliable
        # THEN DiscountedCorroboration(P)
        for pred in kb.query("Corroborated"):
            person = pred.subject
            # Check if any witness who mentioned corroboration is now unreliable
            for f in facts:
                if f.get("name") != person and f.get("corroborated_by_witness") is False:
                    if f.get("name") and kb.exists("Unreliable", f.get("name")):
                        if not kb.exists("DiscountedCorroboration", person):
                            if kb.add(Predicate("DiscountedCorroboration", person,
                                      {"reason": f"Corroborating witness {f.get('name')} flagged as unreliable"},
                                      source="derived")):
                                changed = True
                                logger.info(f"DERIVED: DiscountedCorroboration({person})")

    logger.info(f"Forward chaining completed in {iteration} iterations. "
                f"KB final size: {kb.size()}, Contradictions: {len(contradictions)}, "
                f"Derived facts: {len(kb.get_derived())}")

    derived_descriptions = [repr(p) for p in kb.get_derived()]

    return {
        "contradictions": contradictions,
        "derived_facts": derived_descriptions,
        "iterations": iteration,
        "kb": kb
    }
```

#### 4.6 `backend/scoring.py` — (Bug 2 Fixed: dedup guard for all reason categories)
```python
"""
Non-Monotonic Suspicion Scoring Engine.
Satisfies Unit 6: Reasoning Under Uncertainty / Non-Monotonic Reasoning.

Score increases with contradictions/motives and RETRACTS with witness corroboration.
Uses the KnowledgeBase from the rules engine to access derived facts.
"""
import json
import logging
from typing import List, Dict, Any
from backend.knowledge_base import KnowledgeBase

logger = logging.getLogger("DocMind-Scoring")


def compute_suspicion_scores(
    facts: List[Dict[str, Any]],
    contradictions: List[Dict[str, Any]],
    kb: KnowledgeBase = None
) -> List[Dict[str, Any]]:
    """
    Compute non-monotonic suspicion scores using facts, contradictions, and derived KB predicates.
    """
    scores = {}
    reasons = {}
    applied_categories = {}  # BUG FIX: Track applied reason categories per person to prevent duplicates

    for f in facts:
        person = f.get("name")
        role = f.get("role", "Witness")
        if not person:
            continue

        if person not in scores:
            scores[person] = 0
            reasons[person] = []
            applied_categories[person] = set()

        notes = (f.get("notes") or "").lower()

        # Rule: Suspect Base Weight (applied ONCE per person)
        if role.lower() == "suspect" and "base_suspect" not in applied_categories[person]:
            scores[person] += 1
            reasons[person].append("Base suspect designation (+1)")
            applied_categories[person].add("base_suspect")

        # Rule: Identified Motive / Access (applied ONCE per person) — BUG 2 FIX
        motive_keywords = ["motive", "stole", "key", "access", "debt", "argument", "grudge"]
        if any(w in notes for w in motive_keywords) and "motive_access" not in applied_categories[person]:
            scores[person] += 2
            reasons[person].append("Identified motive or direct access mentioned (+2)")
            applied_categories[person].add("motive_access")

        # Rule: Non-Monotonic Retraction — Corroboration reduces suspicion (applied ONCE)
        if f.get("corroborated_by_witness") is True and "corroborated" not in applied_categories[person]:
            scores[person] -= 2
            reasons[person].append("Alibi/statement corroborated by independent witness (-2)")
            applied_categories[person].add("corroborated")
        elif role.lower() == "suspect" and "uncorroborated" not in applied_categories[person]:
            if not f.get("corroborated_by_witness"):
                scores[person] += 1
                reasons[person].append("Uncorroborated claim (+1)")
                applied_categories[person].add("uncorroborated")

    # Contradiction Penalties (each unique contradiction adds +3)
    seen_contradictions = set()
    for c in contradictions:
        person = c.get("person")
        conflict_key = (person, c.get("conflict"))
        if person in scores and conflict_key not in seen_contradictions:
            seen_contradictions.add(conflict_key)
            scores[person] += 3
            reasons[person].append(f"Contradiction detected: {c.get('conflict')} (+3)")

    # Use derived KB facts if available
    if kb:
        for person in scores:
            # HighRisk derived fact bonus (applied ONCE)
            if kb.exists("HighRisk", person) and "high_risk" not in applied_categories.get(person, set()):
                scores[person] += 1
                reasons[person].append("Derived inference: HighRisk — has both motive and access (+1)")
                applied_categories[person].add("high_risk")

            # Discounted corroboration: partially reverse corroboration retraction
            if kb.exists("DiscountedCorroboration", person) and "discount_corr" not in applied_categories.get(person, set()):
                scores[person] += 1
                reasons[person].append("Corroborating witness flagged as Unreliable — partial retraction reversal (+1)")
                applied_categories[person].add("discount_corr")

    # Build result, floor scores at 0
    result = []
    for person in scores:
        result.append({
            "name": person,
            "score": max(0, scores[person]),
            "reasons": json.dumps(reasons[person])
        })

    result.sort(key=lambda x: x["score"], reverse=True)
    logger.info(f"Suspicion scores computed for {len(result)} persons")
    return result
```

#### 4.7 `backend/qa.py`
```python
import logging
from typing import List, Dict, Any
from backend.llm_client import call_llm

logger = logging.getLogger("DocMind-QA")

QA_PROMPT_TEMPLATE = """
You are DocMind, an intelligent AI case file investigation assistant.
Answer the investigator's question strictly based on the provided Case Facts and Contradictions.
Do NOT invent information outside this context. If the answer cannot be determined from the given facts, say so.

Case Facts Knowledge Base:
{facts_str}

Detected Contradictions:
{contradictions_str}

Derived Inferences:
{derived_str}

Investigator Question: {question}

Provide a concise, direct, and logically reasoned answer citing specific facts or contradictions.
"""


def answer_question(
    question: str,
    facts: List[Dict[str, Any]],
    contradictions: List[Dict[str, Any]],
    derived_facts: List[str] = None
) -> str:
    """Answer investigator's question using case facts, contradictions, and derived inferences."""
    facts_str = "\n".join([
        f"- {f.get('name')} ({f.get('role')}): Time={f.get('claimed_time')}, "
        f"Loc={f.get('claimed_location')}, Notes={f.get('notes')}"
        for f in facts
    ])
    contradictions_str = "\n".join([
        f"- {c.get('person')}: {c.get('conflict')} [Severity: {c.get('severity')}]"
        for c in contradictions
    ])
    derived_str = "\n".join([f"- {d}" for d in (derived_facts or [])])

    prompt = QA_PROMPT_TEMPLATE.format(
        facts_str=facts_str or "No facts recorded.",
        contradictions_str=contradictions_str or "No contradictions detected.",
        derived_str=derived_str or "No derived inferences.",
        question=question
    )
    logger.info(f"Q&A query: {question}")
    return call_llm(prompt)
```

* **Phase 4 Verification Gate:** Run a standalone test that creates a KnowledgeBase, adds predicates, runs `find_contradictions` on mock facts, and computes scores.

---

### PHASE 5: FastAPI REST API & Endpoint Wiring

#### 5.1 `backend/routes/case_routes.py`
```python
import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import User, Case, Document, Fact, Contradiction, SuspicionScore
from backend.schemas import CaseCreate, CaseResponse, QuestionRequest, QAResponse
from backend.auth import get_current_user
from backend.ocr import extract_text_from_file
from backend.extractor import extract_facts
from backend.rules import find_contradictions
from backend.scoring import compute_suspicion_scores
from backend.qa import answer_question

router = APIRouter(prefix="/cases", tags=["Cases"])


def get_user_case(case_id: int, user_id: int, db: Session) -> Case:
    """Verify case exists and belongs to the current user."""
    case = db.query(Case).filter(Case.id == case_id, Case.owner_id == user_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found or access denied")
    return case


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
def create_case(case_in: CaseCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = Case(title=case_in.title, owner_id=current_user.id)
    db.add(case)
    db.commit()
    db.refresh(case)
    return case


@router.get("", response_model=List[CaseResponse])
def list_cases(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Case).filter(Case.owner_id == current_user.id).all()


@router.post("/{case_id}/documents")
def upload_document(case_id: int, file: UploadFile = File(...),
                    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = get_user_case(case_id, current_user.id, db)
    contents = file.file.read()
    raw_text = extract_text_from_file(contents, file.filename)
    source_type = "txt" if file.filename.lower().endswith(".txt") else "ocr"

    doc = Document(case_id=case.id, filename=file.filename, raw_text=raw_text, source_type=source_type)
    db.add(doc)
    db.commit()
    return {"message": "Document uploaded successfully", "filename": file.filename, "text_length": len(raw_text)}


@router.post("/{case_id}/extract")
def trigger_extraction(case_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = get_user_case(case_id, current_user.id, db)
    # Clear existing facts (idempotent re-run)
    db.query(Fact).filter(Fact.case_id == case.id).delete()

    extracted_count = 0
    for doc in case.documents:
        raw_facts = extract_facts(doc.raw_text)
        for f in raw_facts:
            fact_row = Fact(
                case_id=case.id,
                document_id=doc.id,
                name=f.get("name", "Unknown"),
                role=f.get("role", "Witness"),
                claimed_time=f.get("claimed_time"),
                claimed_location=f.get("claimed_location"),
                notes=f.get("notes"),
                corroborated_by_witness=f.get("corroborated_by_witness", False)
            )
            db.add(fact_row)
            extracted_count += 1

    db.commit()
    return {"message": "Extraction complete", "facts_extracted": extracted_count}


@router.post("/{case_id}/analyze")
def trigger_analysis(case_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = get_user_case(case_id, current_user.id, db)

    # Clear existing results (idempotent re-run)
    db.query(Contradiction).filter(Contradiction.case_id == case.id).delete()
    db.query(SuspicionScore).filter(SuspicionScore.case_id == case.id).delete()

    facts_data = [
        {
            "name": f.name, "role": f.role, "claimed_time": f.claimed_time,
            "claimed_location": f.claimed_location, "notes": f.notes,
            "corroborated_by_witness": f.corroborated_by_witness
        }
        for f in case.facts
    ]

    # Run iterative forward chaining
    engine_result = find_contradictions(facts_data)
    contradiction_results = engine_result["contradictions"]
    derived_facts = engine_result["derived_facts"]
    kb = engine_result["kb"]
    iterations = engine_result["iterations"]

    for c in contradiction_results:
        db.add(Contradiction(case_id=case.id, person=c["person"], conflict=c["conflict"], severity=c["severity"]))

    # Run non-monotonic scoring with KB
    score_results = compute_suspicion_scores(facts_data, contradiction_results, kb=kb)
    for s in score_results:
        db.add(SuspicionScore(case_id=case.id, name=s["name"], score=s["score"], reasons=s["reasons"]))

    db.commit()
    return {
        "message": "Analysis complete",
        "contradictions_found": len(contradiction_results),
        "scores_computed": len(score_results),
        "derived_facts": derived_facts,
        "inference_iterations": iterations
    }


@router.get("/{case_id}/results")
def get_results(case_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = get_user_case(case_id, current_user.id, db)

    facts = [{"name": f.name, "role": f.role, "claimed_time": f.claimed_time,
              "claimed_location": f.claimed_location, "notes": f.notes,
              "corroborated": f.corroborated_by_witness} for f in case.facts]
    contradictions = [{"person": c.person, "conflict": c.conflict, "severity": c.severity}
                      for c in case.contradictions]
    scores = [{"name": s.name, "score": s.score, "reasons": json.loads(s.reasons)}
              for s in case.suspicion_scores]

    return {"facts": facts, "contradictions": contradictions, "scores": scores}


@router.post("/{case_id}/ask", response_model=QAResponse)
def ask_case_question(case_id: int, req: QuestionRequest,
                      current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = get_user_case(case_id, current_user.id, db)
    facts_data = [{"name": f.name, "role": f.role, "claimed_time": f.claimed_time,
                   "claimed_location": f.claimed_location, "notes": f.notes} for f in case.facts]
    contradiction_data = [{"person": c.person, "conflict": c.conflict, "severity": c.severity}
                          for c in case.contradictions]

    answer = answer_question(req.question, facts_data, contradiction_data)
    return {"answer": answer}
```

#### 5.2 `backend/main.py`
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.db import init_db
from backend.routes.auth_routes import router as auth_router
from backend.routes.case_routes import router as case_router

app = FastAPI(title="DocMind API", version="3.1", description="Intelligent Case File Investigation Reasoning System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    init_db()

app.include_router(auth_router)
app.include_router(case_router)

@app.get("/")
def root():
    return {"message": "DocMind Reasoning System API v3.1 is running."}
```

* **Phase 5 Verification Gate:** Run `uvicorn backend.main:app --port 8000` and test `GET /` returns success.

---

### PHASE 6: Frontend Development (Streamlit UI)

#### 6.1 `frontend/app.py`
```python
import streamlit as st
import requests
import json

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="DocMind — Case File Investigation AI", layout="wide")

if "token" not in st.session_state:
    st.session_state["token"] = None
if "current_case_id" not in st.session_state:
    st.session_state["current_case_id"] = None


def get_headers():
    return {"Authorization": f"Bearer {st.session_state['token']}"}


st.title("🔍 DocMind: Intelligent Case File Investigation System")
st.caption("Hybrid AI Expert System — LLM Perception + Forward Chaining + Non-Monotonic Reasoning")

# ===== AUTH UI =====
if not st.session_state["token"]:
    st.markdown("### 🔐 Authentication")
    auth_mode = st.radio("Choose Action", ["Login", "Sign Up"], horizontal=True)
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Submit", use_container_width=True):
        endpoint = "/auth/login" if auth_mode == "Login" else "/auth/signup"
        try:
            res = requests.post(f"{API_BASE}{endpoint}", json={"username": username, "password": password})
            if res.status_code == 200 and auth_mode == "Login":
                st.session_state["token"] = res.json()["access_token"]
                st.success("✅ Login Successful!")
                st.rerun()
            elif res.status_code == 201 and auth_mode == "Sign Up":
                st.success("✅ Account created! Please log in.")
            else:
                st.error(f"❌ {res.json().get('detail', 'Authentication failed')}")
        except requests.ConnectionError:
            st.error("❌ Cannot connect to backend. Ensure the FastAPI server is running on port 8000.")
    st.stop()

# ===== SIDEBAR: LOGOUT & CASE MANAGEMENT =====
st.sidebar.markdown("### 👤 Session Active")
if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state["token"] = None
    st.session_state["current_case_id"] = None
    st.rerun()

st.sidebar.divider()
st.sidebar.header("📁 Case Management")

try:
    cases_res = requests.get(f"{API_BASE}/cases", headers=get_headers())
    cases = cases_res.json() if cases_res.status_code == 200 else []
except requests.ConnectionError:
    cases = []
    st.sidebar.error("Backend connection lost.")

case_titles = {c["id"]: c["title"] for c in cases}
if cases:
    selected_case_id = st.sidebar.selectbox(
        "Select Active Case",
        options=list(case_titles.keys()),
        format_func=lambda x: case_titles[x]
    )
    st.session_state["current_case_id"] = selected_case_id
else:
    st.session_state["current_case_id"] = None

new_case_title = st.sidebar.text_input("New Case Title")
if st.sidebar.button("➕ Create Case", use_container_width=True):
    if new_case_title:
        res = requests.post(f"{API_BASE}/cases", json={"title": new_case_title}, headers=get_headers())
        if res.status_code == 201:
            st.sidebar.success("✅ Case Created!")
            st.rerun()

if not st.session_state["current_case_id"]:
    st.info("📂 Please create or select a case from the sidebar to begin investigation.")
    st.stop()

case_id = st.session_state["current_case_id"]
st.header(f"🗂️ Investigation: {case_titles.get(case_id, 'Unknown Case')}")

# ===== DOCUMENT UPLOAD & PIPELINE =====
col1, col2, col3 = st.columns(3)
with col1:
    st.subheader("📄 Upload Evidence")
    uploaded_file = st.file_uploader("Upload (.txt, .png, .pdf)", type=["txt", "png", "pdf", "jpg"])
    if uploaded_file and st.button("⬆️ Upload Document"):
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
        res = requests.post(f"{API_BASE}/cases/{case_id}/documents", files=files, headers=get_headers())
        if res.status_code == 200:
            st.success(f"✅ Uploaded: {uploaded_file.name}")

with col2:
    st.subheader("🧠 Step 1: Perception")
    if st.button("Extract Facts (LLM + OCR)", use_container_width=True):
        with st.spinner("Extracting structured facts via LLM..."):
            res = requests.post(f"{API_BASE}/cases/{case_id}/extract", headers=get_headers())
            if res.status_code == 200:
                st.success(f"✅ Facts Extracted: {res.json()['facts_extracted']}")
            else:
                st.error(f"❌ Extraction failed: {res.text}")

with col3:
    st.subheader("⚙️ Step 2: Reasoning")
    if st.button("Analyze (Rules + Scoring)", use_container_width=True):
        with st.spinner("Running iterative forward chaining..."):
            res = requests.post(f"{API_BASE}/cases/{case_id}/analyze", headers=get_headers())
            if res.status_code == 200:
                data = res.json()
                st.success(f"✅ Analysis Complete! {data.get('inference_iterations', '?')} inference iterations.")
                if data.get("derived_facts"):
                    with st.expander("🔗 Derived Inference Facts"):
                        for d in data["derived_facts"]:
                            st.code(d)
            else:
                st.error(f"❌ Analysis failed: {res.text}")

# ===== RESULTS DISPLAY =====
st.divider()
results_res = requests.get(f"{API_BASE}/cases/{case_id}/results", headers=get_headers())
if results_res.status_code == 200:
    results = results_res.json()

    t1, t2, t3, t4 = st.tabs([
        "📊 Extracted Facts",
        "⚠️ Contradictions",
        "🎯 Suspicion Ranking",
        "💬 Grounded Q&A"
    ])

    with t1:
        st.subheader("Knowledge Base: Extracted Facts (FOL Predicates)")
        if results["facts"]:
            st.table(results["facts"])
        else:
            st.info("No facts extracted yet. Upload documents and run extraction.")

    with t2:
        st.subheader("Detected Contradictions (Forward Chaining)")
        if results["contradictions"]:
            for c in results["contradictions"]:
                severity_icon = "🔴" if c["severity"] == "CRITICAL" else "🟡"
                st.warning(f"{severity_icon} **{c['person']}**: {c['conflict']} [{c['severity']}]")
        else:
            st.info("No contradictions detected yet. Run analysis after extraction.")

    with t3:
        st.subheader("Non-Monotonic Suspicion Ranking")
        if results["scores"]:
            for s in results["scores"]:
                score_color = "🔴" if s["score"] >= 5 else "🟡" if s["score"] >= 3 else "🟢"
                st.markdown(f"### {score_color} {s['name']} — Suspicion Score: `{s['score']}`")
                for r in s["reasons"]:
                    st.markdown(f"  - {r}")
                st.divider()
        else:
            st.info("No scores computed yet. Run analysis.")

    with t4:
        st.subheader("Investigative Natural Language Q&A")
        question = st.text_input("Ask a question about the case:")
        if question and st.button("🔍 Ask DocMind"):
            with st.spinner("Reasoning over case context..."):
                res = requests.post(
                    f"{API_BASE}/cases/{case_id}/ask",
                    json={"question": question},
                    headers=get_headers()
                )
                if res.status_code == 200:
                    st.markdown(f"**Answer:** {res.json()['answer']}")
                else:
                    st.error(f"❌ Q&A failed: {res.text}")
```

* **Phase 6 Verification Gate:** Launch Streamlit and confirm the UI renders without errors.

---

### PHASE 7: Sample Case Documents (5 Documents)

Create these 5 realistic sample investigation documents in `data/`:

#### 7.1 `data/police_report.txt`
```text
OFFICIAL POLICE INCIDENT REPORT
Case ID: 2026-CR-8821
Incident: High-Value Vault Theft at TechCorp HQ
Date of Incident: July 28, 2026
Estimated Time of Incident: 10:15 PM
Investigating Officer: Det. Rachel Kim

Summary:
At approximately 10:15 PM on July 28, 2026, security alarms were triggered in the main vault room at TechCorp HQ, located at 450 Innovation Drive. The vault contained proprietary hardware prototypes valued at approximately $2.3 million. Upon arrival, officers found the vault door had been opened using a valid keycard — no forced entry detected.

Suspect Profile — Mark Davis (Executive Assistant to CTO):
Corporate financial background checks reveal Mark Davis has accumulated severe personal debts totaling over $180,000 due to gambling. Davis had a valid Level-3 keycard providing direct access to the vault corridor. Davis claims he left the TechCorp building at 9:45 PM and was at his home apartment alone for the remainder of the evening. No witnesses corroborate his claim of being home.

Victim: TechCorp Corporation (represented by CEO Alan Foster).
```

#### 7.2 `data/witness_statement_1.txt`
```text
WITNESS STATEMENT #1
Witness: Sarah Jenkins (Senior Security Guard, TechCorp HQ)
Date Recorded: July 29, 2026
Recorded By: Det. Rachel Kim

Statement:
I was on duty at the front security gate from 9:00 PM to 11:00 PM on July 28, 2026. At approximately 10:12 PM, I distinctly observed Mark Davis exiting the main office building through the east corridor doors. He was carrying a black hard-shell briefcase that I had not seen him bring in earlier that day. He appeared visibly nervous — his hands were shaking and he avoided eye contact as he walked quickly toward the executive parking lot. I called out to him asking if everything was alright, but he did not respond and got into his silver sedan. He was definitely NOT at his home at 10:00 PM as he claims. He was right here at the building.

I did not observe any other unusual activity or unauthorized persons entering the building during my shift.
```

#### 7.3 `data/witness_statement_2.txt`
```text
WITNESS STATEMENT #2
Witness: Robert Vance (Logistics Manager, TechCorp HQ)
Date Recorded: July 29, 2026
Recorded By: Det. Rachel Kim

Statement:
I was working late in the basement logistics office on July 28, 2026, completing quarterly inventory reports. At approximately 10:05 PM, I left my office to use the restroom on the second floor. While waiting for the elevator, I saw Mark Davis near the elevator bank on the ground floor. He appeared startled to see me and quickly said he was "just retrieving forgotten keys from his desk." However, his desk is on the third floor, and he was heading toward the basement level where the vault corridor access point is located. This struck me as unusual.

Later, at approximately 10:30 PM, I encountered Accountant Lisa Ray in the main lobby. Lisa mentioned she had been working at her desk on the fourth floor the entire evening since 6:00 PM until 10:30 PM. This is corroborated by her computer login activity records and the building's WiFi connection logs showing her laptop connected continuously from Floor 4.
```

#### 7.4 `data/alibi_log.txt`
```text
TECHCORP HQ — BUILDING SECURITY SYSTEM
AUTOMATED KEYCARD ACCESS LOG
Date: July 28, 2026
Generated: July 29, 2026 01:00 AM (Auto-Export)

TIME        | BADGE HOLDER    | ACTION         | ACCESS POINT
------------|-----------------|----------------|---------------------------
18:30       | Lisa Ray        | BADGE IN       | Main Entrance (Floor 1)
19:00       | Mark Davis      | BADGE IN       | Main Entrance (Floor 1)
21:45       | Mark Davis      | BADGE OUT      | Main Gate (Floor 1)
22:08       | Mark Davis      | BADGE IN       | Side Entrance B (Floor 1)
22:10       | Mark Davis      | BADGE IN       | Corridor B — Vault Wing
22:17       | Mark Davis      | BADGE OUT      | Emergency Exit C (Floor 1)
22:30       | Lisa Ray        | BADGE OUT      | Main Gate (Floor 1)

NOTES:
- Mark Davis badged out at 21:45 but re-entered the building at 22:08 through Side Entrance B, which is a lesser-monitored access point near the loading docks.
- Mark Davis accessed Corridor B (Vault Wing) at 22:10, which requires Level-3 keycard clearance.
- No other Level-3 badge holders accessed Corridor B between 20:00 and 23:00.
```

#### 7.5 `data/security_access_log.txt`
```text
TECHCORP IT DEPARTMENT — DIGITAL ACCESS AUDIT REPORT
Date Range: July 28, 2026 (18:00 - 23:59)
Prepared By: IT Security Team (Auto-Generated)

VAULT ROOM DIGITAL SECURITY SYSTEM:
- Vault electronic lock was disengaged at 22:11 PM using Keycard ID: MKD-0447 (assigned to Mark Davis).
- Vault door remained open for 4 minutes and 22 seconds (22:11 - 22:15).
- Vault was re-sealed at 22:15 PM (auto-lock engaged).

NETWORK ACTIVITY:
- Lisa Ray's workstation (Floor 4, Desk 4-12): Active session from 18:32 to 22:28. No anomalies.
- Mark Davis's workstation (Floor 3, Desk 3-08): Last login at 19:15, session idle from 20:30 onward. No activity after 20:30.

CCTV NOTE:
- CCTV Camera 7 (Vault Corridor) was offline from 21:55 to 22:20 due to a scheduled firmware update. This update was added to the maintenance calendar 3 days prior by user "MDavis_IT" (Mark Davis's IT account). Investigation recommended.
```

* **Phase 7 Verification Gate:** Verify all 5 files exist in `data/` and are non-empty.

---

### PHASE 8: Comprehensive Test Suite

> [!IMPORTANT]
> **DO NOT RUN TESTS YET.** After creating all test files, **STOP and ask the user** to provide:
> 1. Their `GEMINI_API_KEY`
> 2. Their `OLLAMA_MODEL` name (or confirm default `llama3.2:3b`)
>
> Update the `.env` file with the user-provided values. Only then proceed to Phase 9.

#### 8.1 `tests/__init__.py`
```python
# DocMind Test Suite
```

#### 8.2 `tests/test_knowledge_base.py`
```python
from backend.knowledge_base import Predicate, KnowledgeBase, facts_to_predicates


def test_predicate_creation():
    p = Predicate("ClaimedLocation", "John", {"location": "Office", "time": "10:00 PM"})
    assert p.predicate_type == "ClaimedLocation"
    assert p.subject == "John"
    assert "Office" in repr(p)


def test_predicate_equality():
    p1 = Predicate("ClaimedLocation", "John", {"location": "Office", "time": "10:00 PM"})
    p2 = Predicate("ClaimedLocation", "John", {"location": "Office", "time": "10:00 PM"})
    assert p1 == p2


def test_kb_no_duplicates():
    kb = KnowledgeBase()
    p = Predicate("HasMotive", "Alice", {"description": "debt"})
    assert kb.add(p) is True
    assert kb.add(p) is False  # duplicate rejected
    assert kb.size() == 1


def test_kb_query():
    kb = KnowledgeBase()
    kb.add(Predicate("ClaimedLocation", "Alice", {"location": "Home", "time": "9 PM"}))
    kb.add(Predicate("ClaimedLocation", "Bob", {"location": "Office", "time": "9 PM"}))
    kb.add(Predicate("HasMotive", "Alice", {"description": "debt"}))

    locs = kb.query("ClaimedLocation")
    assert len(locs) == 2

    alice_locs = kb.query("ClaimedLocation", subject="Alice")
    assert len(alice_locs) == 1


def test_kb_exists():
    kb = KnowledgeBase()
    kb.add(Predicate("Unreliable", "Bob", {"reason": "test"}))
    assert kb.exists("Unreliable", "Bob") is True
    assert kb.exists("Unreliable", "Alice") is False


def test_facts_to_predicates():
    facts = [
        {"name": "Mark", "role": "Suspect", "claimed_time": "10 PM", "claimed_location": "Home",
         "notes": "Had motive due to debt and key access", "corroborated_by_witness": False},
        {"name": "Lisa", "role": "Witness", "claimed_time": "10 PM", "claimed_location": "Office",
         "notes": "Working at desk", "corroborated_by_witness": True}
    ]
    kb = facts_to_predicates(facts)
    assert kb.size() > 0
    assert kb.exists("Role", "Mark")
    assert kb.exists("ClaimedLocation", "Mark")
    assert kb.exists("HasMotive", "Mark")
    assert kb.exists("Corroborated", "Lisa")


def test_kb_get_derived():
    kb = KnowledgeBase()
    kb.add(Predicate("Role", "Alice", {"role": "Suspect"}, source="extracted"))
    kb.add(Predicate("Unreliable", "Bob", {"reason": "test"}, source="derived"))
    derived = kb.get_derived()
    assert len(derived) == 1
    assert derived[0].predicate_type == "Unreliable"


def test_empty_kb_operations():
    kb = KnowledgeBase()
    assert kb.size() == 0
    assert kb.query("Anything") == []
    assert kb.exists("Anything", "Nobody") is False
    assert kb.get_all_subjects() == []
    assert kb.get_derived() == []
```

#### 8.3 `tests/test_rules.py`
```python
from backend.rules import find_contradictions


def test_time_location_contradiction():
    """Two claims for same person at same time but different locations should trigger CRITICAL contradiction."""
    mock_facts = [
        {"name": "John Doe", "role": "Suspect", "claimed_time": "10:00 PM",
         "claimed_location": "Office", "notes": "", "corroborated_by_witness": False},
        {"name": "John Doe", "role": "Suspect", "claimed_time": "10:00 PM",
         "claimed_location": "Bar", "notes": "", "corroborated_by_witness": False}
    ]
    result = find_contradictions(mock_facts)
    contradictions = result["contradictions"]
    assert len(contradictions) >= 1
    assert contradictions[0]["person"] == "John Doe"
    assert "Conflicting location claims" in contradictions[0]["conflict"]
    assert contradictions[0]["severity"] == "CRITICAL"


def test_no_contradiction_different_times():
    """Same person at different times and different locations is NOT a contradiction."""
    mock_facts = [
        {"name": "Alice", "role": "Witness", "claimed_time": "9:00 PM",
         "claimed_location": "Home", "notes": "", "corroborated_by_witness": True},
        {"name": "Alice", "role": "Witness", "claimed_time": "11:00 PM",
         "claimed_location": "Office", "notes": "", "corroborated_by_witness": True}
    ]
    result = find_contradictions(mock_facts)
    assert len(result["contradictions"]) == 0


def test_derived_uncorroborated():
    """An uncorroborated suspect should get Uncorroborated derived fact."""
    mock_facts = [
        {"name": "Bob", "role": "Suspect", "claimed_time": "10 PM",
         "claimed_location": "Home", "notes": "No witnesses", "corroborated_by_witness": False}
    ]
    result = find_contradictions(mock_facts)
    assert len(result["derived_facts"]) >= 1
    assert any("Uncorroborated" in d for d in result["derived_facts"])


def test_derived_high_risk():
    """Person with both motive and access should get HighRisk derived fact."""
    mock_facts = [
        {"name": "Eve", "role": "Suspect", "claimed_time": "10 PM",
         "claimed_location": "Vault", "notes": "Had motive due to debt and key access to vault",
         "corroborated_by_witness": False}
    ]
    result = find_contradictions(mock_facts)
    assert any("HighRisk" in d for d in result["derived_facts"])


def test_iterations_returned():
    """Engine should report how many forward chaining iterations were performed."""
    mock_facts = [
        {"name": "Test", "role": "Witness", "claimed_time": "8 PM",
         "claimed_location": "Lobby", "notes": "", "corroborated_by_witness": True}
    ]
    result = find_contradictions(mock_facts)
    assert "iterations" in result
    assert result["iterations"] >= 1


def test_empty_facts():
    """Empty facts list should not crash."""
    result = find_contradictions([])
    assert result["contradictions"] == []
    assert result["derived_facts"] == []
    assert result["iterations"] >= 1


def test_idempotent_rerun():
    """Running the same facts twice should produce identical results."""
    mock_facts = [
        {"name": "X", "role": "Suspect", "claimed_time": "10 PM",
         "claimed_location": "A", "notes": "motive", "corroborated_by_witness": False},
        {"name": "X", "role": "Suspect", "claimed_time": "10 PM",
         "claimed_location": "B", "notes": "", "corroborated_by_witness": False}
    ]
    r1 = find_contradictions(mock_facts)
    r2 = find_contradictions(mock_facts)
    assert len(r1["contradictions"]) == len(r2["contradictions"])
    assert len(r1["derived_facts"]) == len(r2["derived_facts"])
```

#### 8.4 `tests/test_scoring.py`
```python
import json
from backend.scoring import compute_suspicion_scores
from backend.knowledge_base import KnowledgeBase, Predicate


def test_non_monotonic_retraction():
    """Corroborated suspect should score LOWER than uncorroborated suspect."""
    uncorr_facts = [
        {"name": "Alice", "role": "Suspect", "notes": "Had motive to steal key",
         "corroborated_by_witness": False}
    ]
    corr_facts = [
        {"name": "Alice", "role": "Suspect", "notes": "Had motive to steal key",
         "corroborated_by_witness": True}
    ]

    scores_uncorr = compute_suspicion_scores(uncorr_facts, [])
    scores_corr = compute_suspicion_scores(corr_facts, [])

    assert scores_corr[0]["score"] < scores_uncorr[0]["score"]


def test_no_double_counting_motive():
    """BUG 2 FIX: Same person appearing multiple times should NOT double-count motive points."""
    facts = [
        {"name": "Mark", "role": "Suspect", "notes": "Had motive due to debt",
         "corroborated_by_witness": False},
        {"name": "Mark", "role": "Suspect", "notes": "Had key access to vault",
         "corroborated_by_witness": False}
    ]
    scores = compute_suspicion_scores(facts, [])
    mark_score = [s for s in scores if s["name"] == "Mark"][0]
    reasons = json.loads(mark_score["reasons"])

    # Count how many times "motive" reason appears — should be exactly 1
    motive_count = sum(1 for r in reasons if "motive" in r.lower() or "access" in r.lower())
    assert motive_count == 1, f"Motive/access reason applied {motive_count} times instead of 1"


def test_contradiction_adds_points():
    """Each contradiction should add +3 to the person's score."""
    facts = [{"name": "Bob", "role": "Suspect", "notes": "", "corroborated_by_witness": False}]
    contradictions = [{"person": "Bob", "conflict": "Time conflict", "severity": "CRITICAL"}]

    scores = compute_suspicion_scores(facts, contradictions)
    bob_score = [s for s in scores if s["name"] == "Bob"][0]
    assert bob_score["score"] >= 3


def test_score_floor_at_zero():
    """Score should never go below 0."""
    facts = [
        {"name": "Good", "role": "Witness", "notes": "Helpful witness",
         "corroborated_by_witness": True}
    ]
    scores = compute_suspicion_scores(facts, [])
    good_score = [s for s in scores if s["name"] == "Good"][0]
    assert good_score["score"] >= 0


def test_kb_derived_high_risk_bonus():
    """If KB has HighRisk derived for a person, they should get +1 bonus."""
    facts = [{"name": "Eve", "role": "Suspect", "notes": "motive and access",
              "corroborated_by_witness": False}]
    kb = KnowledgeBase()
    kb.add(Predicate("HighRisk", "Eve", {"reason": "motive+access"}, source="derived"))

    scores = compute_suspicion_scores(facts, [], kb=kb)
    eve_score = [s for s in scores if s["name"] == "Eve"][0]
    reasons = json.loads(eve_score["reasons"])
    assert any("HighRisk" in r for r in reasons)


def test_sorted_by_score_descending():
    """Results should be sorted by score descending."""
    facts = [
        {"name": "Low", "role": "Witness", "notes": "", "corroborated_by_witness": True},
        {"name": "High", "role": "Suspect", "notes": "motive and debt",
         "corroborated_by_witness": False}
    ]
    scores = compute_suspicion_scores(facts, [])
    assert scores[0]["score"] >= scores[-1]["score"]


def test_empty_inputs():
    """Empty facts and contradictions should not crash."""
    scores = compute_suspicion_scores([], [])
    assert scores == []
```

#### 8.5 `tests/test_extractor.py`
```python
"""Tests for extractor module — focuses on JSON parsing resilience."""


def test_extract_facts_handles_empty_response(monkeypatch):
    """If LLM returns empty or invalid JSON, extract_facts should return empty list, not crash."""
    import backend.extractor as ext
    monkeypatch.setattr(ext, "call_llm", lambda prompt: "This is not valid JSON at all")

    result = ext.extract_facts("Some document text")
    assert result == []


def test_extract_facts_handles_markdown_wrapped_json(monkeypatch):
    """LLM sometimes wraps JSON in markdown code fences — extractor should strip them."""
    import backend.extractor as ext
    monkeypatch.setattr(ext, "call_llm", lambda prompt: '```json\n[{"name": "Test", "role": "Witness", "claimed_time": null, "claimed_location": null, "notes": "test", "corroborated_by_witness": false}]\n```')

    result = ext.extract_facts("Some document text")
    assert len(result) == 1
    assert result[0]["name"] == "Test"


def test_extract_facts_handles_non_list_json(monkeypatch):
    """If LLM returns a JSON object instead of array, should return empty list."""
    import backend.extractor as ext
    monkeypatch.setattr(ext, "call_llm", lambda prompt: '{"name": "Test"}')

    result = ext.extract_facts("Some document text")
    assert result == []
```

#### 8.6 `tests/test_llm_client.py`
```python
def test_llm_unavailable_error_exists():
    """LLMUnavailableError should be importable."""
    from backend.llm_client import LLMUnavailableError
    assert issubclass(LLMUnavailableError, RuntimeError)


def test_call_llm_function_exists():
    """call_llm function should be importable."""
    from backend.llm_client import call_llm
    assert callable(call_llm)
```

#### 8.7 `tests/test_api_routes.py`
```python
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "DocMind" in response.json()["message"]


def test_unauthorized_case_access():
    """Accessing /cases without a token should return 401."""
    response = client.get("/cases")
    assert response.status_code == 401


def test_signup_and_login():
    """Full signup → login flow should work and return a token."""
    # Signup
    signup_res = client.post("/auth/signup", json={"username": "testuser_api", "password": "testpass123"})
    assert signup_res.status_code == 201

    # Login
    login_res = client.post("/auth/login", json={"username": "testuser_api", "password": "testpass123"})
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()


def test_duplicate_signup_rejected():
    """Signing up with the same username twice should fail."""
    client.post("/auth/signup", json={"username": "dupuser", "password": "pass"})
    dup_res = client.post("/auth/signup", json={"username": "dupuser", "password": "pass"})
    assert dup_res.status_code == 400


def test_wrong_password_login():
    """Login with wrong password should return 401, not crash."""
    client.post("/auth/signup", json={"username": "wrongpw_user", "password": "correct"})
    res = client.post("/auth/login", json={"username": "wrongpw_user", "password": "incorrect"})
    assert res.status_code == 401


def test_case_crud_with_auth():
    """Authenticated user should be able to create and list cases."""
    client.post("/auth/signup", json={"username": "caseuser", "password": "pass"})
    login_res = client.post("/auth/login", json={"username": "caseuser", "password": "pass"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create case
    create_res = client.post("/cases", json={"title": "Test Case"}, headers=headers)
    assert create_res.status_code == 201

    # List cases
    list_res = client.get("/cases", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1
```

* **Phase 8 Verification Gate:** All test files created. **STOP HERE.** Ask the user for their API keys.

---

### PHASE 9: Testing, Self-Healing & Verification

> [!CRITICAL]
> **Pre-Condition:** The user has provided `GEMINI_API_KEY` and `OLLAMA_MODEL`. These values have been written to `.env`.

> **Self-Healing Execution Protocol:**
> 1. Run `pip install -r requirements.txt`
> 2. Run `pytest tests/ -v`
> 3. If ANY test fails:
>    - Read the full stack trace
>    - Identify the root cause in the source code
>    - Fix the source file
>    - Re-run `pytest tests/ -v`
>    - Repeat until **100% pass rate**
> 4. Once all tests pass, start the backend: `uvicorn backend.main:app --port 8000 --reload`
> 5. In a separate terminal, start the frontend: `streamlit run frontend/app.py`
> 6. Perform a manual smoke test:
>    - Sign up a new user
>    - Log in
>    - Create a case
>    - Upload all 5 sample documents from `data/`
>    - Run Extract Facts
>    - Run Analyze Case — verify contradictions are detected and derived facts appear
>    - Check suspicion ranking — verify Mark Davis ranks highest
>    - Ask a Q&A question: "Who is the primary suspect and why?"
>    - Log out and log back in — verify case persists
> 7. Report results to user.

---

## 5. Execution Command Summary

```bash
# Phase 1: Create virtual environment & install dependencies
python -m venv venv
.\venv\Scripts\Activate.ps1          # Windows PowerShell
# source venv/bin/activate            # Linux/Mac
pip install -r requirements.txt

# Phase 8 STOP: User provides API keys → update .env

# Phase 9: Run tests (ensure venv is active)
pytest tests/ -v

# Phase 9: Start backend (ensure venv is active)
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# Phase 9: Start frontend in separate terminal (ensure venv is active)
.\venv\Scripts\Activate.ps1
streamlit run frontend/app.py
```
