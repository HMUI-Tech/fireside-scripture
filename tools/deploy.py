"""python tools/deploy.py: builds the private site, locks every page and makes the zip to upload.

Set SITE_PASSWORD to choose the password. Otherwise a new one is made and printed.
"""
import json
import os
import secrets
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE, OUT = ROOT / "site", ROOT / "out"
MAX_FILES = 1000            # Cloudflare's limit for drag and drop
MAX_BYTES = 25 * 1024 * 1024
LETTERS = "abcdefghjkmnpqrstuvwxyz23456789"        # nothing that looks like something else


def new_password():
    return "-".join("".join(secrets.choice(LETTERS) for _ in range(4)) for _ in range(4))


def build(dist, password):
    shutil.rmtree(dist, ignore_errors=True)
    env = {**os.environ, "ASTRO_TELEMETRY_DISABLED": "1", "SHOW_CATECHISM_QUOTES": "1", "SITE_PASSWORD": password}
    subprocess.run(["npx", "astro", "build", "--outDir", str(dist), "--silent"], cwd=SITE, check=True, env=env)
    subprocess.run(["node", str(ROOT / "tools" / "lock.mjs"), str(dist)], check=True, env=env)


def check(dist):
    """Refuses to make a zip in which any text can be read without the password."""
    files = [f for f in dist.rglob("*") if f.is_file()]
    if len(files) > MAX_FILES or max(f.stat().st_size for f in files) > MAX_BYTES:
        raise SystemExit(f"{len(files)} files: too many or too large for drag and drop.")
    for f in files:
        data = f.read_bytes()
        if f.suffix == ".html" and b'id="sealed"' not in data: raise SystemExit(f"Not locked: {f}")
        if f.suffix not in (".html", ".css", ".js", ".svg", ".woff2", ".woff", ".json"): raise SystemExit(f"Unexpected file: {f}")
        if f.suffix == ".json":
            try: json.loads(data)
            except ValueError: continue
            raise SystemExit(f"Not locked: {f}")
        if f.suffix == ".html" and any(w in data for w in (b"Elder", b"Genesis", b"Catechism")): raise SystemExit(f"Readable text in {f}")
    return len(files)


def main():
    password = os.environ.get("SITE_PASSWORD", "").strip() or new_password()
    dist = OUT / "site"
    build(dist, password)
    n = check(dist)
    archive = shutil.make_archive(str(OUT / "bible-study-cloudflare"), "zip", dist)
    print(f"{archive}\n{n} files, {Path(archive).stat().st_size / 1e6:.1f} MB\nPassword: {password}")


if __name__ == "__main__":
    main()
