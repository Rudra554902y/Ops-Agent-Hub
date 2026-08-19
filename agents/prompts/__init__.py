import os

PROMPTS_DIR = os.path.dirname(__file__)

def _load_prompt(filename: str) -> str:
    path = os.path.join(PROMPTS_DIR, filename)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception as e:
        # Fallback empty string if not found
        return ""

TRIAGE_PROMPT_TEMPLATE = _load_prompt("triage.txt")
KNOWLEDGE_QUERY_PROMPT_TEMPLATE = _load_prompt("knowledge.txt")
ACTION_PROMPT_TEMPLATE = _load_prompt("action.txt")
VALIDATION_PROMPT_TEMPLATE = _load_prompt("validation.txt")
