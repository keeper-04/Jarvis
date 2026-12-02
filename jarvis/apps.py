"""Open applications by spoken name."""
import json
import os
import shutil
import subprocess
import sys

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
    "υπολογιστής": "calc.exe",
}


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
    key = name.lower().strip()
    apps = load_apps()
    target = apps.get(key)
    if target is None:
        return False, f"I don't know an app called '{name}'. Add it to data/apps.json."
    launcher = launcher or _launch
    try:
        launcher(target)
    except Exception as exc:
        return False, f"Could not open {name}: {exc}"
    return True, f"Opened {name}."


def _launch(target):
    if sys.platform.startswith("win"):
        # `start` resolves app aliases and Start Menu entries, not just paths.
        subprocess.Popen(f'start "" "{target}"', shell=True)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-a", target])
    else:
        exe = shutil.which(target)
        if not exe:
            raise FileNotFoundError(target)
        subprocess.Popen([exe])
