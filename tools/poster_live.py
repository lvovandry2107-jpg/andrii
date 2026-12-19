#!/usr/bin/env python3
"""CHORNA VADA x Distorment Fest Vol.2 - "living poster": band footage under a see-through poster.
usage: poster_live.py <assets_dir> <clip.mp4> <out.mp4> <W> <H> <variant A|B|C>
  A  living poster: footage cut on the beat under the poster the whole time
  B  inside the letters: intro footage only inside poster letters, drop flips to A
  C  torn strips: poster strips slide in, then on every beat one strip goes see-through
"""
import sys, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

A, CLIP, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, VAR = int(sys.argv[4]), int(sys.argv[5]), sys.argv[6].upper()
FPS, DUR, AUD0, BEAT = 30, 16.2, 1.0, 0.6853
HIT = 1.283 - AUD0
T0 = 5.663 - AUD0
def beat(n): return T0 + n * BEAT
END = beat(11)
RED = (200, 34, 40)
rng = np.random.default_rng(7)
U = W / 1080
TALL = W / H < 0.7
FONT = f"{A}/RussoOne.ttf"

poster = Image.open(f"{A}/poster.jpg").convert("RGB")
PW, PH = poster.size
logo = Image.open(f"{A}/logo.png").convert("RGBA")

# see-through poster: bright text opaque, black panels transparent, texture half
pn = np.asarray(poster).astype(np.float32) / 255
mx = pn.max(axis=2)
ALPHA_ALL = np.clip((mx - 0.16) / 0.5, 0, 1) ** 1.3
ALPHA_TXT = np.clip((mx - 0.58) / 0.25, 0, 1)
BOX = (866, 748, 1174, 812)
STRIPS = [0, 375, 472, 655, 1150, 1400, PH]

# poster placement: fit width on tall formats, fit height otherwise
S0 = W / PW if PW / PH > W / H else H * 0.84 / PH
import os
S0 *= float(os.environ.get("POSTER_SCALE", "1"))
SMALL = S0 * PH < H * 0.8                    # poster leaves room above/below
POFF = -0.02 * H if (TALL and SMALL) else 0  # lift a bit away from the bottom app UI
PTOP = (H - PH * S0 * 1.04) / 2 + POFF       # poster edges at max zoom
PBOT = (H + PH * S0 * 1.04) / 2 + POFF
CAP_TOP = PTOP - 0.032 * H if SMALL else (H * (0.075 if TALL else 0.042))
CAP_BOT = PBOT + 0.032 * H if SMALL else (H * (0.93 if TALL else 0.96))

# ---------- footage ----------
SRCH = 360 if H <= 700 else 1080
def grab(t, dur):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t}", "-i", CLIP, "-t", f"{dur+0.2}",
           "-vf", f"fps={FPS},scale=-2:{SRCH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    w = (SRCH * 16 // 9) // 2 * 2
    return np.frombuffer(raw, np.uint8).reshape(-1, SRCH, w, 3)

# (start, end, clip_time)
CUTS = [(0, HIT, 112.0), (HIT, beat(-4), 113.5), (beat(-4), beat(-2), 81.0), (beat(-2), T0, 96.0),
        (beat(0), beat(1), 72.2), (beat(1), beat(2), 93.2), (beat(2), beat(3), 42.3),
        (beat(3), beat(4), 141.2), (beat(4), beat(4.5), 129.3), (beat(4.5), beat(5), 144.2),
        (beat(5), beat(6), 76.0), (beat(6), beat(7), 133.0), (beat(7), beat(8), 12.0),
        (beat(8), beat(9), 88.5), (beat(9), END, 60.0), (END, DUR + 0.1, 177.0)]
FOOT = [grab(c, e - s) for s, e, c in CUTS]

def cover(fr, w, h, zoom=1.0):
    im = Image.fromarray(fr)
    s = max(w / im.width, h / im.height) * zoom
    im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.BILINEAR)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return np.asarray(im.crop((x, y, x + w, y + h))).astype(np.float32)

def footage(t):
    k = max(i for i, c in enumerate(CUTS) if t >= c[0])
    s = CUTS[k][0]; lt = t - s; fr = FOOT[k]
    return cover(fr[min(int(lt * FPS), len(fr) - 1)], W, H, 1.06 + 0.03 * lt), lt

# ---------- helpers ----------
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def fnt(px): return ImageFont.truetype(FONT, max(8, int(px)))

def text_c(img, txt, cy, px, fill=(255, 255, 255), scale=1.0, alpha=255, plate=None):
    f = fnt(px * U * scale)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sw = max(1, int(px * U * scale * 0.06))
    bb = d.textbbox((0, 0), txt, font=f, stroke_width=sw)
    x = (img.width - (bb[2] - bb[0])) // 2 - bb[0]; y = int(cy - (bb[3] - bb[1]) / 2 - bb[1])
    if plate:
        px_, py_ = int(px * U * scale * 0.35), int(px * U * scale * 0.22)
        d.rectangle((x + bb[0] - px_, y + bb[1] - py_, x + bb[2] + px_, y + bb[3] + py_), fill=plate + (int(alpha * 0.92),))
    d.text((x, y), txt, font=f, fill=fill + (alpha,), stroke_width=sw, stroke_fill=(10, 10, 10, alpha))
    img.alpha_composite(lay)

