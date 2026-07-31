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

            # RefutedAlibi derived fact: stated departure disproved by later on-scene evidence
            if kb.exists("RefutedAlibi", person) and "refuted_alibi" not in applied_categories.get(person, set()):
                scores[person] += 2
                reasons[person].append("Derived inference: RefutedAlibi — stated departure disproved by evidence (+2)")
                applied_categories[person].add("refuted_alibi")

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
