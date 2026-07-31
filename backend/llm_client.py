"""
Resilient Dual-LLM Perception Client.

Primary:  Google Gemini (cloud)
Fallback: Ollama (local)

If both providers are unavailable the call raises LLMUnavailableError. It must never
return substitute content: DocMind is an evidence-reasoning system, so silently
fabricating facts would corrupt the knowledge base and every downstream inference.
"""
import logging
from backend.config import GEMINI_API_KEY, GEMINI_MODEL, OLLAMA_MODEL

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DocMind-LLM")


class LLMUnavailableError(RuntimeError):
    """Raised when both primary Gemini and fallback Ollama LLMs are unavailable."""
    pass


def _candidate_gemini_models() -> list[str]:
    """
    Model IDs to try, in order. The configured model is tried first; the remaining
    aliases cover keys whose project has no quota on a specific pinned version.
    """
    candidates = [GEMINI_MODEL, "gemini-flash-latest", "gemini-2.0-flash", "gemini-flash-lite-latest"]
    seen, ordered = set(), []
    for m in candidates:
        if m and m not in seen:
            seen.add(m)
            ordered.append(m)
    return ordered


def call_llm(prompt: str) -> str:
    """
    Resilient LLM call with automatic failover.
    Tries Google Gemini first; falls back to local Ollama on any failure.
    """
    failures = []

    # Attempt 1: Google Gemini (primary)
    if GEMINI_API_KEY and GEMINI_API_KEY.strip():
        try:
            import google.generativeai as genai
            genai.configure(api_key=GEMINI_API_KEY)
            for model_name in _candidate_gemini_models():
                try:
                    response = genai.GenerativeModel(model_name).generate_content(prompt)
                    if response and response.text:
                        logger.info(f"LLM response received from Gemini (primary, model={model_name})")
                        return response.text
                    failures.append(f"Gemini/{model_name}: empty response")
                except Exception as e:
                    # 404 (model retired) and 429 (no quota) are both per-model, so keep trying.
                    logger.warning(f"Gemini model '{model_name}' failed: {type(e).__name__}: {e}")
                    failures.append(f"Gemini/{model_name}: {type(e).__name__}: {e}")
        except Exception as e:
            logger.warning(f"Gemini client could not be initialised: {e}")
            failures.append(f"Gemini init: {type(e).__name__}: {e}")
    else:
        failures.append("Gemini: GEMINI_API_KEY is not set")

    logger.warning("Gemini unavailable. Initiating Ollama fallback.")

    # Attempt 2: Local Ollama (fallback)
    ollama_model = OLLAMA_MODEL if OLLAMA_MODEL and OLLAMA_MODEL.strip() else "llama3.2:3b"
    try:
        import ollama
        response = ollama.chat(
            model=ollama_model,
            messages=[{"role": "user", "content": prompt}]
        )
        logger.info(f"LLM response received from Ollama (fallback, model={ollama_model})")
        return response["message"]["content"]
    except Exception as e2:
        failures.append(f"Ollama/{ollama_model}: {type(e2).__name__}: {e2}")
        logger.error(f"Local Ollama fallback also failed: {e2}")
        raise LLMUnavailableError(
            "Both primary Gemini and local Ollama LLMs are unavailable.\n"
            "Ensure a valid GEMINI_API_KEY with available quota is set in .env, "
            "or that Ollama is running locally (`ollama serve`).\n"
            "Provider errors:\n  - " + "\n  - ".join(failures)
        ) from e2
