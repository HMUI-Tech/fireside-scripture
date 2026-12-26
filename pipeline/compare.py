"""Marks the words of a novel section that differ from the CPDV verses beside it."""
import re
from difflib import SequenceMatcher

_WORD = re.compile(r"[A-Za-z0-9]+(?:[’'][A-Za-z]+)*")


def _key(word):
    return word.lower().replace("’", "'")


def mark_changes(blocks, bible_text):
    """Adds {'d': True} to runs that hold changed words. The text itself stays the same."""
    words = [(n, m) for n, b in enumerate(blocks) for m in _WORD.finditer("".join(r["t"] for r in b["runs"]))]
    ours, theirs = [_key(m[0]) for _, m in words], [_key(w) for w in _WORD.findall(bible_text)]
    changed = {}
    for tag, a, b, _, _ in SequenceMatcher(None, ours, theirs, autojunk=False).get_opcodes():
        if tag in ("replace", "delete"):
            for n, m in words[a:b]:
                changed.setdefault(n, []).append(m.span())
    for n, spans in changed.items():
        blocks[n]["runs"] = _split(blocks[n]["runs"], spans)


def _split(runs, spans):
    out, pos = [], 0
    for run in runs:
        text, start = run["t"], pos
        pos += len(text)
        cuts = sorted({0, len(text), *(max(0, min(len(text), p - start)) for s in spans for p in s)})
        for a, b in zip(cuts, cuts[1:]):
            inside = any(s <= start + a and start + b <= e for s, e in spans)
            out.append({**run, "t": text[a:b], **({"d": True} if inside else {})})
    return out
