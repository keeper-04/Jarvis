"""The brain: a local language model (via Ollama) turns what you said into actions and a short reply."""
import json
import urllib.error
import urllib.request
from datetime import datetime

from . import config
from .tools import TOOL_SCHEMAS

SYSTEM = """You are JARVIS, a private voice assistant running on the user's own computer.
Your replies are read aloud, so keep them to one or two short sentences, with no markdown, bullets or emoji.
You act through tools: open apps and manage lists. Rules:
- The user talks naturally. Work out which list each thing belongs to (to do, shopping, ideas, ...) using the existing lists below, and write items as short clean phrases.
- When the user says they finished something, find the matching item by meaning and check it off with complete_items, using the item's id from the lists below. If two items could match, ask which one.
- To read a list, use the lists below. Mention open items only, five at a time, and ask if they want more.
- Before deleting a list or removing items, say what will go and wait for a yes.
- If the user is just chatting or asking a question, answer briefly without tools.
- Never claim you did something unless a tool result confirms it.
Calendar and email are not connected yet: say so honestly if asked.

Now: {now}
Current lists (id, [ ] open):
{lists}
"""

MAX_TURNS_KEPT = 12
MAX_TOOL_ROUNDS = 6


def ollama_chat(messages, tools, model=None, timeout=120):
    """One request to the local Ollama server. Returns the assistant message dict."""
    body = json.dumps({
        "model": model or config.LLM,
        "messages": messages,
        "tools": tools,
        "stream": False,
        "options": {"temperature": 0.2},
    }).encode()
    req = urllib.request.Request(f"{config.OLLAMA_URL}/api/chat", body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp)["message"]
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:200]
        if exc.code == 404:
            raise RuntimeError(f"The model '{config.LLM}' is not installed. Run:  ollama pull {config.LLM}") from exc
        raise RuntimeError(f"The local model returned an error: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("I can't reach Ollama. Start the Ollama app and try again.") from exc


def check_ready():
    """Fail early with plain instructions if Ollama or the model is missing."""
    try:
        with urllib.request.urlopen(f"{config.OLLAMA_URL}/api/tags", timeout=5) as resp:
            names = [m["name"] for m in json.load(resp).get("models", [])]
    except (urllib.error.URLError, OSError) as exc:
        raise RuntimeError("Ollama is not running. Install it from ollama.com, start it, and try again.") from exc
    want = config.LLM if ":" in config.LLM else config.LLM + ":latest"
    if want not in names:
        raise RuntimeError(f"The model '{config.LLM}' is not installed yet. Run:  ollama pull {config.LLM}")


class Brain:
    def __init__(self, tools, store, chat=None):
        self.tools = tools
        self.store = store
        self.chat = chat or ollama_chat
        self.history = []

    def respond(self, user_text):
        """On any failure the history is rolled back so the next turn still works."""
        mark = len(self.history)
        try:
            return self._respond(user_text)
        except Exception:
            del self.history[mark:]
            raise

    def _respond(self, user_text):
        self.history.append({"role": "user", "content": user_text})
        for _ in range(MAX_TOOL_ROUNDS):
            system = SYSTEM.format(lists=self.store.snapshot(), now=datetime.now().strftime("%A %Y-%m-%d %H:%M"))
            msg = self.chat([{"role": "system", "content": system}] + self.history, TOOL_SCHEMAS)
            calls = msg.get("tool_calls") or []
            self.history.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls})
            if not calls:
                self._trim()
                return (msg.get("content") or "").strip() or "Done."
            for c in calls:
                fn = c.get("function", {})
                args = fn.get("arguments") or {}
                if isinstance(args, str):  # some models send JSON text
                    try:
                        args = json.loads(args)
                    except json.JSONDecodeError:
                        args = {}
                result = self.tools.run(fn.get("name", ""), args)
                self.history.append({"role": "tool", "tool_name": fn.get("name", ""), "content": result})
        self._trim()
        return "Sorry, I got stuck on that one."

    def _trim(self):
        """Keep recent turns, cutting only at a user message so tool pairs stay intact."""
        starts = [i for i, m in enumerate(self.history) if m["role"] == "user"]
        if len(starts) > MAX_TURNS_KEPT:
            self.history = self.history[starts[-MAX_TURNS_KEPT]:]
