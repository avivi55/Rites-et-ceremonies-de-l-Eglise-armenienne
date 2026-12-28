#!/usr/bin/env python3
"""
EPUB 3.0 (+ EPUB 2 NCX fallback) Builder for:
  Rites et cérémonies de l'Église arménienne (Venise, 1876)
  P. Jacques Dr. Issaverdenz

Reads book_structured.json and assets/ to produce a clean, standards-compliant,
universally e-reader-friendly EPUB (Kobo, PocketBook, Vivlio, Kindle Send-to-Kindle,
KOReader, Apple Books, Calibre).
"""

import html
import json
import os
import re
import sys
import zipfile
from datetime import datetime, timezone

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(WORKSPACE_DIR, "book_structured.json")
ASSETS_DIR = os.path.join(WORKSPACE_DIR, "assets")
EPUB_OUTPUT = os.path.join(WORKSPACE_DIR, "Rites_et_ceremonies_de_l_Eglise_armenienne.epub")

BOOK_UID = "urn:uuid:issaverdenz-1876-rites-eglise-armenienne"

CSS_CONTENT = """@charset "UTF-8";

/* Respecte les thèmes natifs de la liseuse (Jour, Sépia, Sombre) :
   aucun background-color ni color forcé sur body. */

body {
    font-family: Georgia, "Palatino Linotype", "Book Antiqua", "Noto Serif", serif;
    line-height: 1.5;
    margin: 0;
    padding: 0;
    text-align: justify;
    hyphens: auto;
    -webkit-hyphens: auto;
    -moz-hyphens: auto;
    orphans: 2;
    widows: 2;
}

/* Couverture plein écran */
body.cover-page {
    margin: 0;
    padding: 0;
    text-align: center;
}

div.cover-wrap {
    margin: 0;
    padding: 0;
    text-align: center;
}

div.cover-wrap svg {
    max-width: 100%;
    max-height: 100vh;
    width: auto;
    height: auto;
}

/* Page de titre */
section.titlepage, div.titlepage {
    text-align: center;
    margin-top: 10%;
    margin-bottom: 5%;
    padding: 0 5%;
    page-break-after: always;
    break-after: page;
}

div.title-ornament {
    width: 4.5em;
    margin: 0 auto 1.8em auto;
    border-top: 1px solid currentColor;
    opacity: 0.45;
}

h1.main-title {
    font-size: 1.75em;
    font-weight: normal;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    line-height: 1.45;
    margin: 0 0 0.4em 0;
}

span.title-de {
    display: block;
    font-size: 0.52em;
    font-style: italic;
    letter-spacing: 0.2em;
    margin: 0.35em 0;
    opacity: 0.75;
}

p.title-by {
    font-style: italic;
    font-size: 0.9em;
    text-indent: 0;
    margin: 2.2em 0 0.3em 0;
    opacity: 0.78;
}

p.author {
    font-size: 1.18em;
    font-weight: bold;
    letter-spacing: 0.04em;
    text-indent: 0;
    margin: 0 0 0.35em 0;
}

p.author-desc {
    font-size: 0.92em;
    font-style: italic;
    text-indent: 0;
    margin: 0;
    opacity: 0.82;
}

div.title-rule {
    width: 5em;
    height: 3px;
    margin: 2.8em auto;
    border-top: 2px solid currentColor;
    border-bottom: 1px solid currentColor;
    opacity: 0.7;
}

p.part-title {
    font-size: 0.95em;
    font-weight: bold;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    text-indent: 0;
    margin: 0 0 1.4em 0;
    text-align: center;
    opacity: 0.85;
    break-after: avoid;
}

p.publisher {
    font-size: 0.92em;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    line-height: 1.75;
    text-indent: 0;
    margin: 0;
}

p.publisher-year {
    font-size: 1.05em;
    font-weight: bold;
    letter-spacing: 0.14em;
    text-indent: 0;
    margin-top: 0.8em;
}

p.colophon {
    font-size: 0.78em;
    font-style: italic;
    text-indent: 0;
    margin-top: 3.5em;
    line-height: 1.5;
    opacity: 0.68;
}

/* En-têtes de chapitre */
header.chapter-header {
    text-align: center;
    margin-top: 1.8em;
    margin-bottom: 1.6em;
    page-break-after: avoid;
    break-after: avoid;
}

p.chapter-num {
    font-size: 0.92em;
    font-weight: normal;
    text-transform: uppercase;
    letter-spacing: 0.18em;
    text-indent: 0;
    margin: 0 0 0.6em 0;
    opacity: 0.78;
    break-after: avoid;
}

hr.chapter-rule {
    border: none;
    border-top: 1px solid currentColor;
    width: 3.5em;
    margin: 0.4em auto 0.8em auto;
    opacity: 0.45;
}

h1.chapter-title {
    font-size: 1.38em;
    font-weight: bold;
    text-align: center;
    line-height: 1.32;
    letter-spacing: 0.02em;
    margin: 0;
    hyphens: none;
    -webkit-hyphens: none;
    page-break-after: avoid;
    break-after: avoid;
}

h2.section-title {
    font-size: 1.12em;
    font-weight: bold;
    font-style: italic;
    text-align: center;
    line-height: 1.35;
    margin: 1.9em 0 0.9em 0;
    hyphens: none;
    -webkit-hyphens: none;
    page-break-after: avoid;
    break-after: avoid;
}

h3.subsection-title {
    font-size: 1em;
    font-weight: bold;
    text-align: left;
    margin: 1.4em 0 0.5em 0;
    page-break-after: avoid;
    break-after: avoid;
}

/* Sommaire / Argument de chapitre */
div.argument {
    font-style: italic;
    font-size: 0.91em;
    line-height: 1.45;
    margin: 0.4em 1.2em 1.6em 1.2em;
    padding: 0.35em 0 0.35em 0.95em;
    border-left: 2px solid #888888;
    text-align: left;
    opacity: 0.88;
}

div.argument p {
    text-indent: 0;
    margin: 0;
}

/* Paragraphes */
p {
    text-indent: 1.4em;
    margin: 0;
}

p.first,
header + p,
h1 + p,
h2 + p,
h3 + p,
div.argument + p,
figure + p,
table + p,
ol + p,
ul + p,
p.speaker + p {
    text-indent: 0;
}

/* Dialogues, intervenants en ligne et versets liturgiques */
p.dialogue {
    text-indent: -1.1em;
    padding-left: 1.5em;
    margin-top: 0.36em;
    margin-bottom: 0.36em;
}

span.speaker-inline {
    font-variant: small-caps;
    font-weight: bold;
    letter-spacing: 0.04em;
}

p.verse {
    text-indent: -0.6em;
    padding-left: 1.8em;
    margin-top: 0.16em;
    margin-bottom: 0.16em;
    text-align: left;
}

p.speaker {
    text-indent: 0;
    font-weight: bold;
    font-size: 0.92em;
    letter-spacing: 0.06em;
    font-variant: small-caps;
    margin-top: 0.9em;
    margin-bottom: 0.15em;
    page-break-after: avoid;
    break-after: avoid;
}

/* Listes */
ol, ul {
    margin: 0.7em 0 0.9em 0;
    padding-left: 1.8em;
}

li {
    margin-bottom: 0.25em;
    line-height: 1.45;
    text-align: left;
}

p.list-item {
    text-indent: -1.4em;
    padding-left: 1.8em;
    margin-top: 0.25em;
    margin-bottom: 0.25em;
    text-align: left;
}

/* Gravures des vêtements liturgiques */
figure.vestment {
    text-align: center;
    margin: 1.3em auto;
    padding: 0;
    page-break-inside: avoid;
    break-inside: avoid;
}

figure.vestment img {
    max-width: 92%;
    max-height: 45vh;
    width: auto;
    height: auto;
    background-color: #ffffff;
    padding: 0.45em;
    border: 1px solid #cccccc;
    display: block;
    margin: 0 auto;
}

figure.vestment figcaption {
    font-size: 0.86em;
    font-style: italic;
    margin-top: 0.45em;
    text-align: center;
    opacity: 0.82;
}

/* Tableau du calendrier arménien */
table.calendar {
    width: 100%;
    border-collapse: collapse;
    margin: 1.3em 0;
    font-size: 0.92em;
    page-break-inside: avoid;
    break-inside: avoid;
}

table.calendar th {
    text-align: left;
    font-weight: bold;
    padding: 0.45em 0.5em;
    border-top: 1.5px solid #888888;
    border-bottom: 1.5px solid #888888;
}

table.calendar td {
    padding: 0.36em 0.5em;
    border-bottom: 1px solid #bbbbbb;
    text-align: left;
}

table.calendar tr:last-child td {
    font-style: italic;
    border-bottom: 1.5px solid #888888;
}

/* Croix liturgique */
span.cross {
    font-style: normal;
}

/* Notes de bas de page bidirectionnelles */
a.noteref {
    font-size: 0.72em;
    vertical-align: super;
    line-height: 0;
    text-decoration: none;
    font-weight: bold;
    padding: 0 0.14em;
    color: inherit;
}

section.footnotes {
    margin-top: 2.4em;
    padding-top: 1em;
    border-top: 1px solid #888888;
    font-size: 0.85em;
    line-height: 1.42;
}

h2.footnotes-heading {
    font-size: 0.88em;
    font-weight: bold;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    margin: 0 0 0.8em 0;
    text-align: left;
    opacity: 0.75;
    page-break-after: avoid;
    break-after: avoid;
}

aside.footnote {
    margin: 0 0 0.55em 0;
}

aside.footnote p {
    text-indent: 0;
    text-align: justify;
    margin: 0;
}

a.fn-num {
    font-weight: bold;
    text-decoration: none;
    margin-right: 0.3em;
    color: inherit;
}

a.fn-back {
    text-decoration: none;
    font-size: 0.9em;
    margin-left: 0.3em;
    opacity: 0.75;
    color: inherit;
}

/* Table des matières (nav.xhtml) */
nav#toc {
    padding: 0.5em 2%;
}

nav#toc h1 {
    font-size: 1.35em;
    font-weight: bold;
    text-align: center;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin: 1.2em 0 0.6em 0;
}

nav#toc ol {
    list-style-type: none;
    padding-left: 0;
    margin: 0.8em 0;
}

nav#toc ol ol {
    padding-left: 1.4em;
    margin: 0.25em 0 0.5em 0;
    font-size: 0.9em;
}

nav#toc li {
    margin-bottom: 0.38em;
    line-height: 1.4;
}

nav#toc a {
    text-decoration: none;
    color: inherit;
}
"""


