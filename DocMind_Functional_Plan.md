# DocMind: Case File Investigation Reasoning System
## Part 1: Functional Plan (v3.1 — Academic & Domain Functional Specification)

---

## 1. Executive Summary & Project Context

* **Project Title:** DocMind — An Intelligent Document Reasoning System for Case File Investigation
* **Course:** Bachelor of Engineering (B.E.) — Semester VI, Artificial Intelligence
* **Institution:** Lok Jagruti University (LJU), Institute of Engineering & Technology
* **Project Nature:** Individual AI Practical Project Submission

### Core Vision
DocMind is a hybrid Artificial Intelligence system designed to assist investigators in analyzing complex legal and criminal case files. In law enforcement and legal investigations, analyzing multiple witness statements, police reports, and alibi logs manually is prone to human error, oversight, and missing subtle contradictions.

DocMind bridges **modern Generative AI (Large Language Models)** with **classic Symbolic AI (Rule-Based Reasoning & Forward Chaining)**:
1. **Perception Layer (LLM + OCR):** Ingests raw case documents (plain text, scanned PDFs, or images) and extracts structured facts (names, roles, timestamps, locations, claims).
2. **Knowledge Representation Layer (FOL Predicates):** Converts extracted facts into formal First-Order Logic predicates stored in a structured Knowledge Base — e.g., `ClaimedLocation("Mark", "Office", "10:00 PM")`, `HasMotive("Mark", "debt")`.
3. **Inference Engine (Iterative Forward Chaining):** Applies deterministic production rules in an iterative loop until no new inferences can be derived — detecting contradictions, flagging unreliable witnesses, and producing derived facts that feed back into the knowledge base.
4. **Non-Monotonic Scoring Engine:** Dynamically adjusts suspect suspicion scores as new evidence arrives — scores increase with contradictions/motives and **retract** when independent witnesses corroborate claims.
5. **Conversational Engine (Grounded Q&A):** Answers natural language queries about the case strictly based on extracted facts and derived inferences to avoid hallucination.

---

## 2. Syllabus Mapping & Realistic Scope Strategy

### A. Academic Realism Policy
To deliver a **realistic, production-grade AI project**, DocMind does **not** attempt to artificially cram every unrelated topic from the syllabus (such as 8-Puzzle, Water-Jug Problem, Min-Max Game Search, or Blocks World Planning). Attempting to include game-playing algorithms in a legal document investigation app makes the project feel artificial and poorly designed to academic evaluators.

Instead, DocMind deeply implements **5 core syllabus units (Units 4, 5, 6, 9, 10)** which together form the complete architecture of a modern **Expert System**.

### B. Detailed Syllabus Mapping Table

| DocMind Feature / Module | Syllabus Unit | Specific Topic / Concept Mapped | Academic Justification |
|---|---|---|---|
| **OCR & Text Preprocessing** (`ocr.py`) | **Unit 9:** Natural Language Processing | *9.1 Overview of NLP / 9.2 Phases of NLP* | Document digitization, noise reduction, and text extraction from raw image/PDF formats. |
| **Structured Fact Extraction** (`extractor.py`) | **Unit 9:** Natural Language Processing & AI Tools | *9.2 NLP Application / 10.4 AI Recent Trends & Tools* | Using LLM prompt engineering as a semantic NLP parser to extract structured entities from unstructured prose. |
| **Formal Predicate Knowledge Base** (`knowledge_base.py`) | **Unit 4:** Knowledge Representation & Logical Agents | *4.1 Knowledge Representation / 4.4 Knowledge-based agents / 4.6 First-Order Logic* | Facts stored as formal FOL predicates: `ClaimedLocation(Person, Loc, Time)`, `HasMotive(Person, Motive)`, `Corroborated(Person, Witness)`. Enables structured logical reasoning over domain assertions. |
| **Iterative Forward Chaining Rules Engine** (`rules.py`) | **Unit 4 & Unit 5:** Logical Agents & FOL Inference | *4.7 Propositional Inferences / 4.8 & 5.4 Forward Chaining* | Production rules fire iteratively in a loop until **fixpoint** (no new facts derived). Derived facts (e.g., `Unreliable(Witness)`) feed back as inputs for subsequent rule iterations, forming genuine inference chains. |
| **Non-Monotonic Suspicion Scoring** (`scoring.py`) | **Unit 6:** Symbolic & Probabilistic Reasoning | *6.1 Logical Reasoning / 6.2 Non-Monotonic Reasoning* | Suspicion score updates dynamically as evidence arrives. Corroboration **retracts** prior score increments — a textbook non-monotonic reasoning pattern. |
| **Hybrid Expert System Architecture** | **Unit 10:** Expert Systems & AI Tools | *10.1 ES Overview / 10.2 Components of ES / 10.3 Building an ES* | Complete Expert System: Knowledge Base (DB + Predicates), Inference Engine (`rules.py` forward chaining loop), User Interface (Streamlit), and Explanation Facility (`reasons` log per suspect). |
| **Natural Language Q&A Engine** (`qa.py`) | **Unit 9 & Unit 10:** NLP & Modern AI Tools | *9.1 NLP / 10.4 AI Recent Trends (LLM)* | Context-grounded Q&A over extracted case facts, combining LLM language understanding with strict factual bounds. |

