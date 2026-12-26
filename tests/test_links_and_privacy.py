import json

import pytest

from pipeline import config
from pipeline.ids import IdLock, TextChanged
from pipeline.inline import plain

needs_texts = pytest.mark.skipif(not config.HAS_TEXTS, reason="the novels and companion are not in this copy")


def load(folder, name):
    return json.loads((folder / name).read_text("utf-8"))


@needs_texts
def test_every_link_says_where_it_comes_from():
    known = set()
    for path in config.CONTENT.glob("c*.ch*.json"): known |= {b["id"] for b in json.loads(path.read_text("utf-8"))["blocks"]}
    for path in config.CONTENT.glob("n*.c*.json"):
        for s in json.loads(path.read_text("utf-8"))["sections"]: known |= {s["id"], *(b["id"] for b in s["blocks"])}
    links = load(config.CONTENT, "links.json")
    assert links
    for link in links:
        assert link["evidence"] and link["from"] in known, link


@needs_texts
def test_every_quoted_bible_passage_is_linked():
    linked = {l["from"] for l in load(config.CONTENT, "links.json") if l["kind"] == "quotes"}
    for path in config.CONTENT.glob("c*.ch*.json"):
        for b in json.loads(path.read_text("utf-8"))["blocks"]:
            assert b["kind"] != "bible_quote" or b["id"] in linked, b["id"]


@needs_texts
def test_creation_links():
    pairs = {(l["from"], l["to"]) for l in load(config.CONTENT, "links.json")}
    first = load(config.CONTENT, "n1.c01.json")["sections"][0]
    assert first["verses"][0] == "gen.1.1" and first["verses"][-1] == "gen.1.25"
    assert ("c1.ch08.b020", "gen.1.1") in pairs      # the Bible quotation
    assert ("c1.ch08.b090", "gen.2.3") in pairs      # "On the seventh day: Genesis 2:1-3"


@needs_texts
def test_every_thread_note_is_labelled():
    notes = 0
    for path in config.CONTENT.glob("n*.c*.json"):
        thread = json.loads(path.read_text("utf-8"))["sections"][-1]
        assert thread["heading"] == "The Thread"
        kinds = [b["kind"] for b in thread["blocks"]]
        assert kinds[0] == "thread_label" and set(kinds[1:]) == {"thread_note"}, path.name
        notes += len(kinds) - 1
    assert notes > 600


@needs_texts
def test_catechism_quotations_stay_out_of_public_content():
    known = {r["passage"] for r in load(config.CONTENT, "repeated_quotations.json")}
    quotes = load(config.PRIVATE, "catechism_quotes.json")
    assert len(quotes) == 424
    words = [w for q in quotes.values() if len((w := plain(q["runs"]).strip('"“”')).split()) >= 6]
    for path in config.CONTENT.glob("[nc]*.c*.json"):
        chapter = json.loads(path.read_text("utf-8"))
        for b in chapter.get("blocks") or [b for s in chapter["sections"] for b in s["blocks"]]:
            if b["id"] in known or b["kind"] == "retelling": continue
            text = b.get("text") or plain(b.get("runs", []))
            assert not [w for w in words if w in text], b["id"]


def test_ids_survive_a_new_paragraph(tmp_path):
    path = tmp_path / "lock.json"
    lock = IdLock(path); first = lock.assign("x", "p", ["one", "two"]); lock.save()
    with pytest.raises(TextChanged):
        IdLock(path).assign("x", "p", ["one", "new", "two"])
    later = IdLock(path, accept=True).assign("x", "p", ["one", "new", "two"])
    assert [later[0], later[2]] == first and later[1] == "x.p003"
