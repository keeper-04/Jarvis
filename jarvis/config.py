import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # dotenv is optional
    pass

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("JARVIS_DATA_DIR", ROOT / "data"))
# The local language model, served by Ollama (https://ollama.com).
LLM = os.environ.get("JARVIS_LLM", "qwen2.5:7b")
OLLAMA_URL = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
if not OLLAMA_URL.startswith("http"):
    OLLAMA_URL = "http://" + OLLAMA_URL
WHISPER_MODEL = os.environ.get("JARVIS_WHISPER_MODEL", "small.en")
VOICE = os.environ.get("JARVIS_VOICE", "en_US-lessac-medium")
SAMPLE_RATE = 16000
SILENCE_SECONDS = float(os.environ.get("JARVIS_SILENCE_SECONDS", "1.8"))
MAX_RECORD_SECONDS = float(os.environ.get("JARVIS_MAX_RECORD_SECONDS", "60"))
# Speech must be this many times louder than the room noise measured at start.
SPEECH_RATIO = float(os.environ.get("JARVIS_SPEECH_RATIO", "3.0"))
MIN_THRESHOLD = float(os.environ.get("JARVIS_MIN_THRESHOLD", "0.006"))
