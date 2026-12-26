"""python tools/deploy.py: builds the private site and makes the zip for Cloudflare Pages.

Set SITE_PASSWORD to choose the password. Otherwise a new one is made and printed.
"""
import hashlib
import os
import secrets
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE, OUT = ROOT / "site", ROOT / "out"
MAX_FILES = 1000            # Cloudflare's limit for drag and drop
MAX_BYTES = 25 * 1024 * 1024
WORDS = ("river lamp olive bread stone vine salt well dove cedar grain shepherd harvest valley lantern garden "
         "morning desert anchor basket candle mountain feather harbour meadow orchard pillar ribbon silver thunder willow").split()


def new_password():
    return "-".join(secrets.choice(WORDS) for _ in range(4)) + f"-{secrets.randbelow(9000) + 1000}"


def run(*command, **env):
    subprocess.run(command, cwd=SITE, check=True, env={**os.environ, "ASTRO_TELEMETRY_DISABLED": "1", **env})


def build(dist):
    shutil.rmtree(dist, ignore_errors=True)
    run("npx", "astro", "build", "--outDir", str(dist), "--silent", SHOW_CATECHISM_QUOTES="1")
    run("npx", "pagefind", "--site", str(dist), "--silent")
    for extra in ("pagefind-ui.*", "pagefind-modular-ui.*", "pagefind-component-ui.*", "pagefind-highlight.js"):
        for f in (dist / "pagefind").glob(extra): f.unlink()      # ready-made widgets we do not use


def lock(dist, password):
    if len(password) < 12:
        raise SystemExit("Please use a password of at least 12 characters.")
    worker = (ROOT / "hosting" / "worker.js").read_text("utf-8")
    (dist / "_worker.js").write_text(worker.replace("__PASSWORD_HASH__", hashlib.sha256(password.encode()).hexdigest()), "utf-8")


def check(dist):
    files = [f for f in dist.rglob("*") if f.is_file()]
    if len(files) > MAX_FILES or max(f.stat().st_size for f in files) > MAX_BYTES:
        raise SystemExit(f"{len(files)} files: too many or too large for drag and drop. Use wrangler (see README).")
    return len(files)


def main():
    password = os.environ.get("SITE_PASSWORD", "").strip() or new_password()
    dist = OUT / "site"
    build(dist)
    lock(dist, password)
    n = check(dist)
    archive = shutil.make_archive(str(OUT / "bible-study-cloudflare"), "zip", dist)
    print(f"{archive}\n{n} files, {Path(archive).stat().st_size / 1e6:.1f} MB\nPassword: {password}")


if __name__ == "__main__":
    main()
