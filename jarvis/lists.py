"""Named lists (to-do, shopping, ...) stored as JSON on this computer."""
import json
import threading
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path


class ListStore:
    recovered_from = None

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.data = {}
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                # never silently wipe the user's lists: keep the unreadable file aside
                bad = self.path.with_name(f"{self.path.name}.bad-{datetime.now():%Y%m%d-%H%M%S}")
                self.path.replace(bad)
                self.recovered_from = bad
                self.data = {}

    def _save(self):
        if self.path.exists():
            self.path.with_name(self.path.name + ".bak").write_bytes(self.path.read_bytes())
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    @staticmethod
    def _norm(name):
        """Case- and accent-insensitive key, so 'Αγορές' and 'αγορες' are one list."""
        s = unicodedata.normalize("NFD", name.lower())
        s = "".join(c for c in s if not unicodedata.combining(c)).replace("ς", "σ")
        return " ".join(s.split())

    def names(self):
        return list(self.data)

    def add(self, list_name, items):
        name = self._norm(list_name)
        with self._lock:
            lst = self.data.setdefault(name, [])
            added = []
            for text in items:
                text = text.strip()
                if not text or any(e["text"].lower() == text.lower() and not e["done"] for e in lst):
                    continue
                entry = {"id": uuid.uuid4().hex[:6], "text": text, "done": False,
                         "created": datetime.now().isoformat(timespec="seconds")}
                lst.append(entry)
                added.append(entry)
            self._save()
        return added

    def _find(self, list_name, item_id):
        """Look in the named list first, then anywhere (the AI can slip on the list name)."""
        for e in self.data.get(self._norm(list_name), []):
            if e["id"] == item_id:
                return e
        for items in self.data.values():
            for e in items:
                if e["id"] == item_id:
                    return e
        return None

    def set_done(self, list_name, item_ids, done=True):
        changed = []
        with self._lock:
            for item_id in item_ids:
                e = self._find(list_name, item_id)
                if e:
                    e["done"] = done
                    changed.append(e)
            self._save()
        return changed

    def remove(self, list_name, item_ids):
        removed = []
        with self._lock:
            for name, items in self.data.items():
                removed += [e for e in items if e["id"] in item_ids]
                self.data[name] = [e for e in items if e["id"] not in item_ids]
            self._save()
        return removed

    def delete_list(self, list_name):
        with self._lock:
            existed = self.data.pop(self._norm(list_name), None) is not None
            self._save()
        return existed

    def get(self, list_name):
        return list(self.data.get(self._norm(list_name), []))

    def done_items(self, list_name=None):
        names = [self._norm(list_name)] if list_name else list(self.data)
        return [(n, e) for n in names for e in self.data.get(n, []) if e["done"]]

    def snapshot(self):
        """Compact text of all open and done items; goes into the AI's context."""
        if not self.data:
            return "(no lists yet)"
        lines = []
        for name, items in self.data.items():
            lines.append(f"[{name}]")
            open_items = [e for e in items if not e["done"]]
            for e in open_items:
                lines.append(f"  {e['id']} [ ] {e['text']}")
            done = len(items) - len(open_items)
            if done:
                lines.append(f"  ({done} done item(s) hidden; use show_done_items to see them)")
            if not items:
                lines.append("  (empty)")
        return "\n".join(lines)
