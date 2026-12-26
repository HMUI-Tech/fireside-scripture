"""python -m pipeline.build [--accept]: sources -> content/ and content-private/."""
import argparse
import json
import re
import shutil

from . import config, links
from .bible import Bible
from .compare import mark_changes
from .companion import read_opening
from .ids import IdLock
from .inline import plain
from .refs import parse_numbers
from .sources import companion_opening, load_companion, load_novel
from .versification import esther_rows, psalm_to_modern


def write(folder, name, data):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")


def section_verses(section, bible, esther):
    if section["heading"] in esther:        # numbered differently: see data/esther_numbering.csv
        return esther[section["heading"]]
    return [v for r in section["refs"] for v in links.verse_targets(r, bible)]


def verse_text(verse, bible):
    book, c, v = verse.split(".")
    return bible.chapters[book][int(c)][int(v)]


def build_novel(chapter, bible, lock, esther):
    found = []
    for section in chapter["sections"]:
        section["verses"] = section_verses(section, bible, esther)
        section.pop("refs")
        letter = "t" if section["kind"] == "thread" else "p"
        ids = lock.assign(section["id"], letter, [plain(b["runs"]) for b in section["blocks"]])
        for block, block_id in zip(section["blocks"], ids):
            block["id"] = block_id
            found += links.ccc_links(block)
        # Book 1 is a real retelling: nearly every line would be marked.
        if section["verses"] and chapter["book"] > 1:
            mark_changes(section["blocks"], " ".join(verse_text(v, bible) for v in section["verses"]))
    return found


def build_companion(chapter, bible, lock):
    """Returns the chapter's links, the private quotations and what a person must check."""
    found, quotes, problems = [], {}, []
    blocks = [b for b in chapter["blocks"] if b["kind"] != "space"]
    ids = lock.assign(chapter["id"], "b", [b["raw"].strip() for b in blocks])
    for block, block_id in zip(blocks, ids):
        block["id"] = block_id
        block.pop("raw")
        leftovers = []
        if block["kind"] == "catechism_quote":
            number = parse_numbers(block["source"])[0]
            quote_id = f"ccc.{number}.{block_id}"
            quotes[quote_id] = {"ccc": number, "source": block["source"], "runs": block.pop("runs")}
            block["quote"] = quote_id
            found.append(links.link(block_id, f"ccc.{number}", "quotes_ccc", block["source"]))
        elif block["kind"] == "bible_quote":
            new, leftovers = links.quote_links(block, bible)
            found += new
        elif block["part"] == "where" and block["kind"] == "item":
            new, leftovers = links.where_links(block, bible)
            found += new
        if block["part"] in ("fire", "remember", "talk"):
            found += links.ccc_links(block)
        problems += [f"{block_id}: {t!r}" for t in leftovers]
        if "review" in block:
            problems.append(f"{block_id}: {block['review']}")
    chapter["blocks"] = blocks
    return found, quotes, problems


def _plain_words(text):
    return " " + " ".join(re.findall(r"[a-z]+", text.lower())) + " "


def repeated_quotations(chapters, quotes):
    """Passages of explanation that hold a whole Catechism quotation without its own box.

    Hiding the quotations does not hide these, so a public build stops while any are left.
    """
    wanted = {k: _plain_words(plain(q["runs"])) for k, q in quotes.items()}
    wanted = {k: w for k, w in wanted.items() if len(w.split()) >= 6}
    blocks = [b for c in chapters for b in (c.get("blocks") or [b for s in c["sections"] for b in s["blocks"]])]
    return [{"passage": b["id"], "ccc": quotes[k]["ccc"]} for b in blocks if b["kind"] not in ("retelling", "bible_quote")
            for text in [_plain_words(b.get("text") or plain(b.get("runs", [])))] for k, w in wanted.items() if w in text]


def bible_page(book, chapter, bible):
    other = psalm_to_modern(chapter) if book == "ps" else []
    return {"chapter": chapter, "verses": [{"id": f"{book}.{chapter}.{v}", "n": v, "t": t}
                                           for v, t in sorted(bible.chapters[book][chapter].items())],
            **({"modern": other} if other not in ([], [chapter]) else {})}


def main(accept=False):
    bible, lock = Bible(), IdLock(config.LOCK, accept)
    for folder in (config.CONTENT, config.PRIVATE):
        shutil.rmtree(folder, ignore_errors=True)
    all_links, quotes, problems, fronts, openings, esther = [], {}, [], {}, {}, {}
    chapters = []
    for row in esther_rows():
        esther.setdefault(row["novel_section"], []).append("esth." + row["cpdv"].replace(":", "."))
    for book in config.NOVEL_BOOKS:
        novel = load_novel(book, bible)
        fronts[book] = novel["front"]
        for chapter in novel["chapters"]:
            chapters.append(chapter)
            all_links += build_novel(chapter, bible, lock, esther)
            write(config.CONTENT, f"{chapter['id']}.json", chapter)
    for book in config.COMPANION_BOOKS:
        openings[book] = [{k: v for k, v in b.items() if k != "raw"} for b in read_opening(companion_opening(book))]
        for chapter in load_companion(book):
            found, q, p = build_companion(chapter, bible, lock)
            all_links += found; quotes |= q; problems += p
            chapters.append(chapter)
            write(config.CONTENT, f"{chapter['id']}.json", chapter)
    for order, (book, bible_chapters) in enumerate(bible.chapters.items(), 1):
        write(config.CONTENT, f"bible.{order:02d}.{book}.json", {
            "book": book, "name": bible.names[book], "order": order,
            "chapters": [bible_page(book, c, bible) for c in sorted(bible_chapters)]})
    write(config.CONTENT, "links.json", all_links)
    write(config.CONTENT, "novel_fronts.json", fronts)
    write(config.CONTENT, "companion_openings.json", openings)
    write(config.PRIVATE, "catechism_quotes.json", quotes)
    repeated = repeated_quotations(chapters, quotes)
    write(config.CONTENT, "repeated_quotations.json", repeated)
    problems += [f"{r['passage']}: repeats the words of CCC {r['ccc']}" for r in repeated]
    lock.save()
    print(f"{len(all_links)} links, {len(quotes)} Catechism quotations kept apart")
    for p in problems: print("CHECK:", p)
    return problems


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--accept", action="store_true", help="accept changed text and keep the IDs of the rest")
    main(a.parse_args().accept)
