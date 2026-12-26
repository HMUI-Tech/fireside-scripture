"""Splits a line of text into runs: {t: text, b?: bold, i?: italic, ccc?: [numbers]}."""
import re

from .refs import parse_numbers

_TOKEN = re.compile(r"\\(.)|(\*\*)|(\*)|([^\\*]+)", re.S)
_CCC = re.compile(
    r"\((?:explains CCC |CCC |=)[\d,\s–-]+(?:and [\d,\s–-]+)*\)"   # companion
    r"|\(\d{1,4}(?:(?:, | and |–|-)\d{1,4})*\)")                   # Thread notes


def markdown_runs(text):
    runs, bold, italic = [], False, False
    for escaped, b, i, plain in _TOKEN.findall(text):
        if b: bold = not bold
        elif i: italic = not italic
        else: runs.append(make_run(escaped or plain, bold, italic))
    if bold or italic:
        raise ValueError(f"Unclosed emphasis in: {text[:80]!r}")
    return mark_ccc(merge(runs))


def make_run(text, bold=False, italic=False):
    return {"t": text, **({"b": True} if bold else {}), **({"i": True} if italic else {})}


def merge(runs):
    out = []
    for r in runs:
        if out and {k: v for k, v in out[-1].items() if k != "t"} == {k: v for k, v in r.items() if k != "t"}:
            out[-1] = {**out[-1], "t": out[-1]["t"] + r["t"]}
        elif r["t"]:
            out.append(r)
    return out


def mark_ccc(runs):
    out = []
    for r in runs:
        pos = 0
        for m in _CCC.finditer(r["t"]):
            if m.start() > pos: out.append({**r, "t": r["t"][pos:m.start()]})
            out.append({**r, "t": m[0], "ccc": parse_numbers(m[0])})
            pos = m.end()
        if pos < len(r["t"]): out.append({**r, "t": r["t"][pos:]})
    return out


def plain(runs):
    return "".join(r["t"] for r in runs)