---

## 3. Key Design Decisions & Refinements

1. **Iterative Forward Chaining (Not Single-Pass):**
   * The rules engine runs in a `while changed` loop. Each iteration may produce **derived facts** (e.g., flagging a witness as "unreliable") that become inputs to subsequent rule evaluations. This continues until a fixpoint is reached — no new facts or contradictions can be derived. This is genuine forward chaining per Unit 5 of the syllabus.

2. **Formal Predicate Knowledge Representation:**
   * A dedicated `Predicate` data structure converts raw JSON facts into typed logical predicates. This makes the code directly match the FOL claims in the academic report — evaluators can see `Predicate("ClaimedLocation", "Mark", {"location": "Office", "time": "10:00 PM"})` in the actual running code, not just in documentation.

3. **Derived Inference Facts (Inference Chains):**
   * Rules don't just output contradictions — they produce **new derived facts** that feed back into the knowledge base. Example inference chain:
     * `Witness A contradicts Witness B` → Derived: `Unreliable(A)` and `Unreliable(B)` → Scoring rule: unreliable witnesses' corroborations are discounted → Final suspicion scores change.
   * This creates visible multi-step reasoning that an evaluator can trace.

4. **Non-Monotonic Score Retraction:**
   * When a suspect's alibi is independently corroborated, their suspicion score is **reduced** (-2 points), demonstrating belief retraction. When that corroborating witness is later flagged as unreliable by the inference engine, the retraction itself may be reconsidered.

5. **Resilient Dual-LLM Perception Architecture:**
   * Primary: Cloud-based Google Gemini. Automatic failover to local Ollama if Gemini fails.

6. **Clean AI Core vs. Engineering Infrastructure Boundary:**
   * The project report explicitly separates AI modules (Predicates, Forward Chaining, Scoring, Q&A) from supporting infrastructure (FastAPI, SQLite, JWT Auth, Streamlit UI).

---

## 4. Functional Scope & Module Breakdown

```
                             +-----------------------------------+
                             |     User / Investigator (UI)      |
                             +-----------------------------------+
                                               |
                                        (Streamlit Client)
                                               |
                                               v
                             +-----------------------------------+
                             |     FastAPI Backend & JWT Auth    |
                             +-----------------------------------+
                                               |
                     +-------------------------+-------------------------+
                     |                                                   |
                     v                                                   v
        +-------------------------+                         +----------------------------------+
        |  Perception Layer (AI)  |                         |  Symbolic Reasoning Engine (AI)  |
        +-------------------------+                         +----------------------------------+
        | - OCR (Pytesseract)     |                         | - FOL Predicate Knowledge Base   |
        | - Facts Extraction      |                         | - Iterative Forward Chaining     |
        | - Resilient LLM Client  |                         | - Derived Fact Inference Chains  |
        |   (Gemini -> Ollama)    |                         | - Non-Monotonic Scoring Engine   |
        +-------------------------+                         | - Grounded QA Engine             |
                     |                                      +----------------------------------+
                     |                                                   |
                     +-------------------------+-------------------------+
                                               |
                                               v
                             +-----------------------------------+
                             |  SQLite Knowledge Base (Database) |
                             +-----------------------------------+
```

### Module 1: User Security & Workspace Management
* **User Accounts:** Sign up and log in using encrypted passwords (Bcrypt).
* **Case Isolation:** Multi-case workspace support where each investigator's cases, documents, facts, and investigation results are isolated via JSON Web Tokens (JWT).

### Module 2: Document Ingestion & OCR Preprocessing
* **Multi-Format Ingestion:** Supports `.txt` documents as well as scanned paper documents and photographs in `.png`, `.jpg`, and `.pdf` formats.
* **OCR Pipeline:** Utilizes Tesseract OCR (`pytesseract`) and `pdf2image` to convert scanned visual evidence into clean raw text before sending to the extraction pipeline.

### Module 3: Knowledge Extraction (Perception Layer)
* **LLM Entity & Fact Extractor:** Processes document text through structured prompt engineering to produce structured JSON records containing:
  * Suspect/Witness Names & Roles (e.g., Suspect, Witness, Victim)
  * Stated Timestamps & Time Windows
  * Stated Locations
  * Motives, Key Claims, and Alibis
  * Corroborating mentions.

