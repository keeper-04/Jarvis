"""Run with:  python -m jarvis          (voice)
              python -m jarvis --text   (type instead of talk, no mic/speakers needed)"""
import argparse
import sys

from . import config
from .brain import Brain
from .lists import ListStore
from .tools import Tools

EXIT_WORDS = {"exit", "quit", "goodbye", "bye", "έξοδος", "κλείσε", "αντίο", "τέλος"}


def _flush_stdin():
    try:
        import msvcrt
        while msvcrt.kbhit():
            msvcrt.getch()
    except ImportError:
        pass


def _log_error(exc):
    import traceback
    from datetime import datetime
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(config.DATA_DIR / "jarvis.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now()} {''.join(traceback.format_exception(exc))}\n")


def main():
    ap = argparse.ArgumentParser(prog="jarvis")
    ap.add_argument("--text", action="store_true", help="keyboard in, text out")
    ap.add_argument("--no-speak", action="store_true", help="voice in, text out")
    args = ap.parse_args()

    store = ListStore(config.DATA_DIR / "lists.json")
    if store.recovered_from:
        print(f"Warning: your lists file was unreadable. It was kept as {store.recovered_from.name}.")
    try:
        brain = Brain(Tools(store), store)
    except RuntimeError as exc:
        sys.exit(f"\n{exc}\nOpen the .env file in this folder, paste your key after ANTHROPIC_API_KEY=, save, and start again.")

    listener = speaker = None
    if not args.text:
        from .stt import Listener
        print("Loading speech model (first run downloads it)...")
        listener = Listener()
    if not args.text and not args.no_speak:
        from .tts import Speaker
        speaker = Speaker()

    print("JARVIS ready. Say 'exit' to quit." if listener else "JARVIS text mode. Type 'exit' to quit.")
    while True:
        if listener:
            _flush_stdin()
            input("Press Enter, then speak after the beep... ")
            print("Listening...")
            text = listener.listen()
            if not text:
                print("(heard nothing)")
                if speaker:
                    speaker.speak("Δεν σε άκουσα. I didn't catch that.")
                continue
            print(f"You > {text}")
        else:
            try:
                text = input("You > ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not text:
                continue
        if text.lower().strip(" .!;·") in EXIT_WORDS:
            break
        try:
            reply = brain.respond(text)
        except Exception as exc:
            _log_error(exc)
            reply = "Κάτι πήγε στραβά, δοκίμασε ξανά. Something went wrong, please try again."
        print(f"Jarvis > {reply}")
        if speaker:
            speaker.speak(reply)


if __name__ == "__main__":
    sys.exit(main())
