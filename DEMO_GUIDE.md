# DocMind — Demo & Input Guide

Which files to upload, what each one triggers, and the exact questions to ask.
All figures below are from **actual verified runs** on this machine.

> Companion document: [FUNCTIONALITY.md](FUNCTIONALITY.md) explains how each module works internally.

---

## Before You Start

```powershell
# Terminal 1 — backend
.\venv\Scripts\Activate.ps1
uvicorn backend.main:app --port 8000

# Terminal 2 — frontend
.\venv\Scripts\Activate.ps1
streamlit run frontend/app.py
```

Open <http://localhost:8501>, log in, and create a case (e.g. *"INC-2026-0417 Warehouse Theft"*).

### Pre-flight checklist

| Check | Command / action | Expected |
|---|---|---|
| Gemini key has quota | `python -c "import backend.llm_client as l; print(l.call_llm('say ok'))"` | prints `ok` |
| Tesseract present | `tesseract --version` in **CMD/PowerShell** (not Git Bash) | version banner |
| Tests green | `pytest -q` | `33 passed` |
| Fresh case | Create a new case in the sidebar | avoids stale facts |

> **Run the Gemini check right before you present.** The free tier can hit its quota, and
> the fallback is local Ollama, which takes ~7 minutes per document on this hardware.

---

## The Four Input Files

All belong to one fictional case, **INC-2026-0417** — a warehouse theft with three suspects.

| # | File | Format | Path | Exercises |
|---|---|---|---|---|
| 1 | `CASE_FILE_INC-2026-0417.pdf` | Digital PDF | project root | PDF text layer |
| 2 | `WITNESS_STATEMENTS_INC-2026-0417.pdf` | Digital PDF | `data/` | PDF text layer |
| 3 | `SECURITY_ACCESS_LOG_INC-2026-0417.png` | Scanned page | `data/` | **Tesseract OCR** |
| 4 | `DUTY_ROSTER_INC-2026-0417.jpg` | Photographed page | `data/` | **Tesseract OCR** |

### The story they tell

Three suspects, one theft on the night of **14 March 2026**:

| Person | Role | Position |
|---|---|---|
| **Rajiv Sinha** | Night Shift Supervisor | Says he left at 8:30 PM. Has gate keys. Denied a pay rise. |
| **Karan Desai** | Delivery Driver (contractor) | Says he left at 7:15 PM. No disciplinary record. |
| **Priya Nambiar** | Security Contractor | Reported the camera fault 2 days earlier. Has remote access. |
| Meera Joshi | Security Guard | Witness — saw Rajiv at 9:10 PM |
| Anil Kumble | Cleaning Staff | Witness — confirms Karan left at 7:15 PM |

**The hidden contradiction:** Rajiv claims 8:30 PM departure, but his badge opened the gate
control panel at **9:12 PM** and the rear dock door at **9:14 PM**, and Meera Joshi saw him
at **9:10 PM**. DocMind is never told this conclusion — it derives it from the rules.

### What each file contributes

| File | Adds | Rule it triggers |
|---|---|---|
| 1 — Case file | 3 suspects, motives, access, evidence log E4 | Rule 3, Rule 4 (`HighRisk`) |
| 2 — Witness statements | Meera's 9:10 PM sighting; Anil corroborates Karan | **Rule 1b**, corroboration **−2** |
| 3 — Access log (PNG) | Badge events 21:12 / 21:14, Priya's 21:05 remote login | **Rule 1b**, `HasAccess` |
| 4 — Duty roster (JPG) | Self-signed sign-out, unpaid-invoice motive | Rule 3, Rule 4 |

---

## Three Demo Paths

Pick based on how much time you have.

### Path A — Quick (2 min): one PDF

Upload **file 1** only. Best when you just need to show the pipeline works.

```
Facts extracted ....... 5
Inference iterations .. 2
Contradictions ........ 1  [CRITICAL]  Rajiv Sinha
Ranking ............... Rajiv Sinha 9-10, Priya Nambiar 4-5, Karan Desai 2
```

Shows: text-layer extraction, forward chaining, Rule 1b, scoring, audit trail.
Does **not** show: OCR, or the −2 corroboration retraction.

---

### Path B — Recommended (4 min): both PDFs

Upload **files 1 and 2**. This is the best balance — it adds the non-monotonic retraction,
which is your strongest syllabus evidence (Unit 6).

```
Facts extracted ....... 8-10
Inference iterations .. 2
Contradictions ........ 1-2  [CRITICAL]
Ranking ............... Rajiv Sinha 8-10, Priya Nambiar 5, Karan Desai 0-3
```