def render_inline(text: str) -> str:
    """Escape XML special chars, render inline speakers, *italics*, liturgical cross, and footnote links."""
    safe = html.escape(text, quote=False)
    # Restore inline liturgical speaker labels (e.g. Diacre. — Bénissez, Père.)
    safe = re.sub(
        r"__SPK__(.*?)__/SPK__",
        r'<span class="speaker-inline">\1</span>',
        safe,
    )
    # Restore footnote references (EPUB 3 popup + bidirectional back-link target)
    safe = re.sub(
        r"\[\[FN:([^:]+):([^:]+):([^\]]+)\]\]",
        r'<a epub:type="noteref" role="doc-noteref" id="\2" href="#\1" class="noteref">\3</a>',
        safe,
    )
    # Render *italic* spans cleanly
    safe = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", safe)
    # Keep liturgical cross non-italic for legibility
    safe = safe.replace("✠", '<span class="cross">✠</span>')
    return safe


def render_block(block: dict, is_first_after_heading: bool = False) -> str:
    btype = block["type"]
    if btype == "h2":
        hid = f' id="{html.escape(block["id"], quote=True)}"' if block.get("id") else ""
        return f'    <h2 class="section-title"{hid}>{render_inline(block["text"])}</h2>'
    if btype == "h3":
        hid = f' id="{html.escape(block["id"], quote=True)}"' if block.get("id") else ""
        return f'    <h3 class="subsection-title"{hid}>{render_inline(block["text"])}</h3>'
    if btype == "speaker":
        return f'    <p class="speaker">{render_inline(block["text"])}</p>'
    if btype == "dialogue":
        return f'    <p class="dialogue">{render_inline(block["text"])}</p>'
    if btype == "verse":
        return f'    <p class="verse">{render_inline(block["text"])}</p>'
    if btype == "list_item":
        return f'    <p class="list-item">{render_inline(block["text"])}</p>'
    if btype in ("ol", "ul"):
        items = "\n".join(f"      <li>{render_inline(it)}</li>" for it in block["items"])
        return f"    <{btype}>\n{items}\n    </{btype}>"
    if btype == "figure":
        src = html.escape(block["src"], quote=True)
        alt = html.escape(block.get("alt", ""), quote=True)
        cap = render_inline(block.get("caption", ""))
        return (
            f'    <figure class="vestment">\n'
            f'      <img src="{src}" alt="{alt}"/>\n'
            f'      <figcaption>{cap}</figcaption>\n'
            f'    </figure>'
        )
    if btype == "table":
        ths = "".join(f"<th>{render_inline(h)}</th>" for h in block["headers"])
        rows = []
        for r in block["rows"]:
            tds = "".join(f"<td>{render_inline(c)}</td>" for c in r)
            rows.append(f"        <tr>{tds}</tr>")
        tbody = "\n".join(rows)
        return (
            f'    <table class="calendar">\n'
            f'      <thead><tr>{ths}</tr></thead>\n'
            f'      <tbody>\n{tbody}\n      </tbody>\n'
            f'    </table>'
        )
    # Default paragraph
    cls = ' class="first"' if is_first_after_heading else ""
    return f"    <p{cls}>{render_inline(block['text'])}</p>"


