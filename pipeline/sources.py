"""Finds and loads the source files."""
from .companion import read_chapter, split_book
from .config import SOURCES
from .novel import read_novel


def load_novel(book, bible):
    return read_novel(SOURCES / "novels" / f"book{book}.docx", book, bible)


def companion_slices(book):
    """[(chapter number, text)] for one companion book, in either file layout."""
    folder = SOURCES / "companion"
    single = folder / f"book{book}.md"
    if single.exists():
        return [(n, t) for n, t in split_book(single.read_bytes().decode("utf-8")) if n is not None]
    return [(int(p.stem), p.read_bytes().decode("utf-8"))
            for p in sorted((folder / f"book{book}").glob("[0-9][0-9].md")) if p.stem not in ("00", "99")]


def companion_opening(book):
    folder = SOURCES / "companion"
    single = folder / f"book{book}.md"
    if single.exists():
        return split_book(single.read_bytes().decode("utf-8"))[0][1]
    return (folder / f"book{book}" / "00-opening.md").read_bytes().decode("utf-8")


def load_companion(book):
    return [read_chapter(text, book, number) for number, text in companion_slices(book)]
