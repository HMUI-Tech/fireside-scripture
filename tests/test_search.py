"""Runs the search code itself (in Node) on the text that the site publishes."""
import json
import shutil
import subprocess

import pytest

from pipeline import config
from pipeline.config import ROOT

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
RUN = """
import fs from 'node:fs';
const { prepare, findPhrase, findWords, findReference } = await import(process.argv[1]);
const rows = [];
for (const f of fs.readdirSync(process.argv[2]).filter((f) => f.startsWith('bible.')).sort()) {
  const b = JSON.parse(fs.readFileSync(`${process.argv[2]}/${f}`));
  for (const c of b.chapters) for (const v of c.verses) rows.push([v.id, `${b.book === 'ps' ? 'Psalm' : b.name} ${c.chapter}:${v.n}`, 'Bible', v.t]);
}
const entries = prepare(rows), refs = (l) => l.map((f) => f.row[1]);
console.log(JSON.stringify(JSON.parse(process.argv[3]).map((q) => ({ phrase: refs(findPhrase(entries, q)), words: refs(findWords(entries, q)),
  most: refs(findWords(entries, q, 1)).length, place: findReference(entries, q)?.[1] ?? null }))));
"""


def ask(*queries):
    done = subprocess.run(["node", "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", RUN,
                           (ROOT / "site/src/lib/find.ts").as_uri(), str(config.CONTENT), json.dumps(queries)],
                          capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def test_finds_a_whole_sentence_in_the_right_verse():
    a, b = ask("In the beginning, God created heaven and earth", "to whom would we go")
    assert a["phrase"] == ["Genesis 1:1"] and b["phrase"] == ["John 6:69"]


def test_apostrophes_and_capitals_do_not_matter():
    a, b, c = ask("the lord's house", "THE LORD’S HOUSE", 'the lord"s house')
    assert a["phrase"] == b["phrase"] == c["phrase"]


def test_words_in_any_order_and_other_endings():
    a, = ask("mercy truth God love")
    assert "Psalm 83:12" in a["words"]          # "For God loves mercy and truth."


def test_short_words_are_whole_words():
    a, b = ask("go mountain", "loving mercy")
    assert a["words"] and b["words"]
    assert "Exodus 3:1" not in a["words"]       # "the mountain of God", but no "go"


def test_goes_to_a_place():
    a, b, c = ask("John 3:16", "psalm 118", "love of God")
    assert a["place"] == "John 3:16" and b["place"] == "Psalm 118:1" and c["place"] is None


def test_strange_input_is_safe():
    for r in ask("(((", "[)-", "''", "xqzt"): assert r["phrase"] == [] and r["place"] is None
