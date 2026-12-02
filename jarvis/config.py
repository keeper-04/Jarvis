import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # dotenv is optional
    pass

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("JARVIS_DATA_DIR", ROOT / "data"))
MODEL = os.environ.get("JARVIS_MODEL", "claude-sonnet-5-5")
WHISPER_MODEL = os.environ.get("JARVIS_WHISPER_MODEL", "small")
GREEK_VOICE = os.environ.get("JARVIS_GREEK_VOICE", "el-GR-AthinaNeural")
ENGLISH_VOICE = os.environ.get("JARVIS_ENGLISH_VOICE", "en-GB-SoniaNeural")
SAMPLE_RATE = 16000
