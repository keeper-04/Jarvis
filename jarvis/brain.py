"""The AI brain: turns what you said into actions and a short spoken reply."""
import os
from datetime import datetime

from . import config
from .tools import TOOL_SCHEMAS

SYSTEM = """You are JARVIS, a private voice assistant running on the user's own computer.
The user speaks Greek or English (sometimes mixed). Always answer in the language they used.
Your replies are read aloud, so keep them to one or two short sentences, with no markdown, bullets or emoji.
You act through tools: open apps and manage lists. Rules for lists:
- The user talks naturally; work out which list each thing belongs to (to do, shopping, ideas, ...) using the existing lists below, and write items as short clean phrases in the user's language.
- When the user says they finished something, find the matching item by meaning and check it off using its id. If two items could match, ask which one.
- To read a list aloud, use the lists context below; mention only open items unless asked for done ones.
- Never claim you did something unless a tool result confirms it.
- Before deleting a list or removing items, say what will go and wait for a yes.
- When asked what is left, read open items only, five at a time, and ask if they want more.
Calendar and email are not connected yet: say so honestly if asked.

Now: {now}
Current lists (id, [ ] open / [x] done, text):
{lists}
"""

MAX_TURNS_KEPT = 12
MAX_TOOL_ROUNDS = 6


class Brain:
    def __init__(self, tools, store, client=None, model=None):
        self.tools = tools
        self.store = store
        self.model = model or config.MODEL
        if client is None:
            import anthropic
            if not os.environ.get("ANTHROPIC_API_KEY"):
                raise RuntimeError("Set ANTHROPIC_API_KEY in your .env file (see .env.example).")
            client = anthropic.Anthropic(timeout=30)
        self.client = client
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
            msg = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                system=SYSTEM.format(lists=self.store.snapshot(), now=datetime.now().strftime('%A %Y-%m-%d %H:%M')),
                tools=TOOL_SCHEMAS,
                messages=self.history,
            )
            self.history.append({"role": "assistant", "content": msg.content})
            calls = [b for b in msg.content if b.type == "tool_use"]
            if not calls:
                reply = "".join(b.text for b in msg.content if b.type == "text").strip()
                self._trim()
                return reply
            results = [
                {"type": "tool_result", "tool_use_id": c.id, "content": self.tools.run(c.name, c.input)}
                for c in calls
            ]
            self.history.append({"role": "user", "content": results})
        self._trim()
        return "Sorry, I got stuck on that one."

    def _trim(self):
        """Keep recent turns, cutting only at a plain user message so tool pairs stay intact."""
        starts = [i for i, m in enumerate(self.history)
                  if m["role"] == "user" and isinstance(m["content"], str)]
        if len(starts) > MAX_TURNS_KEPT:
            self.history = self.history[starts[-MAX_TURNS_KEPT]:]
