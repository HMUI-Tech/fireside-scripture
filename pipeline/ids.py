"""Keeps passage IDs stable. A passage keeps its ID even if others are added or removed.

data/ids.lock.json remembers which text belongs to which ID. If the text has
changed, nothing is written until someone looks at the change and accepts it.
"""
import difflib
import hashlib
import json


class TextChanged(RuntimeError):
    pass


def fingerprint(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


class IdLock:
    def __init__(self, path, accept=False):
        self.path, self.accept = path, accept
        self.data = json.loads(path.read_text("utf-8")) if path.exists() else {}

    def assign(self, parent, letter, texts):
        """Return one ID per text, e.g. parent 'c1.ch08', letter 'b' -> 'c1.ch08.b010'."""
        new = [fingerprint(t) for t in texts]
        entry = self.data.get(parent)
        if entry is None:
            entry = {"next": 1, "items": []}
        old = [h for _, h in entry["items"]]
        if old and old != new and not self.accept:
            raise TextChanged(f"The text of {parent} has changed. Compare it with the last version, "
                              "then run the build again with --accept.")
        ids = [None] * len(new)
        for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
            # Same text, or a one-for-one edit, keeps its ID. Added text gets a fresh one.
            if tag == "equal" or (tag == "replace" and a2 - a1 == b2 - b1):
                ids[b1:b2] = [i for i, _ in entry["items"][a1:a2]]
        for n, existing in enumerate(ids):
            if existing is None:
                ids[n] = f"{parent}.{letter}{entry['next']:03d}"
                entry["next"] += 1
        self.data[parent] = {"next": entry["next"], "items": [list(p) for p in zip(ids, new)]}
        return ids

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=0) + "\n", "utf-8")
