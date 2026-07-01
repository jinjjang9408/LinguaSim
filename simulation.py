"""Simulation orchestrator: manages turn-taking and calls agents/evaluator."""
import random
import time
import anthropic
from typing import Callable, Optional

from config import (ENGLISH_AGENTS, EVAL_EVERY_N_TURNS, MAX_TURNS,
                    NATIVE_THRESHOLD, LANGUAGES, HOURS_PER_TURN, IMMERSION_HOURS_DAY)
from models import SimulationState, Message
from agents import EnglishAgent, LearnerAgent
from evaluator import evaluate, blend_score


def make_state(language: str) -> SimulationState:
    lang = LANGUAGES[language]
    return SimulationState(
        language         = language,
        language_name    = lang["name"],
        acquisition_rate = lang["acquisition_rate"],
        fsi_hours_to_c2  = lang["fsi_hours_to_c2"],
    )


class Simulation:
    def __init__(self, api_key: str, language: str):
        self._client   = anthropic.Anthropic(api_key=api_key)
        self.state     = make_state(language)
        self._eng      = [EnglishAgent(p, self._client) for p in ENGLISH_AGENTS]
        self._learner  = LearnerAgent(self._client)
        self._last_eng = None   # avoid same speaker twice in a row

        # Callbacks (set by UI or CLI)
        self.on_message:   Optional[Callable[[Message], None]] = None
        self.on_eval:      Optional[Callable[[dict], None]]    = None
        self.on_finish:    Optional[Callable[[SimulationState], None]] = None

    # ── Public control ─────────────────────────────────────────────────────────

    def run(self, delay: float = 0.3):
        """Blocking run. Set callbacks before calling this."""
        state = self.state
        state.running  = True
        state.finished = False

        # Opening snapshot
        state.record_snapshot(0.0)

        while state.turn < MAX_TURNS and not state.finished:
            if not state.running:
                time.sleep(0.1)
                continue

            self._do_turn(delay)

        state.running  = False
        state.finished = True
        if self.on_finish:
            self.on_finish(state)

    def pause(self):
        self.state.running = False

    def resume(self):
        self.state.running = True

    def stop(self):
        self.state.running  = False
        self.state.finished = True

    # ── Turn logic ─────────────────────────────────────────────────────────────

    def _do_turn(self, delay: float):
        state = self.state

        # --- English speaker turn ---
        speaker = self._pick_english_speaker()
        msg_eng = speaker.speak(state)
        state.history.append(msg_eng)
        state.turn += 1
        if self.on_message:
            self.on_message(msg_eng)
        time.sleep(delay)

        if state.finished:
            return

        # --- S responds ---
        msg_s = self._learner.speak(state)
        state.history.append(msg_s)
        state.turn += 1
        if self.on_message:
            self.on_message(msg_s)
        time.sleep(delay)

        # --- Occasional 2nd English speaker reacts (70% chance) ---
        if random.random() < 0.70 and not state.finished:
            reactor = self._pick_english_speaker(exclude=speaker)
            msg_r   = reactor.speak(state)
            state.history.append(msg_r)
            state.turn += 1
            if self.on_message:
                self.on_message(msg_r)
            time.sleep(delay)

        # --- Evaluate S every N turns ---
        if state.turn % EVAL_EVERY_N_TURNS == 0:
            eval_result = evaluate(state, self._client)
            new_score   = blend_score(state.proficiency, eval_result["score"])
            state.proficiency = max(state.proficiency, new_score)   # proficiency never goes down
            snap = state.record_snapshot(eval_result.get("english_word_ratio", 0.0))

            if self.on_eval:
                self.on_eval({**eval_result, "snapshot": snap})

            # Check native level
            if state.proficiency >= NATIVE_THRESHOLD and not state.native_reached_at_turn:
                state.native_reached_at_turn  = state.turn
                state.native_reached_at_hours = state.hours_immersed
                state.native_reached_at_days  = state.days_immersed
                state.finished = True

    def _pick_english_speaker(self, exclude: Optional[EnglishAgent] = None) -> EnglishAgent:
        pool = [a for a in self._eng if a is not exclude]
        choice = random.choice(pool)
        self._last_eng = choice
        return choice
