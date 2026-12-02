from jarvis import apps
from jarvis.brain import Brain
from jarvis.lists import ListStore
from jarvis.tools import Tools


def call(tool, **args):
    return {"function": {"name": tool, "arguments": args}}


class FakeModel:
    """Plays back scripted assistant messages and records what it was sent."""
    def __init__(self, script):
        self.script = list(script)
        self.requests = []

    def __call__(self, messages, tools):
        self.requests.append(messages)
        return self.script.pop(0)


def say(t):
    return {"role": "assistant", "content": t}


def tools_msg(*calls):
    return {"role": "assistant", "content": "", "tool_calls": list(calls)}


def make(tmp_path, script):
    store = ListStore(tmp_path / "lists.json")
    launched = []
    model = FakeModel(script)
    return Brain(Tools(store, launcher=launched.append), store, chat=model), store, model, launched


def test_add_and_complete_flow(tmp_path):
    brain, store, model, _ = make(tmp_path, [
        tools_msg(call("add_to_list", list_name="shopping", items=["milk", "bread"])), say("Added."),
    ])
    assert brain.respond("I need to buy milk and bread") == "Added."
    assert [e["text"] for e in store.get("shopping")] == ["milk", "bread"]
    milk = store.get("shopping")[0]["id"]

    model.script = [tools_msg(call("complete_items", list_name="shopping", item_ids=[milk])), say("Done.")]
    brain.respond("I bought the milk")
    assert store.get("shopping")[0]["done"] and not store.get("shopping")[1]["done"]
    assert milk in model.requests[1][0]["content"]          # open items carry ids in the context
    assert "1 done" in model.requests[-1][0]["content"]     # checked-off items are summarised


def test_tool_arguments_sent_as_json_text(tmp_path):
    brain, store, *_ = make(tmp_path, [
        tools_msg({"function": {"name": "add_to_list", "arguments": '{"list_name": "to do", "items": ["call mum"]}'}}),
        say("ok"),
    ])
    brain.respond("remind me to call mum")
    assert store.get("to do")[0]["text"] == "call mum"


def test_persistence(tmp_path):
    s = ListStore(tmp_path / "l.json")
    s.add("To  Do", ["call dentist"])
    assert ListStore(tmp_path / "l.json").get("to do")[0]["text"] == "call dentist"


def test_open_app_uses_launcher(tmp_path):
    brain, _, _, launched = make(tmp_path, [tools_msg(call("open_app", **{"name": "Notepad"})), say("ok")])
    brain.respond("open notepad")
    assert launched == ["notepad.exe"]


def test_unknown_app_is_reported():
    ok, msg = apps.open_app("nonexistent-thing", launcher=lambda t: None)
    assert not ok and "don't know" in msg


def test_fuzzy_app_names():
    got = []
    assert apps.open_app("notpad", launcher=got.append)[0]
    assert apps.open_app("Calculator", launcher=got.append)[0]
    assert got == ["notepad.exe", "calc.exe"]


def test_history_trim_keeps_tool_pairs_intact(tmp_path):
    script = []
    for i in range(20):
        script += [tools_msg(call("add_to_list", list_name="x", items=[str(i)])), say("ok")]
    brain, *_ = make(tmp_path, script)
    for i in range(20):
        brain.respond(f"item {i}")
    h = brain.history
    assert h[0]["role"] == "user"
    assert len([m for m in h if m["role"] == "user"]) == 12


def test_failed_turn_rolls_back_history(tmp_path):
    def boom(messages, tools):
        raise RuntimeError("model is down")
    store = ListStore(tmp_path / "l.json")
    brain = Brain(Tools(store), store, chat=boom)
    try:
        brain.respond("hello")
    except RuntimeError:
        pass
    assert brain.history == []
    brain.chat = FakeModel([say("hi")])
    assert brain.respond("hello again") == "hi"


def test_bad_tool_args_do_not_crash(tmp_path):
    store = ListStore(tmp_path / "l.json")
    assert "Bad arguments" in Tools(store).run("add_to_list", {"wrong": 1})
    assert "Unknown tool" in Tools(store).run("nope", {})
    assert "Unknown tool" in Tools(store).run("_open_app", {"name": "x"})


def test_tool_exception_is_contained(tmp_path):
    s = ListStore(tmp_path / "l.json")
    t = Tools(s, launcher=lambda target: (_ for _ in ()).throw(OSError("boom")))
    assert "boom" in t.run("open_app", {"name": "notepad"})


def test_corrupt_file_is_kept_not_wiped(tmp_path):
    f = tmp_path / "l.json"
    f.write_text("{not json", encoding="utf-8")
    s = ListStore(f)
    assert s.recovered_from and s.recovered_from.read_text() == "{not json"
    assert s.data == {}


def test_list_names_ignore_case_and_accents_and_no_phantoms(tmp_path):
    s = ListStore(tmp_path / "l.json")
    s.add("Café", ["a"])
    s.add("cafe", ["b"])
    assert len(s.names()) == 1 and len(s.get("CAFÉ")) == 2
    s.remove("ghost", ["zzz"])
    assert len(s.names()) == 1


def test_item_found_even_if_list_name_is_wrong(tmp_path):
    s = ListStore(tmp_path / "l.json")
    e = s.add("shopping", ["milk"])[0]
    assert s.set_done("to do", [e["id"]])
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


def test_voice_download_url():
    from jarvis.tts import _voice_url
    assert _voice_url("en_US-lessac-medium").endswith("/en/en_US/lessac/medium/en_US-lessac-medium")
