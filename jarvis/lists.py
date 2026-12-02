"""Named lists (to-do, shopping, ...) stored as JSON on this computer."""
import json
import threading
import uuid
from datetime import datetime
from pathlib import Path


class ListStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.data = {}
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self.data = {}

    def _save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    @staticmethod
    def _norm(name):
        return " ".join(name.lower().split())

    def names(self):
        return list(self.data)

    def add(self, list_name, items):
        name = self._norm(list_name)
        with self._lock:
            lst = self.data.setdefault(name, [])
            added = []
            for text in items:
                text = text.strip()
                if not text:
                    continue
                entry = {"id": uuid.uuid4().hex[:6], "text": text, "done": False,
                         "created": datetime.now().isoformat(timespec="seconds")}
                lst.append(entry)
                added.append(entry)
            self._save()
        return added

    def _find(self, list_name, item_id):
        for e in self.data.get(self._norm(list_name), []):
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
        name = self._norm(list_name)
        with self._lock:
            before = self.data.get(name, [])
            removed = [e for e in before if e["id"] in item_ids]
            self.data[name] = [e for e in before if e["id"] not in item_ids]
            self._save()
        return removed

    def delete_list(self, list_name):
        with self._lock:
            existed = self.data.pop(self._norm(list_name), None) is not None
            self._save()
        return existed

    def get(self, list_name):
        return list(self.data.get(self._norm(list_name), []))

    def snapshot(self):
        """Compact text of all open and done items; goes into the AI's context."""
        if not self.data:
            return "(no lists yet)"
        lines = []
        for name, items in self.data.items():
            lines.append(f"[{name}]")
            for e in items:
                lines.append(f"  {e['id']} {'[x]' if e['done'] else '[ ]'} {e['text']}")
            if not items:
                lines.append("  (empty)")
        return "\n".join(lines)
