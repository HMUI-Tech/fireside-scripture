# Fireside Scripture

A free website for reading the Catholic Bible, a plain-English novel of it, and a companion to the Catechism side by side.

> **Draft.** This project has no Church approval and does not claim any.

## What is here now
- The website and the Python tools that build it.
- The full Bible text: the Catholic Public Domain Version (CPDV), which is in the public domain.
- The numbering tables that explain why verse numbers differ between Bibles.

The six novels and the four companion books are **not here yet**. They are being reviewed first.
Quotations from the Catechism of the Catholic Church are under copyright and are never stored in this repository.

## Run it
You need Python 3.11+ and Node 22.12+.

    pip install -r requirements.txt
    (cd site && npm ci)
    python -m pipeline.build
    python -m pytest
    cd site && npm run dev

## Folders
| Folder | What it does |
|---|---|
| `sources/cpdv/` | The Bible text, never edited |
| `pipeline/` | Python: gives every passage an ID and builds links from references in the text |
| `content/` | The result, as JSON |
| `site/` | The website, built with Astro |
| `tests/` | Checks for lost text, numbering, links and the finished pages |
| `hosting/`, `tools/` | Private preview hosting and helper scripts |

## Take part
Everyone may read, copy, fork, open issues and suggest changes. Only the maintainer can accept a change into this project.
Please read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## Licences
- **Code:** MIT, see [LICENSE](LICENSE).
- **Bible text:** public domain, see `sources/cpdv/LICENSE`.
- **The author's own texts, when they are added:** see [LICENSE-TEXTS.md](LICENSE-TEXTS.md).