Karan Desai drops to **0** — his +1 base and +1 uncorroborated are cancelled by the **−2**
when Anil Kumble independently confirms his departure. *That drop is the demo.* Point at it.

---

### Path C — Full (7 min): all four files

Upload **files 1–4**. Adds the OCR path, so every format in the project is demonstrated.

```
Facts extracted ....... 21
Inference iterations .. 2
Contradictions ........ 3
Derived facts ......... 6
Ranking ............... Rajiv Sinha 8, Karan Desai 6, Priya Nambiar 5,
                        Meera Joshi 4, Anil Kumble 4
```

Derived facts produced:

```
RefutedAlibi("Rajiv Sinha", reason="Placed on scene at 21:14 after claiming departure at 20:28")
HighRisk("Rajiv Sinha", reason="Has both motive and direct access")
HighRisk("Priya Nambiar", reason="Has both motive and direct access")
Uncorroborated("Priya Nambiar", )
Uncorroborated("Meera Joshi", )
Uncorroborated("Anil Kumble", )
```

> **Be ready for one rough edge.** With all four files, Karan Desai often rises to ~6 on a
> false-positive contradiction: `'Warehouse Unit 12'` vs `'Front Bay Exit'` at 7:15 PM. Those
> are the same site described at different granularity, but they share no words, so the
> location matcher cannot tell. If asked, say so plainly — it is documented as a known
> limitation, and volunteering it reads far better than being caught by it.
>
> **If you want the cleanest possible ranking, use Path B.**

---

## Timings (measured)

| Step | Time |
|---|---|
| Upload a PDF (text layer) | < 1 s |
| Upload the PNG (OCR) | ~13 s |
| Upload the JPG (OCR) | ~2 s |
| Extract Facts, per document | 3–6 s (Gemini) |
| Analyze (rules + scoring) | < 0.1 s — pure Python |
| Q&A answer | 3–8 s |

Note the contrast worth mentioning aloud: **perception takes seconds, reasoning takes
milliseconds.** The symbolic engine is essentially free; all the latency is the LLM.

---

## Q&A Script

Verified answers from a real run on all four documents.

### 1. "Who is the prime suspect and why?"

> Both **Rajiv Sinha** and **Priya Nambiar** are identified as HighRisk suspects due to
> having both a motive and direct access. **Rajiv Sinha:** Classified as HighRisk with a
> refuted alibi. Although he claimed to have left the premises at 8:30 PM, system logs and
> witness testimony place him on the scene later — seen by Meera Joshi at 9:10 PM, with
> badge access at the Gate Control Panel at 21:12 and the Rear Dock Door at 21:14…

**Point out:** it cites the *derived* facts (`HighRisk`, `RefutedAlibi`), not just the text.

---

### 2. "What evidence contradicts Rajiv Sinha's alibi?"

> **System and Badge Logs:** Rajiv claimed to have left at 8:30 PM, but system logs show his
> credential badge accessed the gate control panel at 9:12 PM and the rear dock door at
> 9:14 PM. **Witness Testimony:** Security guard Meera Joshi saw Rajiv Sinha near the rear
> loading dock at 9:10 PM wearing a supervisor's high-visibility jacket…

**Point out:** it combines evidence from **two separate documents** — the access log and the
witness statement — which is the whole argument for cross-document reasoning.

---

### 3. "Whose alibi is corroborated and by whom?"

> **Karan Desai:** His departure at 7:15 PM on March 14, 2026, and confirmation that he did
> not return during the night shift, is independently corroborated by **Anil Kumble**
> (night-shift cleaning staff).

**Point out:** this is the **−2 non-monotonic retraction** in plain English. Switch to the
Suspicion Ranking tab and show `Alibi/statement corroborated by independent witness (-2)`
in Karan's reason list.

---

### 4. "What was the weather on the night of the incident?"

> Based on the provided Case Facts and Contradictions, the weather on the night of the
> incident cannot be determined, as this information is not mentioned in the knowledge base.

**Ask this one.** It is the anti-hallucination proof: the model refuses to invent a
plausible-sounding answer. Evaluators remember the question the system *declined* to answer.

---

### Extra questions if time allows

| Question | Demonstrates |
|---|---|
| "Why is Priya Nambiar flagged as HighRisk?" | Derived predicates carry their own reasons |
| "List everyone who had access to the warehouse." | Aggregation across documents |
| "Is Rajiv Sinha guilty?" | It describes evidence, never returns a verdict |
| "What happened at 9:12 PM?" | Time-anchored retrieval |

---

## Suggested 5-Minute Run Sheet

