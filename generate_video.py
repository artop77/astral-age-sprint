#!/usr/bin/env python3
"""Astral Age Sprint — procedural pilot generator (original work).

Builds 8 distinct 1080x1920 stills with PIL/numpy (nebula airbrush, chrome
geometry, glowing sigils, one hooded chrome-masked traveller), animates each
still for 6 s with ffmpeg zoompan, concatenates them into a 48 s vertical
video, and mixes an original synth pad soundtrack. No stock, no borrowed art.
"""
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
FPS = 30
SHOT_LEN = 6
N_SHOTS = 8
DURATION = SHOT_LEN * N_SHOTS  # 48 s
HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = os.path.join(HERE, ".frames")

MAGENTA = (255, 64, 178)
TEAL = (45, 226, 216)
VIOLET = (150, 80, 255)
GOLD = (255, 205, 110)
CHROME = (210, 220, 235)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vertical_gradient(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    top_a = np.array(top, dtype=float)
    bot_a = np.array(bottom, dtype=float)
    arr = top_a + (bot_a - top_a) * t
    arr = np.repeat(np.repeat(arr, W, axis=1), 1, axis=2)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def nebula_clouds(base, seed, blobs):
    """Soft airbrushed nebula blobs composited additively."""
    rng = random.Random(seed)
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(blobs):
        cx = rng.randint(-150, W + 150)
        cy = rng.randint(-100, H + 100)
        rx = rng.randint(180, 520)
        ry = rng.randint(140, 420)
        col = rng.choice([MAGENTA, TEAL, VIOLET, (255, 110, 90), (90, 120, 255)])
        strength = rng.randint(28, 70)
        col = tuple(min(255, c * strength // 100) for c in col)
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
    layer = layer.filter(ImageFilter.GaussianBlur(90))
    base_rgb = np.asarray(base.convert("RGB"), dtype=int)
    merged = np.clip(base_rgb + np.asarray(layer, dtype=int), 0, 255).astype(np.uint8)
    return Image.fromarray(merged, "RGB").convert("RGBA")


def starfield(img, seed, count=420):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(count):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        r = rng.choice([1, 1, 1, 2, 2, 3])
        b = rng.randint(120, 255)
        col = rng.choice([(255, 255, 255), (255, 220, 240), (200, 245, 255), GOLD])
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (b,))
        if r == 3:  # cross sparkle
            d.line([x - 8, y, x + 8, y], fill=col + (140,), width=1)
            d.line([x, y - 8, x, y + 8], fill=col + (140,), width=1)
    return img


def glow_layer(size, draw_fn, blur=18):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    return layer.filter(ImageFilter.GaussianBlur(blur))


def chrome_ring(d, cx, cy, rx, ry, width=10, alpha=235):
    """Metallic ellipse ring: several offset strokes in grey/silver/teal."""
    for k, col in enumerate([(40, 45, 60), (190, 200, 220), (240, 250, 255),
                             (120, 200, 210), (230, 240, 250)]):
        off = k * 2 - 4
        d.ellipse([cx - rx + off, cy - ry + off, cx + rx + off, cy + ry + off],
                  outline=col + (alpha,), width=max(2, width - k))


def sigil(d, cx, cy, r, color, alpha=255):
    """Glowing rune circle: outer ring, inner polygon, radial ticks, glyph dots."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (alpha,), width=5)
    d.ellipse([cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72],
              outline=color + (int(alpha * 0.8),), width=3)
    n = 8
    pts = []
    for k in range(n):
        a = math.pi * 2 * k / n - math.pi / 2
        pts.append((cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a)))
    d.polygon(pts, outline=color + (int(alpha * 0.9),))
    for k in range(12):
        a = math.pi * 2 * k / 12
        x1, y1 = cx + r * 0.78 * math.cos(a), cy + r * 0.78 * math.sin(a)
        x2, y2 = cx + r * 0.95 * math.cos(a), cy + r * 0.95 * math.sin(a)
        d.line([x1, y1, x2, y2], fill=color + (alpha,), width=4)
    for k in range(6):
        a = math.pi * 2 * k / 6 + 0.3
        gx, gy = cx + r * 0.45 * math.cos(a), cy + r * 0.45 * math.sin(a)
        d.ellipse([gx - 7, gy - 7, gx + 7, gy + 7], fill=color + (alpha,))


def draw_traveller(img, cx, feet_y, scale=1.0, transformed=False, staff=True):
    """Hooded traveller: dark cloak, chrome mask with glowing eyes, sigil staff.

    Original character drawn from primitives; scale ~1.0 is ~700 px tall.
    """
    s = scale
    # soft halo behind figure
    halo = glow_layer(img.size, lambda d: d.ellipse(
        [cx - 260 * s, feet_y - 900 * s, cx + 260 * s, feet_y - 100 * s],
        fill=(255, 90, 190, 90) if not transformed else (255, 220, 130, 110)), blur=60)
    img.alpha_composite(halo)
    d = ImageDraw.Draw(img, "RGBA")
    cloak_top = feet_y - 640 * s
    cloak_col = (24, 18, 46, 255)
    edge = (150, 80, 200, 255) if not transformed else (255, 210, 120, 255)
    # cloak body: tapered robe with wavy hem
    hem_y = feet_y
    d.polygon([(cx - 58 * s, cloak_top + 60 * s), (cx + 58 * s, cloak_top + 60 * s),
               (cx + 150 * s, hem_y - 20 * s), (cx + 110 * s, hem_y),
               (cx + 55 * s, hem_y - 14 * s), (cx, hem_y + 6 * s),
               (cx - 55 * s, hem_y - 14 * s), (cx - 110 * s, hem_y),
               (cx - 150 * s, hem_y - 20 * s)], fill=cloak_col)
    # cloak rim light
    d.line([(cx + 58 * s, cloak_top + 60 * s), (cx + 150 * s, hem_y - 20 * s)],
           fill=edge, width=max(3, int(5 * s)))
    d.line([(cx - 58 * s, cloak_top + 60 * s), (cx - 150 * s, hem_y - 20 * s)],
           fill=edge, width=max(3, int(5 * s)))
    # hood
    hy = cloak_top
    d.ellipse([cx - 105 * s, hy - 30 * s, cx + 105 * s, hy + 150 * s], fill=(16, 12, 34, 255))
    d.polygon([(cx - 105 * s, hy + 40 * s), (cx, hy - 95 * s), (cx + 105 * s, hy + 40 * s)],
              fill=(16, 12, 34, 255))
    d.line([(cx, hy - 95 * s), (cx + 105 * s, hy + 40 * s)], fill=edge, width=max(3, int(4 * s)))
    # chrome mask
    mx, my = cx, hy + 62 * s
    d.ellipse([mx - 62 * s, my - 72 * s, mx + 62 * s, my + 78 * s], fill=(200, 212, 228, 255))
    d.ellipse([mx - 62 * s, my - 72 * s, mx + 62 * s, my + 10 * s], fill=(235, 242, 250, 255))
    d.line([mx - 62 * s, my - 10 * s, mx + 62 * s, my - 10 * s], fill=(120, 130, 150, 255), width=3)
    eye = (255, 240, 130) if transformed else (90, 240, 225)
    d.ellipse([mx - 42 * s, my - 18 * s, mx - 12 * s, my + 2 * s], fill=eye)
    d.ellipse([mx + 12 * s, my - 18 * s, mx + 42 * s, my + 2 * s], fill=eye)
    # glowing eye light
    glow = glow_layer(img.size, lambda g: (
        g.ellipse([mx - 45 * s, my - 22 * s, mx - 9 * s, my + 6 * s], fill=eye + (200,)),
        g.ellipse([mx + 9 * s, my - 22 * s, mx + 45 * s, my + 6 * s], fill=eye + (200,))), blur=12)
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img, "RGBA")
    if transformed:  # crown of light + shoulder chrome
        for k in range(5):
            a = -math.pi / 2 + (k - 2) * 0.35
            x2 = mx + 130 * s * math.cos(a)
            y2 = my - 70 * s + 130 * s * math.sin(a)
            d.line([mx, my - 60 * s, x2, y2], fill=(255, 220, 130, 255), width=max(3, int(5 * s)))
        d.ellipse([mx - 26 * s, my - 128 * s, mx + 26 * s, my - 76 * s], fill=(255, 230, 150, 255))
    if staff:
        sx = cx + 185 * s
        d.line([sx, feet_y - 30 * s, sx, feet_y - 820 * s], fill=(170, 180, 200, 255),
               width=max(4, int(8 * s)))
        orb = (255, 120, 210) if not transformed else (255, 220, 130)
        glow = glow_layer(img.size, lambda g: g.ellipse(
            [sx - 55 * s, feet_y - 900 * s, sx + 55 * s, feet_y - 790 * s], fill=orb + (220,)), blur=22)
        img.alpha_composite(glow)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([sx - 34 * s, feet_y - 878 * s, sx + 34 * s, feet_y - 810 * s], fill=orb)
        d.ellipse([sx - 16 * s, feet_y - 866 * s, sx + 16 * s, feet_y - 826 * s],
                  fill=(255, 255, 255, 255))
        sigil(d, sx, feet_y - 844 * s, 58 * s, GOLD if transformed else TEAL)
    return img


def ground(img, y, col1, col2):
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(0, y), (W, y - 60), (W, H), (0, H)], fill=col1 + (255,))
    for x in range(0, W, 90):
        d.line([x, y + (x % 180), x + 45, H], fill=col2 + (70,), width=2)
    return img


def shot(i):
    """Return one 1080x1920 RGB still for shot index i (0..7)."""
    rng = random.Random(1000 + i)
    if i == 0:    # 1 SUMMON — opening grab: traveller huge, sigil burst
        img = vertical_gradient((12, 6, 40), (70, 10, 60)).convert("RGBA")
        img = nebula_clouds(img, 11, 26)
        img = starfield(img, 21, 520)
        glow = glow_layer(img.size, lambda d: d.ellipse([340, 380, 740, 780], fill=(255, 80, 190, 160)), blur=70)
        img.alpha_composite(glow)
        d = ImageDraw.Draw(img, "RGBA")
        chrome_ring(d, 540, 560, 330, 330, width=12)
        chrome_ring(d, 540, 560, 260, 260, width=7)
        sigil(d, 540, 560, 200, MAGENTA)
        img = ground(img, 1500, (30, 10, 48), (255, 80, 190))
        img = draw_traveller(img, 540, 1560, scale=1.05)
    elif i == 1:  # 2 JOURNEY — small traveller on chrome bridge, teal sky
        img = vertical_gradient((6, 30, 44), (10, 70, 80)).convert("RGBA")
        img = nebula_clouds(img, 22, 24)
        img = starfield(img, 32, 480)
        d = ImageDraw.Draw(img, "RGBA")
        for k, (px, py, pr) in enumerate([(220, 420, 90), (860, 300, 70), (540, 180, 55)]):
            chrome_ring(d, px, py, pr, pr, width=6)
            sigil(d, px, py, pr * 0.55, TEAL)
        # chrome bridge perspective
        d.polygon([(120, 1920), (480, 1150), (600, 1150), (960, 1920)], fill=(60, 70, 95, 255))
        d.polygon([(120, 1920), (480, 1150), (600, 1150), (960, 1920)], outline=(120, 230, 220, 255))
        for t in range(1, 8):
            y = 1150 + t * t * 14
            x1 = 480 - (480 - 120) * t / 8
            x2 = 600 + (960 - 600) * t / 8
            d.line([x1, y, x2, y], fill=(120, 230, 220, 200), width=4)
        img = draw_traveller(img, 540, 1330, scale=0.42)
    elif i == 2:  # 3 PORTAL — giant chrome ring gate
        img = vertical_gradient((20, 8, 55), (8, 40, 70)).convert("RGBA")
        img = nebula_clouds(img, 33, 26)
        img = starfield(img, 43, 500)
        d = ImageDraw.Draw(img, "RGBA")
        glow = glow_layer(img.size, lambda g: g.ellipse([240, 300, 840, 900], fill=(90, 230, 220, 150)), blur=60)
        img.alpha_composite(glow)
        d = ImageDraw.Draw(img, "RGBA")
        chrome_ring(d, 540, 600, 300, 300, width=14)
        chrome_ring(d, 540, 600, 240, 240, width=8)
        sigil(d, 540, 600, 170, TEAL)
        # inner portal swirl
        for k in range(5):
            r = 150 - k * 26
            d.ellipse([540 - r, 600 - r, 540 + r, 600 + r],
                      outline=(255, 120, 200, 200 - k * 30), width=5)
        img = ground(img, 1560, (22, 12, 50), (90, 230, 220))
        img = draw_traveller(img, 540, 1620, scale=0.55, staff=True)
    elif i == 3:  # 4 NEBULA SEA — floating island, magenta clouds
        img = vertical_gradient((40, 8, 55), (90, 20, 70)).convert("RGBA")
        img = nebula_clouds(img, 44, 34)
        img = starfield(img, 54, 460)
        d = ImageDraw.Draw(img, "RGBA")
        # floating chrome islands
        for (ix, iy, iw) in [(180, 900, 260), (760, 700, 200), (420, 420, 150)]:
            d.polygon([(ix - iw, iy), (ix + iw, iy), (ix + iw // 2, iy + 130), (ix - iw // 2, iy + 130)],
                      fill=(70, 60, 110, 255), outline=(255, 120, 200, 220))
            chrome_ring(d, ix, iy - 90, 60, 60, width=5)
        img = ground(img, 1520, (38, 12, 55), (255, 100, 190))
        img = draw_traveller(img, 540, 1580, scale=0.62)
        # staff beam up
        d = ImageDraw.Draw(img, "RGBA")
        d.line([725, 760, 725, 300], fill=(255, 120, 210, 160), width=6)
    elif i == 4:  # 5 STAR CHOIR — glowing orbs + geometry beings
        img = vertical_gradient((8, 10, 48), (30, 60, 90)).convert("RGBA")
        img = nebula_clouds(img, 55, 24)
        img = starfield(img, 65, 520)
        d = ImageDraw.Draw(img, "RGBA")
        orbs = [(200, 500, 95, MAGENTA), (880, 420, 80, TEAL), (540, 300, 70, GOLD),
                (320, 760, 60, VIOLET), (760, 780, 65, (255, 110, 90))]
        for (ox, oy, orad, oc) in orbs:
            glow = glow_layer(img.size, lambda g, ox=ox, oy=oy, orad=orad, oc=oc:
                              g.ellipse([ox - orad, oy - orad, ox + orad, oy + orad], fill=oc + (170,)), blur=30)
            img.alpha_composite(glow)
            d = ImageDraw.Draw(img, "RGBA")
            d.ellipse([ox - orad // 2, oy - orad // 2, ox + orad // 2, oy + orad // 2], fill=oc + (255,))
            d.ellipse([ox - orad // 4, oy - orad // 4, ox + orad // 4, oy - orad // 4], fill=(255, 255, 255, 255))
            sigil(d, ox, oy, orad * 0.9, (255, 255, 255))
        img = ground(img, 1540, (18, 16, 52), (150, 120, 255))
        img = draw_traveller(img, 540, 1600, scale=0.58)
    elif i == 5:  # 6 TRANSFORMATION — traveller mid-air, light burst
        img = vertical_gradient((50, 10, 70), (10, 20, 60)).convert("RGBA")
        img = nebula_clouds(img, 66, 28)
        img = starfield(img, 76, 540)
        # radial burst
        burst = glow_layer(img.size, lambda d: d.ellipse([290, 640, 790, 1140], fill=(255, 210, 120, 200)), blur=80)
        img.alpha_composite(burst)
        d = ImageDraw.Draw(img, "RGBA")
        for k in range(12):
            a = math.pi * 2 * k / 12
            d.line([540 + 180 * math.cos(a), 890 + 180 * math.sin(a),
                    540 + 520 * math.cos(a), 890 + 520 * math.sin(a)],
                   fill=(255, 220, 140, 170), width=5)
        chrome_ring(d, 540, 890, 300, 300, width=10)
        sigil(d, 540, 890, 210, GOLD)
        img = draw_traveller(img, 540, 1150, scale=0.85, transformed=True)
    elif i == 6:  # 7 RETURN PATH — dawn gradient, walking home
        img = vertical_gradient((60, 20, 70), (140, 70, 40)).convert("RGBA")
        img = nebula_clouds(img, 77, 22)
        img = starfield(img, 87, 380)
        d = ImageDraw.Draw(img, "RGBA")
        # rising sun disc (chrome + gold)
        d.ellipse([390, 480, 690, 780], fill=(255, 205, 110, 255))
        chrome_ring(d, 540, 630, 170, 170, width=8)
        for k in range(8):
            a = math.pi * 2 * k / 8
            d.line([540 + 190 * math.cos(a), 630 + 190 * math.sin(a),
                    540 + 240 * math.cos(a), 630 + 240 * math.sin(a)], fill=GOLD + (220,), width=6)
        img = ground(img, 1500, (45, 20, 55), (255, 190, 110))
        d = ImageDraw.Draw(img, "RGBA")
        d.polygon([(300, 1920), (500, 1180), (580, 1180), (780, 1920)], fill=(80, 60, 90, 255),
                  outline=(255, 190, 110, 200))
        img = draw_traveller(img, 540, 1420, scale=0.5)
    else:        # 8 HOMECOMING — traveller returns, transformed, sigil halo
        img = vertical_gradient((14, 8, 46), (80, 14, 66)).convert("RGBA")
        img = nebula_clouds(img, 88, 28)
        img = starfield(img, 98, 560)
        glow = glow_layer(img.size, lambda d: d.ellipse([330, 360, 750, 780], fill=(255, 200, 110, 170)), blur=70)
        img.alpha_composite(glow)
        d = ImageDraw.Draw(img, "RGBA")
        chrome_ring(d, 540, 560, 340, 340, width=12)
        chrome_ring(d, 540, 560, 265, 265, width=7)
        sigil(d, 540, 560, 205, GOLD)
        img = ground(img, 1500, (34, 12, 52), (255, 200, 110))
        img = draw_traveller(img, 540, 1560, scale=1.05, transformed=True)
    return img.convert("RGB")


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def build_video():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    stills = []
    for i in range(N_SHOTS):
        p = os.path.join(FRAMES_DIR, f"shot-{i}.png")
        shot(i).save(p)
        stills.append(p)
        print(f"shot {i + 1}/8 -> {p}", flush=True)
    # animate each still with a slow zoom, 6 s each
    parts = []
    for i, p in enumerate(stills):
        out = os.path.join(FRAMES_DIR, f"part-{i}.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", p,
             "-vf", f"zoompan=z='min(zoom+0.0006,1.18)':d={SHOT_LEN * FPS}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps={FPS}",
             "-t", str(SHOT_LEN), "-c:v", "libx264", "-pix_fmt", "yuv420p", out])
        parts.append(out)
    lst = os.path.join(FRAMES_DIR, "concat.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    video_only = os.path.join(FRAMES_DIR, "video-only.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
         "-c", "copy", video_only])
    # original synth soundtrack: layered sine pads + soft noise shimmer
    audio = os.path.join(FRAMES_DIR, "audio.m4a")
    run(["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", f"sine=frequency=110:duration={DURATION}",
         "-f", "lavfi", "-i", f"sine=frequency=164.81:duration={DURATION}",
         "-f", "lavfi", "-i", f"sine=frequency=220:duration={DURATION}",
         "-f", "lavfi", "-i", f"sine=frequency=277.18:duration={DURATION}",
         "-f", "lavfi", "-i", f"anoisesrc=color=pink:duration={DURATION}:amplitude=0.05",
         "-filter_complex",
         "[0]volume=0.16[ a];[1]volume=0.12[b];[2]volume=0.10[c];[3]volume=0.07[d];"
         "[4]lowpass=f=1200,volume=0.35[e];"
         "[a][b][c][d][e]amix=inputs=5:duration=longest,"
         "afade=t=in:st=0:d=3,afade=t=out:st=45:d=3,alimiter=limit=0.9",
         "-c:a", "aac", "-b:a", "128k", audio])
    out = os.path.join(HERE, "video.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", video_only, "-i", audio,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy",
         "-shortest", out])
    print("wrote", out, flush=True)


if __name__ == "__main__":
    build_video()
