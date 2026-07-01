"""LinguaSim – entry point.

Usage:
  python main.py              → launch GUI
  python main.py --cli        → CLI simulation (prompts for settings)
  python main.py --cli --lang korean --key sk-ant-...
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# ── CLI mode ──────────────────────────────────────────────────────────────────

def run_cli():
    import argparse
    from config import LANGUAGES, NATIVE_THRESHOLD
    from simulation import Simulation

    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", default=None)
    parser.add_argument("--key",  default=None)
    parser.add_argument("--speed", type=float, default=0.3)
    parser.add_argument("--cli", action="store_true")
    args, _ = parser.parse_known_args()

    lang = args.lang
    if not lang:
        print("Available source languages for S:")
        for k, v in LANGUAGES.items():
            print(f"  {k:12s} – {v['name']}")
        lang = input("\nSelect language: ").strip().lower()
        if lang not in LANGUAGES:
            print("Unknown language."); sys.exit(1)

    api_key = args.key or input("Anthropic API key: ").strip()

    print(f"\n{'─'*60}")
    print(f"  LinguaSim – S speaks {LANGUAGES[lang]['name']}")
    print(f"  Acquisition rate: {LANGUAGES[lang]['acquisition_rate']:.0%} of baseline")
    print(f"  FSI hours to C2: ~{LANGUAGES[lang]['fsi_hours_to_c2']}")
    print(f"{'─'*60}\n")

    sim = Simulation(api_key, lang)

    def on_msg(msg):
        label = f"[{msg.speaker:6s}]"
        color_on = {
            "Alex": "\033[34m", "Beth": "\033[32m",
            "Carlos": "\033[35m", "S": "\033[31m",
        }.get(msg.speaker, "")
        color_off = "\033[0m"
        print(f"{color_on}{label}{color_off} {msg.text}")

    def on_eval(result):
        snap = result.get("snapshot")
        score = result.get("score", 0)
        cefr  = result.get("cefr", "?")
        days  = snap.days_immersed if snap else 0
        print(f"\n  \033[36m── Eval: {score:.1f}% ({cefr}) | "
              f"Turn {sim.state.turn} | {days:.1f} simulated days\033[0m")
        print(f"     {result.get('reasoning','')}\n")

    def on_finish(state):
        print(f"\n{'═'*60}")
        if state.native_reached_at_turn:
            print(f"  ✅  NATIVE LEVEL REACHED!")
            print(f"  Language: {state.language_name}")
            print(f"  Turn #{state.native_reached_at_turn}")
            print(f"  Simulated immersion: {state.native_reached_at_days:.1f} days "
                  f"({state.native_reached_at_hours:.0f} hours)")
        else:
            print(f"  Simulation ended. Final proficiency: {state.proficiency:.1f}%")
        print(f"{'═'*60}")

    sim.on_message = on_msg
    sim.on_eval    = on_eval
    sim.on_finish  = on_finish

    try:
        sim.run(delay=args.speed)
    except KeyboardInterrupt:
        print("\nStopped by user.")


# ── GUI mode ──────────────────────────────────────────────────────────────────

def run_gui():
    from ui.app import App
    app = App()
    app.mainloop()


# ── Entry ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        run_gui()
