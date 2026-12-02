#!/usr/bin/env python3
"""
Build a phone-optimised reader (PDF + HTML) of the deuterocanonical books
-- i.e. the books missing from a 66-book reading tracker.

Text: World English Bible, Catholic Edition (public domain).
Source: https://ebible.org/Scriptures/eng-web-c_usfm.zip

Usage:  python build.py            # writes deuterocanon.html, index.html, deuterocanon.pdf
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"

# --------------------------------------------------------------------------
# books in reading order, with the USFM file and anything special about them
# --------------------------------------------------------------------------
BOOKS = [
    dict(code="TOB", file="41-TOB", slug="tobit",
         runhead="Tobit",
         blurb="A short story of a righteous man, his son, and the angel Raphael."),
    dict(code="JDT", file="42-JDT", slug="judith",
         runhead="Judith",
         blurb="A widow delivers her people by courage and cunning."),
    dict(code="ESG", file="43-ESG", slug="esther",
         title="Esther, with the Additions",
         runhead="Esther",
         subtitle="English text of the Greek version, which carries the five "
                  "deuterocanonical additions",
         blurb="The additions your tracker's Esther is missing are printed inside "
               "[square brackets]; the rest of the story is included so they read "
               "in context."),
    dict(code="WIS", file="45-WIS", slug="wisdom",
         runhead="Wisdom",
         blurb="The Wisdom of Solomon: immortality, the fate of the righteous, "
               "and a meditation on wisdom's origin."),
    dict(code="SIR", file="46-SIR", slug="sirach",
         runhead="Sirach",
         blurb="The Wisdom of Jesus son of Sirach, also called Ecclesiasticus "
               "-- the book at catholic.org/bible book 28."),
    dict(code="BAR", file="47-BAR", slug="baruch",
         runhead="Baruch",
         blurb="Baruch, with the Letter of Jeremiah as the sixth chapter."),
    dict(code="1MA", file="52-1MA", slug="1-maccabees",
         runhead="1 Maccabees",
         blurb="The Maccabean revolt, from Mattathias to Simon."),
    dict(code="2MA", file="53-2MA", slug="2-maccabees",
         runhead="2 Maccabees",
         blurb="The same struggle told as a moral history, with the martyrs of "
               "2 Maccabees 7 at its centre."),
    dict(code="DAG", file="66-DAG", slug="daniel",
         title="Daniel, with the Additions",
         runhead="Daniel",
         subtitle="The deuterocanonical additions to Daniel, in English",
         blurb="The portions of Daniel that the Hebrew text (and so your "
               "tracker) does not contain.",
         # only these portions: the Song of the Three, Susanna, Bel and the Dragon
         portions=[
             dict(label="The Song of the Three Holy Children",
                  chapter=3, first=24, last=90,
                  note="Found in the Greek between Daniel 3:23 and 3:24."),
             dict(label="Susanna", chapter=13),
             dict(label="Bel and the Dragon", chapter=14),
         ]),
]

MARK = re.compile(r"\\([a-z0-9]+)(\*)?")
WS = re.compile(r"[ \t\r\n]+")

# inline character markers -> html
INLINE_PAIRS = {
    "bk": ("<i>", "</i>"),
    "add": ("<i>", "</i>"),
    "it": ("<i>", "</i>"),
    "bd": ("<b>", "</b>"),
    "bdit": ("<b><i>", "</i></b>"),
    "em": ("<i>", "</i>"),
    "nd": ('<span class="divine">', "</span>"),
    "sc": ('<span class="divine">', "</span>"),
    "qs": ("", ""),
    "qt": ("", ""),
    "wj": ('<span class="jesus">', "</span>"),
}
DROP_INLINE = {"fig", "cat", "ef", "ex", "fv", "fm", "va", "vp", "pn", "pro"}


def tokenize(text):
    out = []
    pos = 0
    for m in MARK.finditer(text):
        if m.start() > pos:
            out.append(("t", text[pos:m.start()]))
        out.append(("m", m.group(1), bool(m.group(2))))
        pos = m.end()
    if pos < len(text):
        out.append(("t", text[pos:]))
    return out


def take_text(tokens, i):
    """return (text_of_next_text_token_or_'', next_index)"""
    if i < len(tokens) and tokens[i][0] == "t":
        return tokens[i][1], i + 1
    return "", i


def clean(s):
    return WS.sub(" ", s).strip()


def render_text(s):
    """escape + turn USFM character markers into html"""
    s = html.escape(s, quote=False)
    s = s.replace("\\+", "\\")        # USFM 3 escapes a nested marker as \+mk

    # drop paired markers that carry editor data, contents and all
    for name in ("fig", "cat", "ex", "fv", "ef", "pro"):
        s = re.sub(r"\\%s(?!\w).*?\\%s\*" % (name, name), "", s, flags=re.S)
        s = re.sub(r"\\%s\*" % name, "", s)

    # character markers that survive as styling
    for name, (open_, close) in INLINE_PAIRS.items():
        s = re.sub(r"\\%s(?!\w)\s+(.*?)(?=\\%s\*)" % (name, name),
                   lambda m: open_ + m.group(1).strip() + close, s, flags=re.S)
        s = re.sub(r"\\%s\*" % name, "", s)

    # \w word|lemma\w*
    s = re.sub(r"\\w(?!\w)\s+([^|\\]*)(\|[^\\]*)?\\w\*", r"\1", s)
    # any marker still standing
    s = re.sub(r"\\[a-z0-9]+\\*?", "", s)
    return WS.sub(" ", s).strip()


def parse_footnote(tokens, i):
    """i points just after the \\f marker; collect text, return (note, next_i)"""
    parts = {"main": [], "alt": [], "ref": [], "label": []}
    key = "main"
    while i < len(tokens):
        tok = tokens[i]
        if tok[0] == "t":
            parts[key].append(tok[1])
            i += 1
            continue
        name, star = tok[1], tok[2]
        if name == "f" and star:
            i += 1
            break
        if name in ("fl", "fk", "fq"):
            key = "label"
        elif name == "fr":
            key = "ref"
        elif name == "fqa":
            key = "alt"
        else:
            key = "main"
        i += 1
    ref = clean("".join(parts["ref"]))
    body = render_text("".join(parts["main"]))
    alt = render_text("".join(parts["alt"]))
    label = render_text("".join(parts["label"]))
    bits = []
    if label:
        bits.append(label + ":")
    bits.append(body)
    if alt:
        bits.append("<i>Or</i> " + alt)
    note = " ".join(b for b in bits if b).strip()
    return (ref, note, label), i


def parse_book(path):
    text = path.read_text(encoding="utf-8")
    tokens = tokenize(text)
    meta = dict(name="", subtitles=[], intro=[], toc="")
    chapters = []          # list of dict(num=str, units=[], notes=[], heading=None)
    chap = None
    units = []
    notes = list(chap["notes"]) if chap else []
    notes = []

    # current unit being filled
    sink = None            # list of html fragments
    kind = None            # 'p' | 'q'
    ind = 1
    verse = None
    para_break = True
    sink_brk = True

    def flush():
        nonlocal sink, kind, verse, ind, sink_brk
        if sink is not None and kind:
            body = render_text(clean("".join(sink))) if any(t.strip() for t in sink) else ""
            if body:
                body = body.replace("[[FN]]", '<sup class="fnref">\u2020</sup>')
                units.append(dict(t=kind, ind=ind, v=verse, html=body, brk=sink_brk))
            sink, kind, verse = None, None, None

    i = 0
    n = len(tokens)
    cap = None             # capture state for \f or \x
    while i < n:
        tok = tokens[i]
        if tok[0] == "t":
            if sink is not None:
                sink.append(tok[1])
            elif kind and tok[1].strip():
                # a line that carries no verse marker of its own: poetry
                # continuation (\q2 and friends) or an unnumbered prose line
                sink = [tok[1]]
                if kind == "p":
                    sink_brk = para_break
                    para_break = False
            i += 1
            continue
        name, star = tok[1], tok[2]
        i += 1
        if star:                        # stray end marker
            continue
        if name == "f":
            note, i = parse_footnote(tokens, i)
            notes.append(note)
            if sink is not None and note[1]:
                sink.append(" [[FN]] ")
            continue
        if name == "x":
            depth = 1
            while i < n:
                t = tokens[i]
                if t[0] == "m" and t[1] == "x" and t[2]:
                    i += 1
                    break
                i += 1
            continue
        if name in ("id", "ide", "h", "toc1", "toc2", "toc3", "mt1", "mt2", "mt3",
                    "is1", "is2", "imt1", "ip", "ipi", "ib", "rem", "ide", "usfm"):
            val, i = take_text(tokens, i)
            val = clean(val)
            if name == "h" and val:
                meta["name"] = val
            elif name == "toc2" and val:
                meta["toc"] = val
            elif name in ("mt2", "mt3") and val:
                meta["subtitles"].append(val)
            elif name in ("ip", "ipi", "imt1", "is1") and val:
                meta["intro"].append(val)
            continue
        if name == "c":
            flush()
            val, i = take_text(tokens, i)
            num = clean(val).split()[0] if clean(val) else ""
            chap = dict(num=num, units=[], notes=[])
            # heading lines from previous chapter end
            chapters.append(chap)
            units = chap["units"]
            notes = chap["notes"]
            continue
        if name in ("p", "m", "pc", "pi1", "pi2", "pi3", "mi", "nb", "cls", "lit"):
            flush()
            kind = "p"
            para_break = True
            continue
        if name in ("q1", "q2", "q3", "q4", "qr", "qc", "qm1", "qm2", "qm3", "li1", "li2"):
            flush()
            kind = "q"
            ind = {"q1": 1, "q2": 2, "q3": 3, "q4": 4, "qr": 1, "qc": 1}.get(name, 1)
            if name.startswith("qm"):
                ind = int(name[-1]) if name[-1].isdigit() else 1
            if name.startswith("li"):
                ind = int(name[-1]) if name[-1].isdigit() else 1
            continue
        if name == "b":
            flush()
            units.append(dict(t="gap"))
            continue
        if name in ("s1", "s2", "s3", "s4", "ms1", "d"):
            flush()
            val, i = take_text(tokens, i)
            val = render_text(clean(val))
            if val:
                units.append(dict(t="h", html=val, level=name))
            continue
        if name == "v":
            raw, i = take_text(tokens, i)
            raw = raw.lstrip()
            m = re.match(r"([0-9]+[a-z]?|[0-9]+-[0-9]+)\s*", raw)
            num = m.group(1) if m else ""
            rest = raw[m.end():] if m else raw
            if kind == "q":
                verse = num          # verse number for the poetry line just opened
                if sink is not None:
                    sink.append(rest)
                else:
                    sink = [rest]
            else:
                flush()
                kind = "p"
                verse = num
                sink = [rest]
                sink_brk = para_break
                para_break = False
            continue
        # anything else: ignore marker, keep flowing text
    flush()
    return meta, chapters


# --------------------------------------------------------------------------
# render
# --------------------------------------------------------------------------
def render_chapter_units(units):
    out = []
    i = 0
    while i < len(units):
        u = units[i]
        if u["t"] == "h":
            out.append('<h3 class="sub">%s</h3>' % u["html"])
            i += 1
            continue
        if u["t"] == "gap":
            out.append('<div class="gap"></div>')
            i += 1
            continue
        if u["t"] == "q":
            out.append('<div class="po">')
            while i < len(units) and units[i]["t"] in ("q", "gap"):
                line = units[i]
                if line["t"] == "gap":
                    out.append('<div class="gap"></div>')
                    i += 1
                    continue
                vn = ('<span class="vn">%s</span>' % line["v"]) if line["v"] else ""
                out.append('<div class="ln q%d">%s%s</div>' % (line["ind"], vn, line["html"]))
                i += 1
            out.append("</div>")
            continue
        # prose: accumulate into a paragraph until a 'brk' unit or other type
        out.append('<p class="pr">')
        first = True
        while i < len(units) and units[i]["t"] == "p":
            if units[i]["brk"] and not first:
                break
            vn = '<span class="vn">%s</span>' % units[i]["v"] if units[i]["v"] else ""
            out.append("%s%s " % (vn, units[i]["html"]))
            first = False
            i += 1
        out.append("</p>")
    return "".join(out)


def build_html():
    body = []
    toc = []
    for bi, b in enumerate(BOOKS, 1):
        meta, chapters = parse_book(SRC / (b["file"] + "eng-web-c.usfm"))
        if not any(c["units"] for c in chapters):
            raise SystemExit("empty book: %s" % b["code"])
        title = b.get("title") or meta["name"] or b["runhead"]
        slug = b["slug"]

        # collect the chapters/portions we actually print
        printed = []
        if b.get("portions"):
            for p in b["portions"]:
                src = next((c for c in chapters if c["num"] == str(p["chapter"])), None)
                if src is None:
                    raise SystemExit("missing chapter for %s" % p["label"])
                units = []
                for u in src["units"]:
                    if "v" in u and u["v"] and p.get("first"):
                        try:
                            vno = int(re.match(r"\d+", u["v"]).group(0))
                        except Exception:
                            vno = 0
                        if not (p["first"] <= vno <= p["last"]):
                            continue
                    units.append(dict(u))
                # a running section heading that just repeats the portion label
                def norm(s):
                    return re.sub(r"[^a-z ]", "", s.lower()).strip()
                while units and units[0]["t"] == "h" and \
                        norm(re.sub(r"<[^>]+>", "", units[0]["html"])) == norm(p["label"]):
                    units.pop(0)
                # keep verse numbers as they are in Daniel (3:24-90, 13, 14)
                ch = dict(num="", units=units, notes=src["notes"],
                          label=p["label"], ref="%s %s" % (title, p["chapter"]),
                          note=p.get("note", ""))
                printed.append(ch)
        else:
            for c in chapters:
                c["label"] = "Chapter " + c["num"]
                c["ref"] = "%s %s" % (title, c["num"])
                c["note"] = ""
                printed.append(c)

        toc.append((len(printed), slug, title, b, meta))
        body.append('<section class="book" id="%s">' % slug)
        body.append('<div class="bookpage">')
        body.append('<div class="bookkicker">Book %d of %d</div>' % (bi, len(BOOKS)))
        body.append('<h1 class="booktitle">%s</h1>' % html.escape(title))
        for s in ([b["subtitle"]] if b.get("subtitle") else meta["subtitles"]):
            body.append('<p class="booksub">%s</p>' % html.escape(s))
        if b.get("blurb"):
            body.append('<p class="bookblurb">%s</p>' % html.escape(b["blurb"]))
        if meta["intro"]:
            for para in meta["intro"]:
                body.append('<p class="bookintro">%s</p>' % html.escape(para))
        body.append('<p class="bookmeta">%d section%s &middot; World English Bible, '
                    'Catholic Edition (public domain)</p>'
                    % (len(printed), "" if len(printed) == 1 else "s"))
        body.append("</div>")

        for c in printed:
            anchor = "%s-%s" % (slug, re.sub(r"[^0-9a-z]+", "-", (c["label"] or "x").lower()).strip("-"))
            body.append('<section class="chapter" id="%s">' % anchor)
            head = c["label"]
            if head.startswith("Chapter "):
                head = head.replace("Chapter ", "")
                body.append('<h2 class="chapnum" data-book="%s">%s</h2>'
                            % (html.escape(title), html.escape(head)))
            else:
                body.append('<h2 class="chapnum named" data-book="%s">%s</h2>'
                            % (html.escape(title), html.escape(head)))
            if c.get("note"):
                body.append('<p class="chapnote">%s</p>' % html.escape(c["note"]))
            body.append(render_chapter_units(c["units"]))
            if c["notes"]:
                body.append('<div class="notes"><div class="noteshead">Notes</div><ul>')
                for ref, note, label in c["notes"]:
                    body.append('<li><span class="nref">%s</span> %s</li>'
                                % (html.escape(ref), note))
                body.append("</ul></div>")
            body.append("</section>")
        body.append("</section>")
    return "\n".join(body), toc


COVER = """
<section class="cover">
  <div class="coverinner">
    <div class="coverrule"></div>
    <h1 class="covertitle">The Books<br>Your Tracker<br>Leaves Out</h1>
    <p class="coversub">The deuterocanonical books of the Catholic Old
    Testament, in modern English</p>
    <div class="coverrule"></div>
    <ol class="coverlist">
      <li>Tobit</li><li>Judith</li><li>Esther, with the Additions</li>
      <li>Wisdom</li><li>Sirach</li><li>Baruch</li>
      <li>1 Maccabees</li><li>2 Maccabees</li>
      <li>Daniel, with the Additions</li>
    </ol>
    <p class="coverfoot">World English Bible, Catholic Edition<br>English &middot; public domain</p>
  </div>