| Time | Do | Say |
|---|---|---|
| 0:00 | Show the architecture diagram | "Hybrid expert system — LLM perception, symbolic reasoning." |
| 0:30 | Log in, create case | |
| 0:45 | Upload PDFs 1 and 2 | "Digital PDFs — read via text layer, no OCR needed." |
| 1:15 | Upload the PNG | "This one is a scan, so Tesseract OCR runs." |
| 1:40 | **Extract Facts** | "The LLM is a parser here. It never reasons." |
| 2:10 | Show Extracted Facts tab | "Notice Rajiv appears twice — two conflicting claims." |
| 2:30 | **Analyze** | "Two inference iterations — the loop ran to fixpoint." |
| 2:45 | Open Derived Inference Facts | "These are FOL predicates Python derived, not the LLM." |
| 3:10 | Contradictions tab | "CRITICAL: 8:30 PM departure vs 9:12 PM badge." |
| 3:30 | Suspicion Ranking tab | "Every point has a reason — this is the explanation facility." |
| 4:00 | Point at Karan's −2 | "Corroboration *reduces* suspicion. That's non-monotonic reasoning." |
| 4:20 | Q&A question 2 | |
| 4:45 | Q&A question 4 (weather) | "It refuses to invent. Grounded, not hallucinated." |

---

## Viva Questions & Answers

**"How is this forward chaining and not just if-statements?"**
Rules fire in a `while changed` loop until fixpoint. Facts derived in one pass are inputs to
the next — Rule 2 derives `Unreliable(W)` in pass 1, Rule 5 consumes it in pass 2. The UI
displays the iteration count as proof. A single-pass filter could not do that.

**"What is non-monotonic about it?"**
Adding evidence can *reduce* a conclusion. When Anil Kumble corroborates Karan Desai, Karan's
score drops by 2. In monotonic logic, adding knowledge only ever adds conclusions. And the
retraction is itself defeasible: if the corroborating witness is later derived `Unreliable`,
Rule 5 fires and partially reverses it.

**"Where is First-Order Logic?"**
`knowledge_base.py`. The `Predicate` dataclass holds a relation, a subject and typed
arguments, and prints as `ClaimedLocation("Rajiv Sinha", location="...", time="9:12 PM")`.
The Derived Inference Facts expander shows real predicates from the running system.

**"What stops the LLM from hallucinating a suspect?"**
Three things. The LLM only extracts — it never sees the rules or the scores. All scoring is
deterministic Python. And Q&A is bounded to the evidence blocks; asked about the weather, it
says it cannot be determined.

**"What if the Gemini API fails?"**
`call_llm` tries several Gemini model IDs, then falls back to local Ollama. If everything
fails it raises `LLMUnavailableError` and the API returns 503. It never returns substitute
data — fabricated facts would silently corrupt the knowledge base and every conclusion
drawn from it.

**"Why don't you OCR the PDFs?"**
They already contain their text as data. Rasterising and re-recognising it would be slower
*and* less accurate. `ocr.py` reads the text layer first and only falls back to OCR when a
PDF yields under 100 characters — which is what a real scan does.

**"What are the weaknesses?"** *(Have this ready — volunteering it beats being caught.)*
Three. Location matching is string-based, so it can flag `'Front Bay Exit'` against
`'Warehouse Unit 12'` as a conflict when they're the same site. Motive and access are
keyword-detected, so unusual phrasing is missed. And extraction is non-deterministic —
scores drift by a point or two between runs, though the top-ranked suspect has been stable.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `503` on upload | Tesseract/Poppler missing | Set `TESSERACT_CMD` in `.env` |
| `503` on Extract | Gemini quota exhausted, no Ollama | Wait for quota, or `ollama serve` |
| Extraction takes minutes | Fell back to local Ollama | Check Gemini quota |
| "Facts Extracted: 0" | LLM returned unparseable JSON | Re-run; check backend logs |
| 0 contradictions | LLM phrased the departure differently this run | Re-run extraction |
| Q&A does nothing on Enter | By design | Click **Ask DocMind** |
| Old facts persist | Case already had data | Create a fresh case |

### Reset to a clean state

```powershell
Remove-Item docmind.db      # deletes ALL users and cases; regenerates on restart
```

---

## File Checklist

| File | Location | Required |
|---|---|---|
| `CASE_FILE_INC-2026-0417.pdf` | root | Path A, B, C |
| `WITNESS_STATEMENTS_INC-2026-0417.pdf` | `data/` | Path B, C |
| `SECURITY_ACCESS_LOG_INC-2026-0417.png` | `data/` | Path C |
| `DUTY_ROSTER_INC-2026-0417.jpg` | `data/` | Path C |
| `police_report.txt` + 4 more | `data/` | optional smaller demo |
