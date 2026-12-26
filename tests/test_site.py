"""Builds the site twice (private and public-style) and checks the pages people would see."""
import html
import json
import os
import re
import shutil
import subprocess

import pytest

from pipeline import config
from pipeline.inline import plain

needs_texts = pytest.mark.skipif(not config.HAS_TEXTS, reason="the novels and companion are not in this copy")

SITE = config.ROOT / "site"
if not (SITE / "node_modules").exists() or not shutil.which("npx"):
    pytest.skip("run npm ci in site/ first", allow_module_level=True)


def build(out, **env):
    done = subprocess.run(["npx", "astro", "build", "--outDir", str(out)], cwd=SITE, capture_output=True, text=True,
                          env={**os.environ, "ASTRO_TELEMETRY_DISABLED": "1", "SHOW_CATECHISM_QUOTES": "", "PUBLIC_SITE": "", **env})
    return done, {"/" + p.relative_to(out).as_posix().removesuffix("index.html"): p.read_text("utf-8") for p in out.rglob("*.html")}


@pytest.fixture(scope="module")
def private(tmp_path_factory):
    done, pages = build(tmp_path_factory.mktemp("private"), SHOW_CATECHISM_QUOTES="1")
    assert done.returncode == 0, done.stderr
    return pages


@pytest.fixture(scope="module")
def without_quotes(tmp_path_factory):
    done, pages = build(tmp_path_factory.mktemp("default"))
    assert done.returncode == 0, done.stderr
    return pages


def squash(text):
    return re.sub(r"\s+", "", text)


def visible(page):
    return squash(html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S))))


def has(text, part):
    """A plain yes or no. pytest would otherwise try to print 20 MB of text when a check fails."""
    return squash(part) in text


def pages_under(pages, prefix):
    return "".join(visible(page) for url, page in sorted(pages.items()) if url.startswith(prefix))


@needs_texts
def test_every_passage_is_on_the_site(private):
    for path in config.CONTENT.glob("n*.c*.json"):
        chapter = json.loads(path.read_text("utf-8"))
        text = pages_under(private, f"/novels/{chapter['book']}/{chapter['number']}/")
        for s in chapter["sections"]:
            assert has(text, s["heading"]), s["id"]
            for b in s["blocks"]: assert has(text, plain(b["runs"])), b["id"]
    for path in config.CONTENT.glob("c*.ch*.json"):
        chapter = json.loads(path.read_text("utf-8"))
        text = pages_under(private, f"/companion/{chapter['book']}/{chapter['number']}/")
        for b in chapter["blocks"]: assert has(text, b.get("text") or plain(b.get("runs", []))), b["id"]


def test_every_verse_is_on_the_site(private):
    for path in config.CONTENT.glob("bible.*.json"):
        book = json.loads(path.read_text("utf-8"))
        text = pages_under(private, f"/bible/{book['book']}/")
        for c in book["chapters"]:
            for v in c["verses"]: assert has(text, re.sub(r"</?I>", "", v["t"])), v["id"]


def test_no_broken_links(private):
    ids = {url: set(re.findall(r'\sid="([^"]+)"', page)) for url, page in private.items()}
    assert len(ids) > (400 if config.HAS_TEXTS else 100)
    for url, page in private.items():
        assert len(re.findall(r'\sid="([^"]+)"', page)) == len(ids[url]), f"repeated id on {url}"
        for link in re.findall(r'<a [^>]*href="([^"]+)"', page):
            if link.startswith(("https://", "mailto:")): continue
            path, _, target = link.partition("#")
            assert (path or url) in private, (url, link)
            assert not target or target in ids[path or url], (url, link)


@needs_texts
def test_quotations_are_hidden_unless_switched_on(private, without_quotes):
    quotes = json.loads((config.PRIVATE / "catechism_quotes.json").read_text("utf-8"))
    repeated = {r["ccc"] for r in json.loads((config.CONTENT / "repeated_quotations.json").read_text("utf-8"))}
    shown, hidden = pages_under(private, "/companion/"), pages_under(without_quotes, "/")
    for q in quotes.values():
        words = squash(plain(q["runs"]))
        assert has(shown, words), q["source"]
        assert len(words) < 30 or q["ccc"] in repeated or not has(hidden, words), q["source"]


def test_impressum_is_complete(private):
    text = visible(private["/impressum/"])
    operator = json.loads((SITE / "site.config.json").read_text("utf-8"))["operator"]
    assert all(value and squash(value) in text for value in operator.values())
    assert "tobeadded" not in text


def test_public_build_refuses_until_ready(tmp_path):
    done, _ = build(tmp_path / "a", PUBLIC_SITE="1", SHOW_CATECHISM_QUOTES="1")
    assert done.returncode != 0 and "written permission" in done.stderr + done.stdout
    if not config.HAS_TEXTS: return
    done, _ = build(tmp_path / "b", PUBLIC_SITE="1")
    said = done.stderr + done.stdout
    assert done.returncode != 0 and ("Impressum" in said or "repeat Catechism sentences" in said)


def test_nothing_loads_from_other_companies(private):
    for url, page in private.items():
        assert not re.search(r'<(?:script|link|img|iframe)[^>]+(?:src|href)="(?:https?:)?//', page), url
        assert "Not approved by the Church" in page