def build_chapter_xhtml(chap: dict) -> str:
    c_roman = chap["roman"]
    c_title = chap["title"]
    c_title_esc = html.escape(f"Chapitre {c_roman} — {c_title}", quote=False)

    parts = []
    parts.append('    <header class="chapter-header">')
    if chap.get("part_title"):
        parts.append(f'      <p class="part-title">{html.escape(chap["part_title"], quote=False)}</p>')
    parts.append(f'      <p class="chapter-num">Chapitre {html.escape(c_roman, quote=False)}</p>')
    parts.append('      <hr class="chapter-rule"/>')
    parts.append(f'      <h1 class="chapter-title">{html.escape(c_title, quote=False)}</h1>')
    parts.append('    </header>')

    if chap.get("argument"):
        parts.append('    <div class="argument">')
        parts.append(f'      <p>{render_inline(chap["argument"])}</p>')
        parts.append('    </div>')

    after_heading = True
    for block in chap["blocks"]:
        parts.append(render_block(block, is_first_after_heading=after_heading))
        after_heading = block["type"] in ("h2", "h3", "figure", "table", "ol", "ul", "speaker")

    if chap.get("footnotes"):
        parts.append('    <section epub:type="footnotes" role="doc-endnotes" class="footnotes">')
        parts.append('      <h2 class="footnotes-heading">Notes</h2>')
        for fn in chap["footnotes"]:
            fn_id = html.escape(fn["id"], quote=True)
            ref_id = html.escape(fn["ref_id"], quote=True)
            num = fn["num"]
            txt = render_inline(fn["text"])
            parts.append(
                f'      <aside epub:type="footnote" role="doc-footnote" id="{fn_id}" class="footnote">'
                f'<p><a href="#{ref_id}" class="fn-num">{num}.</a> {txt} '
                f'<a href="#{ref_id}" class="fn-back" aria-label="Retour au texte">↩</a></p></aside>'
            )
        parts.append('    </section>')

    body_inner = "\n".join(parts)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="fr" lang="fr">