</section>
"""

FRONT = """
<section class="front">
  <h1 class="fronttitle">Why this book</h1>
  <p>Your reading tracker counts 66 books. The Catholic Old Testament has 46, not
  39, so nine texts sit outside the tracker entirely &mdash; and they are the ones
  this volume collects. <b>All of it is in English.</b></p>
  <ul class="plainlist">
    <li><b>Tobit</b>, <b>Judith</b>, <b>Wisdom</b>, <b>Sirach</b> (Ecclesiasticus),
        <b>Baruch</b> with the Letter of Jeremiah, <b>1&nbsp;Maccabees</b>,
        <b>2&nbsp;Maccabees</b>;</li>
    <li><b>Esther, with the Additions</b> &mdash; the five passages of Esther that
        survive only in Greek, marked here in [square brackets];</li>
    <li><b>Daniel, with the Additions</b> &mdash; the Song of the Three, Susanna,
        and Bel and the Dragon.</li>
  </ul>
  <p>A word on the labels, since they can mislead: &ldquo;the additions&rdquo; are
  the passages that exist only in the ancient Greek translation (the Septuagint)
  and not in the Hebrew &mdash; they are printed here in English, like everything
  else. Nothing in this book is in Greek.</p>
  <p>The link you followed, <i>catholic.org/bible/book&nbsp;28</i>, is
  <b>Sirach</b> &mdash; the longest book of the nine, and the fifth section here.</p>
  <h2 class="frontsub">About the text</h2>
  <p>The site you linked serves the New Jerusalem Bible, which is under copyright
  and cannot be republished. This edition therefore uses the <b>World English
  Bible, Catholic Edition</b>: a modern-English translation in the public domain,
  based on the same critical texts, and it includes all the deuterocanonical
  books in full. Verse numbers match the ones you are used to, so a reference
  from your tracker still lands in the right place.</p>
  <h2 class="frontsub">How to read it on a phone</h2>
  <p>The page is set to @MMW@&nbsp;&times;&nbsp;@MMH@&nbsp;mm so one page fills a phone
  screen without zooming, at @PTPT@&nbsp;point type. Every chapter starts on a fresh
  page. Tap the page for the outline: books at the top level, chapters beneath,
  so you can jump straight to Sirach&nbsp;24 or 2&nbsp;Maccabees&nbsp;7. The
  number on the left of each verse is the verse number; poem lines are indented
  as the Hebrew poetry is laid out.</p>
  <p class="frontfoot">Text: World English Bible, Catholic Edition &middot;
  public domain. Typeset for a @MMW@&nbsp;&times;&nbsp;@MMH@&nbsp;mm page.</p>
