"""Text to speech, fully local (Piper). Falls back to the Windows voice if Piper is unavailable."""
import subprocess
import sys
import tempfile
import urllib.request
import wave
from pathlib import Path

import numpy as np

from . import config

_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"


def _voice_url(voice):
    # en_US-lessac-medium -> en/en_US/lessac/medium/en_US-lessac-medium
    lang_region, name, quality = voice.split("-")
    return f"{_BASE}/{lang_region.split('_')[0]}/{lang_region}/{name}/{quality}/{voice}"


def ensure_voice(voice=None):
    """Download the voice files once (about 60 MB); after that no internet is needed."""
    voice = voice or config.VOICE
    folder = config.DATA_DIR / "voices"
    folder.mkdir(parents=True, exist_ok=True)
    model = folder / f"{voice}.onnx"
    for suffix in (".onnx", ".onnx.json"):
        target = folder / f"{voice}{suffix}"
        if not target.exists():
            print(f"Downloading voice file {target.name} (one time)...")
            tmp = target.with_suffix(target.suffix + ".part")
            urllib.request.urlretrieve(_voice_url(voice) + suffix, tmp)
            tmp.replace(target)
    return model


class Speaker:
    def __init__(self):
        self.model = None
        try:
            self.model = ensure_voice()
        except Exception as exc:
            print(f"(Piper voice unavailable: {exc}; using the Windows voice)")

    def speak(self, text):
        if not text:
            return
        if self.model:
            try:
                self._speak_piper(text)
                return
            except Exception as exc:
                print(f"(Piper failed: {exc}; using the Windows voice)")
        self._speak_windows(text)

    def _speak_piper(self, text):
        import sounddevice as sd
        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "out.wav"
            subprocess.run([sys.executable, "-m", "piper", "-m", str(self.model), "-f", str(wav_path)],
                           input=text.encode("utf-8"), check=True, capture_output=True, timeout=60)
            with wave.open(str(wav_path), "rb") as w:
                rate, frames = w.getframerate(), w.readframes(w.getnframes())
        sd.play(np.frombuffer(frames, dtype=np.int16), rate)
        sd.wait()

    def _speak_windows(self, text):
        import pyttsx3
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
