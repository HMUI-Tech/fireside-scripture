"""Builds links only from references that are written in the text."""
import re

from .bible import verse_id
from .refs import LAST, parse_refs
from .versification import modern_to_cpdv


def link(source, target, kind, evidence, **extra):
    return {"from": source, "to": target, "kind": kind, "evidence": evidence, **extra}


def verse_targets(ref, bible):
    return [verse_id(ref.book, c, v) for c, v in bible.verses(ref.book, ref.start, ref.end)]


def label(ref, bible):
    """A reference in CPDV numbers, e.g. 'Psalm 118:105'."""
    (c, v), (c2, v2) = ref.start, ref.end
    name = "Psalm" if ref.book == "ps" else bible.names[ref.book]
    if v == 0 or v2 == LAST:
        return f"{name} {c}" + (f"-{c2}" if c2 != c else "")
    end = "" if (c, v) == (c2, v2) else f"-{v2}" if c == c2 else f"-{c2}:{v2}"
    return f"{name} {c}:{v}{end}"


def ccc_links(block):
    numbers = [n for run in block.get("runs", []) for n in run.get("ccc", [])]
    kind = "cites_ccc" if block["kind"] == "thread_note" else "explains"
    return [link(block["id"], f"ccc.{n}", kind, "Catechism number in the text") for n in dict.fromkeys(numbers)]


def where_links(block, bible):
    """'Where this lives in the Bible' uses the Catechism's own verse numbers.

    Also turns each reference in the text into a link (run['ref']) and lists the
    ones that have another number in the CPDV (block['renumbered']).
    """
    found, leftovers, renumbered, runs = [], [], [], []
    for run in block["runs"]:
        if run.get("b") or "ccc" in run:
            runs.append(run)
            continue
        refs, left = parse_refs(run["t"], bible)
        leftovers += left
        pos = 0
        for ref in refs:
            converted = modern_to_cpdv(ref)
            targets = verse_targets(converted.ref, bible)
            if not targets:
                leftovers.append(f"no such verse: {ref.text}")
                continue
            note = {"review": "Verse number may differ in the CPDV"} if converted.needs_review else {}
            found += [link(block["id"], t, "cites", ref.text, **note) for t in targets]
            if converted.changed:
                renumbered.append(f"{ref.text} is {label(converted.ref, bible)}")
            runs += [{**run, "t": run["t"][pos:ref.at]}, {**run, "t": ref.text, "ref": targets[0]}]
            pos = ref.at + len(ref.text)
        runs.append({**run, "t": run["t"][pos:]})
    block["runs"] = [r for r in runs if r["t"]]
    if renumbered:
        block["renumbered"] = renumbered
    return found, leftovers


def _words(text):
    return re.findall(r"[a-z]+", re.sub(r"[’'‘]|<[^>]+>", "", text.lower()))


def _holds(ref, quote, bible):
    text = _words(" ".join(bible.chapters[ref.book][c][v] for c, v in bible.verses(ref.book, ref.start, ref.end)))
    pairs, wanted = set(zip(text, text[1:])), list(zip(quote, quote[1:]))
    return bool(pairs) and sum(p in pairs for p in wanted) >= 0.8 * len(wanted)


def quote_links(block, bible):
    """Labels on Bible quotations should use CPDV numbers. The wording decides if they do."""
    source = re.sub(r",\s*(?:(?:first|last|second) )?part\b|,\s*CPDV$", "", block["source"])
    refs, leftovers = parse_refs(source, bible)
    quote = _words("".join(r["t"] for r in block["runs"]))
    if len(refs) == 1 and not _holds(refs[0], quote, bible):
        other = modern_to_cpdv(refs[0]).ref
        if not _holds(other, quote, bible):
            return [], leftovers + [f"the words are not in {source}"]
        block["renumbered"] = [f"{refs[0].text} is {label(other, bible)}"]
        refs = [other]
    return [link(block["id"], t, "quotes", source) for r in refs for t in verse_targets(r, bible)], leftovers