</section>
"""

TOC_HTML = """
<section class="toc">
  <h1 class="toctitle">Contents</h1>
  <ol class="toclist">{items}</ol>
</section>
"""

PRINT_CSS = """
@page {
  size: @PAGEW@ @PAGEH@;
  margin: 11mm 9mm 12mm 9mm;
  @top-center {
    content: string(runhead);
    font-family: "Bitstream Charter", "Liberation Serif", serif;
    font-size: 7.6pt; letter-spacing: .12em; text-transform: uppercase;
    color: #9b9187; margin-bottom: 2mm; vertical-align: bottom;
  }
  @bottom-center {
    content: counter(page);
    font-family: "Bitstream Charter", "Liberation Serif", serif;
    font-size: 8.4pt; color: #9b9187; vertical-align: top; margin-top: 2mm;
  }
}
@page cover { margin: 0; @top-center { content: none } @bottom-center { content: none } }
@page front { @top-center { content: none } }
@page toc   { @top-center { content: none } }

html { font-family: "Bitstream Charter", "Liberation Serif", serif; }
body { margin: 0; font-size: @BODYPT@; line-height: 1.46; color: #1b1917;
       text-align: justify; hyphens: auto; }
h1, h2, h3 { font-weight: 700; text-align: left; hyphens: none; }

