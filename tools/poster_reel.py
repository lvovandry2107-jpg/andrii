#!/usr/bin/env python3
"""CHORNA VADA x Distorment Fest Vol.2 - animated poster reel.
usage: poster_reel.py <assets_dir> <clip.mp4> <out.mp4> <W> <H>
  reels/stories: W:H = 9:16, post: 4:5
"""
import sys, subprocess, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

A, CLIP, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = int(sys.argv[4]), int(sys.argv[5])
FPS = 30
DUR = 14.0
AUD0 = 1.0                      # clip audio start (track and clip audio are in sync)
BEAT = 0.6853
HIT = 1.283 - AUD0              # first hit
T0 = 5.663 - AUD0               # band entry
def beat(n): return T0 + n * BEAT
RED = (200, 34, 40)
rng = np.random.default_rng(7)

poster = Image.open(f"{A}/poster.jpg").convert("RGB")
PW, PH = poster.size
logo = Image.open(f"{A}/logo.png").convert("RGBA")
FONT = f"{A}/RussoOne.ttf"

# ---------- canvas: poster on blurred extension to fit output aspect ----------
asp = W / H
CW, CH = (PW, round(PW / asp)) if PW / PH > asp else (round(PH * asp), PH)
CW, CH = max(CW, PW), max(CH, PH)
OX, OY = (CW - PW) // 2, (CH - PH) // 2
bg = poster.resize((CW, round(PH * CW / PW)) if CW / PW > CH / PH else (round(PW * CH / PH), CH))
bg = bg.crop(((bg.width - CW) // 2, (bg.height - CH) // 2, (bg.width - CW) // 2 + CW, (bg.height - CH) // 2 + CH))
bg = Image.eval(bg.filter(ImageFilter.GaussianBlur(28)), lambda v: int(v * 0.35))
canvas0 = bg.copy(); canvas0.paste(poster, (OX, OY))
POSTER_NP = np.asarray(poster).astype(np.float32)

BOX = (866, 748, 1174, 812)        # CHORNA VADA cell
COL = (812, 668, 1206, 1145)       # Sunday lineup column

# ---------- footage ----------
SRCH = 360 if H <= 700 else 1080
def grab(t, dur):
    n = int(round(dur * FPS)) + 2
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t}", "-i", CLIP, "-t", f"{dur+0.2}",
           "-vf", f"fps={FPS},scale=-2:{SRCH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    w = (SRCH * 16 // 9) // 2 * 2
    fr = np.frombuffer(raw, np.uint8).reshape(-1, SRCH, w, 3)
    return fr[:n]

# beat-cut shots: (start_beat, len_beats, clip_time, text)
SHOTS = [(0, 1, 72.2, "LOGO"), (1, 1, 81.0, "LOGO"), (2, 1, 93.2, "SUNDAY"),
         (3, 1, 42.3, "14 FEB"), (4, 1, 141.2, "JUNKYARD"),
         (5, 0.5, 129.3, "TBILISI"), (5.5, 0.5, 144.2, "TBILISI")]
FOOT = {i: grab(s[2], s[1] * BEAT) for i, s in enumerate(SHOTS)}
LIVE = grab(66.0, 3.8)           # footage living inside the poster
ENDBG = grab(177.0, 2.2)

def cover(fr, w, h, zoom=1.0):
    im = Image.fromarray(fr)
    s = max(w / im.width, h / im.height) * zoom
    im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.BILINEAR)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))

# ---------- helpers ----------
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def fnt(px): return ImageFont.truetype(FONT, max(8, int(px)))
U = W / 1080                      # ui scale

def text_c(img, txt, cy, px, fill=(255, 255, 255), stroke=None, scale=1.0, alpha=255, plate=None):
    f = fnt(px * U * scale)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sw = max(1, int(px * U * scale * 0.06)) if stroke is None else stroke
    bb = d.textbbox((0, 0), txt, font=f, stroke_width=sw)
    x = (img.width - (bb[2] - bb[0])) // 2 - bb[0]; y = int(cy - (bb[3] - bb[1]) / 2 - bb[1])
    if plate:
        px_, py_ = int(px * U * scale * 0.35), int(px * U * scale * 0.22)
        d.rectangle((x + bb[0] - px_, y + bb[1] - py_, x + bb[2] + px_, y + bb[3] + py_), fill=plate + (int(alpha * 0.92),))
    d.text((x, y), txt, font=f, fill=fill + (alpha,), stroke_width=sw, stroke_fill=(10, 10, 10, alpha))
    img.alpha_composite(lay) if img.mode == "RGBA" else img.paste(lay, (0, 0), lay)