def paste_logo(img, cy, width):
    lw = int(width); lh = int(logo.height * lw / logo.width)
    l = logo.resize((lw, lh), Image.LANCZOS)
    sh = Image.new("RGBA", l.size, (0, 0, 0, 0)); sh.putalpha(l.getchannel("A").filter(ImageFilter.GaussianBlur(6 * U + 1)))
    pos = ((img.width - lw) // 2, int(cy - lh / 2))
    img.alpha_composite(sh, pos); img.alpha_composite(l, pos)

def pulse(t):
    if t < T0: return 0.0
    return math.exp(-(((t - T0) / BEAT) % 1.0) * 6)

def glitch(a, amt):
    if amt <= 0: return a
    a = a.copy(); s = int(amt * 14 * U) + 1
    a[..., 0] = np.roll(a[..., 0], s, axis=1); a[..., 2] = np.roll(a[..., 2], -s, axis=1)
    for _ in range(int(3 + amt * 5)):
        y = rng.integers(0, H - 4); h = rng.integers(2, max(3, int(H * 0.05)))
        a[y:y + h] = np.roll(a[y:y + h], int(rng.integers(-40, 40) * U * amt), axis=1)
    return a

yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.55 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2).clip(0.35, 1)[..., None]

def finish(a, glitch_amt=0.0, flash=0.0):
    a = glitch(a.clip(0, 255).astype(np.uint8), glitch_amt).astype(np.float32)
    a = a * VIG + rng.normal(0, 7, (H, W, 1))
    a = a + (255 - a) * flash
    return a.clip(0, 255).astype(np.uint8)

def placed(arr, scale, dx=0, dy=0, interp=Image.BILINEAR):
    """resample a poster-sized array (HxW[xC]) onto the output frame. returns float array"""
    s = S0 * scale
    x0 = (W - PW * s) / 2 + dx; y0 = (H - PH * s) / 2 + dy + POFF
    im = Image.fromarray(arr)
    out = im.transform((W, H), Image.AFFINE, (1 / s, 0, -x0 / s, 0, 1 / s, -y0 / s), interp, fillcolor=0)
    return np.asarray(out).astype(np.float32)

POSTER_U8 = np.asarray(poster)
A_ALL_U8 = (ALPHA_ALL * 255).astype(np.uint8)
A_TXT_U8 = (ALPHA_TXT * 255).astype(np.uint8)

def box_overlay(img, scale, pul, dx=0, dy=0, on=1.0):
    if on <= 0: return
    s = S0 * scale; x0 = (W - PW * s) / 2 + dx; y0 = (H - PH * s) / 2 + dy + POFF
    b = [x0 + BOX[0] * s, y0 + BOX[1] * s, x0 + BOX[2] * s, y0 + BOX[3] * s]
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    lw = max(2, int((6 + 5 * pul) * U * 1.4))
    d.rectangle(b, fill=RED + (int((40 + 60 * pul) * on),))
    d.rectangle(b, outline=RED + (int(255 * on),), width=lw)
    f = fnt(24 * U * 1.3)
    tw = d.textlength("WE PLAY", font=f)
    d.rectangle((b[0], b[3], b[0] + tw + 14 * U, b[3] + 34 * U), fill=RED + (int(255 * on),))
    d.text((b[0] + 7 * U, b[3] + 3 * U), "WE PLAY", font=f, fill=(255, 255, 255, int(255 * on)))
    img.alpha_composite(lay)

def bands_text(img, t):
    """captions in the free bands of tall formats"""
    a1 = int(255 * ease((t - HIT) / 0.3))
    text_c(img, "OUR SET - SUNDAY 14.02", CAP_TOP, 58 if TALL else 50, alpha=a1, plate=RED)
    if t > T0:
        text_c(img, "SEE YOU IN THE PIT", CAP_BOT, 58 if TALL else 46, alpha=int(255 * ease((t - T0) / 0.25)))

def end_card(t):
    lt = t - END
    f, _ = footage(t)
    img = Image.fromarray(f.astype(np.uint8)).filter(ImageFilter.GaussianBlur(3 * U + 1))
    img = Image.eval(img, lambda v: int(v * 0.45)).convert("RGBA")
    up = ease(lt / 0.25)
    paste_logo(img, H * (0.38 if TALL else 0.32), W * 0.78 * lerp(1.15, 1, up) * (1 + 0.025 * pulse(t) + 0.03 * lt / 4))
    text_c(img, "LIVE AT DISTORMENT FEST VOL.2", H * (0.56 if TALL else 0.60), 46, alpha=int(255 * up))
    text_c(img, "14 FEB 2027", H * (0.635 if TALL else 0.71), 104, fill=RED, alpha=int(255 * up))
    text_c(img, "JUNKYARD - TBILISI", H * (0.70 if TALL else 0.81), 54, alpha=int(255 * up))
    a = finish(np.asarray(img.convert("RGB")).astype(np.float32), glitch_amt=max(0, 1 - lt / 0.12))
    return (a * (1 - ease((t - (DUR - 0.7)) / 0.7))).astype(np.uint8)

