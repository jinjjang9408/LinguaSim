"""LinguaSim GUI – conversation panel + live proficiency chart."""
import sys
import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.patches as mpatches

from config import LANGUAGES, NATIVE_THRESHOLD, CEFR
from models import SimulationState, Message
from simulation import Simulation


# ── Color palette ─────────────────────────────────────────────────────────────
SPEAKER_COLORS = {
    "Alex":   "#2980b9",
    "Beth":   "#27ae60",
    "Carlos": "#8e44ad",
    "S":      "#c0392b",
}
LEVEL_COLORS = {
    "pre-A1": "#95a5a6", "A1": "#e74c3c", "A2": "#e67e22",
    "B1": "#f1c40f",     "B2": "#2ecc71", "C1": "#3498db",
    "C2": "#9b59b6",
}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LinguaSim – Language Acquisition Simulator")
        self.geometry("1200x780")
        self.minsize(900, 600)
        self._sim: Simulation | None = None
        self._sim_thread: threading.Thread | None = None
        self._speed = tk.DoubleVar(value=0.5)
        self._set_icon()
        self._build()

    def _set_icon(self):
        ico = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "assets", "icon.ico")
        png = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "assets", "icon.png")
        try:
            self.iconbitmap(ico)
        except Exception:
            try:
                img = tk.PhotoImage(file=png)
                self.iconphoto(True, img)
            except Exception:
                pass

    # ── Build layout ───────────────────────────────────────────────────────────

    def _build(self):
        # ── Top bar ────────────────────────────────────────────────────────────
        top = tk.Frame(self, bg="#2c3e50", height=54)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(top, text="LinguaSim", bg="#2c3e50", fg="white",
                 font=("Segoe UI", 15, "bold")).pack(side="left", padx=16, pady=12)

        # API key
        tk.Label(top, text="API Key:", bg="#2c3e50", fg="#bdc3c7",
                 font=("Segoe UI", 9)).pack(side="left", padx=(20, 4))
        self._api_var = tk.StringVar()
        api_e = tk.Entry(top, textvariable=self._api_var, show="*", width=36,
                         font=("Segoe UI", 9))
        api_e.pack(side="left")

        # Language selector
        tk.Label(top, text="  S speaks:", bg="#2c3e50", fg="#bdc3c7",
                 font=("Segoe UI", 9)).pack(side="left", padx=(16, 4))
        self._lang_var = tk.StringVar(value="spanish")
        lang_cb = ttk.Combobox(top, textvariable=self._lang_var, width=22, state="readonly",
                               values=[f"{k} – {v['name']}" for k, v in LANGUAGES.items()])
        lang_cb.pack(side="left")
        lang_cb.bind("<<ComboboxSelected>>", self._on_lang_change)

        # Speed
        tk.Label(top, text="  Speed:", bg="#2c3e50", fg="#bdc3c7",
                 font=("Segoe UI", 9)).pack(side="left", padx=(16, 4))
        tk.Scale(top, from_=0.05, to=2.0, resolution=0.05,
                 variable=self._speed, orient="horizontal",
                 length=100, bg="#2c3e50", fg="white",
                 highlightthickness=0, troughcolor="#34495e",
                 showvalue=False).pack(side="left")

        # Buttons
        self._start_btn = tk.Button(top, text="▶  Start", command=self._start,
                                    bg="#27ae60", fg="white",
                                    font=("Segoe UI", 9, "bold"),
                                    relief="flat", padx=10)
        self._start_btn.pack(side="left", padx=(16, 4))

        self._pause_btn = tk.Button(top, text="⏸  Pause", command=self._pause,
                                    bg="#e67e22", fg="white",
                                    font=("Segoe UI", 9, "bold"),
                                    relief="flat", padx=10, state="disabled")
        self._pause_btn.pack(side="left", padx=4)

        self._stop_btn = tk.Button(top, text="■  Stop", command=self._stop,
                                   bg="#e74c3c", fg="white",
                                   font=("Segoe UI", 9, "bold"),
                                   relief="flat", padx=10, state="disabled")
        self._stop_btn.pack(side="left", padx=4)

        # ── Main pane ──────────────────────────────────────────────────────────
        main = tk.PanedWindow(self, orient="horizontal", sashrelief="raised",
                               sashwidth=5, bg="#ecf0f1")
        main.pack(fill="both", expand=True)

        # Left: conversation
        left_frame = tk.Frame(main, bg="#fafafa")
        main.add(left_frame, minsize=400, width=580)
        self._build_conversation(left_frame)

        # Right: chart + stats
        right_frame = tk.Frame(main, bg="#f0f0f0")
        main.add(right_frame, minsize=320)
        self._build_chart(right_frame)

        # ── Status bar ─────────────────────────────────────────────────────────
        status_bar = tk.Frame(self, bg="#2c3e50", height=28)
        status_bar.pack(fill="x", side="bottom")
        status_bar.pack_propagate(False)
        self._status_var = tk.StringVar(value="Ready. Select a language and enter your API key to start.")
        tk.Label(status_bar, textvariable=self._status_var,
                 bg="#2c3e50", fg="#ecf0f1", font=("Segoe UI", 8),
                 anchor="w").pack(side="left", padx=10, fill="y")

        self._turn_var = tk.StringVar(value="Turn: 0")
        tk.Label(status_bar, textvariable=self._turn_var,
                 bg="#2c3e50", fg="#bdc3c7", font=("Segoe UI", 8)).pack(side="right", padx=10)

    def _build_conversation(self, parent):
        hdr = tk.Frame(parent, bg="#fafafa")
        hdr.pack(fill="x", padx=10, pady=(8, 4))
        tk.Label(hdr, text="Conversation", font=("Segoe UI", 11, "bold"),
                 bg="#fafafa").pack(side="left")

        # Legend
        for name, color in SPEAKER_COLORS.items():
            tk.Label(hdr, text=f"  {name}", fg=color,
                     font=("Segoe UI", 8, "bold"), bg="#fafafa").pack(side="left")

        self._conv_text = scrolledtext.ScrolledText(
            parent, wrap="word", state="disabled",
            font=("Segoe UI", 10), bg="white", relief="flat",
            padx=10, pady=8,
        )
        self._conv_text.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        # Configure speaker color tags
        for name, color in SPEAKER_COLORS.items():
            self._conv_text.tag_configure(f"speaker_{name}", foreground=color,
                                          font=("Segoe UI", 10, "bold"))
        self._conv_text.tag_configure("text_S", foreground="#7f0000")
        self._conv_text.tag_configure("eval_tag", foreground="#2980b9",
                                      font=("Segoe UI", 9, "italic"),
                                      background="#eaf4fb")
        self._conv_text.tag_configure("native_tag", foreground="#27ae60",
                                      font=("Segoe UI", 11, "bold"),
                                      background="#eafaf1")

    def _build_chart(self, parent):
        # ── Proficiency chart ──────────────────────────────────────────────────
        chart_lf = tk.LabelFrame(parent, text="  Proficiency Over Time",
                                  font=("Segoe UI", 9, "bold"), bg="#f0f0f0")
        chart_lf.pack(fill="both", expand=True, padx=8, pady=(8, 4))

        self._fig = Figure(figsize=(4.5, 3.5), facecolor="#f0f0f0", tight_layout=True)
        self._ax  = self._fig.add_subplot(111)
        self._setup_chart()

        self._canvas = FigureCanvasTkAgg(self._fig, chart_lf)
        self._canvas.get_tk_widget().pack(fill="both", expand=True)

        # ── Stats panel ────────────────────────────────────────────────────────
        stats_lf = tk.LabelFrame(parent, text="  Statistics",
                                  font=("Segoe UI", 9, "bold"), bg="#f0f0f0")
        stats_lf.pack(fill="x", padx=8, pady=(0, 8))

        self._stats_vars = {}
        stats_fields = [
            ("Language (S):", "lang"),
            ("Proficiency:",  "score"),
            ("CEFR Level:",   "cefr"),
            ("Turn #:",       "turn"),
            ("Simul. Hours:", "hours"),
            ("Simul. Days:",  "days"),
            ("To Native:",    "eta"),
        ]
        for row_i, (label, key) in enumerate(stats_fields):
            tk.Label(stats_lf, text=label, font=("Segoe UI", 8),
                     bg="#f0f0f0", anchor="e", width=14).grid(
                row=row_i, column=0, sticky="e", padx=(6, 2), pady=2)
            var = tk.StringVar(value="—")
            tk.Label(stats_lf, textvariable=var, font=("Segoe UI", 8, "bold"),
                     bg="#f0f0f0", anchor="w").grid(
                row=row_i, column=1, sticky="w", padx=(2, 6))
            self._stats_vars[key] = var

    def _setup_chart(self):
        ax = self._ax
        ax.clear()
        ax.set_facecolor("#ffffff")
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 105)
        ax.set_xlabel("Conversation turns", fontsize=8)
        ax.set_ylabel("English proficiency (%)", fontsize=8)
        ax.tick_params(labelsize=7)

        # CEFR band backgrounds
        cefr_band_colors = {
            "pre-A1": "#fadbd8", "A1": "#f9ebea",
            "A2": "#fef9e7",     "B1": "#fdfefe",
            "B2": "#eafaf1",     "C1": "#eaf4fb",
            "C2": "#f5eef8",
        }
        for name, lo, hi in CEFR:
            color = cefr_band_colors.get(name, "#ffffff")
            ax.axhspan(lo, hi, alpha=0.25, color=color, zorder=0)
            ax.text(1, (lo + hi) / 2, name, fontsize=6, va="center",
                    color="#888888", alpha=0.8)

        # Native threshold line
        ax.axhline(y=NATIVE_THRESHOLD, color="#27ae60", linestyle="--",
                   linewidth=1.2, alpha=0.8, label=f"Native ({NATIVE_THRESHOLD}%)")
        ax.legend(fontsize=7, loc="upper left")

        self._score_line, = ax.plot([], [], color="#c0392b", linewidth=2, zorder=5)
        self._score_dot,  = ax.plot([], [], "o", color="#c0392b", markersize=6, zorder=6)
        self._canvas.draw() if hasattr(self, "_canvas") else None

    # ── Simulation control ─────────────────────────────────────────────────────

    def _get_lang_key(self) -> str:
        raw = self._lang_var.get()
        return raw.split(" – ")[0] if " – " in raw else raw

    def _on_lang_change(self, _=None):
        key = self._get_lang_key()
        if self._sim:
            return
        self._stats_vars["lang"].set(LANGUAGES[key]["name"])

    def _start(self):
        api_key = self._api_var.get().strip()
        if not api_key:
            messagebox.showwarning("API Key Required", "Please enter your Anthropic API key.")
            return

        lang = self._get_lang_key()
        self._clear_conversation()
        self._setup_chart()

        self._sim = Simulation(api_key, lang)
        self._sim.on_message = self._on_message
        self._sim.on_eval    = self._on_eval
        self._sim.on_finish  = self._on_finish

        self._update_stats(self._sim.state)
        self._start_btn.config(state="disabled")
        self._pause_btn.config(state="normal")
        self._stop_btn.config(state="normal")
        self._status_var.set(f"Simulation running – S is learning English from {LANGUAGES[lang]['name']}…")

        self._sim_thread = threading.Thread(
            target=self._sim.run,
            kwargs={"delay": self._speed.get()},
            daemon=True,
        )
        self._sim_thread.start()

    def _pause(self):
        if self._sim is None:
            return
        if self._sim.state.running:
            self._sim.pause()
            self._pause_btn.config(text="▶  Resume")
            self._status_var.set("Paused.")
        else:
            self._sim.resume()
            self._pause_btn.config(text="⏸  Pause")
            self._status_var.set("Resumed…")

    def _stop(self):
        if self._sim:
            self._sim.stop()
        self._start_btn.config(state="normal")
        self._pause_btn.config(state="disabled", text="⏸  Pause")
        self._stop_btn.config(state="disabled")
        self._status_var.set("Stopped.")

    # ── Callbacks from simulation thread ──────────────────────────────────────

    def _on_message(self, msg: Message):
        self.after(0, lambda m=msg: self._append_message(m))

    def _on_eval(self, result: dict):
        self.after(0, lambda r=result: self._handle_eval(r))

    def _on_finish(self, state: SimulationState):
        self.after(0, lambda s=state: self._handle_finish(s))

    # ── UI updates (must run on main thread) ──────────────────────────────────

    def _append_message(self, msg: Message):
        t = self._conv_text
        t.config(state="normal")

        tag = f"speaker_{msg.speaker}"
        t.insert("end", f"\n{msg.speaker}:  ", tag)

        text_tag = "text_S" if msg.speaker == "S" else ""
        t.insert("end", msg.text + "\n", text_tag)

        t.config(state="disabled")
        t.see("end")

        if self._sim:
            self._update_stats(self._sim.state)
            self._turn_var.set(f"Turn: {self._sim.state.turn}")

    def _handle_eval(self, result: dict):
        snap = result.get("snapshot")
        t    = self._conv_text
        t.config(state="normal")

        score = result.get("score", 0)
        cefr  = result.get("cefr", "?")
        reason = result.get("reasoning", "")
        prog   = result.get("notable_progress", "")

        eval_text = (
            f"\n  ─── Evaluation: {score:.1f}% ({cefr}) ── {reason}"
        )
        if prog:
            eval_text += f" ▲ {prog}"
        eval_text += "\n"

        t.insert("end", eval_text, "eval_tag")
        t.config(state="disabled")
        t.see("end")

        # Update chart
        if self._sim:
            state = self._sim.state
            xs = [s.turn  for s in state.snapshots]
            ys = [s.score for s in state.snapshots]
            if xs:
                self._ax.set_xlim(0, max(xs[-1] + 20, 100))
            self._score_line.set_data(xs, ys)
            self._score_dot.set_data([xs[-1]], [ys[-1]]) if xs else None
            self._canvas.draw_idle()
            self._update_stats(state)

    def _handle_finish(self, state: SimulationState):
        t = self._conv_text
        t.config(state="normal")

        if state.native_reached_at_turn:
            msg = (
                f"\n\n  ✅  S has reached NATIVE-LEVEL English! ({state.proficiency:.1f}%)\n"
                f"  • Turn #{state.native_reached_at_turn}\n"
                f"  • Simulated immersion: {state.days_immersed:.1f} days "
                f"({state.hours_immersed:.0f} hours)\n"
            )
        else:
            msg = f"\n\n  ■  Simulation ended at turn {state.turn}. "
            msg += f"S reached {state.proficiency:.1f}% ({state.cefr_level}).\n"

        t.insert("end", msg, "native_tag")
        t.config(state="disabled")
        t.see("end")

        self._start_btn.config(state="normal")
        self._pause_btn.config(state="disabled", text="⏸  Pause")
        self._stop_btn.config(state="disabled")
        status = (f"Done! S ({state.language_name}) reached native English "
                  f"after {state.days_immersed:.1f} simulated days."
                  if state.native_reached_at_turn else "Simulation ended.")
        self._status_var.set(status)
        self._update_stats(state)

    def _update_stats(self, state: SimulationState):
        self._stats_vars["lang"].set(state.language_name)
        self._stats_vars["score"].set(f"{state.proficiency:.1f}%")
        self._stats_vars["cefr"].set(state.cefr_level)
        self._stats_vars["turn"].set(str(state.turn))
        self._stats_vars["hours"].set(f"{state.hours_immersed:.1f} h")
        self._stats_vars["days"].set(f"{state.days_immersed:.1f} days")
        if state.native_reached_at_days:
            self._stats_vars["eta"].set(f"✅ {state.native_reached_at_days:.1f} days")
        else:
            remaining = (NATIVE_THRESHOLD - state.proficiency)
            self._stats_vars["eta"].set(f"~{remaining:.0f}% to go")

    def _clear_conversation(self):
        self._conv_text.config(state="normal")
        self._conv_text.delete("1.0", "end")
        self._conv_text.config(state="disabled")
