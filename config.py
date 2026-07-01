"""Language acquisition simulation – configuration."""

# ── Source languages S can speak ──────────────────────────────────────────────
LANGUAGES = {
    "spanish": {
        "name": "Spanish (Español)",
        "code": "es",
        "acquisition_rate": 0.72,   # relative speed vs. English (1.0 = fastest)
        "fsi_hours_to_c2": 1320,    # FSI Category I × 2.2 for C2
        "native_phrase": "¡Hola! No entiendo inglés.",
        "typical_errors": {
            "A1": "drops subject pronouns, uses direct Spanish negation ('I no understand'), no articles",
            "A2": "'I have 25 years' (tengo), missing -ing forms, wrong verb tense",
            "B1": "'since 2 hours' (desde), inverted questions, false cognates",
            "B2": "'I'm agree' (estoy de acuerdo), preposition errors, occasional tense confusion",
            "C1": "minor preposition nuances, natural Spanish sentence rhythm",
        },
    },
    "french": {
        "name": "French (Français)",
        "code": "fr",
        "acquisition_rate": 0.65,
        "fsi_hours_to_c2": 1320,
        "native_phrase": "Bonjour ! Je ne parle pas anglais.",
        "typical_errors": {
            "A1": "gender pronoun transfer ('she' for objects), 'I no have'",
            "A2": "'make' vs 'do' confusion, missing -ing, 'I am very hunger'",
            "B1": "'I am agree', liaison habits, negative question forms",
            "B2": "'remember of something', register mixing",
            "C1": "false cognates, slight formality mismatch",
        },
    },
    "portuguese": {
        "name": "Portuguese (Português)",
        "code": "pt",
        "acquisition_rate": 0.70,
        "fsi_hours_to_c2": 1320,
        "native_phrase": "Olá! Não falo inglês.",
        "typical_errors": {
            "A1": "subject dropping, articles omitted",
            "A2": "'I have X years', ser/estar confusion transfer",
            "B1": "preposition confusion, diminutive overuse",
            "B2": "false cognates ('embarassed' = pregnant?), prepositions",
            "C1": "intonation patterns, minor tense subtleties",
        },
    },
    "italian": {
        "name": "Italian (Italiano)",
        "code": "it",
        "acquisition_rate": 0.68,
        "fsi_hours_to_c2": 1320,
        "native_phrase": "Ciao! Non parlo inglese.",
        "typical_errors": {
            "A1": "subject dropping, double articles",
            "A2": "'I make a shower', future for plans confusion",
            "B1": "congiuntivo transfer, gerund misuse",
            "B2": "aspect errors, false cognates",
            "C1": "minor preposition, formality nuances",
        },
    },
    "german": {
        "name": "German (Deutsch)",
        "code": "de",
        "acquisition_rate": 0.55,
        "fsi_hours_to_c2": 1650,
        "native_phrase": "Hallo! Ich spreche kein Englisch.",
        "typical_errors": {
            "A1": "verb at end of clause, capitalized nouns",
            "A2": "'I go now home', compound noun creation, modal overuse",
            "B1": "separable verbs, genitive instead of 'of'",
            "B2": "subordinate clause word order, over-precision",
            "C1": "modal nuances, subtle formality differences",
        },
    },
    "arabic": {
        "name": "Arabic (العربية)",
        "code": "ar",
        "acquisition_rate": 0.28,
        "fsi_hours_to_c2": 4840,
        "native_phrase": "مرحبا! أنا لا أتكلم الإنجليزية.",
        "typical_errors": {
            "A1": "missing articles, consonant cluster difficulties, 'the book is beautiful the'",
            "A2": "missing 'be' verb, gender agreement errors, dual number transfer",
            "B1": "broken plural confusion, root-pattern thinking, 'I am agree'",
            "B2": "diglossia effects, preposition transfer",
            "C1": "pharyngeal stress patterns, subtle register",
        },
    },
    "korean": {
        "name": "Korean (한국어)",
        "code": "ko",
        "acquisition_rate": 0.20,
        "fsi_hours_to_c2": 4840,
        "native_phrase": "안녕하세요! 저는 영어를 못 해요.",
        "typical_errors": {
            "A1": "SOV word order, no articles at all, verb placed at end",
            "A2": "'Yesterday I school went', topic-prominent structures, missing plurals",
            "B1": "article omission persists, passive voice confusion, honorific transfer",
            "B2": "article errors, compound verbs, politeness level bleeding",
            "C1": "subtle article nuances, intonation differences",
        },
    },
    "mandarin": {
        "name": "Mandarin (普通话)",
        "code": "zh",
        "acquisition_rate": 0.20,
        "fsi_hours_to_c2": 4840,
        "native_phrase": "你好！我不会说英语。",
        "typical_errors": {
            "A1": "tonal stress transfer, no articles, time-first word order",
            "A2": "'Yesterday I go school', no plural markers, aspect confusion",
            "B1": "'very very' intensifiers, measure word transfer, tense omission",
            "B2": "article errors, degree complement structures",
            "C1": "tonal stress patterns in English, article nuances",
        },
    },
    "japanese": {
        "name": "Japanese (日本語)",
        "code": "ja",
        "acquisition_rate": 0.20,
        "fsi_hours_to_c2": 4840,
        "native_phrase": "こんにちは！英語が話せません。",
        "typical_errors": {
            "A1": "SOV order, no articles, subject dropping, katakana-English pronunciation",
            "A2": "'I study English am', missing plurals, overly formal speech",
            "B1": "passive overuse, article omission, vague answers to avoid imposition",
            "B2": "understatement patterns, 'it has been decided that'",
            "C1": "over-polite forms, subtle article errors",
        },
    },
}

