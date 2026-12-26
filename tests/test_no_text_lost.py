"""The rule that matters most: no word is lost, added or changed."""
import hashlib
import json
import re
import zipfile
from xml.etree import ElementTree

import pytest

from pipeline import config
from pipeline.companion import read_chapter, read_opening
from pipeline.inline import plain
from pipeline.sources import companion_opening, companion_slices, load_novel

needs_texts = pytest.mark.skipif(not config.HAS_TEXTS, reason="the novels and companion are not in this copy")

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def word_paragraphs(path):
    """Reads the Word file, tables included, without the library that the pipeline uses."""
    body = ElementTree.fromstring(zipfile.ZipFile(path).read("word/document.xml")).find(f"{W}body")
    for p in body.iter(f"{W}p"):
        text = "".join({f"{W}t": e.text or "", f"{W}tab": "\t", f"{W}br": "\n"}.get(e.tag, "") for e in p.iter())
        if text.strip():
            yield text


@needs_texts
@pytest.mark.parametrize("book", range(1, 7))
def test_novel_paragraphs_match_the_word_file(book, bible):
    novel = load_novel(book, bible)
    ours = [t for f in novel["front"] for t in ([c for row in f["rows"] for c in row] if f["kind"] == "table" else [plain(f["runs"])])]
    for c in novel["chapters"]:
        ours.append(c["heading"])
        for s in c["sections"]:
            ours += [s["heading"], *(plain(b["runs"]) for b in s["blocks"])]
    assert ours == list(word_paragraphs(config.SOURCES / "novels" / f"book{book}.docx"))


@needs_texts
@pytest.mark.parametrize("book", range(1, 5))
def test_companion_comes_back_character_for_character(book):
    slices = companion_slices(book)
    assert len(slices) == {1: 24, 2: 18, 3: 24, 4: 16}[book]
    for number, text in slices:
        assert "".join(b["raw"] for b in read_chapter(text, book, number)["blocks"]) == text


def bare(text):
    """Words and punctuation only, without Markdown signs or spacing."""
    return re.sub(r"[\s\\*>#]|---|—", "", text)


@needs_texts
@pytest.mark.parametrize("book", range(1, 5))
def test_companion_display_text_matches_the_source(book):
    """Checks what readers see, not only the raw slice."""
    for number, text in companion_slices(book):
        for b in read_chapter(text, book, number)["blocks"]:
            shown = b.get("text") or plain(b.get("runs", []))
            source = bare(b["raw"])
            if b["kind"] == "title": source = re.sub(r"^\d+\.", "", source)
            if "speaker" in b and not b.get("continued"): source = source.replace(bare(b["speaker"]) + ":", "", 1)
            if b["kind"].endswith("_quote"): shown = f"THE {b['kind'].split('_')[0].upper()} SAYS ({b['source']})" + shown
            if b["kind"] == "item" or b.get("item"): source = re.sub(r"^(-|\d+\.)", "", source)
            assert bare(shown) == source, (book, number, b["raw"][:80])


@needs_texts
@pytest.mark.parametrize("book", range(1, 5))
def test_companion_openings_come_back(book):
    text = companion_opening(book)
    assert bare("".join(b["raw"] for b in read_opening(text))) == bare(text)


def test_bible_pages_hold_the_exact_cpdv(bible):
    pages = [json.loads(p.read_text("utf-8")) for p in config.CONTENT.glob("bible.*.json")]
    assert len(pages) == 73
    for page in pages:
        assert {c["chapter"]: {v["n"]: v["t"] for v in c["verses"]} for c in page["chapters"]} == bible.chapters[page["book"]]
    assert sum(len(c["verses"]) for p in pages for c in p["chapters"]) == 35839


@needs_texts
def test_marking_changed_words_does_not_change_them(bible):
    for book in range(1, 7):
        for chapter in load_novel(book, bible)["chapters"]:
            built = json.loads((config.CONTENT / f"{chapter['id']}.json").read_text("utf-8"))
            assert [[plain(b["runs"]) for b in s["blocks"]] for s in built["sections"]] == \
                   [[plain(b["runs"]) for b in s["blocks"]] for s in chapter["sections"]]


def test_sources_are_untouched():
    for line in (config.ROOT / "data" / "sources.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        assert hashlib.sha256((config.ROOT / name).read_bytes()).hexdigest() == digest, name