def paste_logo(img, cy, width, alpha=1.0):
    lw = int(width); lh = int(logo.height * lw / logo.width)
    l = logo.resize((lw, lh), Image.LANCZOS)
    if alpha < 1: l.putalpha(Image.eval(l.getchannel("A"), lambda v: int(v * alpha)))
    sh = Image.new("RGBA", l.size, (0, 0, 0, 0)); sh.putalpha(l.getchannel("A").filter(ImageFilter.GaussianBlur(6 * U + 1)))
    pos = ((img.width - lw) // 2, int(cy - lh / 2))
    img.paste(sh, pos, sh); img.paste(l, pos, l)

def camera(cv, cx, cy, vw, shake=0.0):
    vh = vw * H / W
    dx, dy = rng.normal(0, shake, 2) if shake else (0, 0)
    x0, y0 = cx - vw / 2 + dx, cy - vh / 2 + dy
    return cv.transform((W, H), Image.EXTENT, (x0, y0, x0 + vw, y0 + vh), Image.BILINEAR)

def highlight(cv, t_on, t, pulse=0.0, dim=0.0):
    """red box around CHORNA VADA (poster coords + offset), dim other names"""
    d = ImageDraw.Draw(cv, "RGBA")
    x0, y0, x1, y1 = [v + o for v, o in zip(BOX, (OX, OY, OX, OY))]
    if dim > 0:
        cx0, cy0, cx1, cy1 = [v + o for v, o in zip(COL, (OX, OY, OX, OY))]
        a = int(150 * dim)
        d.rectangle((cx0, cy0, cx1, y0), fill=(0, 0, 0, a)); d.rectangle((cx0, y1, cx1, cy1), fill=(0, 0, 0, a))
    p = ease((t - t_on) / 0.45)
    if p <= 0: return
    lw = int(7 + 5 * pulse)
    per = 2 * ((x1 - x0) + (y1 - y0)); L = per * p
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    for a, b in zip(pts, pts[1:]):
        seg = math.dist(a, b)
        if L <= 0: break
        k = min(1, L / seg); d.line([a, (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)], fill=RED + (255,), width=lw)
        L -= seg
    if p >= 1:
        d.rectangle((x0, y0, x1, y1), fill=RED + (int(40 + 70 * pulse),))
        # tag "WE PLAY HERE" under the box (inside poster coords)
        f = ImageFont.truetype(FONT, 22)
        d.rectangle((x0, y1, x0 + 150, y1 + 30), fill=RED + (255,))
        d.text((x0 + 8, y1 + 3), "WE PLAY", font=f, fill=(255, 255, 255, 255))

def beat_pulse(t):
    if t < T0: return 0.0
    ph = ((t - T0) / BEAT) % 1.0
    return math.exp(-ph * 6)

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

def finish(img, t, glitch_amt=0.0, flash=0.0):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    a = glitch(a.astype(np.uint8), glitch_amt).astype(np.float32)
    a = a * VIG + rng.normal(0, 7, (H, W, 1))
    a = a + (255 - a) * flash
    return a.clip(0, 255).astype(np.uint8)

# ---------- frame ----------
def frame(i):
    t = i / FPS
    pul = beat_pulse(t)
    if t < HIT:                                   # 0: darkness before the hit
        img = Image.new("RGB", (W, H), (0, 0, 0))
        return finish(img, t)

    if t < T0:                                    # A: the poster comes alive
        cv = canvas0.copy()
        k1 = ease((t - 1.75) / 1.45)              # glide from title to Sunday column
        cx = lerp(OX + PW / 2, OX + 1012, k1)
        cy = lerp(OY + 215, OY + 860, k1)
        vw = lerp(lerp(CW * 1.0, CW * 0.86, ease((t - HIT) / 1.5)), 560, k1)
        highlight(cv, 3.25, t, pulse=0.5 + 0.5 * math.sin(t * 9), dim=ease((t - 3.3) / 0.4))
        img = camera(cv, cx, cy, vw, shake=max(0, 14 * (1 - (t - HIT) / 0.35)))
        fl = max(0, 0.9 * (1 - (t - HIT) / 0.25))
        if t > 3.75:
            img = img.convert("RGBA")
            text_c(img, "14.02 - SUNDAY", H * 0.86, 96, fill=(255, 255, 255), plate=RED,
                   scale=lerp(1.25, 1, ease((t - 3.75) / 0.15)))
        return finish(img, t, glitch_amt=max(0, 1 - (t - HIT) / 0.2), flash=fl)

    if t < beat(6):                               # B: band on the beat
        si = max(j for j, s in enumerate(SHOTS) if t >= beat(s[0]))
        s = SHOTS[si]; lt = t - beat(s[0])
        fr = FOOT[si][min(int(lt * FPS), len(FOOT[si]) - 1)]
        img = cover(fr, W, H, zoom=1.08 + 0.06 * lt / BEAT).convert("RGBA")
        punch = lerp(1.3, 1.0, ease(lt / 0.14))
        if s[3] == "LOGO":
            paste_logo(img, H * 0.5, W * 0.82 * punch)
        else:
            text_c(img, s[3], H * 0.5, 150 if len(s[3]) < 8 else 128, scale=punch)
            text_c(img, "DISTORMENT FEST VOL.2", H * 0.6, 44, plate=RED)
        return finish(img, t, glitch_amt=max(0, 1 - lt / 0.12), flash=max(0, 0.35 * (1 - lt / 0.1)))

    if t < beat(11):                              # C: poster with us living inside it
        lt = t - beat(6)
        fr = LIVE[min(int(lt * FPS), len(LIVE) - 1)]
        foot = np.asarray(cover(fr, PW, PH, zoom=1.0)).astype(np.float32) * 0.78
        merged = np.maximum(POSTER_NP, foot).astype(np.uint8)
        cv = bg.copy(); cv.paste(Image.fromarray(merged), (OX, OY))
        highlight(cv, -9, t, pulse=pul)
        k = ease(lt / (5 * BEAT))
        img = camera(cv, OX + PW / 2, lerp(CH / 2, OY + 1080, k), lerp(CW * 1.0, CW * 0.82, k),
                     shake=6 * pul if lt > 0.05 else 0)
        img = img.convert("RGBA")
        if W / H < 0.7:                           # tall formats: captions in the free bands
            text_c(img, "SEE YOU IN THE PIT", H * 0.9, 70, plate=RED, alpha=int(255 * ease((lt - 0.3) / 0.3)))
        return finish(img, t, glitch_amt=max(0, 1 - lt / 0.12) + 0.25 * pul)

    lt = t - beat(11)                             # D: end card
    fr = ENDBG[min(int(lt * FPS), len(ENDBG) - 1)]
    img = cover(fr, W, H, zoom=1.15 + 0.05 * lt)
    img = Image.eval(img.filter(ImageFilter.GaussianBlur(3 * U + 1)), lambda v: int(v * 0.45)).convert("RGBA")
    up = ease(lt / 0.25)
    tall = W / H < 0.7
    paste_logo(img, H * (0.36 if tall else 0.30), W * 0.78 * lerp(1.15, 1, up))
    text_c(img, "LIVE AT DISTORMENT FEST VOL.2", H * (0.53 if tall else 0.55), 46, alpha=int(255 * up))
    text_c(img, "14 FEB 2027", H * (0.60 if tall else 0.65), 104, fill=RED, alpha=int(255 * up))
    text_c(img, "JUNKYARD - TBILISI", H * (0.665 if tall else 0.75), 54, alpha=int(255 * up))
    a2 = int(255 * ease((lt - 0.35) / 0.3))
    text_c(img, "TICKETS - LINK IN BIO", H * (0.80 if tall else 0.88), 50, fill=(255, 255, 255), alpha=a2)
    fade = ease((t - (DUR - 0.5)) / 0.5)
    a = finish(img, t, glitch_amt=max(0, 1 - lt / 0.12))
    return (a * (1 - fade)).astype(np.uint8)

# ---------- encode ----------
crf = "26" if H <= 700 else "18"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
    "-r", str(FPS), "-i", "-", "-ss", str(AUD0), "-t", str(DUR), "-i", CLIP,
    "-filter_complex", f"[1:a]afade=t=out:st={DUR-1.0}:d=1.0,loudnorm=I=-11:TP=-1[a]",
    "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", crf,
    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT],
    stdin=subprocess.PIPE)
for i in range(int(DUR * FPS)):
    enc.stdin.write(frame(i).tobytes())
enc.stdin.close(); enc.wait()
print("done", OUT)