# ── CEFR proficiency levels ───────────────────────────────────────────────────
CEFR = [
    ("pre-A1", 0,  10),
    ("A1",     10, 25),
    ("A2",     25, 45),
    ("B1",     45, 65),
    ("B2",     65, 80),
    ("C1",     80, 92),
    ("C2",     92, 100),
]

NATIVE_THRESHOLD = 92   # C2 considered "native-level" for this simulation

# ── English-speaking agent personas ──────────────────────────────────────────
ENGLISH_AGENTS = [
    {
        "name": "Alex",
        "personality": (
            "friendly and patient. You naturally slow down and use simpler words "
            "when S seems confused, but you don't talk down to them. You're genuinely "
            "curious about S's background and culture."
        ),
    },
    {
        "name": "Beth",
        "personality": (
            "warm and encouraging. You instinctively use gestures, point at objects, "
            "and use context clues to help communication. You celebrate S's progress "
            "enthusiastically without making it feel condescending."
        ),
    },
    {
        "name": "Carlos",
        "personality": (
            "casual and humorous. You use natural colloquial English and sometimes "
            "catch yourself using slang, then explain it when S looks puzzled. "
            "You treat S as a full peer from day one."
        ),
    },
]

# ── Conversation topics by S's proficiency phase ─────────────────────────────
TOPICS_BY_PHASE = {
    (0, 25):  [
        "greetings and introductions",
        "food and drink",
        "basic daily routines",
        "numbers, colors, simple objects",
        "where to find things nearby",
    ],
    (25, 50): [
        "shopping and money",
        "weather and seasons",
        "family and home",
        "work and hobbies",
        "likes and dislikes",
    ],
    (50, 75): [
        "past weekend experiences",
        "future plans and dreams",
        "opinions on everyday topics",
        "local news and events",
        "feelings and health",
    ],
    (75, 100): [
        "current events and news",
        "complex personal opinions",
        "abstract ideas and philosophy",
        "humor, sarcasm, and idioms",
        "cultural comparisons",
    ],
}

# ── Simulation parameters ─────────────────────────────────────────────────────
EVAL_EVERY_N_TURNS   = 8     # evaluate S's proficiency every N turns
HOURS_PER_TURN       = 0.4   # each conversation turn ≈ 24 minutes
IMMERSION_HOURS_DAY  = 8     # hours of language exposure per simulated day
MAX_TURNS            = 600   # hard cap per run
CLAUDE_MODEL         = "claude-haiku-4-5-20251001"   # fast + cheap for agents
EVAL_MODEL           = "claude-sonnet-4-6"           # stronger for evaluation
