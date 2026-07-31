# DocMind — Functionality Reference

A module-by-module explanation of what every part of the system does, why it exists,
and how it maps to the AI syllabus.

DocMind is a **hybrid AI expert system**. It joins two very different traditions:

| | Perception (modern AI) | Reasoning (classical AI) |
|---|---|---|
| **What it does** | Reads messy documents, pulls out structured facts | Applies formal logic rules to those facts |
| **How** | LLM prompt engineering, OCR | First-Order Logic predicates, forward chaining |
| **Built from** | Gemini / Ollama, Tesseract | Pure Python — no AI involved |
| **Property** | Flexible, probabilistic, can be wrong | Deterministic, auditable, repeatable |

The critical design rule: **the LLM extracts, Python reasons.** The LLM never sees the
rules, never sees the scores, and never decides who is guilty. That separation is what
makes every conclusion explainable and reproducible.

---

## Table of Contents

1. [Pipeline Overview](#1-pipeline-overview)
2. [Module 1 — Configuration (`config.py`)](#module-1--configuration)
3. [Module 2 — Database & Models (`db.py`, `models.py`, `schemas.py`)](#module-2--database--models)
4. [Module 3 — Authentication (`auth.py`, `auth_routes.py`)](#module-3--authentication)
5. [Module 4 — Document Ingestion & OCR (`ocr.py`)](#module-4--document-ingestion--ocr)
6. [Module 5 — Resilient LLM Client (`llm_client.py`)](#module-5--resilient-llm-client)
7. [Module 6 — Fact Extraction (`extractor.py`)](#module-6--fact-extraction)
8. [Module 7 — FOL Knowledge Base (`knowledge_base.py`)](#module-7--fol-knowledge-base)
9. [Module 8 — Forward Chaining Rules Engine (`rules.py`)](#module-8--forward-chaining-rules-engine)
10. [Module 9 — Non-Monotonic Scoring (`scoring.py`)](#module-9--non-monotonic-scoring)
11. [Module 10 — Grounded Q&A (`qa.py`)](#module-10--grounded-qa)
12. [Module 11 — REST API (`case_routes.py`, `main.py`)](#module-11--rest-api)
13. [Module 12 — Streamlit UI (`frontend/app.py`)](#module-12--streamlit-ui)
14. [Module 13 — Test Suite (`tests/`)](#module-13--test-suite)
15. [Sample Input Files](#14-sample-input-files)
16. [Syllabus Mapping](#15-syllabus-mapping)
17. [Worked Example](#16-worked-example-end-to-end)

---

## 1. Pipeline Overview

A document travels through six stages. Each stage has one job and hands a cleaner
representation to the next.

```
   [ PDF / PNG / JPG / TXT ]
              |
              v
   +---------------------+   ocr.py
   |  1. TEXT EXTRACTION |   Text layer for digital PDFs, Tesseract OCR for scans
   +---------------------+
              |  raw text
              v
   +---------------------+   extractor.py + llm_client.py
   |  2. PERCEPTION      |   LLM turns prose into structured JSON facts
   +---------------------+
              |  [{name, role, claimed_time, claimed_location, notes, corroborated}]
              v
   +---------------------+   knowledge_base.py
   |  3. FORMALISATION   |   JSON facts become FOL predicates
   +---------------------+
              |  ClaimedLocation("Rajiv Sinha", location="...", time="9:12 PM")
              v
   +---------------------+   rules.py
   |  4. INFERENCE       |   Forward chaining loop until fixpoint
   +---------------------+
              |  contradictions + derived facts
              v
   +---------------------+   scoring.py
   |  5. SCORING         |   Non-monotonic suspicion scores with audit trail
   +---------------------+
              |  ranked suspects
              v
   +---------------------+   qa.py
   |  6. EXPLANATION     |   Natural-language Q&A grounded in the above
   +---------------------+
```

**Why this order matters.** Each stage narrows uncertainty. Stage 1 removes format noise.
Stage 2 removes linguistic noise. Stage 3 removes representational ambiguity. From stage 3
onward everything is deterministic — run it a hundred times and you get identical output.

---

## Module 1 — Configuration

**File:** [`backend/config.py`](backend/config.py)

Loads settings from `.env` via `python-dotenv` and exposes them as module constants.
Every other module imports from here, so there is exactly one place where configuration lives.

| Setting | Purpose | Default if unset |
|---|---|---|
| `GEMINI_API_KEY` | Cloud LLM credential | `""` (Gemini skipped) |
| `GEMINI_MODEL` | Which Gemini model to call | `gemini-flash-latest` |
| `OLLAMA_MODEL` | Local fallback model | `llama3.2:3b` |
| `JWT_SECRET` | Signs login tokens | `default_secret_key` |
| `DATABASE_URL` | SQLAlchemy connection string | `sqlite:///./docmind.db` |
| `ALGORITHM` | JWT signing algorithm | `HS256` (hardcoded) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | 1440 (24 h, hardcoded) |

Two optional variables are read directly by `ocr.py` rather than here, because they are
only relevant when OCR runs: `TESSERACT_CMD` and `POPPLER_PATH`.

> `.env` holds live secrets and must never be committed. `.env.example` is the safe
> template to share — same keys, blank values.

---

## Module 2 — Database & Models

**Files:** [`backend/db.py`](backend/db.py), [`backend/models.py`](backend/models.py), [`backend/schemas.py`](backend/schemas.py)

### `db.py` — Connection management

Creates the SQLAlchemy `engine`, a `SessionLocal` factory, and the `Base` class all ORM
models inherit from. Two functions matter:

- **`get_db()`** — a FastAPI dependency that yields a session and *always* closes it in a
  `finally` block, so connections never leak even when a request raises.
- **`init_db()`** — creates all tables. Called on app startup; safe to call repeatedly
  because `create_all` skips tables that already exist.

The `check_same_thread: False` argument is applied only for SQLite. SQLite normally forbids
using a connection across threads; FastAPI's threadpool needs that, so the guard is relaxed.

### `models.py` — The six tables

```
User ──1:N──> Case ──1:N──> Document
                 ├──1:N──> Fact
                 ├──1:N──> Contradiction
                 └──1:N──> SuspicionScore
```

| Table | Holds | Notes |
|---|---|---|
| `users` | Username + bcrypt hash | Password is never stored in plain text |
| `cases` | Investigation workspaces | `owner_id` enforces isolation between investigators |
| `documents` | Uploaded evidence + extracted raw text | `source_type` records `txt` or `ocr` |
| `facts` | Structured facts from the LLM | One row per person-claim |
| `contradictions` | Conflicts found by the rules engine | Carries a severity label |
| `suspicion_scores` | Final ranking | `reasons` is a JSON-encoded audit trail |

All child relationships use `cascade="all, delete-orphan"` — deleting a case removes its
documents, facts, contradictions and scores together, leaving no orphan rows.

### `schemas.py` — Request/response contracts

Pydantic models that define the API's shape and validate every payload. `UserCreate`,
`Token`, `CaseCreate`, `CaseResponse`, `FactSchema`, `ContradictionSchema`,
`SuspicionScoreSchema`, `QuestionRequest`, `QAResponse`.

These are deliberately separate from the ORM models: the database schema can change
without altering the public API, and internal fields (like password hashes) can never
leak into a response by accident.

---

## Module 3 — Authentication

**Files:** [`backend/auth.py`](backend/auth.py), [`backend/routes/auth_routes.py`](backend/routes/auth_routes.py)

### Password handling

Passwords are hashed with **bcrypt** through `passlib`. Bcrypt is deliberately slow and
salts each hash automatically, so identical passwords produce different hashes and brute
force is expensive.

- `hash_password(plain)` → hash to store at signup
- `verify_password(plain, hash)` → constant-time comparison at login

### Token handling

- **`create_access_token(user_id)`** builds a JWT carrying `sub` (the user id) and `exp`
  (expiry), signed with `JWT_SECRET` using HS256.
- **`get_current_user(token, db)`** is the guard on every protected route. It decodes the
  token, loads the user, and raises `401` if the signature is invalid, the token expired,
  or the user no longer exists.

Because `get_current_user` is a FastAPI dependency, protecting a route is one parameter —
there is no way to forget the check in the route body.

### Endpoints

| Route | Method | Does |
|---|---|---|
| `/auth/signup` | POST | Creates a user; `400` if the username is taken |
| `/auth/login` | POST | Returns a JWT; `401` on bad credentials |

Login returns the same `401` whether the username or the password was wrong, so an
attacker cannot use the error to discover which usernames exist.

---

## Module 4 — Document Ingestion & OCR

**File:** [`backend/ocr.py`](backend/ocr.py) — *Syllabus Unit 9.1 / 9.2 — NLP document digitization*

Converts any supported evidence file into plain text. It picks the cheapest correct
strategy for each format rather than forcing everything through OCR.

### The three paths

```
  .txt / .log ─────────────────────> UTF-8 decode                    (instant, lossless)

  .pdf ──> has embedded text layer? ─yes─> pypdf extract             (fast, lossless)
                     │
                     no (a real scan)
                     │
                     └──> pdf2image rasterise ──> Tesseract OCR      (slow, lossy)

  .png/.jpg/.jpeg ─────────────────> Tesseract OCR                   (slow, lossy)
```

### Why the text-layer check exists

A PDF exported from Word or ReportLab already contains its text as data. Rasterising such
a file into pixels and asking OCR to guess the letters back is both slower *and* strictly
less accurate — OCR can misread `l` as `1`, drop punctuation, or mangle table columns. The
text layer is the original characters, exactly.

`MIN_TEXT_LAYER_CHARS = 100` is the threshold. Below it the PDF is assumed to be an
image-only scan and OCR takes over. A scanned PDF typically yields 0 characters from the
text layer, so the two cases separate cleanly.

### External tools this project needs (and why pip can't provide them)

| Tool | Installed via | Needed for | Status on this machine |
|---|---|---|---|
| **Tesseract OCR** | `winget install UB-Mannheim.TesseractOCR` | Reading `.png`, `.jpg`, and scanned PDFs | ✅ Installed at `C:\Program Files\Tesseract-OCR\` |
| **Poppler** | download poppler-windows, set `POPPLER_PATH` | Rasterising **scanned** PDFs only | ❌ Not installed (not currently needed) |
| `pytesseract` | pip | Python wrapper that calls Tesseract | ✅ |
| `pdf2image` | pip | Python wrapper that calls Poppler | ✅ |
| `pypdf` | pip | Reads digital PDF text layers | ✅ |
| `Pillow` | pip | Image loading | ✅ |

**Why installing `pytesseract` was not enough.** `pip install pytesseract` installs roughly
200 lines of Python that build a command line and run `tesseract` as a subprocess. It does
not contain an OCR engine. Tesseract itself is a C++ program of tens of megabytes including
trained language models — it has to be installed separately at the operating-system level.
The same is true of `pdf2image`, which shells out to Poppler's `pdftoppm`.

This is why the original error was `TesseractNotFoundError` even though `pip list` showed
`pytesseract` present. The Python side was fine; the engine behind it was missing.

**Poppler is still absent, and that is currently harmless.** It is only used to turn a
*scanned* PDF into images. Digital PDFs go through `pypdf`, and standalone images go
straight to Tesseract — neither touches Poppler. You would only need it to OCR a PDF that
is pure scanned pages.

> Note: Tesseract is not on Git Bash's `PATH`, so `which tesseract` reports nothing.
> `_resolve_tesseract()` finds it anyway by checking the standard Windows install
> directories — which is exactly the case that fallback list was written for.

### Binary discovery

Tesseract and Poppler are **native programs, not pip packages**. `pytesseract` and
`pdf2image` are only thin wrappers that shell out to them.

- `_resolve_tesseract()` checks `TESSERACT_CMD` → `PATH` → common Windows install folders.
- `_resolve_poppler()` checks `POPPLER_PATH` → `PATH`.

If neither finds the binary, an **`OCRUnavailableError`** is raised carrying the exact
install command. Without this the user would see a raw `TesseractNotFoundError` stack
trace and a `500`, with no indication of what to install.

### Functions

| Function | Purpose |
|---|---|
| `extract_text_from_file(bytes, filename)` | Main entry point; dispatches on file extension |
| `_extract_pdf_text_layer(bytes)` | Reads embedded PDF text; returns `""` if none |
| `_ocr_pdf(bytes, filename)` | Rasterises then OCRs a scanned PDF, page by page |
| `_ocr_image(image)` | OCRs a single image |
| `_resolve_tesseract()` / `_resolve_poppler()` | Locate native binaries or explain how to install |

---

## Module 5 — Resilient LLM Client

**File:** [`backend/llm_client.py`](backend/llm_client.py) — *Syllabus Unit 10.4 — AI Tools & Recent Trends*

A single function, `call_llm(prompt)`, is the only way the rest of the system talks to any
language model. Everything else — extraction, Q&A — goes through it.

### Failover chain

```
  1. Gemini (cloud)     try GEMINI_MODEL, then gemini-flash-latest,
                        then gemini-2.0-flash, then gemini-flash-lite-latest
         | all failed
         v
  2. Ollama (local)     OLLAMA_MODEL via the local daemon
         | also failed
         v
  3. raise LLMUnavailableError  (listing every provider error)
```

Trying several Gemini model IDs matters because failures are **per-model**: a key may get
`404` on a retired model and `429` (no quota) on another while a third works fine. Giving
up after one attempt would report an outage that isn't real.

### The one rule this module must never break

**It must never invent content.** If every provider fails it raises. It does not return
placeholder facts, sample data, or a "best guess".

This sounds obvious but is the single most dangerous failure mode in the whole system.
DocMind is an evidence-reasoning tool. If `call_llm` silently returned invented people,
those fabricated names would flow into the knowledge base, get scored, be ranked as
suspects, and be presented to an investigator as findings — with no visible sign that
anything went wrong. A loud crash is vastly safer than a quiet fiction.

---

## Module 6 — Fact Extraction

**File:** [`backend/extractor.py`](backend/extractor.py) — *Syllabus Unit 9.2 — NLP Application*

This is the **perception layer**: it turns unstructured prose into structured records.
The LLM is used purely as a semantic parser, not as a reasoner.

### The prompt contract

`EXTRACTION_PROMPT_TEMPLATE` instructs the model to return a JSON array where each object has:

| Field | Type | Meaning |
|---|---|---|
| `name` | string | Person's full name |
| `role` | `Suspect` / `Witness` / `Victim` | Their standing in the case |
| `claimed_time` | string / null | Time asserted or observed |
| `claimed_location` | string / null | Place asserted or observed |
| `notes` | string | Statement, motive, alibi, key claims |
| `corroborated_by_witness` | boolean | Whether an independent source backs this |

One person can produce **several rows** — one per distinct time/location claim. This is
essential: a contradiction only becomes visible when the same person has two conflicting
records. Collapsing a person into a single row would make contradiction detection impossible.

### `extract_facts(document_text)`

1. Fill the template with the document text.
2. Call `call_llm`.
3. Strip markdown code fences (models wrap JSON in ```json despite instructions).
4. `json.loads` and confirm the result is a list.
5. Return the list of fact dicts.

If the JSON will not parse, the error is logged with the raw response and `[]` is
returned, so one malformed document cannot abort a multi-document case.

---

## Module 7 — FOL Knowledge Base

**File:** [`backend/knowledge_base.py`](backend/knowledge_base.py) — *Syllabus Unit 4.1, 4.4, 4.6 — Knowledge Representation & First-Order Logic*

Converts loose JSON dictionaries into **formal First-Order Logic predicates**. This is the
bridge from the probabilistic world to the logical one.

### The `Predicate` dataclass

```python
Predicate(predicate_type, subject, arguments, source)
```

- `predicate_type` — the relation name, e.g. `ClaimedLocation`
- `subject` — the entity it is about, e.g. `"Rajiv Sinha"`
- `arguments` — typed extras, e.g. `{"location": "Warehouse", "time": "9:12 PM"}`
- `source` — `"extracted"` (from the LLM) or `"derived"` (produced by inference)

Custom `__eq__` and `__hash__` treat two predicates as identical when type, subject and
arguments match — that is what makes duplicate detection work, and duplicate detection is
what lets the forward-chaining loop know when to stop.

`__repr__` prints textbook FOL notation:

```
ClaimedLocation("Rajiv Sinha", location="Warehouse Unit 12", time="9:12 PM")
```

The `source` field is what makes the reasoning **visible**. Filtering on `"derived"` shows
exactly what the engine worked out on its own versus what it was told.

### The `KnowledgeBase` class

| Method | Does |
|---|---|
| `add(predicate)` | Inserts if new; returns `True` only when something actually changed |
| `query(type, subject=None)` | Retrieve predicates by relation, optionally by subject |
| `exists(type, subject)` | Fast membership test used constantly by the rules |
| `get_derived()` | Only inference-produced predicates — the visible reasoning chain |
| `get_all_subjects()` | Unique entity list, insertion-ordered |
| `size()` | Predicate count |

The return value of `add()` is the engine's termination signal. When a full rule pass adds
nothing new, `add()` returns `False` every time, `changed` stays `False`, and the loop halts
at fixpoint.

### `facts_to_predicates(facts)`

Walks the fact list and asserts predicates:

| Condition | Predicate produced |
|---|---|
| always | `Role(person, role=...)` |
| has both time and location | `ClaimedLocation(person, location=..., time=...)` |
| notes contain motive/debt/argument/grudge/revenge/financial/stole | `HasMotive(person, ...)` |
| notes contain key/access/keycard/badge/entry/password | `HasAccess(person, ...)` |
| `corroborated_by_witness` is true | `Corroborated(person)` |

Motive and access are detected by keyword because the LLM writes them into free-text
`notes` rather than a dedicated field. This keeps the extraction schema small at the cost
of some recall — a motive phrased without any of those words is missed.

---

## Module 8 — Forward Chaining Rules Engine

**File:** [`backend/rules.py`](backend/rules.py) — *Syllabus Unit 4.7, 4.8, 5.4 — Propositional Inference & Forward Chaining*

The heart of the symbolic layer, and the module an examiner will look at hardest.

### What forward chaining means here

```python
changed = True
while changed and iteration < MAX_ITERATIONS:
    changed = False
    iteration += 1
    # ... every rule fires; any new predicate sets changed = True
```

Rules fire **repeatedly** over the whole knowledge base. A fact derived by Rule 2 in pass 1
is visible to Rule 5 in pass 2. The loop stops when a complete pass produces nothing new —
the **fixpoint**. `MAX_ITERATIONS = 10` is a safety cap against a rule set that could
oscillate; well-formed rules reach fixpoint in 2–3 passes.

This is what separates real forward chaining from a single-pass filter: **derived facts
feed back as inputs.**

### Time normalisation — why it exists

The LLM writes times in whatever form the document used: `"10:00 PM"`, `"10 PM"`,
`"March 14, 2026, 9:12 PM"`. Comparing those strings byte-for-byte would almost never match,
so contradictions would go undetected on real documents even though the logic was correct.

- **`_normalize_time(raw)`** parses a free-form string into `(date_key, minutes_since_midnight)`.
  `"March 14, 2026, 9:12 PM"` → `("mar-14-2026", 1272)`. It skips bare numbers so a day-of-month
  is not mistaken for an hour, and handles the 12 AM / 12 PM edge cases.
- **`_same_moment(t1, t2)`** compares two strings semantically, falling back to literal
  comparison when neither can be parsed.
- **`_claims_departure(notes)`** detects assertions of absence — *"left the premises"*,
  *"clocked out"*, *"went home"*, *"had already left"* and similar.

### Location normalisation — the same problem, one field over

Locations need the same treatment as times, for the same reason: the LLM paraphrases.

- **`_same_place(l1, l2)`** decides whether two strings denote the same place. It matches on
  exact equality, substring containment, token subset, or ≥ 0.6 token overlap. Without it,
  `"Warehouse Unit 12"` and `"Warehouse Unit 12, front bay"` would count as a contradiction —
  but one is simply a more precise description of the other.
- **`_is_absence(location)`** recognises when a "location" actually expresses *not being
  there* — `"Off-site"`, `"Off the premises"`, `"Away from Warehouse Unit 12"`, `"Elsewhere"`.
  These are not rival places, so Rule 1 skips them; absence is Rule 1b's concern.

`_is_absence` does double duty. Rule 1b accepts a departure signal from **either** the notes
(*"left the premises"*) **or** the location field (*"Off the premises"*), because the LLM
uses the two forms interchangeably from one run to the next. Checking only one of them made
the rule fire on some runs and not others against the identical document.

### The six rules

| # | Rule | Condition | Derives |
|---|---|---|---|
| 1 | **Time–Location Contradiction** | Same person, same moment, two genuinely different locations | `Contradiction` (CRITICAL) |
| 1b | **Alibi vs. Evidence** | Person claims departure at T1, evidence places them on scene at T2 > T1 same date | `Contradiction` (CRITICAL) + `RefutedAlibi` |
| 2 | **Witness Cross-Contradiction** | Two people's accounts of the same moment conflict | `Contradiction` (HIGH) + `Unreliable(witness)` |
| 3 | **Uncorroborated Alibi** | `Role = Suspect` and no `Corroborated` | `Uncorroborated(person)` |
| 4 | **Motive + Access** | `HasMotive` and `HasAccess` both hold | `HighRisk(person)` |
| 5 | **Unreliable Corroboration Discount** | Corroborated by someone since flagged `Unreliable` | `DiscountedCorroboration(person)` |

**Rule 1b deserves special attention.** Rule 1 can only see conflicts at the *same* time.
But the most common real investigative contradiction has *different* times: a suspect says
"I left at 8:30" and a badge log says "on site at 9:12". Nothing about those two records is
simultaneous — Rule 1 is structurally blind to it. Rule 1b closes that gap by reasoning
about *ordering* rather than equality, which is exactly how a human investigator spots it.

### Each rule explained in full

**Rule 1 — Time–Location Contradiction.** The classic impossibility: one person, one moment,
two places. It walks every pair of `ClaimedLocation` predicates for the same person, and
fires when the times denote the same moment (`_same_moment`) but the places are genuinely
different (not `_same_place`, neither an absence). Severity **CRITICAL** — a person cannot
physically be in two places at once, so at least one statement must be false.

**Rule 1b — Alibi vs. Evidence.** Fires when someone claims to have left at one time and
evidence puts them on the scene later that same day. It works in two steps:

1. *Find the departure anchor.* For each person, take the **earliest** moment they claim to
   have left. If the time is a range (`"18:00 - 08:30 PM"`), the departure is the **end** of
   the span — 8:30 PM, the sign-out — not 18:00, when the shift began. Collapsing to one
   anchor per person prevents a badge swipe at 9:12 PM from itself being read as a fresh
   "departure" that the 9:14 PM swipe then contradicts.
2. *Find the latest sighting after it.* Presence records use the **start** of their span —
   the conservative reading. Only the single latest qualifying sighting is reported: five
   badge swipes in one evening are one refuted alibi, not five contradictions.

Derives `RefutedAlibi(person)`. Severity **CRITICAL**.

**Rule 2 — Witness Cross-Contradiction.** When two people give accounts of the same moment
that cannot both be true, the engine cannot tell *which* is lying — so it flags the
conflicting witness `Unreliable` rather than picking a side. Severity **HIGH** (lower than
Rule 1 because a witness may be mistaken rather than deceptive). This is the rule that
seeds the multi-pass inference chain.

**Rule 3 — Uncorroborated Alibi.** If someone is a `Suspect` and no `Corroborated` predicate
exists for them, derive `Uncorroborated(person)`. This is *negation as failure* — concluding
something is false because it cannot be proven true. Note it produces **no contradiction**,
only a derived fact: lacking a witness is suspicious, not impossible.

**Rule 4 — Motive + Access.** The conjunction rule. Motive alone is weak (many people
resent their employer); access alone is weak (many people hold keys). Together they identify
someone who both *wanted* to and *could* — so `HighRisk(person)` is derived only when both
`HasMotive` and `HasAccess` hold.

**Rule 5 — Unreliable Corroboration Discount.** The non-monotonic rule. If a person's alibi
was corroborated, but the corroborating witness has since been derived `Unreliable`, the
corroboration is no longer trustworthy — so `DiscountedCorroboration(person)` is derived and
the scoring engine partially reverses the −2 retraction it previously applied.

### What a "contradiction" actually is here

A contradiction is a **dict with three fields**, stored in the `contradictions` table:

```python
{"person": "Rajiv Sinha", "conflict": "Stated departure at ... — after the claimed departure.", "severity": "CRITICAL"}
```

- `person` — who the conflict is *about*, which determines who gets the +3 penalty.
- `conflict` — a complete human-readable sentence naming both conflicting records with
  their times and places. It is written to be read aloud in court, not parsed by a machine.
- `severity` — `CRITICAL` (physically impossible) or `HIGH` (accounts disagree, one may
  simply be mistaken). The UI colours these 🔴 and 🟡.

Contradictions are **not** predicates and do not enter the knowledge base. They are findings
*about* the knowledge base. What does enter the KB is the derived fact a rule produces
alongside them — `RefutedAlibi`, `Unreliable`. That separation keeps the KB a set of
assertions and the contradiction list a set of conclusions.

Deduplication uses `contradiction_set`, keyed differently per rule (`(person, time, loc1,
loc2)` for Rule 1, `("departure", person, m_dep, m_seen)` for Rule 1b). Without it the
outer `while` loop would re-append the same finding on every pass and never reach fixpoint.

Rule 5 is the clearest inference chain in the system, and it needs at least two passes:

```
pass 1:  Rule 2 fires   ->  derives  Unreliable("Meera Joshi")
pass 2:  Rule 5 sees Unreliable  ->  derives  DiscountedCorroboration("Karan Desai")
pass 3:  nothing new  ->  FIXPOINT
```

### Return value

```python
{
  "contradictions": [ {person, conflict, severity}, ... ],
  "derived_facts":  [ 'Uncorroborated("Rajiv Sinha", )', ... ],  # printable FOL
  "iterations":     2,                                            # proof of looping
  "kb":             KnowledgeBase                                 # passed to scoring
}
```

`iterations` is surfaced in the UI specifically so an evaluator can *see* the loop ran more
than once.

---

## Module 9 — Non-Monotonic Scoring

**File:** [`backend/scoring.py`](backend/scoring.py) — *Syllabus Unit 6.1, 6.2 — Logical & Non-Monotonic Reasoning*

### What "non-monotonic" means

In classical monotonic logic, adding knowledge can only ever add conclusions — you never
retract anything. Real investigation is not like that: an alibi that looked worthless
becomes solid when a witness confirms it, and the suspicion you had must be *withdrawn*.

DocMind models this with **negative score adjustments**. Corroboration subtracts points.
That subtraction can itself be partly reversed if the corroborating witness is later
inferred unreliable. Belief goes up *and* down as evidence arrives — textbook
non-monotonic reasoning.

### The scoring table

| Trigger | Δ | Applied |
|---|---|---|
| Role is Suspect | **+1** | once per person |
| Motive or access keywords in notes | **+2** | once per person |
| Claim is uncorroborated (suspects only) | **+1** | once per person |
| Each unique contradiction | **+3** | per distinct contradiction |
| Derived `HighRisk` (motive **and** access) | **+1** | once per person |
| Derived `RefutedAlibi` (departure disproved) | **+2** | once per person |
| Derived `DiscountedCorroboration` | **+1** | once per person |
| **Corroborated by independent witness** | **−2** | once per person — *the retraction* |

### Why "applied once" matters

`applied_categories` is a per-person set of category tags. Because one person can generate
several fact rows, a naive loop would award the motive bonus once per row — a person
mentioned in four documents would score four times higher than an identical person
mentioned once. That would rank by *how often someone is discussed* rather than by
*how suspicious they are*. The dedup guard makes the score reflect evidence, not verbosity.

Contradictions dedup differently, on `(person, conflict_text)`, because genuinely distinct
contradictions *should* each add points.

### The audit trail

Every adjustment appends a human-readable sentence including its numeric weight:

```
Base suspect designation (+1)
Identified motive or direct access mentioned (+2)
Uncorroborated claim (+1)
Contradiction detected: Stated departure at '8:30 PM' is contradicted by ... (+3)
Derived inference: RefutedAlibi — stated departure disproved by evidence (+2)
```

Stored as JSON in `suspicion_scores.reasons`. This is the **explanation facility** required
of an expert system (Unit 10.2) — no number ever appears without its justification.

Final scores are floored at 0 (`max(0, score)`) so a heavily corroborated person shows `0`
rather than a confusing negative, and the list is sorted descending.

---

## Module 10 — Grounded Q&A

**File:** [`backend/qa.py`](backend/qa.py) — *Syllabus Unit 9.1 + 10.4 — NLP & LLM Tools*

Lets an investigator ask free-text questions and get answers **bounded by case evidence**.

`answer_question(question, facts, contradictions, derived_facts)` assembles a prompt with
three evidence blocks — the facts, the contradictions, and the derived inferences — then
instructs the model to answer *only* from them and to say so when the answer is not present.

### Why this is grounding, not just prompting

The model is handed the **conclusions of the symbolic engine**, not just raw text. When it
explains why Rajiv Sinha is the prime suspect, it is reading `RefutedAlibi(...)` — a fact
Python derived through explicit logic — rather than forming its own opinion about guilt.

This is the anti-hallucination design: the LLM's job is to *phrase* the reasoning, never to
*perform* it. Empty sections are filled with explicit placeholders ("No contradictions
detected.") so the model is never left guessing what an empty block means.

### What the Q&A engine does, step by step

1. **Collect evidence from the database.** `/cases/{id}/ask` pulls the case's facts and
   contradictions, then **re-runs the forward-chaining engine** to regenerate the derived
   facts. (Derived facts aren't persisted — they're cheap to recompute and this guarantees
   they always match the current fact set.)

2. **Flatten each block into text.** Facts become one line per person:
   `- Rajiv Sinha (Suspect): Time=8:30 PM, Loc=Warehouse Unit 12, Notes=...`
   Contradictions become `- Rajiv Sinha: <conflict> [Severity: CRITICAL]`.
   Derived facts arrive already in FOL notation: `- RefutedAlibi("Rajiv Sinha", ...)`.

3. **Assemble the grounded prompt.** Three labelled blocks — Case Facts, Detected
   Contradictions, Derived Inferences — followed by the question and the instruction to
   answer *only* from them and to say when something cannot be determined.

4. **Call the LLM and return the prose.** No post-processing; the answer is the model's text.

### What it can and cannot answer

| Question type | Handled? | Why |
|---|---|---|
| "Who is the prime suspect?" | ✅ | Ranking and derived facts are in context |
| "What contradicts Rajiv's alibi?" | ✅ | The contradiction sentence is in context |
| "Why is Priya flagged HighRisk?" | ✅ | `HighRisk` predicate carries its reason |
| "Who corroborated Karan's alibi?" | ✅ | Present in the facts' notes |
| "What was the weather that night?" | ❌ | Not in evidence — the model says so |
| "Is Rajiv guilty?" | ⚠️ | It will describe the evidence, not return a verdict |

The last row is the point worth defending in a viva: DocMind produces **suspicion rankings
with reasons**, not verdicts. Guilt is a legal determination, and nothing in the system
claims to make one.

---

## Module 11 — REST API

**Files:** [`backend/routes/case_routes.py`](backend/routes/case_routes.py), [`backend/main.py`](backend/main.py)

### `main.py`

Creates the FastAPI app, adds CORS middleware for the Streamlit origin, registers both
routers, and calls `init_db()` on startup. `GET /` is a health check.

### Endpoints

| Route | Method | Does |
|---|---|---|
| `/cases` | POST | Create a case |
| `/cases` | GET | List the current user's cases |
| `/cases/{id}/documents` | POST | Upload evidence; runs text extraction / OCR |
| `/cases/{id}/extract` | POST | Run the LLM over every document; store facts |
| `/cases/{id}/analyze` | POST | Run forward chaining + scoring; store results |
| `/cases/{id}/results` | GET | Facts, contradictions and scores for display |
| `/cases/{id}/ask` | POST | Grounded Q&A |

### Case isolation

`get_user_case(case_id, user_id, db)` filters on **both** the case id and the owner id, and
raises `404` when either fails. Every case route calls it first. Requesting another
investigator's case returns "not found" rather than "forbidden", so the existence of other
users' cases is never revealed.

### Error handling

| Situation | Status | Why |
|---|---|---|
| OCR toolchain missing | `503` | A fixable setup problem, not bad input |
| Unsupported file type | `400` | Caller's mistake |
| File produced no text | `422` | Valid file, unusable content |
| Extract with no documents | `422` | Nothing to work on |
| LLM providers all down | `503` | Transient outage — session rolled back |

The `503` on LLM failure is important: rather than committing an empty fact set and
reporting "success, 0 facts", the transaction rolls back and the real error surfaces.

### Idempotency

`/extract` and `/analyze` both delete their previous output before writing new rows, so
re-running is safe and never accumulates duplicates.

---

## Module 12 — Streamlit UI

**File:** [`frontend/app.py`](frontend/app.py)

A pure HTTP client — it holds no business logic and talks to the backend only through
`requests`. All AI work happens server-side.

### Layout

- **Auth gate** — login/signup; `st.stop()` prevents any further rendering until a token exists.
- **Sidebar** — logout, case selector, case creation.
- **Three action columns** — Upload Evidence, Step 1: Perception, Step 2: Reasoning.
- **Four result tabs:**

| Tab | Shows |
|---|---|
| Extracted Facts | The knowledge base as a table |
| Contradictions | Conflicts with severity icons (🔴 CRITICAL / 🟡 HIGH) |
| Suspicion Ranking | Ranked suspects, each with its full reason list |
| Grounded Q&A | Free-text question box |

The JWT lives in `st.session_state` and is attached as a Bearer header on every call.
After analysis, a **Derived Inference Facts** expander displays the raw FOL predicates the
engine produced — the most direct demonstration that symbolic reasoning actually happened.

> The Q&A box needs the **Ask DocMind** button; pressing Enter alone re-runs the script
> without submitting.

---

## Module 13 — Test Suite

**Directory:** [`tests/`](tests/) — 33 tests

| File | Covers |
|---|---|
| `conftest.py` | Shared fixtures; builds an isolated throwaway test database |
| `test_knowledge_base.py` | Predicate equality/hashing, KB add/query/exists, fact conversion |
| `test_rules.py` | Contradiction detection, derived facts, fixpoint, idempotency, empty input |
| `test_scoring.py` | Point arithmetic, corroboration retraction, dedup guards |
| `test_extractor.py` | Malformed JSON, code fences, non-list responses |
| `test_llm_client.py` | Failover contract and error types |
| `test_api_routes.py` | Signup, login, duplicate rejection, auth guards, case CRUD |

### Test isolation

`conftest.py` creates a separate `tests/test_docmind.db`, overrides FastAPI's `get_db`
dependency to point at it, and deletes the file afterwards. This guarantees two things:
the suite gives the same result on the tenth run as the first, and **real case data is
never touched by tests**.

```bash
pytest -q          # 33 passed
```

---

## 14. Sample Input Files

Located in [`data/`](data/), plus `CASE_FILE_INC-2026-0417.pdf` in the project root.
All belong to the same fictional case so they can be uploaded together for cross-document reasoning.

| File | Format | Exercises | Contains |
|---|---|---|---|
| `CASE_FILE_INC-2026-0417.pdf` | Digital PDF | Text-layer path | Incident report, 3 suspects, evidence log |
| `WITNESS_STATEMENTS_INC-2026-0417.pdf` | Digital PDF | Text-layer path | W-1 contradicts Rajiv; W-2 corroborates Karan |
| `SECURITY_ACCESS_LOG_INC-2026-0417.png` | Scanned page | **OCR path** | Badge access log with the 9:12 PM entry |
| `DUTY_ROSTER_INC-2026-0417.jpg` | Photographed page | **OCR path** | Roster, self-signed sign-out, motive notes |
| `police_report.txt` and 4 others | Plain text | Direct decode | Original small demo set |

### What each one is designed to trigger

- **The two PDFs together** produce the full reasoning chain: Rule 1b fires on Rajiv Sinha
  (departure refuted), and W-2's independent corroboration triggers the **−2 non-monotonic
  retraction** on Karan Desai — the single best demonstration of Unit 6.
- **The PNG and JPG** exist to exercise the Tesseract path. They are rendered at scan
  resolution with slight rotation, paper tint and speckle so they behave like real scans
  rather than clean synthetic images.

> **The PNG and JPG require Tesseract**, which is installed on this machine and verified
> working. The PDFs and text files need nothing extra.

See [DEMO_GUIDE.md](DEMO_GUIDE.md) for which files to upload in which order, and the exact
Q&A questions to ask with their expected answers.

---

## 15. Syllabus Mapping

| Unit | Topic | Where it lives |
|---|---|---|
| **4.1, 4.4, 4.6** | Knowledge Representation, Logical Agents, First-Order Logic | `knowledge_base.py` — `Predicate`, `KnowledgeBase` |
| **4.7, 4.8** | Propositional Inference, Forward Chaining | `rules.py` — the `while changed` loop |
| **5.4** | Forward Chaining in FOL | `rules.py` — derived facts re-entering the KB |
| **6.1, 6.2** | Logical & Non-Monotonic Reasoning | `scoring.py` — the −2 corroboration retraction |
| **9.1, 9.2** | NLP Overview, Phases, Applications | `ocr.py` (digitization), `extractor.py` (parsing), `qa.py` |
| **10.1, 10.2, 10.3** | Expert Systems: overview, components, building | Whole system — KB, inference engine, UI, explanation facility |
| **10.4** | AI Recent Trends & Tools | `llm_client.py` — dual-provider LLM integration |

### The four expert-system components

| Component | Implemented by |
|---|---|
| Knowledge Base | `knowledge_base.py` + SQLite tables |
| Inference Engine | `rules.py` forward-chaining loop |
| User Interface | `frontend/app.py` |
| Explanation Facility | `reasons` audit trail + derived-facts display |

---

## 16. Worked Example (End to End)

Uploading `CASE_FILE_INC-2026-0417.pdf`:

**Stage 1 — Text extraction.** ReportLab-generated PDF with a text layer. `pypdf` returns
**2607 characters**. OCR is skipped entirely.

**Stage 2 — Perception.** Gemini returns 5 facts, including two separate rows for Rajiv Sinha:

```
Rajiv Sinha | Suspect | March 14, 2026, 8:30 PM | Warehouse Unit 12       | "claims to have left the premises at 8:30 PM..."
Rajiv Sinha | Suspect | March 14, 2026, 9:12 PM | Gate control panel      | "access log E4 confirms badge used at 9:12 PM..."
```

**Stage 3 — Formalisation.** Predicates asserted:

```
Role("Rajiv Sinha", role="Suspect")
ClaimedLocation("Rajiv Sinha", location="Warehouse Unit 12", time="March 14, 2026, 8:30 PM")
ClaimedLocation("Rajiv Sinha", location="Gate control panel", time="March 14, 2026, 9:12 PM")
HasMotive("Rajiv Sinha", ...)      # "denied a salary increment"
HasAccess("Rajiv Sinha", ...)      # "access to gate keys"
```

**Stage 4 — Inference.** `_claims_departure` matches *"left the premises"* on the 8:30 PM row.
`_normalize_time` gives 1230 and 1272 minutes on the same date; 1272 > 1230, so **Rule 1b fires**:

```
[CRITICAL] Stated departure at '8:30 PM' is contradicted by evidence placing
           Rajiv Sinha at 'Gate control panel' at '9:12 PM' — after the claimed departure.

DERIVED: RefutedAlibi("Rajiv Sinha", ...)
DERIVED: Uncorroborated("Rajiv Sinha", )
DERIVED: HighRisk("Rajiv Sinha", reason="Has both motive and direct access")
```

Reaches fixpoint in **2 iterations**.

**Stage 5 — Scoring.**

```
Rajiv Sinha    10   base +1, motive/access +2, uncorroborated +1,
                    contradiction +3, RefutedAlibi +2, HighRisk +1
Priya Nambiar   4
Karan Desai     2
```

**Stage 6 — Q&A.** *"Who is the prime suspect and what evidence contradicts their alibi?"*
answers correctly, citing access log E4 and the 8:30 PM vs 9:12 PM conflict.

The system independently reached the same conclusion as the investigating officer's
preliminary notes in the source document — **without ever being shown that conclusion**.
The officer's note lives in the prose; the engine derived it from predicates and rules.

---

## 17. Known Limitations

Stated plainly, because an examiner may well probe these.

**1. Extraction is not deterministic.** Every run re-queries the LLM, and the same document
can yield slightly different facts — 8 facts one run, 10 the next, with locations phrased
differently. The *reasoning* is fully deterministic (identical facts always give identical
conclusions), but the perception layer feeding it is not. The top-ranked suspect has been
stable across repeated runs; exact scores drift by a point or two.

**2. Location matching is heuristic, not semantic.** `_same_place` uses string overlap. It
correctly merges `"Warehouse Unit 12"` with `"Warehouse Unit 12, front bay"`, but cannot
tell that `"Front bay"` and `"Warehouse Unit 12 premises"` are the same site when they share
no words. This occasionally produces a spurious contradiction on sub-locations described
without their parent name. Fixing it properly needs a location ontology, which is out of
scope. Impact is limited: it can inflate a secondary suspect's score, and has not changed
the top ranking in testing.

**3. Motive and access are keyword-detected.** `facts_to_predicates` scans `notes` for words
like *motive*, *debt*, *key*, *badge*. A motive expressed without any of those words is
missed. The trade-off buys a much simpler extraction schema.

**4. OCR is accurate on prose but imperfect on table columns.** Verified end-to-end with
Tesseract installed: the PNG yielded 1416 characters in 13 s, the JPG 1043 characters in
1.8 s. Every narrative sentence came through perfectly. Tabular data degraded slightly —
badge IDs lost a leading character (`KX-2201` → `X-2201`) and horizontal rules became noise
(`——S—S ee`). This does not affect the reasoning, because the facts that matter are in the
prose notes, but it is a real property of OCR on ruled tables. Scanned *PDFs* remain
untested because Poppler is not installed.

**5. Ollama fallback is slow on this hardware.** CPU-only inference took ~7 minutes for one
document with `gemma3:4b`; `qwen3:4b` was slower still and emits `<think>` blocks. The
failover architecture is sound, but a live demo of it on a full document is impractical here.

---

## Quick Reference

```bash
# Backend
uvicorn backend.main:app --port 8000

# Frontend (separate terminal)
streamlit run frontend/app.py

# Tests
pytest -q
```

| Concern | File |
|---|---|
| "How is this forward chaining?" | `rules.py` — the `while changed` loop, `iterations` in the UI |
| "What is non-monotonic here?" | `scoring.py` — the −2 corroboration retraction |
| "Where is First-Order Logic?" | `knowledge_base.py` — `Predicate.__repr__` |
| "How do you avoid hallucination?" | `qa.py` — grounded prompt; `llm_client.py` — never fabricates |
| "Perception vs reasoning?" | LLM extracts (`extractor.py`); Python reasons (`rules.py`) |