<head>
  <meta charset="UTF-8"/>
  <title>{c_title_esc}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body epub:type="bodymatter">
  <section epub:type="chapter" id="chap_{chap['num']:02d}">
{body_inner}
  </section>
</body>
</html>
"""


def build_cover_xhtml(meta: dict) -> str:
    title_esc = html.escape(meta["title"], quote=False)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="fr" lang="fr">
<head>
  <meta charset="UTF-8"/>
  <title>Couverture — {title_esc}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body epub:type="cover" class="cover-page">
  <div class="cover-wrap">
    <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" version="1.1" width="100%" height="100%" viewBox="0 0 1600 2400" preserveAspectRatio="xMidYMid meet">
      <image width="1600" height="2400" xlink:href="images/cover.png"/>
    </svg>
  </div>
</body>
</html>
"""


def build_titlepage_xhtml(meta: dict) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="fr" lang="fr">
<head>
  <meta charset="UTF-8"/>
  <title>{html.escape(meta["title"], quote=False)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body epub:type="frontmatter">
  <section epub:type="titlepage" class="titlepage">
    <div class="title-ornament"></div>
    <h1 class="main-title">Rites et cérémonies<span class="title-de">de</span>l’Église arménienne</h1>
    <p class="title-by">par le</p>
    <p class="author">{html.escape(meta["author"], quote=False)}</p>
    <p class="author-desc">{html.escape(meta["author_desc"], quote=False)}</p>
    <div class="title-rule"></div>
    <p class="publisher">{html.escape(meta["city"], quote=False)}<br/>{html.escape(meta["publisher"], quote=False)}</p>
    <p class="publisher-year">{html.escape(meta["date"], quote=False)}</p>
    <p class="colophon">Édition numérique établie d’après l’édition originale de 1876.<br/>Texte intégral revu sur le fac-similé original, avec les dix gravures liturgiques d’époque.</p>
  </section>
</body>
</html>
"""


def build_nav_xhtml(chapters: list) -> str:
    items = []
    for ch in chapters:
        fname = f"chap_{ch['num']:02d}.xhtml"
        label = f"{ch['roman']}. {ch['title']}"
        h2s = [b for b in ch["blocks"] if b["type"] == "h2" and b.get("id")]
        if h2s:
            sub = "\n".join(
                f'            <li><a href="{fname}#{html.escape(h["id"], quote=True)}">{html.escape(h["text"], quote=False)}</a></li>'
                for h in h2s
            )
            items.append(
                f'        <li>\n'
                f'          <a href="{fname}">{html.escape(label, quote=False)}</a>\n'
                f'          <ol>\n{sub}\n          </ol>\n'
                f'        </li>'
            )
        else:
            items.append(f'        <li><a href="{fname}">{html.escape(label, quote=False)}</a></li>')
    nav_ol = "\n".join(items)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="fr" lang="fr">
<head>
  <meta charset="UTF-8"/>
  <title>Table des matières</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
  <nav epub:type="toc" role="doc-toc" id="toc">
    <h1>Table des matières</h1>
    <hr class="chapter-rule"/>
    <ol>
{nav_ol}
    </ol>
  </nav>
  <nav epub:type="landmarks" hidden="">
    <ol>
      <li><a epub:type="cover" href="cover.xhtml">Couverture</a></li>
      <li><a epub:type="titlepage" href="titlepage.xhtml">Page de titre</a></li>
      <li><a epub:type="toc" href="nav.xhtml#toc">Table des matières</a></li>
      <li><a epub:type="bodymatter" href="chap_01.xhtml">Début de lecture</a></li>
    </ol>
  </nav>
</body>
</html>
"""


def build_toc_ncx(meta: dict, chapters: list) -> str:
    points = []
    play_order = 1

    def add_point(label, src, children_xml=""):
        nonlocal play_order
        po = play_order
        play_order += 1
        inner = f"\n{children_xml}\n    " if children_xml else ""
        return (
            f'    <navPoint id="np_{po}" playOrder="{po}">\n'
            f'      <navLabel><text>{html.escape(label, quote=False)}</text></navLabel>\n'
            f'      <content src="{html.escape(src, quote=True)}"/>{inner}'
            f'    </navPoint>'
        )

    points.append(add_point("Page de titre", "titlepage.xhtml"))
    for ch in chapters:
        fname = f"chap_{ch['num']:02d}.xhtml"
        label = f"{ch['roman']}. {ch['title']}"
        h2s = [b for b in ch["blocks"] if b["type"] == "h2" and b.get("id")]
        po_parent = play_order
        play_order += 1
        child_lines = []
        for h in h2s:
            po_c = play_order
            play_order += 1
            child_lines.append(
                f'      <navPoint id="np_{po_c}" playOrder="{po_c}">\n'
                f'        <navLabel><text>{html.escape(h["text"], quote=False)}</text></navLabel>\n'
                f'        <content src="{fname}#{html.escape(h["id"], quote=True)}"/>\n'
                f'      </navPoint>'
            )
        children_block = "\n" + "\n".join(child_lines) + "\n    " if child_lines else ""
        points.append(
            f'    <navPoint id="np_{po_parent}" playOrder="{po_parent}">\n'
            f'      <navLabel><text>{html.escape(label, quote=False)}</text></navLabel>\n'
            f'      <content src="{fname}"/>{children_block}'
            f'    </navPoint>'
        )

    ncx_body = "\n".join(points)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="{BOOK_UID}"/>
    <meta name="dtb:depth" content="2"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle>
    <text>{html.escape(meta["title"], quote=False)}</text>
  </docTitle>
  <navMap>
{ncx_body}
  </navMap>
</ncx>
"""


def build_package_opf(meta: dict, chapters: list, image_files: list) -> str:
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    manifest_items = [
        '<item id="style" href="style.css" media-type="text/css"/>',
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>',
        '<item id="titlepage" href="titlepage.xhtml" media-type="application/xhtml+xml"/>',
        '<item id="cover-img" href="images/cover.png" media-type="image/png" properties="cover-image"/>',
    ]
    for img_name in sorted(image_files):
        if img_name == "cover.png":
            continue
        item_id = os.path.splitext(img_name)[0].replace("_", "-")
        manifest_items.append(
            f'<item id="{item_id}" href="images/{img_name}" media-type="image/png"/>'
        )

    spine_items = [
        '<itemref idref="cover" linear="yes"/>',
        '<itemref idref="titlepage"/>',
        '<itemref idref="nav"/>',
    ]
    for ch in chapters:
        cid = f"chap_{ch['num']:02d}"
        manifest_items.append(
            f'<item id="{cid}" href="{cid}.xhtml" media-type="application/xhtml+xml"/>'
        )
        spine_items.append(f'<itemref idref="{cid}"/>')

    manifest_xml = "\n    ".join(manifest_items)
    spine_xml = "\n    ".join(spine_items)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id" xml:lang="fr">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="pub-id">{BOOK_UID}</dc:identifier>
    <dc:title>{html.escape(meta["title"], quote=False)}</dc:title>
    <dc:creator id="creator">{html.escape(meta["author"], quote=False)}</dc:creator>
    <meta refines="#creator" property="role" scheme="marc:relators">aut</meta>
    <meta refines="#creator" property="file-as">{html.escape(meta["author_file_as"], quote=False)}</meta>
    <dc:publisher>{html.escape(meta["publisher"], quote=False)} ({html.escape(meta["city"], quote=False)})</dc:publisher>
    <dc:date>{html.escape(meta["date"], quote=False)}</dc:date>
    <dc:language>fr</dc:language>
    <dc:subject>{html.escape(meta["subject"], quote=False)}</dc:subject>
    <dc:description>{html.escape(meta["description"], quote=False)}</dc:description>
    <dc:rights>{html.escape(meta["rights"], quote=False)}</dc:rights>
    <meta name="cover" content="cover-img"/>
    <meta property="dcterms:modified">{modified}</meta>
  </metadata>
  <manifest>
    {manifest_xml}
  </manifest>
  <spine toc="ncx">
    {spine_xml}
  </spine>
</package>
"""


def build_epub():
    print("=" * 68)
    print(" ASSEMBLAGE DE L’EPUB 3 UNIVERSEL (avec gravures et notes pop-up)")
    print("=" * 68)

    if not os.path.exists(DATA_JSON):
        print(f"Erreur : {DATA_JSON} introuvable. Exécutez build_book_data.py d’abord.", file=sys.stderr)
        sys.exit(1)

    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    meta = data["metadata"]
    chapters = data["chapters"]
    image_files = sorted(fn for fn in os.listdir(ASSETS_DIR) if fn.endswith(".png"))

    container_xml = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""

    opf_xml = build_package_opf(meta, chapters, image_files)
    nav_xhtml = build_nav_xhtml(chapters)
    ncx_xml = build_toc_ncx(meta, chapters)
    cover_xhtml = build_cover_xhtml(meta)
    titlepage_xhtml = build_titlepage_xhtml(meta)

    with zipfile.ZipFile(EPUB_OUTPUT, "w") as zf:
        # 1. mimetype MUST be first and uncompressed
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        # 2. META-INF/container.xml
        zf.writestr("META-INF/container.xml", container_xml, compress_type=zipfile.ZIP_DEFLATED)
        # 3. Package, style, navigation, frontmatter
        zf.writestr("EPUB/package.opf", opf_xml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("EPUB/style.css", CSS_CONTENT, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("EPUB/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("EPUB/toc.ncx", ncx_xml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("EPUB/cover.xhtml", cover_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("EPUB/titlepage.xhtml", titlepage_xhtml, compress_type=zipfile.ZIP_DEFLATED)

        # 4. Chapters
        for ch in chapters:
            fname = f"EPUB/chap_{ch['num']:02d}.xhtml"
            zf.writestr(fname, build_chapter_xhtml(ch), compress_type=zipfile.ZIP_DEFLATED)

        # 5. Images (cover + 10 engravings)
        for img_name in image_files:
            img_path = os.path.join(ASSETS_DIR, img_name)
            zf.write(img_path, f"EPUB/images/{img_name}", compress_type=zipfile.ZIP_DEFLATED)

    epub_size = os.path.getsize(EPUB_OUTPUT)
    print(f"Chapitres assemblés : {len(chapters)}")
    print(f"Images embarquées   : {len(image_files)} (couverture + {len(image_files) - 1} gravures)")
    print(f"Fichier généré      : {EPUB_OUTPUT}")
    print(f"Taille totale       : {epub_size:,} octets ({epub_size / 1024:.1f} Ko)")


if __name__ == "__main__":
    build_epub()
