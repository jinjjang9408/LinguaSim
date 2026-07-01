"""Agent classes for the language acquisition simulation."""
import anthropic
from config import CLAUDE_MODEL, CEFR, ENGLISH_AGENTS, LANGUAGES
from models import SimulationState, Message


def _fmt_history(history: list[Message], last_n: int = 20) -> str:
    recent = history[-last_n:] if len(history) > last_n else history
    lines = []
    for m in recent:
        lines.append(f"{m.speaker}: {m.text}")
    return "\n".join(lines)


def _cefr_description(level: str) -> str:
    descriptions = {
        "pre-A1": "zero English – you don't understand anything said to you in English",
        "A1":     "absolute beginner – you know maybe 50-100 English words (hello, yes, no, water, food, name)",
        "A2":     "elementary – you understand simple sentences, know ~500 words, speak in broken phrases",
        "B1":     "intermediate – you communicate on familiar topics with many errors, know ~1500 words",
        "B2":     "upper-intermediate – you communicate fairly well with occasional errors, ~3000 words",
        "C1":     "advanced – you speak fluently with only minor errors, near-native",
        "C2":     "mastery – you speak English like a native speaker",
    }
    return descriptions.get(level, "intermediate")


# ── English-speaking agents (A, B, C) ─────────────────────────────────────────

class EnglishAgent:
    def __init__(self, persona: dict, client: anthropic.Anthropic):
        self.name        = persona["name"]
        self.personality = persona["personality"]
        self._client     = client

    def speak(self, state: SimulationState) -> Message:
        topic   = state.get_topic()
        history = _fmt_history(state.history)

        system = (
            f"You are {self.name}, an English-speaking person. {self.personality}\n\n"
            "STRICT RULE: You speak ONLY English. Never use any other language.\n"
            f"You are talking with Alex, Beth, Carlos (all English speakers) and S "
            f"(a native {state.language_name} speaker who is learning English).\n"
            f"S's current English level: {_cefr_description(state.cefr_level)}.\n\n"
            "Guidelines:\n"
            "- Keep your message SHORT (1-3 sentences). Natural conversation, not a lecture.\n"
            "- If S's level is pre-A1/A1/A2, adapt your language accordingly (simpler words, "
            "slower pace – but still ONLY English).\n"
            "- Sometimes talk to the group, sometimes directly address S.\n"
            f"- Current conversation topic: {topic}\n"
            "- Do NOT start every message the same way. Be natural."
        )

        user = (
            f"Recent conversation:\n{history}\n\n"
            f"Now it's your turn to speak as {self.name}. "
            "Write only your spoken words (no action descriptions, no quotation marks)."
        )

        resp = self._client.messages.create(
            model=CLAUDE_MODEL, max_tokens=120, temperature=0.9,
            system=system, messages=[{"role": "user", "content": user}],
        )
        text = resp.content[0].text.strip()
        return Message(speaker=self.name, text=text, turn=state.turn,
                       proficiency_at_turn=state.proficiency)


# ── S – the language learner ───────────────────────────────────────────────────

def _s_system_prompt(state: SimulationState) -> str:
    lang     = LANGUAGES[state.language]
    cefr     = state.cefr_level
    errors   = lang["typical_errors"].get(cefr, "")
    pct      = state.proficiency

    if cefr == "pre-A1":
        english_instruction = (
            "You speak ONLY in your native language. You do not understand English at all. "
            "You might repeat English words back questioningly, but you respond in your native language. "
            "Show confusion, ask if anyone speaks your language."
        )
    elif cefr == "A1":
        english_instruction = (
            "You speak ALMOST ENTIRELY in your native language, but you now know a handful of "
            "English words (hello, yes, no, thank you, what, food, water, name, please, sorry). "
            "Occasionally drop one of these words into your native-language sentences."
        )
    elif cefr == "A2":
        english_instruction = (
            "You mostly speak your native language, but you're starting to build simple English phrases. "
            "Mix languages freely (code-switch). Attempt simple English sentences like "
            "'I want... water?' or 'My name Sam.' Make the grammar errors listed below."
        )
    elif cefr == "B1":
        english_instruction = (
            "You now speak MOSTLY English, but still switch to your native language "
            "when frustrated, emotional, or when you can't find a word. "
            "Your English has many errors. You try hard and self-correct sometimes."
        )
    elif cefr == "B2":
        english_instruction = (
            "You speak English most of the time with good comprehension. "
            "You occasionally slip into your native language for emphasis or when emotional. "
            "You make occasional grammatical errors, especially the typical ones listed below."
        )
    elif cefr == "C1":
        english_instruction = (
            "You speak English fluently and confidently. Only very minor errors remain. "
            "You rarely use your native language, maybe only for cultural expressions or emotion. "
        )
    else:  # C2
        english_instruction = (
            "You speak English like a native speaker. "
            "No detectable errors. Natural idioms, humor, cultural references all work perfectly."
        )

    return (
        f"You are Sam (S), a {state.language_name} native speaker living among English speakers.\n\n"
        f"Your English proficiency: {pct:.0f}% ({cefr}) — {_cefr_description(cefr)}\n\n"
        f"Language behavior at this level:\n{english_instruction}\n\n"
        f"Typical errors for your level ({cefr}): {errors}\n\n"
        "IMPORTANT:\n"
        "- Your responses must AUTHENTICALLY reflect your current proficiency level.\n"
        "- Show genuine struggle, progress, and personality.\n"
        "- React naturally to what others say — don't just answer mechanically.\n"
        "- Keep responses SHORT (1-4 sentences). Real conversation, not a monologue.\n"
        "- NO action descriptions. Just speak."
    )


class LearnerAgent:
    def __init__(self, client: anthropic.Anthropic):
        self._client = client

    def speak(self, state: SimulationState) -> Message:
        history = _fmt_history(state.history)
        system  = _s_system_prompt(state)

        user = (
            f"Recent conversation:\n{history}\n\n"
            "Now respond as Sam (S). "
            "Write only your spoken words."
        )

        resp = self._client.messages.create(
            model=CLAUDE_MODEL, max_tokens=150, temperature=1.0,
            system=system, messages=[{"role": "user", "content": user}],
        )
        text = resp.content[0].text.strip()
        return Message(speaker="S", text=text, turn=state.turn,
                       proficiency_at_turn=state.proficiency)
