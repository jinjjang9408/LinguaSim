"""Evaluator agent: scores S's English proficiency from recent messages."""
import json
import anthropic
from config import EVAL_MODEL, CEFR, LANGUAGES
from models import SimulationState, Message


_SYSTEM = """You are an expert linguistics evaluator specializing in second language acquisition.
Your task is to objectively evaluate a learner's English proficiency based on their recent utterances.
Be precise and consistent. Respond ONLY with valid JSON."""

_TEMPLATE = """Native language of S: {language_name}
S's previous score: {prev_score:.1f}%

Recent messages from S (last {n} turns):
{s_messages}

Full recent context (so you understand what was being discussed):
{full_context}

Evaluate S's CURRENT English proficiency on a 0-100 scale:
  0-10:  Pre-A1 (no English, only native language)
  10-25: A1 (single words, basic phrases only)
  25-45: A2 (simple broken sentences, heavy native language mixing)
  45-65: B1 (communicates on familiar topics, many errors)
  65-80: B2 (good communication, occasional errors)
  80-92: C1 (fluent, minor errors)
  92-100: C2 / Native (near-perfect)

Consider:
- What fraction of S's words are English vs. native language?
- Grammar accuracy at their current level
- Vocabulary range and appropriateness
- Progression from their previous score (can go up OR down if they regressed)

Respond in JSON:
{{
  "score": <float 0-100>,
  "cefr": "<pre-A1|A1|A2|B1|B2|C1|C2>",
  "english_word_ratio": <float 0-1>,
  "reasoning": "<1-2 sentence justification>",
  "notable_progress": "<one specific thing S did better>",
  "remaining_gap": "<main thing still holding S back>"
}}"""


def evaluate(state: SimulationState, client: anthropic.Anthropic) -> dict:
    """Evaluate S's current English proficiency. Returns evaluation dict."""
    # Collect S's recent messages
    recent_all = state.history[-state.turn:] if len(state.history) < 30 else state.history[-30:]
    s_messages = [m for m in recent_all if m.speaker == "S"]

    if not s_messages:
        return {"score": 0.0, "cefr": "pre-A1", "english_word_ratio": 0.0,
                "reasoning": "No messages from S yet.", "notable_progress": "", "remaining_gap": ""}

    s_text_block = "\n".join(f"  • {m.text}" for m in s_messages[-10:])
    full_ctx     = "\n".join(f"{m.speaker}: {m.text}" for m in recent_all[-20:])

    prompt = _TEMPLATE.format(
        language_name = state.language_name,
        prev_score    = state.proficiency,
        n             = len(s_messages[-10:]),
        s_messages    = s_text_block,
        full_context  = full_ctx,
    )

    try:
        resp = client.messages.create(
            model   = EVAL_MODEL,
            max_tokens = 300,
            temperature = 0,
            system  = _SYSTEM,
            messages = [{"role": "user", "content": prompt}],
        )
        raw = resp.content[0].text.strip()
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw.strip())
    except Exception as e:
        print(f"[evaluator] error: {e}")
        # Fallback: gentle upward nudge
        return {
            "score": min(state.proficiency + 1.5, 100),
            "cefr": state.cefr_level,
            "english_word_ratio": 0.5,
            "reasoning": "Evaluation error – estimated slight progress.",
            "notable_progress": "",
            "remaining_gap": "",
        }


def blend_score(old: float, new_eval: float, alpha: float = 0.35) -> float:
    """Smooth the proficiency update to avoid wild jumps."""
    return old + alpha * (new_eval - old)
