"""Paths and the choice of chapters. Override with environment variables."""
import os
from pathlib import Path

ROOT = Path(os.environ.get("BIBLE_STUDY_ROOT", Path(__file__).resolve().parent.parent))
SOURCES = ROOT / "sources"
CONTENT = ROOT / "content"            # may be published once review is done
PRIVATE = ROOT / "content-private"    # Catechism quotations: never in the public repo
LOCK = ROOT / "data" / "ids.lock.json"

# The books that the website is built from.
# Books whose text is not here yet are left out, so the code and the Bible also work alone.
NOVEL_BOOKS = [n for n in range(1, 7) if (SOURCES / "novels" / f"book{n}.docx").exists()]
COMPANION_BOOKS = [n for n in range(1, 5) if (SOURCES / "companion" / f"book{n}.md").exists()
                   or (SOURCES / "companion" / f"book{n}").is_dir()]
HAS_TEXTS = bool(NOVEL_BOOKS and COMPANION_BOOKS)
