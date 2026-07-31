import json
import re
import logging
from typing import List, Dict, Any
from backend.llm_client import call_llm

logger = logging.getLogger("DocMind-Extractor")

EXTRACTION_PROMPT_TEMPLATE = """
You are an expert criminal investigation AI parser. Analyze the following document text and extract all key entities and factual claims.

Return ONLY a valid JSON array of objects. Do not include markdown code block formatting or any commentary outside the JSON.
Each object must have these exact keys:
- "name": String (Person's full name)
- "role": String (one of: "Suspect", "Witness", or "Victim")
- "claimed_time": String or null (Timestamp or time range mentioned for this person)
- "claimed_location": String or null (Location claimed or observed for this person)
- "notes": String (Summary of their statement, motive, alibi, or key claims)
- "corroborated_by_witness": Boolean (true if another independent person/source corroborates this claim in the document, else false)

Extract ALL persons mentioned. If a person is mentioned multiple times at different times/locations, create separate entries.

Document Content:
---
{document_text}
---
"""


def extract_facts(document_text: str) -> List[Dict[str, Any]]:
    """Extract structured facts from document text using the LLM."""
    prompt = EXTRACTION_PROMPT_TEMPLATE.format(document_text=document_text)
    raw_response = call_llm(prompt)

    # Clean markdown code fences if present
    cleaned = re.sub(r"```json\s*", "", raw_response)
    cleaned = re.sub(r"```\s*", "", cleaned).strip()

    try:
        facts = json.loads(cleaned)
        if isinstance(facts, list):
            logger.info(f"Successfully extracted {len(facts)} facts from document")
            return facts
        else:
            logger.warning(f"LLM returned non-list JSON: {type(facts)}")
            return []
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM JSON extraction: {e}. Raw response: {raw_response[:500]}")
        return []
