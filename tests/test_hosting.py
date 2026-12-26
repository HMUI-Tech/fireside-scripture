"""Runs the password lock itself (in Node) against a pretend host."""
import base64
import hashlib
import json
import shutil
import subprocess

import pytest

from pipeline.config import ROOT

RUN = """
import { pathToFileURL } from 'node:url';
const worker = (await import(pathToFileURL(process.argv[1]))).default;
const env = { ASSETS: { fetch: async () => new Response('secret page') } };
const out = [];
for (const auth of JSON.parse(process.argv[2])) {
  const r = await worker.fetch(new Request('https://x.test/a', auth ? { headers: { Authorization: auth } } : {}), env);
  out.push([r.status, (await r.text()).includes('secret'), r.headers.get('X-Robots-Tag') ?? '']);
}
console.log(JSON.stringify(out));
"""


def ask(tmp_path, password_hash, *headers):
    file = tmp_path / "worker.mjs"
    file.write_text((ROOT / "hosting" / "worker.js").read_text("utf-8").replace("__PASSWORD_HASH__", password_hash), "utf-8")
    done = subprocess.run(["node", "--input-type=module", "-e", RUN, str(file), json.dumps(headers)], capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def basic(text):
    return "Basic " + base64.b64encode(text.encode()).decode()


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_password_lock(tmp_path):
    right = hashlib.sha256(b"lamp-olive-1234").hexdigest()
    answers = ask(tmp_path, right, None, basic("priest:wrong"), basic("priest:"), "Basic %%%", "Bearer x", basic("priest:lamp-olive-1234"))
    assert [a[:2] for a in answers] == [[401, False]] * 5 + [[200, True]]
    assert "noindex" in answers[-1][2]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_stays_closed_without_a_password(tmp_path):
    assert ask(tmp_path, "", basic("a:b"))[0][:2] == [503, False]
