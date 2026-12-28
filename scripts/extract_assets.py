#!/usr/bin/env python3
"""
Extract and clean the 10 original woodcut engravings of Armenian liturgical
vestments (PDF pages 40-44, printed pp. 37-41) and generate a crisp classic
typographic cover (Venise 1876 style, 1600x2400 px) for e-readers.
"""

import os
import subprocess
import tempfile
from collections import deque
from PIL import Image, ImageOps

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
PDF_FILE = os.path.join(
    WORKSPACE_DIR,
    "Rites_et_cérémonies_de_l'Église_[...]Issaverdenz_Jacques_bpt6k107961b.pdf",
)
ASSETS_DIR = os.path.join(WORKSPACE_DIR, "assets")

# Calibrated boxes on the native 1749x2481 CCITT scans (PDF pp. 40-44)
# (raw_index, (x1, y1, x2, y2), output_filename, caption)
ENGRAVINGS = [
    (0, (434, 902, 660, 1170), "fig_01_couronne.png", "La couronne (saghavard)"),
    (1, (450, 558, 602, 766), "fig_02_manches.png", "Les manches (pasban)"),
    (1, (444, 878, 566, 1368), "fig_03_etole.png", "L’étole (ourare)"),
    (1, (462, 1418, 846, 1632), "fig_04_ceinture.png", "La ceinture"),
    (2, (428, 340, 558, 592), "fig_05_ecu.png", "L’écu (gonker)"),
    (2, (428, 634, 788, 908), "fig_06_superhumeral.png", "Le superhuméral (vagas)"),
    (2, (424, 1034, 644, 1320), "fig_07_chape.png", "La chape (chourtchar)"),
    (3, (486, 820, 600, 1328), "fig_08_crosse_vartabied.png", "La crosse des Vartabieds"),
    (4, (424, 326, 878, 708), "fig_09_aube_diacre.png", "L’aube des diacres"),
    (4, (438, 886, 532, 1276), "fig_10_etole_diacre.png", "L’étole des diacres"),
]


def remove_small_specks(img_l, threshold=160, min_area=10, edge_margin=10):
    """Remove tiny isolated scanner dust specks (especially near crop edges)."""
    w, h = img_l.size
    px = img_l.load()
    visited = [[False] * w for _ in range(h)]

    for y in range(h):
        for x in range(w):
            if px[x, y] < threshold and not visited[y][x]:
                comp = []
                q = deque([(x, y)])
                visited[y][x] = True
                while q:
                    cx, cy = q.popleft()
                    comp.append((cx, cy))
                    for nx in (cx - 1, cx, cx + 1):
                        for ny in (cy - 1, cy, cy + 1):
                            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx]:
                                if px[nx, ny] < threshold:
                                    visited[ny][nx] = True
                                    q.append((nx, ny))
                # Remove tiny dust; be slightly stricter near the crop border
                xs = [c[0] for c in comp]
                ys = [c[1] for c in comp]
                near_edge = (
                    min(xs) < edge_margin
                    or max(xs) > w - 1 - edge_margin
                    or min(ys) < edge_margin
                    or max(ys) > h - 1 - edge_margin
                )
                if len(comp) < min_area or (near_edge and len(comp) < 28):
                    for cx, cy in comp:
                        px[cx, cy] = 255
    return img_l


def tight_crop_and_pad(img_l, pad=20, threshold=220):
    """Tight-crop around dark ink and add uniform white padding."""
    inv = ImageOps.invert(img_l).point(lambda p: 255 if p > (255 - threshold) else 0)
    bbox = inv.getbbox()
    if bbox:
        img_l = img_l.crop(bbox)
    canvas = Image.new("L", (img_l.width + pad * 2, img_l.height + pad * 2), 255)
    canvas.paste(img_l, (pad, pad))
    return canvas


