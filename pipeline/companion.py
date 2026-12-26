"""Reads companion Markdown into chapters and blocks.

Every block keeps `raw`, its exact slice of the source. Joined together, the
slices give the source file back character for character (see tests).
"""
import re

from .inline import markdown_runs
from .refs import parse_numbers

_TITLE = re.compile(r"# (?:(\d+)\. )?(.+)")
_QUOTE = re.compile(r"\*\*THE (BIBLE|CATECHISM) SAYS \((.+)\)\*\*\\?")
_SPEAKER = re.compile(r"(?:(?:---|—) )?\*\*([A-Z][A-Za-z ]+):\*\*\s*")
_ITEM = re.compile(r"(?:[-*]|\d+\.)\s+")
PARTS = {"The question of the night": "question", "Around the fire": "fire",
         "Where this lives in the Bible": "where", "Remember this": "remember",
         "Talk about it": "talk", "Paragraphs used in this chapter": "used"}


class CompanionError(ValueError):
    pass


def split_book(text):
    """One-file book -> [(chapter number, slice)]. Number None is front or end matter."""
    starts = [m.start() for m in re.finditer(r"^# ", text, re.M)] + [len(text)]
    out = [(None, text[:starts[0]])] if starts[0] else []
    for a, b in zip(starts, starts[1:]):
        part, m = text[a:b], _TITLE.match(text, a)
        is_chapter = "**Catechism paragraphs covered:**" in part
        out.append(((int(m[1]) if m[1] else 0) if is_chapter else None, part))
    return out


def chunks(text):
    """Split into paragraphs and list items, keeping every character."""
    out, after_blank = [], True
    for line in text.splitlines(keepends=True):
        blank = not line.strip()
        in_item = bool(out and _ITEM.match(out[-1]))
        new_item = bool(_ITEM.match(line))
        # A list item ends where the next one starts, or at the next line that is not indented.
        if not out or (not blank and (after_blank or new_item or (in_item and not line[0].isspace()))):
            out.append(line)
        else:
            out[-1] += line
        after_blank = blank
    return out


def read_chapter(text, book, number):
    chapter = {"id": f"c{book}.ch{number:02d}", "book": book, "number": number, "blocks": []}
    part, speaker = "head", None
    for raw in chunks(text):
        for block in _blocks(raw, part, speaker):
            if block["kind"] == "title":
                chapter["title"] = block["text"]
            elif block["kind"] == "range":
                chapter["ccc"] = parse_numbers(block["raw"].split("CCC", 1)[1])
            elif block["kind"] == "part":
                part, speaker = PARTS[block["text"]], None
            elif block["kind"] in ("elder", "listener"):
                speaker = block["speaker"]
            chapter["blocks"].append({"part": part, **block})
    if "title" not in chapter or "ccc" not in chapter:
        raise CompanionError(f"{chapter['id']}: title or Catechism range is missing")
    return chapter


def read_opening(text):
    """The pages before chapter 1. Same rules: every character is kept."""
    out = []
    for raw in chunks(text):
        body = raw.strip()
        if body.startswith(">"):
            out += _quotes(raw)
        elif body:
            heading = re.match(r"#+ ", body)
            out.append({"kind": "heading" if heading else "text", "raw": raw,
                        "runs": markdown_runs(_unwrap(body[heading.end():] if heading else body))})
    return out


def _blocks(raw, part, speaker):
    body = raw.strip()
    if not body:
        return [{"kind": "space", "raw": raw}]
    if body.startswith("### "):
        return [{"kind": "subheading", "raw": raw, "text": body[4:]}]
    if body.startswith("## "):
        if body[3:] not in PARTS:
            raise CompanionError(f"Unknown part: {body!r}")
        return [{"kind": "part", "raw": raw, "text": body[3:]}]
    if body.startswith("# "):
        return [{"kind": "title", "raw": raw, "text": _TITLE.fullmatch(body)[2]}]
    if body.startswith("**Catechism paragraphs covered:**"):
        return [{"kind": "range", "raw": raw, "runs": markdown_runs(body)}]
    if body.startswith(">"):
        return _quotes(raw)
    named = _SPEAKER.match(body)
    if part == "fire" and named:
        name = named[1]
        kind = "elder" if name == "The Elder" else "listener"
        return [{"kind": kind, "raw": raw, "speaker": name, "runs": markdown_runs(_unwrap(body[named.end():]))}]
    item = _ITEM.match(body)
    runs = markdown_runs(_unwrap(body[item.end():] if item else body))
    if part == "fire":
        if speaker is None:
            raise CompanionError(f"Nobody is speaking here: {body[:80]!r}")
        # No name in the source: the last named speaker goes on. After a listener that is a guess, so flag it.
        return [{"kind": "elder" if speaker == "The Elder" else "listener", "raw": raw, "speaker": speaker,
                 "continued": True, "item": bool(item), "runs": runs,
                 **({} if speaker == "The Elder" else {"review": "Is this still " + speaker + " speaking?"})}]
    if part == "question":
        return [{"kind": "question", "raw": raw, "runs": runs}]
    return [{"kind": "item" if item else "note", "raw": raw, "runs": runs}]


def _unwrap(text):
    return re.sub(r"\n\s*", " ", text)


def _quotes(raw):
    """One '>' block can hold several quotations; each becomes its own item."""
    out = []
    for piece in re.split(r"(?=^> \*\*THE )", raw, flags=re.M):
        if not piece: continue
        lines = [re.sub(r"^>\s?", "", l) for l in piece.strip().split("\n")]
        head = _QUOTE.fullmatch(lines[0].strip())
        if not head:
            raise CompanionError(f"Unknown quotation block: {piece[:80]!r}")
        out.append({"kind": "bible_quote" if head[1] == "BIBLE" else "catechism_quote", "raw": piece,
                    "source": head[2], "runs": markdown_runs(_unwrap("\n".join(l for l in lines[1:] if l.strip())))})
    return out