def cut_glitch(t):
    starts = [c[0] for c in CUTS if c[0] <= t]
    return max(0, 1 - (t - max(starts)) / 0.12) if starts else 0

# ---------- variant composers ----------
def comp_living(t, foot, scale, dx=0, dy=0, fgain=1.0):
    pul = pulse(t)
    P = placed(POSTER_U8, scale, dx, dy)
    a = placed(A_ALL_U8, scale, dx, dy)[..., None] / 255
    f = foot * fgain * (0.85 + 0.45 * pul)
    return P * a + f * (1 - a)

def frame(i):
    t = i / FPS
    if t >= END: return end_card(t)
    foot, lt = footage(t)
    pul = pulse(t)
    flash = max(0, 0.9 * (1 - (t - HIT) / 0.25)) if t >= HIT else 0
    flash = max(flash, max(0, 0.7 * (1 - (t - T0) / 0.2)) if t >= T0 else 0)
    if t < HIT:                       # opening: just the poster, no footage
        P = placed(POSTER_U8, 1.0)
        img = Image.fromarray(P.astype(np.uint8)).convert("RGBA")
        bands_text(img, HIT)
        return finish(np.asarray(img.convert("RGB")).astype(np.float32) * 0.9)
    scale = lerp(1.0, 1.035, (t - HIT) / (END - HIT)) * (1 + 0.012 * pul)
    shake = rng.normal(0, 5 * U * pul, 2) if pul > 0.3 else (0, 0)

    if VAR == "A":
        a = comp_living(t, foot, scale, *shake)
        img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
        box_overlay(img, scale, pul, *shake, on=ease((t - HIT) / 0.4))
        bands_text(img, t)

    elif VAR == "B":
        if t < T0:   # footage lives only inside the letters
            at = placed(A_TXT_U8, scale)[..., None] / 255
            P = placed(POSTER_U8, scale)
            a = (foot * 2.2 + 40) * at + P * 0.22 * (1 - at)
            img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
            box_overlay(img, scale, 0, on=ease((t - 2.6) / 0.4))
            if True:
                text_c(img, "OUR SET - SUNDAY 14.02", CAP_TOP, 58 if TALL else 50, alpha=int(255 * ease((t - 2.6) / 0.3)), plate=RED)
        else:        # drop: flips inside out
            a = comp_living(t, foot, scale, *shake)
            img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
            box_overlay(img, scale, pul, *shake)
            bands_text(img, t)

    else:            # C: torn strips
        P = placed(POSTER_U8, scale, *shake)
        al = placed(A_ALL_U8, scale, *shake) / 255
        s = S0 * scale; y0 = (H - PH * s) / 2 + shake[1] + POFF
        n = len(STRIPS) - 1
        out = foot * 0.55
        kb = int((t - T0) / BEAT) if t >= T0 else -1
        for k in range(n):
            ya, yb = int(y0 + STRIPS[k] * s), int(y0 + STRIPS[k + 1] * s)
            ya, yb = max(ya, 0), min(yb, H)
            if yb <= ya: continue
            tin = HIT + k * (T0 - HIT - 0.4) / n
            p = ease((t - tin) / 0.3)
            if p <= 0: continue
            off = int((1 - p) * W * (1 if k % 2 else -1))
            aa = al[ya:yb].copy()
            if kb >= 0 and k == kb % n:       # this strip goes see-through on this beat
                aa *= lerp(0.15, 1.0, ease(((t - T0) % BEAT) / BEAT))
            seg = P[ya:yb] * aa[..., None] + foot[ya:yb] * (0.9 + 0.4 * pul) * (1 - aa[..., None])
            seg = np.roll(seg, off, axis=1)
            if off:
                if off > 0: seg[:, :off] = out[ya:yb, :off]
                else: seg[:, off:] = out[ya:yb, off:]
            out[ya:yb] = seg
            if p >= 1 and yb - ya > 2:      # thin red seam
                out[ya:ya + max(1, int(2 * U))] = RED
        img = Image.fromarray(out.clip(0, 255).astype(np.uint8)).convert("RGBA")
        box_overlay(img, scale, pul, *shake, on=ease((t - (T0 - 0.5)) / 0.4))
        bands_text(img, t)

    return finish(np.asarray(img.convert("RGB")).astype(np.float32),
                  glitch_amt=cut_glitch(t) + 0.2 * pul, flash=flash)

crf = "26" if H <= 700 else "18"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
    "-r", str(FPS), "-i", "-", "-ss", str(AUD0), "-t", str(DUR), "-i", CLIP,
    "-filter_complex", f"[1:a]afade=t=out:st={DUR-1.5}:d=1.5,loudnorm=I=-11:TP=-1[a]",
    "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", crf,
    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT],
    stdin=subprocess.PIPE)
for i in range(int(DUR * FPS)):
    enc.stdin.write(frame(i).tobytes())
enc.stdin.close(); enc.wait()
print("done", OUT)
