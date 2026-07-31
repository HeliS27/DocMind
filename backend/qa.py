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
