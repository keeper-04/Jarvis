"""Open applications by spoken name."""
import difflib
import json
import os
import shutil
import subprocess
import sys
import unicodedata

from . import config

# Spoken name (lowercase) -> command or path. Extend via data/apps.json.
DEFAULT_APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "explorer": "explorer.exe",
    "file explorer": "explorer.exe",
    "chrome": "chrome",
    "opera": "opera",
    "firefox": "firefox",
    "edge": "msedge",
    "word": "winword",
    "excel": "excel",
    "spotify": "spotify",
    "terminal": "wt.exe",
    # Greek spoken names
    "σημειωματάριο": "notepad.exe",
    "αριθμομηχανή": "calc.exe",
    "κομπιουτεράκι": "calc.exe",
    "χρώμιο": "chrome",
    "φάιρφοξ": "firefox",
    "βορντ": "winword",
    "έξελ": "excel",
    "σποτιφάι": "spotify",
}


def _key(name):
    s = unicodedata.normalize("NFD", name.lower())
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("ς", "σ")
    return " ".join(s.split())


def load_apps():
    apps = dict(DEFAULT_APPS)
    custom = config.DATA_DIR / "apps.json"
    if custom.exists():
        try:
            apps.update({k.lower(): v for k, v in json.loads(custom.read_text(encoding="utf-8")).items()})
        except (json.JSONDecodeError, OSError):
            pass
    return apps


def open_app(name, launcher=None):
    """Returns (ok, message). `launcher` is injectable for tests."""
    apps = {_key(k): v for k, v in load_apps().items()}
    key = _key(name)
    target = apps.get(key)
    if target is None:
        close = difflib.get_close_matches(key, apps, n=1, cutoff=0.8)
        if close:
            target = apps[close[0]]
        else:
            return False, f"I don't know an app called '{name}'. It can be added in data/apps.json."
    launcher = launcher or _launch
    try:
        launcher(target)
    except Exception as exc:
        return False, f"Could not open {name}: {exc}"
    return True, f"Opened {name}."


def _launch(target):
    if sys.platform.startswith("win"):
        if "://" in target or target.endswith(":"):
            os.startfile(target)  # URI style, e.g. spotify:
            return
        exe = shutil.which(target) or (target if os.path.exists(target) else None)
        if exe:
            os.startfile(exe)
            return
        # App Paths / Start Menu aliases: let the shell try, but report real failure
        result = subprocess.run(["cmd", "/c", "start", "", target], capture_output=True, timeout=10)
        if result.returncode != 0:
            raise FileNotFoundError(f"{target} is not installed or not on this PC")
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-a", target])
    else:
        exe = shutil.which(target)
        if not exe:
            raise FileNotFoundError(target)
        subprocess.Popen([exe])
