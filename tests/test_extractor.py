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