def extract_engravings():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        subprocess.run(
            ["pdfimages", "-png", "-f", "40", "-l", "44", PDF_FILE, os.path.join(tmpdir, "raw")],
            check=True,
        )
        raw_files = sorted(
            os.path.join(tmpdir, f) for f in os.listdir(tmpdir) if f.endswith(".png")
        )
        if len(raw_files) != 5:
            raise RuntimeError(f"Expected 5 raw page images, got {len(raw_files)}")

        pages = [Image.open(rf).convert("L") for rf in raw_files]

        for raw_idx, box, out_name, caption in ENGRAVINGS:
            crop = pages[raw_idx].crop(box).copy()
            # Ensure pure white background / dark ink from 1-bit scan
            crop = crop.point(lambda p: 0 if p < 160 else 255)
            # Clean tiny stray dust specks
            crop = remove_small_specks(crop, threshold=160, min_area=9, edge_margin=10)
            # Tight crop and add clean margin
            crop = tight_crop_and_pad(crop, pad=18)

            # Upscale 2x smoothly with crisp contrast for high-DPI e-ink screens, capped at 720 px
            w, h = crop.size
            scale = min(2.0, 720.0 / max(w, h))
            if scale > 1.05:
                new_size = (round(w * scale), round(h * scale))
                crop = crop.resize(new_size, Image.Resampling.LANCZOS)
                # Slightly sharpen black/white levels while keeping clean antialiasing
                crop = crop.point(lambda p: 255 if p > 235 else (0 if p < 30 else p))

            out_path = os.path.join(ASSETS_DIR, out_name)
            crop.save(out_path, format="PNG", optimize=True)
            print(f"Saved {out_name:28s} {crop.size[0]:3d}x{crop.size[1]:3d} px  ({os.path.getsize(out_path):6d} B)  — {caption}")


def generate_cover():
    """Generate a faithful clean recreation of the original 1876 title page (PDF p. 6)."""
    svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="2400" viewBox="0 0 1600 2400">
  <defs>
    <style type="text/css">
      .ink { font-family: 'Noto Serif', 'P052', 'Liberation Serif', Georgia, serif; fill: #111111; text-anchor: middle; }
    </style>
  </defs>

  <!-- Pure white paper background matching original 1876 title page -->
  <rect x="0" y="0" width="1600" height="2400" fill="#ffffff"/>

  <!-- Main title -->
  <text x="800" y="310" class="ink" font-size="72" font-weight="400" letter-spacing="5">RITES ET CÉRÉMONIES</text>
  <text x="800" y="475" class="ink" font-size="34" font-weight="400" letter-spacing="6">DE</text>
  <text x="800" y="645" class="ink" font-size="66" font-weight="400" letter-spacing="4">L’ÉGLISE ARMÉNIENNE</text>

  <!-- Author block -->
  <text x="800" y="825" class="ink" font-size="28" font-weight="400" letter-spacing="5">PAR</text>
  <text x="800" y="975" class="ink" font-size="54" font-weight="700" letter-spacing="3.5">P. JACQUES Dʳ. ISSAVERDENZ</text>
  <text x="800" y="1085" class="ink" font-size="26" font-weight="400" letter-spacing="3">MEMBRE DE L’ACADÉMIE ARMÉNIENNE</text>
  <text x="800" y="1150" class="ink" font-size="26" font-weight="400" letter-spacing="3">DES MEKHITHARISTES</text>

  <!-- Centered double horizontal rule (matching 1876 scan) -->
  <line x1="585" y1="1475" x2="1015" y2="1475" stroke="#111111" stroke-width="3.5"/>
  <line x1="585" y1="1484" x2="1015" y2="1484" stroke="#111111" stroke-width="1.5"/>

  <!-- Publisher imprint -->
  <text x="800" y="1875" class="ink" font-size="46" font-weight="400" letter-spacing="8">VENISE</text>
  <text x="800" y="1965" class="ink" font-size="29" font-weight="400" letter-spacing="2.2">IMPRIMERIE ARMÉNIENNE DE SAINT-LAZARE</text>
  <line x1="767" y1="2032" x2="833" y2="2032" stroke="#111111" stroke-width="2"/>
  <text x="800" y="2115" class="ink" font-size="44" font-weight="400" letter-spacing="4">1876</text>
</svg>
"""
    os.makedirs(ASSETS_DIR, exist_ok=True)
    svg_path = os.path.join(ASSETS_DIR, "cover.svg")
    png_path = os.path.join(ASSETS_DIR, "cover.png")
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)
    subprocess.run(
        ["rsvg-convert", "-w", "1600", "-h", "2400", svg_path, "-o", png_path],
        check=True,
    )
    os.remove(svg_path)
    print(f"Saved cover.png                  1600x2400 px ({os.path.getsize(png_path):7d} B)")


if __name__ == "__main__":
    extract_engravings()
    generate_cover()
