"""Speech to text, fully local (faster-whisper). Understands Greek and English."""
import numpy as np

from . import config


class Listener:
    def __init__(self):
        from faster_whisper import WhisperModel
        self.model = WhisperModel(config.WHISPER_MODEL, compute_type="int8")

    def record(self, max_seconds=30, silence_seconds=1.2, threshold=0.012):
        """Record from the mic until you stop talking."""
        import sounddevice as sd
        sr = config.SAMPLE_RATE
        block = int(sr * 0.1)
        chunks, quiet, spoke = [], 0, False
        with sd.InputStream(samplerate=sr, channels=1, dtype="float32") as stream:
            for _ in range(int(max_seconds * 10)):
                data, _ = stream.read(block)
                chunks.append(data[:, 0].copy())
                loud = float(np.sqrt(np.mean(data ** 2))) > threshold
                spoke = spoke or loud
                quiet = 0 if loud else quiet + 1
                if spoke and quiet >= silence_seconds * 10:
                    break
        return np.concatenate(chunks) if spoke else None

    def transcribe(self, audio):
        if audio is None:
            return ""
        segments, _info = self.model.transcribe(audio, vad_filter=True, beam_size=5)
        return " ".join(s.text.strip() for s in segments).strip()

    def listen(self):
        return self.transcribe(self.record())
