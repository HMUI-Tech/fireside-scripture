"""python -m pipeline.esther_table: rebuilds data/esther_numbering.csv.

The novel numbers Esther in 16 chapters. This CPDV copy has 15, with the
additions in story order. Each CPDV verse goes to the novel section that shares
most of its words. The result is a match by wording, for a person to confirm.
"""
import csv
import re

from .bible import Bible
from .inline import plain
from .sources import load_novel
from .versification import ESTHER_TABLE


def words(text):
    return re.findall(r"[a-z]+", re.sub(r"[’'‘]", "", text.lower()))


def pairs(text):
    w = words(text)
    return set(zip(w, w[1:]))


def match(bible):
    sections = [(s["heading"], pairs(" ".join(plain(b["runs"]) for b in s["blocks"])))
                for c in load_novel(4, bible)["chapters"] for s in c["sections"] if "(Esther " in s["heading"]]
    for chapter, verses in sorted(bible.chapters["esth"].items()):
        for verse, text in sorted(verses.items()):
            wanted = pairs(text)
            score, heading = max((len(wanted & have) / len(wanted), h) for h, have in sections)
            yield {"cpdv": f"{chapter}:{verse}", "novel_section": heading, "words_shared": f"{score:.2f}"}


if __name__ == "__main__":
    rows = list(match(Bible()))
    ESTHER_TABLE.parent.mkdir(exist_ok=True)
    with ESTHER_TABLE.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    print(len(rows), "verses, weakest match", min(r["words_shared"] for r in rows))
