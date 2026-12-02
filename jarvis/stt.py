"""Speech to text, fully local (faster-whisper). Understands Greek and English."""
import numpy as np

from . import config

PROMPT = "Jarvis. Λίστα, to do, ψώνια, shopping, ιδέες. Άνοιξε notepad, Chrome, Spotify."
ALLOWED = ("el", "en")


def beep(freq=880, ms=120):
    try:
        import winsound
        winsound.Beep(freq, ms)
    except Exception:
        pass


class Listener:
    def __init__(self):
        from faster_whisper import WhisperModel
        self.model = WhisperModel(config.WHISPER_MODEL, compute_type="int8")

    def record(self):
        """Record until you stop talking. The 'quiet' level adapts to your room."""
        import sounddevice as sd
        sr = config.SAMPLE_RATE
        block = int(sr * 0.1)
        chunks, quiet, spoke = [], 0, False
        with sd.InputStream(samplerate=sr, channels=1, dtype="float32") as stream:
            noise = [float(np.sqrt(np.mean(stream.read(block)[0] ** 2))) for _ in range(5)]
            threshold = max(config.MIN_THRESHOLD, float(np.median(noise)) * config.SPEECH_RATIO)
            beep(880)
            for _ in range(int(config.MAX_RECORD_SECONDS * 10)):
                data, _ = stream.read(block)
                chunks.append(data[:, 0].copy())
                loud = float(np.sqrt(np.mean(data ** 2))) > threshold
                spoke = spoke or loud
                quiet = 0 if loud else quiet + 1
                if spoke and quiet >= config.SILENCE_SECONDS * 10:
                    break
        beep(660)
        return np.concatenate(chunks) if spoke else None

    def transcribe(self, audio):
        if audio is None:
            return ""
        audio = audio.astype(np.float32)
        kw = dict(vad_filter=True, beam_size=5, initial_prompt=PROMPT)
        segments, info = self.model.transcribe(audio, **kw)
        text = " ".join(s.text.strip() for s in segments).strip()
        if info.language not in ALLOWED:
            # Short commands are sometimes mis-detected as another language: pick el or en.
            probs = dict(info.all_language_probs or [])
            best = max(ALLOWED, key=lambda l: probs.get(l, 0))
            segments, _ = self.model.transcribe(audio, language=best, **kw)
            text = " ".join(s.text.strip() for s in segments).strip()
        return text

    def listen(self):
        return self.transcribe(self.record())
