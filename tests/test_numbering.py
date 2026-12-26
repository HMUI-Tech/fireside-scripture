import csv
import re

import pytest

from pipeline import config
from pipeline.refs import Ref, parse_numbers, parse_refs
from pipeline.sources import load_novel
from pipeline.versification import VERSE_TABLE, esther_rows, modern_to_cpdv, psalm_to_cpdv, psalm_to_modern

needs_texts = pytest.mark.skipif(not config.HAS_TEXTS, reason="the novels and companion are not in this copy")


def one(text, bible):
    refs, leftovers = parse_refs(text, bible)
    assert not leftovers and len(refs) == 1
    return refs[0]


@pytest.mark.parametrize("text, spans", [
    ("Genesis 1:1-2:4", [((1, 1), (2, 4))]),
    ("Wisdom 11:20 and 11:24-26", [((11, 20), (11, 20)), ((11, 24), (11, 26))]),
    ("Matthew 6:11, 34", [((6, 11), (6, 11)), ((6, 34), (6, 34))]),
    ("Romans 15:13; 5:5", [((15, 13), (15, 13)), ((5, 5), (5, 5))]),
    ("Jude 3", [((1, 3), (1, 3))]),
    ("Isaiah 38", [((38, 0), (38, 999))]),
])
def test_reads_references(text, spans, bible):
    refs, leftovers = parse_refs(text, bible)
    assert [(r.start, r.end) for r in refs] == spans and not leftovers


def test_never_guesses(bible):
    assert parse_refs("Hezekiah 3:4", bible) [0] == []
    assert parse_refs("Hezekiah 3:4", bible)[1]


def test_reads_catechism_numbers():
    assert parse_numbers("(explains CCC 270-271, 283 and 290)") == [270, 271, 283, 290]


def test_psalm_118_is_119_elsewhere(bible):
    assert psalm_to_cpdv(119) == [118] and psalm_to_modern(118) == [119]
    c = modern_to_cpdv(one("Psalm 119:105", bible))
    assert c.ref.start == (118, 105) and c.changed
    assert "lamp" in bible.chapters["ps"][118][105]


@needs_texts
def test_every_psalm_heading_in_the_novel_agrees(bible):
    checked = 0
    for c in load_novel(3, bible)["chapters"]:
        for s in c["sections"]:
            m = re.fullmatch(r"Psalm (\d+)(?: \((\d+)(?:[–-](\d+))?\))?(:.*)?", s["heading"])
            if not m: continue
            stated = list(range(int(m[2]), int(m[3] or m[2]) + 1)) if m[2] else [int(m[1])]
            assert psalm_to_modern(int(m[1])) == stated, s["heading"]
            checked += 1
    assert checked >= 150


@pytest.mark.parametrize("modern, first, last", [("John 6:35", 35, 35), ("John 6:51", 51, 52),
                                                  ("John 6:53", 54, 54), ("John 6:71", 72, 72)])
def test_john_6(modern, first, last, bible):
    ref = modern_to_cpdv(one(modern, bible)).ref
    assert (ref.start[1], ref.end[1]) == (first, last)
    assert last in bible.chapters["john"][6]


def test_john_6_wording(bible):
    # Modern 6:53, "unless you eat the flesh", and 6:68, "to whom shall we go"
    assert "unless you eat the flesh" in bible.chapters["john"][6][54]
    assert "to whom would we go" in bible.chapters["john"][6][69]


def test_esther_table_covers_every_verse(bible):
    rows = esther_rows()
    assert [r["cpdv"] for r in rows] == [f"{c}:{v}" for c, vs in sorted(bible.chapters["esth"].items()) for v in sorted(vs)]
    assert min(float(r["words_shared"]) for r in rows) >= 0.4
    where = {r["cpdv"]: r["novel_section"] for r in rows}
    assert "(Esther 11)" in where["1:1"] and "(Esther 1)" in where["3:1"] and "(Esther 14)" in where["8:1"]


def test_every_row_of_the_verse_table_has_the_right_words(bible):
    rows = list(csv.DictReader(VERSE_TABLE.open(encoding="utf-8", newline="")))
    for row in rows:
        ref = modern_to_cpdv(one(row["modern"], bible)).ref
        text = " ".join(bible.chapters[ref.book][c][v] for c, v in bible.verses(ref.book, ref.start, ref.end))
        assert row["cpdv_words"] in text, row
    assert len(rows) == 23


def test_mark_9_is_one_lower(bible):
    ref = modern_to_cpdv(one("Mark 9:24", bible)).ref
    assert ref.start == (9, 23) and "Help my unbelief" in bible.chapters["mark"][9][23]
