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
