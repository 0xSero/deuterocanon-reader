# The Books Your Tracker Leaves Out

Everything in it is **English**. A phone-first reader (PDF + web) of the nine
texts that a 66-book reading tracker has no slot for — the deuterocanonical books of the Catholic Old
Testament — starting with **Sirach**, the book behind
`catholic.org/bible/book.php?id=28`.

| # | Book | Sections |
|---|------|----------|
| 1 | Tobit | 14 |
| 2 | Judith | 16 |
| 3 | Esther, with the Additions (in `[brackets]`) | 10 |
| 4 | Wisdom of Solomon | 19 |
| 5 | Sirach / Ecclesiasticus | 51 |
| 6 | Baruch, with the Letter of Jeremiah | 6 |
| 7 | 1 Maccabees | 16 |
| 8 | 2 Maccabees | 15 |
| 9 | Daniel, with the Additions: the Song of the Three, Susanna, Bel and the Dragon | 3 |

## Read it

| | URL |
|---|---|
| Web edition (GitHub Pages) | https://0xsero.github.io/deuterocanon-reader/ |

## Files

- `deuterocanon-phone.pdf` — 877 pages, page size **106 × 188 mm**, 14 pt type.
- `deuterocanon-phone-large.pdf` — 1036 pages, page size **112 × 198 mm**,
  16.5 pt type, if 14 pt is still too small on your phone.

Both have one chapter per page start, a PDF outline (books → chapters), and a
contents page with live page numbers. A single page fills a phone screen with no
zooming.
- `index.html` — the same text as a self-contained web page (light/dark, phone
  first). No build step, no dependencies.
- `build.py` — USFM → HTML → PDF build (WeasyPrint).
- `src/*.usfm` — the source text, vendored so the build is reproducible offline.

## Text and rights

The site linked in the request serves the **New Jerusalem Bible**, which is under
copyright and cannot be redistributed. This edition therefore uses the
**[World English Bible, Catholic Edition](https://ebible.org/find/details.php?id=eng-web-c)**
— a modern-English translation in the **public domain**, with the full
deuterocanonical corpus. Verse numbers match the standard ones, so references
resolve correctly.

```
https://ebible.org/Scriptures/eng-web-c_usfm.zip
```

Footnotes from the WEB are kept at the end of each chapter as small notes, and
are marked in the text with a dagger (†).

Only the *labels* of the Esther and Daniel sections mention Greek: "the
additions" are the passages that survive only in the Greek (Septuagint) text and
not in the Hebrew. They are printed in English, like everything else here.

## Rebuilding

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt   # weasyprint==68.0
.venv/bin/python build.py
```

`build.py` writes `deuterocanon.html`, `index.html` and `deuterocanon-phone.pdf`;
`build.py large` adds `deuterocanon-phone-large.pdf`.

Note: WeasyPrint **68.0** is pinned on purpose. 70.0 has a line-breaking
regression that occasionally strands a single short word on its own line
(~25 occurrences over 680 pages); 66.0 and 68.0 are clean.

## Layout notes

- `@page { size: 106mm 188mm; margin: 11mm 9mm 12mm 9mm }` — a phone-shaped page.
- 14 pt Charter, `hyphens: auto`, justified, 1.46 line height.
- Running head is `BOOK CHAPTER`, fed by `string-set` from the chapter heading.
- Chapter numbers and headings are PDF bookmarks (level 2 under the book).
- Poetry keeps its `\q1/\q2/\q3` indentation; prose flows as paragraphs with
  inline verse numbers.

Public domain text, freely copyable. The typesetting is free to reuse as well.
