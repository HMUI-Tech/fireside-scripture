"""The one place that knows how CPDV numbering differs from many modern Bibles."""
import csv
from dataclasses import dataclass, replace
from functools import lru_cache

from .config import ROOT
from .refs import LAST

VERSE_TABLE = ROOT / "data" / "verse_numbering.csv"
ESTHER_TABLE = ROOT / "data" / "esther_numbering.csv"


@dataclass(frozen=True)
class Converted:
    ref: object
    changed: bool
    needs_review: bool = False


def psalm_to_cpdv(number):
    """Modern psalm number -> list of CPDV psalm numbers."""
    if not 1 <= number <= 150:
        raise ValueError(f"No such psalm: {number}")
    special = {10: [9], 114: [113], 115: [113], 116: [114, 115], 147: [146, 147]}
    if number in special:
        return special[number]
    return [number - 1] if 11 <= number <= 146 else [number]


def psalm_to_modern(number):
    """CPDV psalm number -> list of modern psalm numbers."""
    return [m for m in range(1, 151) if number in psalm_to_cpdv(m)]


@lru_cache(maxsize=1)
def verse_table():
    """Single passages whose CPDV number was looked up by wording."""
    from .bible import Bible
    from .refs import parse_refs
    bible, table = Bible(), {}
    with VERSE_TABLE.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            old, new = parse_refs(row["modern"], bible)[0][0], parse_refs(row["cpdv"], bible)[0][0]
            table[(old.book, old.start, old.end)] = new
    return table


def modern_to_cpdv(ref):
    """Convert a reference written with the Catechism's (modern) numbers."""
    known = verse_table().get((ref.book, ref.start, ref.end))
    if known:
        return Converted(replace(known, text=ref.text), True)
    if ref.book == "mark" and ref.start[0] == 9 == ref.end[0] and ref.start[1] > 1:
        return Converted(replace(ref, start=(9, ref.start[1] - 1), end=(9, ref.end[1] - 1)), True)
    if ref.book == "ps":
        targets = psalm_to_cpdv(ref.start[0])
        # Verse numbers inside a psalm can also shift by one or two, so a person must check them.
        exact = len(targets) == 1 and ref.start[0] != 10 and ref.start[0] not in (114, 115)
        new = replace(ref, start=(targets[0], ref.start[1] if exact else 0),
                      end=(targets[-1], ref.end[1] if exact else LAST))
        changed = targets != [ref.start[0]]
        return Converted(new, changed, needs_review=changed)
    if ref.book == "john" and ref.start[0] == 6 == ref.end[0]:
        def shift(v, is_end):               # modern 6:51 is CPDV 6:51-52, later verses are +1
            return v if v in (0, LAST) or v < 51 or (v == 51 and not is_end) else v + 1
        new = replace(ref, start=(6, shift(ref.start[1], False)), end=(6, shift(ref.end[1], True)))
        return Converted(new, new != ref)
    if ref.book == "esth":
        return Converted(ref, False, needs_review=True)
    return Converted(ref, False)


def esther_rows():
    with ESTHER_TABLE.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))
