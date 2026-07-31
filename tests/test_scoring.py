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
