"""Data models for the language acquisition simulation."""
from dataclasses import dataclass, field
from typing import Optional
from config import CEFR, NATIVE_THRESHOLD


@dataclass
class Message:
    speaker: str          # "Alex", "Beth", "Carlos", "S"
    text: str
    turn: int
    proficiency_at_turn: float = 0.0   # S's proficiency when this was spoken


@dataclass
class ProficiencySnapshot:
    turn: int
    score: float
    cefr: str
    english_ratio: float    # fraction of S's words that were English
    hours_immersed: float   # simulated hours at this point
    days_immersed: float


@dataclass
class SimulationState:
    language: str
    language_name: str
    acquisition_rate: float
    fsi_hours_to_c2: float

    proficiency: float = 0.0
    turn: int = 0
    history: list = field(default_factory=list)          # list[Message]
    snapshots: list = field(default_factory=list)        # list[ProficiencySnapshot]

    running: bool = False
    finished: bool = False
    native_reached_at_turn: Optional[int] = None
    native_reached_at_hours: Optional[float] = None
    native_reached_at_days: Optional[float] = None

    @property
    def cefr_level(self) -> str:
        for name, lo, hi in CEFR:
            if lo <= self.proficiency < hi:
                return name
        return "C2"

    @property
    def hours_immersed(self) -> float:
        from config import HOURS_PER_TURN, IMMERSION_HOURS_DAY
        return self.turn * HOURS_PER_TURN / self.acquisition_rate

    @property
    def days_immersed(self) -> float:
        from config import IMMERSION_HOURS_DAY
        return self.hours_immersed / IMMERSION_HOURS_DAY

    @property
    def is_native(self) -> bool:
        return self.proficiency >= NATIVE_THRESHOLD

    def record_snapshot(self, english_ratio: float = 0.0):
        snap = ProficiencySnapshot(
            turn          = self.turn,
            score         = self.proficiency,
            cefr          = self.cefr_level,
            english_ratio = english_ratio,
            hours_immersed= self.hours_immersed,
            days_immersed = self.days_immersed,
        )
        self.snapshots.append(snap)
        return snap

    def get_topic(self) -> str:
        import random
        from config import TOPICS_BY_PHASE
        for (lo, hi), topics in TOPICS_BY_PHASE.items():
            if lo <= self.proficiency < hi:
                return random.choice(topics)
        return "any topic of your choice"
