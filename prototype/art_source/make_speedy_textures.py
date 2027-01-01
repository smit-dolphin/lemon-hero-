"""Cuts front/back packet textures from the Speedy Noodles sheet and cleans them.

The front reference shows the eyes, brows and mouth modelled as separate 3D
parts, so those pixels are painted out here; the 3D face parts sit in their
place. Run with plain Python (Pillow + numpy):

    python3 art_source/make_speedy_textures.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parent
SHEET = ROOT / "charecters/speedy_noodles_sheet.png"
OUT = BASE / "assets/textures"
OUT.mkdir(parents=True, exist_ok=True)

# Inner printed area of the packet in the reference sheet (442 x 222 px).
FRONT_BOX = (116, 76, 558, 298)
BACK_BOX = (116, 438, 558, 660)
TEX_SIZE = (1024, 512)

# Face feature rectangles in sheet pixels -> painted with surrounding yellow.
FACE_MASKS = (
    (271, 124, 323, 190),   # viewer-left brow + eye
    (352, 124, 406, 187),   # viewer-right brow + eye
    (309, 190, 372, 214),   # smile + fang
)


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


def make_clean_crop(box, clean_face=False):
    sheet = Image.open(SHEET).convert("RGB")
    crop = sheet.crop(box)
    if clean_face:
        arr = np.array(crop)
        mask = np.zeros(arr.shape[:2], bool)
        for x0, y0, x1, y1 in FACE_MASKS:
            mask[y0 - box[1]:y1 - box[1], x0 - box[0]:x1 - box[0]] = True
        arr = harmonic_inpaint(arr, mask)
        crop = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return crop.resize(TEX_SIZE, Image.LANCZOS)


def make_bump_roughness():
    rng = np.random.default_rng(22)
    w, h = TEX_SIZE
    # Soft packaging crinkles: blend a few noise scales.
    noise = np.zeros((h, w), np.float32)
    for scale, amp in ((48, 0.5), (18, 0.3), (7, 0.2)):
        small = rng.random((max(2, h // scale), max(2, w // scale))).astype(np.float32)
        layer = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        noise += np.array(layer, np.float32) / 255.0 * amp
    noise = (noise - noise.min()) / (noise.max() - noise.min())

    # Bump: mostly smooth film with faint crinkles and puffed centre.
    x = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    y = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    puff = np.clip(1.0 - 0.55 * x ** 4 - 0.35 * y ** 4, 0, 1)
    bump = 0.5 + 0.10 * (noise - 0.5) + 0.10 * puff
    Image.fromarray((np.clip(bump, 0, 1) * 255).astype(np.uint8)).save(OUT / "speedy_noodles_bump.png")

    # Roughness: glossy printed film, slightly rougher in the crinkles.
    rough = np.clip(0.26 + 0.10 * (noise - 0.5), 0.1, 0.6)
    Image.fromarray((rough * 255).astype(np.uint8)).save(OUT / "speedy_noodles_roughness.png")


def make_cured():
    """Healthy green replacement packet front (Veggie Poha)."""
    w, h = TEX_SIZE
    img = Image.new("RGB", (w, h), (74, 168, 82))
    px = np.array(img, np.float32)
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    shade = 1.0 - 0.22 * ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) + 0.03 * rng.standard_normal((h, w))
    px *= shade[..., None]
    img = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    big = ImageFont.truetype(font_path, 120)
    mid = ImageFont.truetype(font_path, 72)
    d.rounded_rectangle((180, 92, 844, 300), 110, fill=(250, 246, 224), outline=(38, 112, 52), width=10)
    d.text((256, 196), "VEGGIE", font=big, fill=(40, 128, 58), anchor="lm")
    d.text((700, 196), "POHA", font=big, fill=(40, 128, 58), anchor="lm")
    d.rounded_rectangle((250, 334, 774, 448), 48, fill=(38, 118, 58))
    d.text((512, 391), "2-MIN  POHA", font=mid, fill=(250, 246, 224), anchor="mm")
    img.save(OUT / "speedy_noodles_cured.png")


make_clean_crop(FRONT_BOX, clean_face=True).save(OUT / "speedy_noodles_front.png")
make_clean_crop(BACK_BOX, clean_face=False).save(OUT / "speedy_noodles_back.png")
make_bump_roughness()
make_cured()
print("Wrote Speedy Noodles textures to", OUT)
