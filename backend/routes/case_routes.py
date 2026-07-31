import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session

from backend.db import get_db
from backend.models import User, Case, Document, Fact, Contradiction, SuspicionScore
from backend.schemas import CaseCreate, CaseResponse, QuestionRequest, QAResponse
from backend.auth import get_current_user
from backend.ocr import extract_text_from_file, OCRUnavailableError
from backend.extractor import extract_facts
from backend.llm_client import LLMUnavailableError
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

    try:
        raw_text = extract_text_from_file(contents, file.filename)
    except OCRUnavailableError as e:
        # Missing native OCR toolchain — actionable setup problem, not a bad request.
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read '{file.filename}': {e}")

    if not raw_text.strip():
        raise HTTPException(
            status_code=422,
            detail=f"No text could be extracted from '{file.filename}'. "
                   f"If this is a scanned document, verify the scan quality."
        )

    source_type = "txt" if file.filename.lower().endswith((".txt", ".log")) else "ocr"

    doc = Document(case_id=case.id, filename=file.filename, raw_text=raw_text, source_type=source_type)
    db.add(doc)
    db.commit()
    return {"message": "Document uploaded successfully", "filename": file.filename, "text_length": len(raw_text)}


@router.post("/{case_id}/extract")
def trigger_extraction(case_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    case = get_user_case(case_id, current_user.id, db)
    if not case.documents:
        raise HTTPException(status_code=422, detail="No documents uploaded for this case yet.")

    # Clear existing facts (idempotent re-run)
    db.query(Fact).filter(Fact.case_id == case.id).delete()

    extracted_count = 0
    for doc in case.documents:
        try:
            raw_facts = extract_facts(doc.raw_text)
        except LLMUnavailableError as e:
            # Surface the perception-layer outage rather than committing an empty KB.
            db.rollback()
            raise HTTPException(status_code=503, detail=str(e))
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
                   "claimed_location": f.claimed_location, "notes": f.notes,
                   "corroborated_by_witness": f.corroborated_by_witness} for f in case.facts]
    contradiction_data = [{"person": c.person, "conflict": c.conflict, "severity": c.severity}
                          for c in case.contradictions]

    # Re-derive inference facts so the Q&A engine is grounded in the symbolic layer too,
    # not just the raw extracted facts.
    derived_facts = find_contradictions(facts_data)["derived_facts"] if facts_data else []

    try:
        answer = answer_question(req.question, facts_data, contradiction_data, derived_facts)
    except LLMUnavailableError as e:
        raise HTTPException(status_code=503, detail=str(e))
    return {"answer": answer}
