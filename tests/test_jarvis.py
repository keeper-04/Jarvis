from types import SimpleNamespace as NS

from jarvis import apps
from jarvis.brain import Brain
from jarvis.lists import ListStore
from jarvis.tools import Tools
from jarvis.tts import is_greek


def text(t):
    return NS(type="text", text=t)


def call(id_, tool, **args):
    return NS(type="tool_use", id=id_, name=tool, input=args)


class FakeClient:
    """Plays back scripted assistant messages and records what it was sent."""
    def __init__(self, script):
        self.script = list(script)
        self.requests = []
        self.messages = self

    def create(self, **kw):
        self.requests.append(kw)
        return NS(content=self.script.pop(0))


def make(tmp_path, script):
    store = ListStore(tmp_path / "lists.json")
    launched = []
    tools = Tools(store, launcher=launched.append)
    client = FakeClient(script)
    return Brain(tools, store, client=client), store, client, launched


def test_add_and_complete_flow(tmp_path):
    brain, store, client, _ = make(tmp_path, [
        [call("a", "add_to_list", list_name="shopping", items=["γάλα", "ψωμί"]), ],
        [text("Τα πρόσθεσα.")],
    ])
    assert brain.respond("πρέπει να αγοράσω γάλα και ψωμί") == "Τα πρόσθεσα."
    assert [e["text"] for e in store.get("shopping")] == ["γάλα", "ψωμί"]
    milk = store.get("shopping")[0]["id"]

    brain.client.script = [[call("b", "complete_items", list_name="shopping", item_ids=[milk])], [text("Done.")]]
    brain.respond("πήρα το γάλα")
    assert store.get("shopping")[0]["done"] and not store.get("shopping")[1]["done"]
    # the lists context was refreshed on the second request and shows the item ids
    assert milk in client.requests[-1]["system"]


def test_persistence(tmp_path):
    s = ListStore(tmp_path / "l.json")
    s.add("To  Do", ["call dentist"])
    assert ListStore(tmp_path / "l.json").get("to do")[0]["text"] == "call dentist"


def test_open_app_uses_launcher(tmp_path):
    brain, _, _, launched = make(tmp_path, [[call("a", "open_app", **{"name": "Notepad"})], [text("ok")]])
    brain.respond("open notepad")
    assert launched == ["notepad.exe"]


def test_unknown_app_is_reported():
    ok, msg = apps.open_app("nonexistent-thing", launcher=lambda t: None)
    assert not ok and "don't know" in msg


def test_history_trim_keeps_tool_pairs_intact(tmp_path):
    script = []
    for i in range(20):
        script += [[call(f"c{i}", "add_to_list", list_name="x", items=[str(i)])], [text("ok")]]
    brain, *_ = make(tmp_path, script)
    for i in range(20):
        brain.respond(f"item {i}")
    h = brain.history
    assert h[0]["role"] == "user" and isinstance(h[0]["content"], str)
    assert len([m for m in h if m["role"] == "user" and isinstance(m["content"], str)]) == 12


def test_bad_tool_args_do_not_crash(tmp_path):
    store = ListStore(tmp_path / "l.json")
    assert "Bad arguments" in Tools(store).run("add_to_list", {"wrong": 1})
    assert "Unknown tool" in Tools(store).run("nope", {})


def test_language_detection():
    assert is_greek("Τα πρόσθεσα στη λίστα")
    assert not is_greek("Added to your list")
