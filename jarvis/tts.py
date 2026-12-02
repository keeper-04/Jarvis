"""Text to speech. Neural voices via edge-tts when online, Windows voices as fallback."""
import asyncio
import os
import re
import tempfile

from . import config

_GREEK = re.compile(r"[Ͱ-Ͽἀ-῿]")


def is_greek(text):
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and sum(bool(_GREEK.match(c)) for c in letters) / len(letters) > 0.3


class Speaker:
    def speak(self, text):
        if not text:
            return
        try:
            self._speak_edge(text)
        except Exception as exc:
            print(f"(online voice unavailable: {exc}; using the offline voice)")
            self._speak_local(text)

    def _speak_edge(self, text):
        import edge_tts
        import pygame
        voice = config.GREEK_VOICE if is_greek(text) else config.ENGLISH_VOICE
        fd, path = tempfile.mkstemp(suffix=".mp3")
        os.close(fd)
        try:
            asyncio.run(edge_tts.Communicate(text, voice).save(path))
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.wait(50)
            pygame.mixer.music.unload()
        finally:
            os.remove(path)

    def _speak_local(self, text):
        import pyttsx3
        engine = pyttsx3.init()
        want = "el" if is_greek(text) else "en"
        for v in engine.getProperty("voices"):
            langs = [str(l).lower() for l in getattr(v, "languages", [])] + [v.name.lower(), v.id.lower()]
            if any(want in l or ("greek" in l and want == "el") for l in langs):
                engine.setProperty("voice", v.id)
                break
        engine.say(text)
        engine.runAndWait()
