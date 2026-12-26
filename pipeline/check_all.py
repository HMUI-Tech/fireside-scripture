"""python -m pipeline.check_all: tries every chapter of every book and lists what needs a person."""
from collections import Counter

from . import config, links
from .bible import Bible
from .sources import companion_slices, load_novel
from .companion import read_chapter


def check_companion(bible):
    kinds, notes = Counter(), []
    for book in config.COMPANION_BOOKS:
        for number, text in companion_slices(book):
            chapter = read_chapter(text, book, number)
            if "".join(b["raw"] for b in chapter["blocks"]) != text:
                raise AssertionError(f"{chapter['id']}: text was lost or changed")
            for i, block in enumerate(chapter["blocks"]):
                block["id"] = f"{chapter['id']} item {i}"
                kinds[block["kind"]] += 1
                found, left = [True], []
                if block["kind"] == "bible_quote":
                    found, left = links.quote_links(block, bible)
                elif block["part"] == "where" and block["kind"] == "item":
                    found, left = links.where_links(block, bible)
                label = block.get("source") or "".join(r["t"] for r in block.get("runs", []))
                if left: notes.append(f"{block['id']}: could not read {left} in: {label[:110]}")
                if not found: notes.append(f"{block['id']}: no such verse in the CPDV: {label[:110]}")
                if "review" in block: notes.append(f"{block['id']}: {block['review']} {label[:70]}")
    return kinds, notes


if __name__ == "__main__":
    bible = Bible()
    for book in config.NOVEL_BOOKS:
        chapters = load_novel(book, bible)["chapters"]
        print(f"Novel {book}: {len(chapters)} chapters, {sum(len(c['sections']) for c in chapters)} sections")
    kinds, notes = check_companion(bible)
    print(dict(kinds))
    print(*notes, sep="\n")
