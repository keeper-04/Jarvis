"""Run with:  python -m jarvis          (voice)
              python -m jarvis --text   (type instead of talk, no mic/speakers needed)"""
import argparse
import sys

from . import config
from .brain import Brain
from .lists import ListStore
from .tools import Tools

EXIT_WORDS = {"exit", "quit", "goodbye", "bye", "έξοδος", "κλείσε", "αντίο", "γεια"}


def main():
    ap = argparse.ArgumentParser(prog="jarvis")
    ap.add_argument("--text", action="store_true", help="keyboard in, text out")
    ap.add_argument("--no-speak", action="store_true", help="voice in, text out")
    args = ap.parse_args()

    store = ListStore(config.DATA_DIR / "lists.json")
    brain = Brain(Tools(store), store)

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
            input("Press Enter, then speak... ")
            print("Listening...")
            text = listener.listen()
            if not text:
                print("(heard nothing)")
                continue
            print(f"You > {text}")
        else:
            try:
                text = input("You > ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not text:
                continue
        if text.lower().strip(" .!") in EXIT_WORDS:
            break
        try:
            reply = brain.respond(text)
        except Exception as exc:
            reply = f"Something went wrong: {exc}"
        print(f"Jarvis > {reply}")
        if speaker:
            speaker.speak(reply)


if __name__ == "__main__":
    sys.exit(main())
