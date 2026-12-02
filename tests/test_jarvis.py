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
    assert milk in client.requests[1]["system"]  # open items carry ids
    assert "1 done" in client.requests[-1]["system"]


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


def test_failed_turn_rolls_back_history(tmp_path):
    class Boom(FakeClient):
        def create(self, **kw):
            raise TimeoutError("network down")
    store = ListStore(tmp_path / "l.json")
    brain = Brain(Tools(store), store, client=Boom([]))
    try:
        brain.respond("hello")
    except TimeoutError:
        pass
    assert brain.history == []
    brain.client = FakeClient([[text("hi")]])
    assert brain.respond("hello again") == "hi"


def test_corrupt_file_is_kept_not_wiped(tmp_path):
    f = tmp_path / "l.json"
    f.write_text("{not json", encoding="utf-8")
    s = ListStore(f)
    assert s.recovered_from and s.recovered_from.read_text() == "{not json"
    assert s.data == {}


def test_accent_insensitive_lists_and_no_phantoms(tmp_path):
    s = ListStore(tmp_path / "l.json")
    s.add("Αγορές", ["γάλα"])
    s.add("αγορες", ["ψωμί"])
    assert s.names() == ["αγορεσ"] and len(s.get("ΑΓΟΡΕΣ")) == 2
    s.remove("ghost", ["zzz"])
    assert s.names() == ["αγορεσ"]


def test_item_found_even_if_list_name_is_wrong(tmp_path):
    s = ListStore(tmp_path / "l.json")
    e = s.add("shopping", ["milk"])[0]
    assert s.set_done("to do", [e["id"]])  # wrong list name from the AI
    assert s.get("shopping")[0]["done"]


def test_no_duplicate_open_items(tmp_path):
    s = ListStore(tmp_path / "l.json")
    s.add("to do", ["call dentist"])
    s.add("to do", ["Call Dentist"])
    assert len(s.get("to do")) == 1


def test_delete_list_needs_confirmation(tmp_path):
    s = ListStore(tmp_path / "l.json")
    s.add("x", ["a"])
    t = Tools(s)
    assert "confirm" in t.run("delete_list", {"list_name": "x", "confirmed": False})
    assert s.names() == ["x"]
    t.run("delete_list", {"list_name": "x", "confirmed": True})
    assert s.names() == []


def test_string_items_are_not_split_into_characters(tmp_path):
    s = ListStore(tmp_path / "l.json")
    Tools(s).run("add_to_list", {"list_name": "x", "items": "milk"})
    assert [e["text"] for e in s.get("x")] == ["milk"]


def test_tool_exception_is_contained(tmp_path):
    s = ListStore(tmp_path / "l.json")
    t = Tools(s, launcher=lambda target: (_ for _ in ()).throw(OSError("boom")))
    assert "boom" in t.run("open_app", {"name": "notepad"})


def test_greek_and_fuzzy_app_names():
    got = []
    assert apps.open_app("Σημειωματάριο", launcher=got.append)[0]
    assert apps.open_app("notpad", launcher=got.append)[0]
    assert got == ["notepad.exe", "notepad.exe"]
    assert not apps.open_app("υπολογιστής", launcher=got.append)[0]  # "computer" is not the calculator


def test_hello_does_not_exit():
    from jarvis.__main__ import EXIT_WORDS
    assert "γεια" not in EXIT_WORDS
