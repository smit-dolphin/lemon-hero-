"""Cuts Bhakharvadi and Masala Cup packet art from their sheets (Pillow + numpy).

The flat face is painted out because the 3D face parts sit there.
Run first, then build_namkeen_reskins.py in Blender.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parents[1]
SHEETS = BASE.parent / "charecters"
OUT = BASE / "art_source/namkeen"

# Boxes are in sheet pixels, measured on an image `width` pixels wide.
PACKETS = {
    "bhakharvadi": {"sheet": "bhakharvadi_sheet.jpg", "width": 1344,
        "front": (92, 196, 348, 570), "back": (683, 196, 942, 570),
        "face": [(138, 340, 302, 408), (166, 400, 270, 445)]},
    "masala_cup": {"sheet": "masala_cup.jpg", "width": 2576,
        "front": (180, 388, 690, 1115), "back": (1322, 388, 1828, 1115),
        "face": [(284, 668, 586, 800), (368, 780, 500, 848)]},
}


def harmonic_inpaint(img: np.ndarray, mask: np.ndarray, iterations: int = 700) -> np.ndarray:
    """Fill masked pixels by relaxing towards the surrounding colours."""
    out = img.astype(np.float32).copy()
    ring = np.zeros(mask.shape, bool)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        ring |= np.roll(mask, (dy, dx), axis=(0, 1))
    ring &= ~mask
    mean = out[ring].mean(axis=0)
    out[mask] = mean
    for _ in range(iterations):
        avg = (np.roll(out, 1, 0) + np.roll(out, -1, 0)
               + np.roll(out, 1, 1) + np.roll(out, -1, 1)) * 0.25
        out[mask] = avg[mask]
    return out


def fill_sides(image: Image.Image, margin: int = 6) -> Image.Image:
    """Replaces the grey sheet background beside the pinched packet with packet colour."""
    a = np.array(image)
    packet = (a.max(axis=2).astype(int) - a.min(axis=2)) > 60
    for row, solid in zip(a, packet):
        columns = np.flatnonzero(solid)
        if columns.size:
            left = min(columns[0] + margin, a.shape[1] - 1)
            right = max(columns[-1] - margin, 0)
            row[:left] = row[left]
            row[right:] = row[right]
    # The drawn arms overlap the lower sides; the 3D arms replace them.
    h, w = a.shape[:2]
    rows, edge = slice(h // 2, int(h * 0.93)), int(w * 0.1)
    a[rows, :edge] = a[rows, edge:edge + 1]
    a[rows, -edge:] = a[rows, -edge - 1:-edge]
    return Image.fromarray(a)


def inset(image: Image.Image, side: float = 0.06) -> Image.Image:
    """Narrows the art so lettering does not wrap round the packet's sides."""
    pad = round(image.width * side)
    narrow = np.array(image.resize((image.width - 2 * pad, image.height), Image.LANCZOS))
    return Image.fromarray(np.pad(narrow, ((0, 0), (pad, pad), (0, 0)), mode="edge"))


OUT.mkdir(exist_ok=True)
(OUT / ".gdignore").touch()
for name, p in PACKETS.items():
    sheet = Image.open(SHEETS / p["sheet"]).convert("RGB")
    k = sheet.width / p["width"]
    scaled = lambda box: tuple(round(v * k) for v in box)
    # Inpaint at sheet-measurement size so large sheets stay quick.
    small = sheet.resize((p["width"], round(sheet.height / k)), Image.LANCZOS)
    mask = Image.new("1", small.size)
    for box in p["face"]:
        ImageDraw.Draw(mask).rounded_rectangle(box, 24, fill=1)
    x0, y0, x1, y1 = p["front"]
    pixels = np.array(small.crop(p["front"]))
    hole = np.array(mask.crop(p["front"]))
    filled = harmonic_inpaint(pixels, hole, 1500)
    front = Image.fromarray(np.clip(filled, 0, 255).astype(np.uint8))
    inset(fill_sides(front.resize((1024, 1024), Image.LANCZOS))).save(OUT / f"{name}_front.png")
    fill_sides(sheet.crop(scaled(p["back"])).resize((1024, 1024), Image.LANCZOS)).save(OUT / f"{name}_back.png")
