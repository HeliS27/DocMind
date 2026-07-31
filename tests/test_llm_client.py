def test_llm_unavailable_error_exists():
    """LLMUnavailableError should be importable."""
    from backend.llm_client import LLMUnavailableError
    assert issubclass(LLMUnavailableError, RuntimeError)


def test_call_llm_function_exists():
    """call_llm function should be importable."""
    from backend.llm_client import call_llm
    assert callable(call_llm)
