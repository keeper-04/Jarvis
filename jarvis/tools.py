"""Actions JARVIS can take. TOOL_SCHEMAS is what the AI sees; Tools.run executes them."""
from . import apps

_SCHEMAS = [
    {
        "name": "open_app",
        "description": "Open an application on the user's computer by its common name (e.g. notepad, chrome, calculator).",
        "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
    },
    {
        "name": "add_to_list",
        "description": (
            "Add one or more items to a named list. Pick the best existing list from the context "
            "(e.g. 'to do', 'shopping', 'ideas'); create a new list name only if none fits. "
            "Split a sentence that mentions several things into separate short items, written in the user's language."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "list_name": {"type": "string"},
                "items": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["list_name", "items"],
        },
    },
    {
        "name": "complete_items",
        "description": "Mark items as done (checked off). Use the item ids shown in the lists context.",
        "input_schema": {
            "type": "object",
            "properties": {"list_name": {"type": "string"}, "item_ids": {"type": "array", "items": {"type": "string"}}},
            "required": ["list_name", "item_ids"],
        },
    },
    {
        "name": "reopen_items",
        "description": "Mark done items as not done again.",
        "input_schema": {
            "type": "object",
            "properties": {"list_name": {"type": "string"}, "item_ids": {"type": "array", "items": {"type": "string"}}},
            "required": ["list_name", "item_ids"],
        },
    },
    {
        "name": "remove_items",
        "description": "Delete items from a list entirely.",
        "input_schema": {
            "type": "object",
            "properties": {"list_name": {"type": "string"}, "item_ids": {"type": "array", "items": {"type": "string"}}},
            "required": ["list_name", "item_ids"],
        },
    },
    {
        "name": "delete_list",
        "description": ("Delete a whole list. First ask the user to confirm (say how many items it has); "
                        "call with confirmed=true only after they said yes."),
        "input_schema": {"type": "object",
                         "properties": {"list_name": {"type": "string"}, "confirmed": {"type": "boolean"}},
                         "required": ["list_name", "confirmed"]},
    },
    {
        "name": "show_done_items",
        "description": "Return the checked-off items (hidden from the context by default). Optionally for one list.",
        "input_schema": {"type": "object", "properties": {"list_name": {"type": "string"}}},
    },
]


TOOL_SCHEMAS = [
    {"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["input_schema"]}}
    for t in _SCHEMAS
]


class Tools:
    def __init__(self, store, launcher=None):
        self.store = store
        self.launcher = launcher

    def run(self, name, args):
        fn = getattr(self, f"_{name}", None)
        if fn is None or name.startswith("_"):
            return f"Unknown tool {name}"
        try:
            return fn(**args)
        except TypeError as exc:
            return f"Bad arguments for {name}: {exc}"
        except Exception as exc:  # a failing tool must never break the conversation
            return f"{name} failed: {exc}"

    def _open_app(self, name):
        return apps.open_app(name, self.launcher)[1]

    def _add_to_list(self, list_name, items):
        if isinstance(items, str):
            items = [items]
        added = self.store.add(list_name, items)
        return f"Added {len(added)} item(s) to '{list_name}': " + "; ".join(e["text"] for e in added)

    def _complete_items(self, list_name, item_ids):
        done = self.store.set_done(list_name, item_ids, True)
        if not done:
            return "No matching items found. Check the ids in the lists context."
        return "Checked off: " + "; ".join(e["text"] for e in done)

    def _reopen_items(self, list_name, item_ids):
        done = self.store.set_done(list_name, item_ids, False)
        return "Reopened: " + "; ".join(e["text"] for e in done) if done else "No matching items found."

    def _remove_items(self, list_name, item_ids):
        gone = self.store.remove(list_name, item_ids)
        return "Removed: " + "; ".join(e["text"] for e in gone) if gone else "No matching items found."

    def _show_done_items(self, list_name=None):
        done = self.store.done_items(list_name)
        return "; ".join(f"{n}: {e['text']}" for n, e in done) or "No done items."

    def _delete_list(self, list_name, confirmed=False):
        if not confirmed:
            return "Not deleted: ask the user to confirm first."
        return "List deleted." if self.store.delete_list(list_name) else "No such list."