/* ---------- cover ---------- */
.cover { page: cover; break-after: page; height: @PAGEH@; width: @PAGEW@;
         background: #fbf7f1; }
.coverinner { padding: 22mm 12mm 0 12mm; text-align: center; }
.coverrule { height: 2.2pt; background: #7b2d26; width: 34mm; margin: 0 auto 10mm; }
.covertitle { font-size: 27pt; line-height: 1.08; margin: 0 0 7mm; letter-spacing: -0.01em;
              text-align: center; color: #1b1917;
              bookmark-level: 1; bookmark-label: "Cover"; }
.coversub { font-size: 11.5pt; line-height: 1.4; color: #6b5f52; margin: 0 0 9mm;
            text-align: center; font-style: italic; }
.coverlist { list-style: none; padding: 0; margin: 0 auto 12mm; text-align: center;
             font-size: 11pt; line-height: 1.75; color: #3a332c; }
.coverfoot { font-size: 8.4pt; letter-spacing: .1em; text-transform: uppercase;
             color: #9b9187; margin-top: 12mm; text-align: center; line-height: 1.6; }

/* ---------- front matter ---------- */
.front { page: front; break-after: page; }
.fronttitle { font-size: 22pt; margin: 4mm 0 5mm; color: #7b2d26; line-height: 1.1; }
.front h2.frontsub { font-size: 12.5pt; margin: 7mm 0 2mm; color: #7b2d26;
                     letter-spacing: .04em; text-transform: uppercase; }
.front p { margin: 0 0 3.4mm; font-size: 11.4pt; line-height: 1.5; }
.plainlist { font-size: 11.4pt; line-height: 1.5; padding-left: 5mm; margin: 0 0 3.4mm; }
.plainlist li { margin-bottom: 1.6mm; }
.frontfoot { margin-top: 7mm !important; font-size: 9pt !important; color: #9b9187;
             border-top: .6pt solid #ddd4c7; padding-top: 3mm; }

/* ---------- contents ---------- */
.toc { page: toc; break-after: page; }
.toctitle { font-size: 22pt; color: #7b2d26; margin: 4mm 0 6mm; }
.toclist { list-style: none; padding: 0; margin: 0; }
.toclist li { font-size: 12.6pt; line-height: 1.4; padding: 1.9mm 0;
              border-bottom: .5pt dotted #d8cfc2; }
.toclist a { color: #1b1917; text-decoration: none; }
.toclist .tnum { color: #7b2d26; font-weight: 700; display: inline-block;
                 width: 7mm; }
.toclist .tpg { float: right; color: #6b5f52; font-variant-numeric: tabular-nums; }
.toclist a::after { content: target-counter(attr(href), page); float: right;
                    color: #6b5f52; }
.toclist .tch { display: block; font-size: 8.8pt; color: #9b9187;
                margin-left: 7mm; }

/* ---------- books ---------- */
.bookpage { break-before: page; break-after: page; padding-top: 22mm; }
.bookkicker { font-size: 8.4pt; letter-spacing: .16em; text-transform: uppercase;
              color: #b0a496; margin-bottom: 4mm; }
.booktitle { font-size: 30pt; line-height: 1.02; margin: 0 0 4mm; color: #1b1917;
             string-set: runhead content(); }
.booksub { font-size: 11.5pt; font-style: italic; color: #6b5f52; margin: 0 0 5mm;
           text-align: left; }
.bookblurb { font-size: 11.4pt; line-height: 1.5; color: #3a332c; margin: 0 0 4mm;
             border-left: 2pt solid #7b2d26; padding-left: 4mm; }
.bookintro { font-size: 10.4pt; line-height: 1.46; color: #5a5147; margin: 0 0 3mm; }
.bookmeta { font-size: 8.6pt; letter-spacing: .06em; text-transform: uppercase;
            color: #b0a496; margin-top: 10mm; }

/* ---------- chapters ---------- */
.chapter { break-before: page; }
.chapnum { font-size: 30pt; line-height: 1; margin: 0 0 4.5mm; color: #7b2d26;
           font-weight: 700; string-set: runhead attr(data-book) " " content(text); }
.chapnum::after { content: attr(data-book); margin-left: 3mm; font-size: 8.6pt;
                  letter-spacing: .13em; text-transform: uppercase; color: #b0a496;
                  vertical-align: 6pt; font-weight: 400; }
.chapnum.named { font-size: 15pt; line-height: 1.22; margin-bottom: 4mm;
                 string-set: runhead attr(data-book); }
.chapnum.named::after { content: none; }
.chapnote { font-size: 9.4pt; font-style: italic; color: #8a7f72; margin: -1mm 0 3.5mm; }

.vn { font-size: 7.6pt; font-weight: 700; color: #a8724b; vertical-align: .34em;
      margin-right: .18em; letter-spacing: .02em; }
.pr { margin: 0 0 2.6mm; }
.po { margin: 0 0 2.6mm; }
.ln { padding-left: 0; margin: 0; text-indent: 0; }
.ln.q2 { padding-left: 5mm; }
.ln.q3 { padding-left: 10mm; }
.ln.q4 { padding-left: 15mm; }
.gap { height: 2.4mm; }
.fnref { font-size: .55em; color: #b0a496; vertical-align: .5em; }
.sub { font-size: 10.4pt; letter-spacing: .1em; text-transform: uppercase;
       color: #7b2d26; margin: 4.5mm 0 2.5mm; }

/* ---------- notes ---------- */
.notes { margin-top: 5mm; border-top: .6pt solid #e2d9cc; padding-top: 2.5mm; }
.noteshead { font-size: 8pt; letter-spacing: .14em; text-transform: uppercase;
             color: #b0a496; margin-bottom: 1.5mm; }
.notes ul { list-style: none; margin: 0; padding: 0; }
.notes li { font-size: 8.4pt; line-height: 1.34; color: #6b5f52; margin-bottom: 1.4mm;
            text-align: left; }
.notes .nref { font-weight: 700; color: #a8724b; }

/* bookmarks */
.booktitle { bookmark-level: 1; bookmark-label: content(); }
.chapnum { bookmark-level: 2; }
.chapnum.named { bookmark-level: 2; bookmark-label: content(); }
.chapnum:not(.named) { bookmark-label: attr(data-book) " " content(text); }
"""

WEB_CSS = """
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0 auto; padding: 14px 16px 60px; max-width: 34rem;
  font-family: Charter, "Bitstream Charter", "Iowan Old Style", Georgia, serif;
  font-size: 18px; line-height: 1.55; color: var(--fg); background: var(--bg); }
:root { --bg:#fbf7f1; --fg:#1b1917; --muted:#8a7f72; --accent:#7b2d26;
        --vn:#a8724b; --line:#e2d9cc; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#16130f; --fg:#eae3d8; --muted:#9b9187; --accent:#e08a72;
          --vn:#d19a6a; --line:#2f2822; }
}
h1,h2,h3 { line-height: 1.15; }
a { color: inherit; }
.cover { padding: 8vh 0 6vh; }
.covertitle { font-size: 2.4rem; margin: 0 0 .4em; color: var(--accent); }
.coversub { font-style: italic; color: var(--muted); }
.coverrule { height: 3px; width: 66px; background: var(--accent); margin: 1.2em 0; }
.coverlist { padding-left: 1.2em; color: var(--muted); columns: 2; }
.coverfoot { font-size: .8rem; letter-spacing: .08em; text-transform: uppercase;
  color: var(--muted); }
.front h1, .toctitle { font-size: 1.9rem; color: var(--accent); margin: .2em 0 .6em; }
.front h2 { font-size: 1rem; letter-spacing: .06em; text-transform: uppercase;
  color: var(--accent); margin: 2em 0 .4em; }
.front p, .plainlist { font-size: 1rem; }
.frontfoot { font-size: .8rem; color: var(--muted); border-top: 1px solid var(--line);
  padding-top: 1em; }
.toclist { list-style: none; padding: 0; }
.toclist li { padding: .55em 0; border-bottom: 1px dotted var(--line); }
.toclist a { text-decoration: none; }
.toclist .tnum { color: var(--accent); font-weight: 700; margin-right: .5em; }
.toclist .tch { display: block; font-size: .78rem; color: var(--muted); }
.toclist a::after { content: ""; }
.bookpage { padding: 8vh 0 4vh; border-bottom: 1px solid var(--line); margin-bottom: 2em; }
.bookkicker { font-size: .72rem; letter-spacing: .16em; text-transform: uppercase;
  color: var(--muted); }
.booktitle { font-size: 2.3rem; margin: .2em 0 .3em; }
.booksub { font-style: italic; color: var(--muted); margin-top: 0; }
.bookblurb { border-left: 3px solid var(--accent); padding-left: .8em;
  color: var(--muted); font-size: .95rem; }
.bookintro { font-size: .92rem; color: var(--muted); }
.bookmeta { font-size: .72rem; letter-spacing: .08em; text-transform: uppercase;
  color: var(--muted); }
.chapter { margin: 0 0 2.6em; scroll-margin-top: 1em; }
.chapnum { font-size: 1.6rem; color: var(--accent); margin: 1.4em 0 .5em; }
.chapnum::after { content: none; }
.chapnum.named { font-size: 1.15rem; font-variant: small-caps; letter-spacing: .03em; }
.chapnote { font-size: .9rem; font-style: italic; color: var(--muted); margin-top: -.4em; }
.vn { font-size: .62em; font-weight: 700; color: var(--vn); vertical-align: .42em;
  margin-right: .2em; }
.pr, .po { margin: 0 0 .9em; }
.ln.q2 { padding-left: 1.1em; } .ln.q3 { padding-left: 2.2em; } .ln.q4 { padding-left: 3.3em; }
.gap { height: .5em; }
.sub { font-size: .85rem; letter-spacing: .1em; text-transform: uppercase;
  color: var(--accent); margin: 1.6em 0 .5em; }
.notes { margin-top: 1.4em; border-top: 1px solid var(--line); padding-top: .6em; }
.noteshead { font-size: .7rem; letter-spacing: .14em; text-transform: uppercase;
  color: var(--muted); }
.notes ul { list-style: none; padding: 0; margin: .4em 0 0; }
.notes li { font-size: .82rem; color: var(--muted); margin-bottom: .5em; }
.notes .nref { color: var(--vn); font-weight: 700; }
.fnref { font-size: .6em; color: var(--muted); vertical-align: .5em; }
.top { position: fixed; right: 14px; bottom: 16px; background: var(--accent);
  color: #fff; border-radius: 999px; padding: .55em .8em; font-size: .8rem;
  text-decoration: none; box-shadow: 0 2px 10px rgba(0,0,0,.25); }
"""


PRESETS = {
    # name: (page width, page height, body point size, pdf filename)
    "standard": ("106mm", "188mm", "14pt", "deuterocanon-phone.pdf"),
    "large":    ("112mm", "198mm", "16.5pt", "deuterocanon-phone-large.pdf"),
}


def fill(template, w, h, pt):
    return (template.replace("@PAGEW@", w).replace("@PAGEH@", h)
                    .replace("@BODYPT@", pt)
                    .replace("@MMW@", w.replace("mm", ""))
                    .replace("@MMH@", h.replace("mm", ""))
                    .replace("@PTPT@", pt.replace("pt", "")))


def main(preset="standard"):
    w, h, pt, pdfname = PRESETS[preset]
    body, toc = build_html()
    # table of contents: one row per book, with its section count
    items = []
    for idx, (count, slug, title, b, meta) in enumerate(toc, 1):
        items.append('<li><a href="#%s"><span class="tnum">%d</span>%s</a>'
                     '<span class="tch">%d sections</span></li>'
                     % (slug, idx, html.escape(title), count))
    toc_html = TOC_HTML.format(items="\n".join(items))

    doc = ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
           "<title>The Books Your Tracker Leaves Out &mdash; deuterocanonical reader</title>"
           "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
           "<style>%s</style></head>\n<body>\n%s\n%s\n%s\n%s\n</body></html>\n")

    front = fill(FRONT, w, h, pt)
    print_html = doc % (fill(PRINT_CSS, w, h, pt), COVER, front, toc_html, body)

    (ROOT / "deuterocanon.html").write_text(print_html, encoding="utf-8")
    web = doc % (WEB_CSS, COVER, front, toc_html, body)
    web = web.replace("</body>", '<a class="top" href="#top">&uarr; top</a></body>')
    web = web.replace("<body>", '<body id="top">')
    (ROOT / "index.html").write_text(web, encoding="utf-8")

    from weasyprint import HTML
    HTML(string=print_html, base_url=str(ROOT)).write_pdf(str(ROOT / pdfname))
    print("wrote %s (page %s x %s, %s), deuterocanon.html, index.html"
          % (pdfname, w, h, pt))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "standard")
