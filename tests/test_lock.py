"""The private site must be unreadable without the password, whatever the web host does."""
import os
import shutil
import subprocess

import pytest

from pipeline.config import ROOT

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
OPEN = """
import fs from 'node:fs'; import { gunzipSync } from 'node:zlib';
const [, dir, password] = process.argv, js = fs.readFileSync(`${dir}/door.js`, 'utf8');
const salt = Buffer.from(js.match(/SALT = '([^']+)'/)[1], 'base64'), iterations = Number(js.match(/Number\\('(\\d+)'\\)/)[1]);
const m = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, ['deriveKey']);
const key = await crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations }, m, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
const open = async (b) => gunzipSync(Buffer.from(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b.subarray(0, 12) }, key, b.subarray(12)))).toString();
const page = fs.readFileSync(`${dir}/a/index.html`, 'utf8').match(/id="sealed">([^<]+)</)[1];
console.log(await open(Buffer.from(page, 'base64')), await open(fs.readFileSync(`${dir}/search-data/x.json`)));
"""


def lock(folder, password):
    return subprocess.run(["node", str(ROOT / "tools/lock.mjs"), str(folder)], capture_output=True, text=True,
                          env={**os.environ, "SITE_PASSWORD": password})


def unlock(folder, password):
    return subprocess.run(["node", "--input-type=module", "-e", OPEN, str(folder), password], capture_output=True, text=True)


def test_only_the_password_opens_it(tmp_path):
    (tmp_path / "a").mkdir(); (tmp_path / "search-data").mkdir()
    (tmp_path / "a/index.html").write_text("<p>the hidden words</p>")
    (tmp_path / "search-data/x.json").write_text('["more hidden words"]')
    assert lock(tmp_path, "abcd-efgh-2345").returncode == 0
    for f in tmp_path.rglob("*"):
        if f.is_file(): assert b"hidden words" not in f.read_bytes() and b"abcd-efgh" not in f.read_bytes()
    good = unlock(tmp_path, "abcd-efgh-2345")
    assert "the hidden words" in good.stdout and "more hidden words" in good.stdout
    assert unlock(tmp_path, "abcd-efgh-2346").returncode != 0


def test_refuses_a_short_password(tmp_path):
    assert lock(tmp_path, "short").returncode != 0
