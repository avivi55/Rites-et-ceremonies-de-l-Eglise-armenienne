#!/usr/bin/env python3
"""
Comprehensive structural, XML, link, footnote, completeness, and OCR-residue
validator for Rites_et_ceremonies_de_l_Eglise_armenienne.epub.
"""

import os
import re
import sys
import zipfile
from lxml import etree

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
EPUB_PATH = os.path.join(WORKSPACE_DIR, "Rites_et_ceremonies_de_l_Eglise_armenienne.epub")

XHTML_NS = "http://www.w3.org/1999/xhtml"
EPUB_NS = "http://www.idpf.org/2007/ops"
OPF_NS = "http://www.idpf.org/2007/opf"
NCX_NS = "http://www.daisy.org/z3986/2005/ncx/"
XLINK_NS = "http://www.w3.org/1999/xlink"


def main():
    errors = []
    warnings = []

    if not os.path.exists(EPUB_PATH):
        print(f"[FAIL] Fichier introuvable : {EPUB_PATH}")
        sys.exit(1)

    with zipfile.ZipFile(EPUB_PATH, "r") as zf:
        infos = zf.infolist()
        names = [i.filename for i in infos]
        name_set = set(names)

        # 1. mimetype check
        if not infos or infos[0].filename != "mimetype":
            errors.append("mimetype doit être le tout premier fichier de l’archive ZIP.")
        else:
            if infos[0].compress_type != zipfile.ZIP_STORED:
                errors.append("mimetype doit être stocké sans compression (ZIP_STORED).")
            mt = zf.read("mimetype").decode("ascii", errors="replace")
            if mt != "application/epub+zip":
                errors.append(f"Contenu mimetype invalide : {mt!r}")

        # 2. Check container.xml -> package.opf
        if "META-INF/container.xml" not in name_set:
            errors.append("META-INF/container.xml manquant.")
        else:
            c_tree = etree.fromstring(zf.read("META-INF/container.xml"))
            rf = c_tree.xpath("//*[local-name()='rootfile']/@full-path")
            if not rf or rf[0] not in name_set:
                errors.append(f"Rootfile OPF introuvable : {rf}")

        # 3. Strict XML parsing for all .xml, .opf, .ncx, .xhtml files
        parsed = {}
        ids_by_file = {}
        nbsp_entity_files = []
        for name in names:
            if name.endswith((".xml", ".opf", ".ncx", ".xhtml")):
                raw = zf.read(name)
                text = raw.decode("utf-8")
                if "&nbsp;" in text:
                    nbsp_entity_files.append(name)
                try:
                    tree = etree.fromstring(raw)
                    parsed[name] = tree
                    ids = tree.xpath("//@id")
                    if len(ids) != len(set(ids)):
                        dups = [x for x in set(ids) if ids.count(x) > 1]
                        errors.append(f"IDs dupliqués dans {name} : {dups}")
                    ids_by_file[name] = set(ids)
                except etree.XMLSyntaxError as e:
                    errors.append(f"Erreur XML dans {name} : {e}")

        if nbsp_entity_files:
            errors.append(f"Entité HTML non-XML &nbsp; détectée dans : {nbsp_entity_files}")

        # 4. Validate manifest & spine in package.opf
        opf_path = "EPUB/package.opf"
        manifest_hrefs = {}
        if opf_path in parsed:
            opf = parsed[opf_path]
            for item in opf.findall(f".//{{{OPF_NS}}}manifest/{{{OPF_NS}}}item"):
                iid = item.get("id")
                href = item.get("href")
                full = f"EPUB/{href}"
                manifest_hrefs[iid] = full
                if full not in name_set:
                    errors.append(f"Manifest item manquant dans le ZIP : {full}")
            for ref in opf.findall(f".//{{{OPF_NS}}}spine/{{{OPF_NS}}}itemref"):
                idref = ref.get("idref")
                if idref not in manifest_hrefs:
                    errors.append(f"Spine idref inexistant dans manifest : {idref}")

        # 5. Validate nav.xhtml links & anchors
        nav_path = "EPUB/nav.xhtml"
        if nav_path in parsed:
            nav = parsed[nav_path]
            for a in nav.findall(f".//{{{XHTML_NS}}}a"):
                href = a.get("href")
                if not href or href.startswith(("http://", "https://")):
                    continue
                target_file, _, frag = href.partition("#")
                full = f"EPUB/{target_file}" if target_file else nav_path
                if full not in name_set:
                    errors.append(f"Lien nav.xhtml cassé (fichier) : {href}")
                elif frag and frag not in ids_by_file.get(full, set()):
                    errors.append(f"Lien nav.xhtml cassé (ancre) : {href}")

        # 6. Validate toc.ncx links, anchors, playOrder monotonicity
        ncx_path = "EPUB/toc.ncx"
        if ncx_path in parsed:
            ncx = parsed[ncx_path]
            play_orders = []
            for np in ncx.findall(f".//{{{NCX_NS}}}navPoint"):
                po = int(np.get("playOrder", "-1"))
                play_orders.append(po)
                src = np.find(f"{{{NCX_NS}}}content").get("src")
                target_file, _, frag = src.partition("#")
                full = f"EPUB/{target_file}"
                if full not in name_set:
                    errors.append(f"Lien toc.ncx cassé (fichier) : {src}")
                elif frag and frag not in ids_by_file.get(full, set()):
                    errors.append(f"Lien toc.ncx cassé (ancre) : {src}")
            if play_orders != list(range(1, len(play_orders) + 1)):
                errors.append(f"playOrder NCX non séquentiel : {play_orders[:10]}...")

        # 7. Validate all images, internal links, and 1-to-1 footnote bidirectional links
        total_noterefs = 0
        total_footnotes = 0
        total_imgs = 0
        ch6_imgs = 0
        cross_count = 0
        all_text = []

        for name, tree in sorted(parsed.items()):
            if not name.endswith(".xhtml"):
                continue

            # img src
            for img in tree.findall(f".//{{{XHTML_NS}}}img"):
                src = img.get("src")
                full = f"EPUB/{src}"
                total_imgs += 1
                if name == "EPUB/chap_06.xhtml":
                    ch6_imgs += 1
                if full not in name_set:
                    errors.append(f"Image manquante référencée dans {name} : {src}")

            # svg image xlink:href
            for simg in tree.xpath(".//*[local-name()='image']"):
                href = simg.get(f"{{{XLINK_NS}}}href")
                if href and f"EPUB/{href}" not in name_set:
                    errors.append(f"Image SVG manquante dans {name} : {href}")

            # Internal links
            for a in tree.findall(f".//{{{XHTML_NS}}}a"):
                href = a.get("href")
                if href and href.startswith("#"):
                    frag = href[1:]
                    if frag not in ids_by_file.get(name, set()):
                        errors.append(f"Ancre interne cassée dans {name} : #{frag}")

            # Bidirectional footnotes
            noterefs = tree.xpath(f".//xhtml:a[@epub:type='noteref']", namespaces={"xhtml": XHTML_NS, "epub": EPUB_NS})
            asides = tree.xpath(f".//xhtml:aside[@epub:type='footnote']", namespaces={"xhtml": XHTML_NS, "epub": EPUB_NS})
            total_noterefs += len(noterefs)
            total_footnotes += len(asides)

            ref_targets = set()
            for nr in noterefs:
                href = nr.get("href", "")
                if not href.startswith("#"):
                    errors.append(f"noteref sans # dans {name} : {href}")
                else:
                    ref_targets.add(href[1:])

            aside_ids = {as_.get("id") for as_ in asides}
            if ref_targets != aside_ids:
                errors.append(f"Incohérence notes/appels dans {name} : diff={ref_targets ^ aside_ids}")

            for as_ in asides:
                backs = as_.xpath(".//xhtml:a[@class='fn-back']", namespaces={"xhtml": XHTML_NS})
                if not backs:
                    errors.append(f"Note sans lien retour dans {name} : {as_.get('id')}")

            txt = "".join(tree.itertext())
            cross_count += txt.count("✠")
            all_text.append(txt)

        # 8. Completeness checks
        chapter_files = [n for n in names if re.match(r"^EPUB/chap_\d{2}\.xhtml$", n)]
        if len(chapter_files) != 24:
            errors.append(f"Nombre de chapitres inattendu : {len(chapter_files)} (attendu 24)")
        if ch6_imgs != 10:
            errors.append(f"Gravures dans Ch. VI : {ch6_imgs} (attendu 10)")
        if total_footnotes != 48 or total_noterefs != 48:
            errors.append(f"Notes/appels : {total_footnotes} notes, {total_noterefs} appels (attendu 48/48)")

        ch6_txt = "".join(parsed["EPUB/chap_06.xhtml"].itertext())
        for needle in ["La Communion", "Communion du Peuple", "Distribution du pain bénit", "Je goûte avec foi ton Corps saint"]:
            if needle not in ch6_txt:
                errors.append(f"Texte restauré absent de Ch. VI : {needle!r}")

        if len(parsed["EPUB/chap_20.xhtml"].findall(f".//{{{XHTML_NS}}}table")) != 1:
            errors.append("Tableau du calendrier arménien absent dans Ch. XX.")

        if len(parsed["EPUB/chap_23.xhtml"].findall(f".//{{{XHTML_NS}}}ol")) < 3:
            errors.append("Listes <ol> des livres canoniques/apocryphes incomplètes dans Ch. XXIII.")

        if cross_count < 6:
            warnings.append(f"Nombre de croix liturgiques ✠ inférieur à 6 : {cross_count}")

        # Count dialogue & verse blocks
        total_dialogues = 0
        total_verses = 0
        bad_dialogue_hits = []
        for name, tree in sorted(parsed.items()):
            if not re.match(r"^EPUB/chap_\d{2}\.xhtml$", name):
                continue
            for p_el in tree.findall(f".//{{{XHTML_NS}}}p"):
                cls = p_el.get("class", "")
                ptxt = "".join(p_el.itertext()).strip()
                if cls == "dialogue":
                    total_dialogues += 1
                elif cls == "verse":
                    total_verses += 1
                if re.search(r"—[\s\u00a0]*-", ptxt) or re.match(r"^-[A-ZÀ-Ö]", ptxt):
                    bad_dialogue_hits.append((name, ptxt[:60]))
        if bad_dialogue_hits:
            errors.append(f"Tirets de dialogue mal formatés ({len(bad_dialogue_hits)}) : {bad_dialogue_hits[:8]}")
        if total_dialogues < 85:
            warnings.append(f"Nombre de blocs dialogue faible : {total_dialogues} (attendu >= 85)")

        # Check spurious artifacts
        spurious_re = re.compile(
            r"attenEt|dévopoint|EspritSaint|SaintEsprit|vraiA|qui êles|mêmes au-|"
            r"\b(?:encore|tout|cierge|hautes|linges|main|approchant|ordre|dans|bénédictions|relatives|donne|mois|autres|livres|temps)\.\s+[a-zà-öø-ÿ]"
        )
        sp_hits = list(spurious_re.finditer("\n".join(all_text)))
        if sp_hits:
            errors.append(f"Artefacts de texte/ponctuation détectés ({len(sp_hits)}) : {[h.group(0) for h in sp_hits[:10]]}")

        # 9. OCR residue scan (exclude authentic 1876 transliteration 'Dzuòm')
        full_corpus = "\n".join(all_text).replace("Dzuòm", "Dzuom")
        bad_re = re.compile(
            r"✈|ć|ė|ò|á|´|•|·|―|Machedo!|service \.divin|Exode 111|sacerdo!aux|évêqne|réél|communić|Bund|OrDiacres|\[\[FN:|__SPK__|__/SPK__|__BR__|__JOIN__|[\u0b80-\u0bff\u0600-\u06ff\u4e00-\u9fff\uac00-\ud7af]"
        )
        hits = list(bad_re.finditer(full_corpus))
        if hits:
            errors.append(f"Résidus OCR détectés ({len(hits)}) : {[h.group(0) for h in hits[:10]]}")

    print("=" * 68)
    print(" RAPPORT DE VALIDATION EPUB 3")
    print("=" * 68)
    print(f"Fichier      : {os.path.basename(EPUB_PATH)} ({os.path.getsize(EPUB_PATH):,} octets)")
    print(f"Chapitres    : {len(chapter_files)}/24")
    print(f"Images       : {total_imgs} (dont {ch6_imgs} gravures dans Ch. VI)")
    print(f"Notes        : {total_footnotes} notes / {total_noterefs} appels bidirectionnels")
    print(f"Dialogues    : {total_dialogues} blocs dialogue, {total_verses} versets")
    print(f"Croix ✠      : {cross_count}")
    print(f"XML/XHTML    : {len(parsed)} fichiers parsés")
    print(f"Erreurs      : {len(errors)}")
    print(f"Avertissements : {len(warnings)}")
    for e in errors:
        print(f"  [ERROR] {e}")
    for w in warnings:
        print(f"  [WARN]  {w}")

    if errors:
        sys.exit(1)
    print("\n[SUCCÈS] L’archive EPUB 3 passe 100 % des contrôles techniques et éditoriaux !")


if __name__ == "__main__":
    main()
