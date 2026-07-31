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