### Module 4: Formal Knowledge Representation (FOL Predicates)
* **Predicate Construction:** Raw JSON facts are converted into formal `Predicate` objects:
  * `ClaimedLocation(Person, Location, Time)`
  * `HasMotive(Person, MotiveDescription)`
  * `Corroborated(Person, WitnessName)`
  * `HasAccess(Person, AccessType)`
* **Knowledge Base Class:** Maintains a queryable collection of predicates with methods to add, query, and check for specific predicate patterns.

### Module 5: Iterative Forward Chaining Rules Engine
* **Production Rules (IF → THEN):**
  1. *Time-Location Contradiction Rule:* IF Person claims Location X at Time T AND (Witness OR Log) places Person at Location Y at same Time T → THEN derive `Contradiction(Person, "time-location conflict")`.
  2. *Inter-Witness Contradiction Rule:* IF Witness A's core claim contradicts Witness B's core claim → THEN derive `Unreliable(A)` AND `Unreliable(B)`.
  3. *Uncorroborated Alibi Rule:* IF Person's claim has no independent corroboration → THEN derive `Uncorroborated(Person)`.
  4. *Motive & Access Rule:* IF Person has identified motive AND direct access → THEN derive `HighRisk(Person)`.
  5. *Unreliable Corroboration Discount Rule (Derived):* IF Person's alibi was corroborated by Witness W AND `Unreliable(W)` has been derived → THEN discount the corroboration.
* **Iterative Loop:** Rules fire repeatedly until no new predicates or contradictions are derived (fixpoint reached).

### Module 6: Non-Monotonic Suspicion Scoring
* **Dynamic Point System:**
  * Base suspicion score = 0.
  * +3 Points: Direct time/location contradiction detected.
  * +2 Points: Identified motive + access (applied once per person).
  * +1 Point: Statement remains completely uncorroborated.
  * -2 Points: Statement fully corroborated by an independent non-suspect witness (Score Retraction).
  * +1 Point: Corroborating witness flagged as unreliable (partial retraction reversal).
* **Ranked Suspect Display:** Ranked list with transparent, audit-ready explanation for each point.

### Module 7: Grounded Conversational Q&A Engine
* **Fact-Grounded Q&A:** Investigators ask natural-language questions; LLM answers using *only* extracted facts, derived inferences, and detected contradictions.

---

## 5. User Journey & Operational Workflow

1. **Authentication:** Investigator logs into DocMind dashboard.
2. **Case Creation:** Investigator creates a new Case (e.g., *"Case #402: TechCorp Vault Theft"*).
3. **Document Upload:** Investigator uploads police reports, witness statements, alibi logs, and security access logs (mix of `.txt` and scanned `.png`/`.pdf`).
4. **Trigger Extraction:** Clicking **"Extract Facts"** executes OCR on image files, calls the resilient LLM client, converts results to formal FOL predicates, and populates the Knowledge Base.
5. **Trigger Analysis:** Clicking **"Analyze Case"** executes the iterative forward chaining engine and non-monotonic scoring, rendering:
   * Formal Predicate Knowledge Base View
   * Derived Facts & Inference Chain Log
   * Logical Contradictions Found (with severity)
   * Ranked Suspect Suspicion Scores & Reason Audit Trail.
6. **Investigative Q&A:** Investigator types free-text questions into the Q&A bar to query case details.

---

## 6. Academic Presentation & Demo Script (5-7 Mins)

1. **Opening Statement (30 Secs):** Explain that DocMind is a **Hybrid AI Expert System** combining LLM perception with iterative forward-chaining symbolic logic, formal FOL knowledge representation, and non-monotonic uncertainty reasoning.
2. **Syllabus Mapping Presentation (1 Min):** Show the Syllabus Mapping Table to prove coverage of Units 4, 5, 6, 9, and 10.
3. **Live Demonstration (3 Mins):**
   * Log in → Create Case → Upload sample documents (police report, witness statements, alibi log, security access log).
   * Run **Extract Facts** → Show formal FOL predicate transformation.
   * Run **Analyze Case** → Highlight the iterative forward chaining loop: show that the first pass detects a time contradiction, the second pass derives "unreliable witness," and scoring adjusts accordingly.
   * Ask Q&A question → Demonstrate factual grounding.
4. **Resilience & Failover Defense (1 Min):** Invalidate Gemini key, show Ollama seamlessly takes over.
5. **Conclusion & Viva Defense (1 Min):** Answer evaluator questions. Key viva points:
   * *"How is this forward chaining?"* → "Rules fire iteratively in a loop. Derived facts from one pass become inputs for the next. The loop stops at fixpoint."
   * *"What is non-monotonic about it?"* → "A corroborated alibi reduces suspicion. But if that corroborating witness is later inferred to be unreliable, the score adjustment is partially reversed."
   * *"What's the difference between perception and reasoning?"* → "LLM extracts; Python reasons. The LLM never sees the rules or scores."
