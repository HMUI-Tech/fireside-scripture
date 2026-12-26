"""python tools/public_export.py FOLDER: copies only what may be public into FOLDER.

Works from a list of what is allowed. Anything new stays out until it is added here.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = ["pipeline", "tests", "hosting", "tools", "sources/cpdv", "requirements.txt",
           "data/verse_numbering.csv", "data/esther_numbering.csv",
           "site/src", "site/public", "site/package.json", "site/package-lock.json",
           "site/astro.config.mjs", "site/tsconfig.json", "site/site.config.json"]


def words(text):
    return re.findall(r"[a-z]+", re.sub(r"[’'‘]", "", text.lower()))


def quotation_shingles(size=8):
    quotes = json.loads((ROOT / "content-private/catechism_quotes.json").read_text("utf-8"))
    for q in quotes.values():
        w = words("".join(r["t"] for r in q["runs"]))
        for i in range(max(1, len(w) - size + 1)):
            if len(w) >= size: yield tuple(w[i:i + size])


def check(target):
    """Stops if any eight words in a row of a Catechism quotation are in the public copy."""
    private = set(quotation_shingles())
    if not private: raise SystemExit("No quotations to compare with: cannot check.")
    for path in target.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "node_modules" in path.parts or "cpdv" in path.parts: continue
        if path.name.startswith("bible."): continue
        w = words(path.read_text("utf-8", errors="ignore"))
        if any(tuple(w[i:i + 8]) in private for i in range(len(w) - 7)):
            raise SystemExit(f"Catechism wording found in {path}")


def main(target):
    for old in target.iterdir():
        if old.name != ".git": shutil.rmtree(old) if old.is_dir() else old.unlink()
    for name in ALLOWED:
        source, dest = ROOT / name, target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir(): shutil.copytree(source, dest, ignore=shutil.ignore_patterns("__pycache__"))
        else: shutil.copy2(source, dest)
    shutil.copytree(ROOT / "public", target, dirs_exist_ok=True)
    (target / "gitignore").rename(target / ".gitignore")
    (target / "data/known_issues.json").write_text("[]\n", "utf-8")
    subprocess.run([sys.executable, "-m", "pipeline.build"], cwd=target, check=True)
    shutil.rmtree(target / "content-private")
    listed = sorted(p for p in (target / "sources").rglob("*") if p.is_file())
    (target / "data/sources.sha256").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(target).as_posix()}\n" for p in listed), "utf-8")
    check(target)
    print("Public copy ready:", target)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
