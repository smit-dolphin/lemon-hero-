"""Generates the painterly, tileable textures for the new forest level.

Run from the repo root:  python3 prototype/art_source/make_forest_textures.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "assets/textures/forest"
OUT.mkdir(parents=True, exist_ok=True)


def tile_noise(size, cells_x, cells_y, seed, octaves=4, persistence=0.5):
    """Periodic value noise in [0, 1], built from wrapped bicubic grids."""
    rng = np.random.default_rng(seed)
    total = np.zeros((size, size), np.float32)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        cx = max(1, int(cells_x * (2 ** o)))
        cy = max(1, int(cells_y * (2 ** o)))
        grid = rng.random((cy, cx)).astype(np.float32)
        tiled = np.tile(grid, (3, 3))
        img = Image.fromarray((tiled * 255).astype(np.uint8)).resize(
            (3 * size, 3 * size), Image.BICUBIC)
        arr = np.asarray(img, np.float32)[size:2 * size, size:2 * size] / 255.0
        total += arr * amp
        norm += amp
        amp *= persistence
    return total / norm


def mix_palette(t, stops):
    """Map a [0,1] array through a list of (position, (r,g,b)) stops."""
    out = np.zeros(t.shape + (3,), np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        m = (t >= p0) & (t <= p1)
        f = np.clip((t - p0) / max(p1 - p0, 1e-5), 0, 1)
        for k in range(3):
            out[..., k] = np.where(m, c0[k] + (c1[k] - c0[k]) * f, out[..., k])
    return np.clip(out, 0, 255)


def save(arr, name, mode="RGB"):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode).save(OUT / name)
    print("wrote", name)


def make_moss(name, size=512, bright=1.0, seed=1):
    n = tile_noise(size, 4, 4, seed, 5)
    n2 = tile_noise(size, 10, 10, seed + 10, 4, 0.6)
    n3 = tile_noise(size, 32, 32, seed + 20, 3, 0.65)
    t = np.clip(n * 0.55 + n2 * 0.3 + n3 * 0.15, 0, 1)
    col = mix_palette(t, [
        (0.00, (26, 36, 20)),
        (0.32, (48, 66, 30)),
        (0.55, (76, 96, 42)),
        (0.74, (98, 116, 52)),
        (0.90, (122, 134, 64)),
        (1.00, (142, 146, 80)),
    ]) * bright
    # little bright leaf flecks
    rng = np.random.default_rng(seed + 3)
    flecks = np.zeros((size, size), np.float32)
    for _ in range(size * 14):
        y = rng.integers(0, size)
        x = rng.integers(0, size)
        flecks[y, x] = rng.uniform(0.35, 1.0)
    flecks = np.asarray(Image.fromarray((flecks * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(0.6)), np.float32) / 255.0
    col = col + flecks[..., None] * np.array([80, 96, 42], np.float32)
    # a few dark earthy gaps
    gaps = tile_noise(size, 7, 7, seed + 50, 3, 0.6)
    dirt = np.clip((gaps - 0.62) * 5.0, 0, 1)[..., None]
    col = col * (1 - dirt * 0.6) + np.array([74, 58, 37], np.float32) * dirt * 0.6
    save(col, name)


def make_rock(name, size=512, seed=5, mossy=True):
    n = tile_noise(size, 4, 4, seed, 4)
    n2 = tile_noise(size, 12, 12, seed + 4, 4, 0.6)
    ridge = np.abs(tile_noise(size, 6, 3, seed + 8, 4) - 0.5) * 2
    crack = np.clip(1.0 - ridge * 7.0, 0, 1)
    t = np.clip(n * 0.5 + n2 * 0.5, 0, 1)
    col = mix_palette(t, [
        (0.00, (38, 39, 36)),
        (0.28, (66, 65, 58)),
        (0.52, (92, 88, 76)),
        (0.74, (114, 109, 94)),
        (0.92, (136, 132, 114)),
        (1.00, (152, 146, 126)),
    ])
    col *= (1.0 - crack[..., None] * 0.45)
    if mossy:
        m = tile_noise(size, 5, 5, seed + 21, 4, 0.55)
        m = np.clip((m - 0.52) * 3.2, 0, 1) * 0.75
        mcol = mix_palette(tile_noise(size, 9, 9, seed + 25, 3),
                           [(0.0, (30, 48, 24)), (0.55, (60, 82, 36)), (1.0, (96, 112, 50))])
        col = col * (1 - m[..., None]) + mcol * m[..., None]
    save(col, name)


def make_bark(name, size=256, seed=31):
    # vertical fibres: many cells in x, few in y
    n = tile_noise(size, 18, 3, seed, 3)
    n2 = tile_noise(size, 30, 4, seed + 5, 3, 0.6)
    ridge = np.clip(np.abs(n - 0.5) * 4.0, 0, 1)
    t = np.clip(n * 0.55 + n2 * 0.45, 0, 1)
    col = mix_palette(t, [
        (0.00, (24, 19, 15)),
        (0.3, (44, 34, 26)),
        (0.55, (66, 52, 37)),
        (0.78, (86, 68, 48)),
        (1.00, (108, 88, 62)),
    ])
    col *= (0.7 + 0.3 * ridge[..., None])
    save(col, name)


def make_needles(name, size=512, seed=41):
    n = tile_noise(size, 5, 5, seed, 4)
    n2 = tile_noise(size, 22, 22, seed + 4, 3, 0.7)
    n3 = tile_noise(size, 48, 48, seed + 8, 2, 0.7)
    t = np.clip(n * 0.45 + n2 * 0.35 + n3 * 0.2, 0, 1)
    col = mix_palette(t, [
        (0.00, (14, 25, 17)),
        (0.28, (26, 43, 25)),
        (0.52, (40, 61, 33)),
        (0.74, (58, 80, 42)),
        (0.90, (82, 102, 54)),
        (1.00, (106, 122, 68)),
    ])
    save(col, name)


def make_planks(name, size=512, seed=61, dark=False):
    rows = 8
    ph = size // rows
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (size, size))
    arr = np.asarray(img, np.float32).copy()
    n = tile_noise(size, 4, 32, seed, 3)  # stretched horizontally grain
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((size, size)), np.float32) / 255
    if dark:
        stops = [(0.0, (25, 31, 31)), (0.35, (45, 54, 52)), (0.65, (64, 73, 67)), (0.85, (82, 89, 78)), (1.0, (102, 102, 86))]
    else:
        stops = [(0.0, (42, 31, 21)), (0.3, (72, 54, 35)), (0.58, (104, 80, 52)), (0.8, (130, 102, 66)), (1.0, (152, 122, 80))]
    base = mix_palette(n, stops)
    for r in range(rows):
        y0 = r * ph
        shade = rng.uniform(0.78, 1.12)
        arr[y0:y0 + ph] = base[y0:y0 + ph] * shade
        # dark seam between boards
        arr[y0:y0 + max(2, ph // 22)] *= 0.32
        # subtle bright lip below seam
        arr[y0 + max(2, ph // 22):y0 + max(4, ph // 11)] *= 1.12
        # board end joints
        x0 = int(rng.integers(0, size))
        x1 = (x0 + rng.integers(size // 4, size // 2)) % size
        for x in (x0, x1):
            arr[y0:y0 + ph, x:x + 2] *= 0.4
    save(arr, name)


def make_shingles(name, size=512, seed=71, mauve=True):
    rows, cols = 8, 8
    rh = size // rows
    cw = size // cols
    rng = np.random.default_rng(seed)
    arr = np.zeros((size, size, 3), np.float32)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    for r in range(rows):
        y0 = r * rh
        offset = (cw // 2) if r % 2 else 0
        for c in range(-1, cols + 1):
            x0 = c * cw + offset
            # local shingle coordinates
            lx = (xx - x0) % size
            ly = (yy - y0) % size
            m = (lx < cw) & (ly < rh)
            # scalloped lower edge (ellipse)
            cx = cw * 0.5
            sc = ((lx - cx) / (cw * 0.5)) ** 2 + ((ly - rh * 0.78) / (rh * 0.52)) ** 2
            inside = sc <= 1.0
            m2 = m & inside
            if mauve:
                base = np.array([104, 61, 70], np.float32) + rng.uniform(-22, 22, 3)
                lip = np.array([146, 92, 98], np.float32) + rng.uniform(-15, 15, 3)
                edge = np.array([46, 25, 31], np.float32)
            else:
                base = np.array([54, 63, 64], np.float32) + rng.uniform(-16, 16, 3)
                lip = np.array([86, 94, 86], np.float32) + rng.uniform(-12, 12, 3)
                edge = np.array([22, 27, 26], np.float32)
            # vertical gradient darker at top, lighter lip at bottom
            g = np.clip(ly / rh, 0, 1)
            col = base[None, None, :] * (0.72 + 0.38 * g[..., None]) + lip * (0.15 * (g ** 3)[..., None])
            # dark rim near lower edge
            rim = np.clip((sc - 0.72) / 0.28, 0, 1) ** 1.5
            col = col * (1 - rim[..., None] * 0.65) + edge * rim[..., None] * 0.65
            # dark gap edges left/right/top
            gap = np.clip(1.0 - np.minimum(lx, cw - lx) / 2.5, 0, 1) + np.clip(1.0 - ly / 3.0, 0, 1)
            col *= (1 - np.clip(gap, 0, 1) * 0.55)[..., None]
            arr = np.where(m2[..., None], col, arr)
    # subtle grain noise
    n = tile_noise(size, 16, 16, seed + 40, 3, 0.6)[..., None]
    arr *= (0.9 + 0.2 * n)
    save(arr, name)


def make_dirt_path(name="dirt_path.png", size=512, seed=91):
    n = tile_noise(size, 5, 5, seed, 4)
    n2 = tile_noise(size, 18, 18, seed + 3, 3, 0.65)
    t = np.clip(n * 0.55 + n2 * 0.45, 0, 1)
    col = mix_palette(t, [
        (0.0, (38, 29, 20)),
        (0.3, (68, 53, 36)),
        (0.55, (94, 76, 52)),
        (0.78, (120, 100, 70)),
        (1.0, (146, 126, 92)),
    ])
    rng = np.random.default_rng(seed + 5)
    for _ in range(140):
        x = rng.integers(0, size)
        y = rng.integers(0, size)
        r = rng.integers(1, 4)
        c = rng.uniform(80, 160)
        y0, y1 = max(0, y - r), min(size, y + r + 1)
        x0, x1 = max(0, x - r), min(size, x + r + 1)
        col[y0:y1, x0:x1] = col[y0:y1, x0:x1] * 0.4 + np.array([c, c * 0.9, c * 0.75]) * 0.6
    # alpha fades out irregularly on left/right edges
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    edge_n = tile_noise(size, 8, 6, seed + 11, 3)
    edge = np.minimum(u, 1 - u) + (edge_n - 0.5) * 0.12
    alpha = np.clip(edge / 0.09, 0, 1) ** 1.4
    rgba = np.dstack([np.clip(col, 0, 255), alpha * 255])
    save(rgba, name, "RGBA")


def make_mist(name="mist_puff.png", size=256, seed=101):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    p = np.sqrt(((xx - size / 2) / (size / 2)) ** 2 + ((yy - size / 2) / (size / 2)) ** 2)
    n = tile_noise(size, 4, 4, seed, 4)
    n2 = tile_noise(size, 9, 9, seed + 7, 3)
    a = np.clip(1.0 - p + (n - 0.5) * 0.55 + (n2 - 0.5) * 0.25, 0, 1)
    a = np.clip(a * 1.8, 0, 1) ** 1.7
    white = np.ones((size, size, 3), np.float32) * 255
    save(np.dstack([white, a * 255]), name, "RGBA")


def make_zone_marker(name="zone_marker.png", size=512):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    p = np.sqrt(((xx - size / 2) / (size / 2)) ** 2 + ((yy - size / 2) / (size / 2)) ** 2)
    n = tile_noise(size, 5, 5, 77, 4)
    wob = p + (n - 0.5) * 0.07
    ring = np.exp(-((wob - 0.62) / 0.025) ** 2) * 0.85
    ring2 = np.exp(-((wob - 0.73) / 0.012) ** 2) * 0.45
    inner = np.clip(1.0 - wob / 0.60, 0, 1) ** 1.3 * (0.18 + 0.20 * n)
    # little dashes around the ring
    ang = np.arctan2(yy - size / 2, xx - size / 2)
    dash = (np.sin(ang * 18.0) > 0.2).astype(np.float32) * np.exp(-((wob - 0.80) / 0.022) ** 2) * 0.5
    a = np.clip(inner + ring + ring2 + dash, 0, 1)
    a *= np.clip((0.95 - wob) / 0.06, 0, 1)
    white = np.ones((size, size, 3), np.float32) * 255
    save(np.dstack([white, a * 255]), name, "RGBA")


make_moss("ground_moss.png", 1024, bright=0.95, seed=11)
make_moss("cliff_moss.png", 512, bright=1.12, seed=16)
make_rock("cliff_rock.png", 512, seed=5, mossy=True)
make_bark("pine_bark.png", 256, seed=31)
make_needles("pine_needles.png", 512, seed=41)
make_planks("wood_planks.png", 512, seed=61, dark=False)
make_planks("roof_dark.png", 512, seed=67, dark=True)
make_shingles("roof_shingle.png", 512, seed=71, mauve=True)
make_dirt_path()
make_mist()
make_zone_marker()
print("Forest textures written to", OUT)
