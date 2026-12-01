"""Dossier No. 4 YouTube Short: Anthropic's December 15 unlock. 1080x1920, 30 fps, ~33 s.
Same look as the Dossier No. 2 Short. Animated cards + real ANT closes. No photos of real people.
Renders one encoded file per scene, joins them, then adds the sound (video-making rules)."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy.io import wavfile

REPO = "/home/claude/alphainteldesk-droid.github.io"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/short4/anthropic-unlock-short.mp4"
ONLY = sys.argv[2] if len(sys.argv) > 2 else None          # "stills" = draw test frames only
W, H, FPS = 1080, 1920, 30
F = lambda n, b=True: ImageFont.truetype(REPO + "/fonts/SpaceGrotesk-%s.ttf" % ("Bold" if b else "Medium"), n)
BG, PANEL, LINE = (11, 17, 28), (17, 29, 45), (36, 58, 82)
CYAN, AMBER, TEXT, MUTED, GREEN, RED = (63, 219, 230), (255, 179, 71), (232, 240, 248), (149, 168, 188), (62, 232, 138), (255, 107, 107)
LOGO = Image.open("/tmp/logo.png").convert("RGBA").resize((96, 96)) if os.path.exists("/tmp/logo.png") else None
CLOSES = [97.17, 88.91, 87.64, 81.91, 82.79, 91.88, 106.45]
SCENES = [(0, 4.0), (4.0, 10.0), (10.0, 15.0), (15.0, 20.5), (20.5, 26.0), (26.0, 29.5), (29.5, 33.5)]
DUR = SCENES[-1][1]

ease = lambda x: 1 - (1 - max(0, min(1, x))) ** 3
def fade(t, a, b=None, d=0.35):
    v = ease((t - a) / d)
    if b is not None:
        v = min(v, ease((b - t) / d))
    return max(0, v)

def text(im, xy, s, font, fill, alpha=1.0, anchor="la", dy=0):
    if alpha <= 0:
        return
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((xy[0], xy[1] + dy), s, font=font, fill=fill + (int(255 * alpha),), anchor=anchor)
    im.alpha_composite(lay)

def box(im, xy, alpha=1.0, outline=LINE, fill=PANEL, r=28, width=3):
    if alpha <= 0:
        return
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(xy, r, fill=fill + (int(235 * alpha),), outline=outline + (int(255 * alpha),), width=width)
    im.alpha_composite(lay)

def wrap(s, font, maxw):
    out, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if font.getlength(t) <= maxw:
            cur = t
        else:
            out.append(cur); cur = w
    return out + [cur]

def para(im, x, y, s, font, fill, alpha, maxw=900, lh=1.25, anchor="la", dy=0):
    for i, ln in enumerate(wrap(s, font, maxw)):
        text(im, (x, y + i * font.size * lh), ln, font, fill, alpha, anchor, dy)

def cta(sc, t, t0):
    """YouTube end card (James, Nov 24, 2026: on every YouTube video)."""
    a = fade(t, t0)
    if a <= 0:
        return
    text(sc, (W // 2, 430), "Like what you see?", F(88), TEXT, a, "mm")
    para(sc, W // 2, 520, "Want more intel like this?", F(50, False), MUTED, fade(t, t0 + 0.3), 900, anchor="ma")
    text(sc, (W // 2, 690), "alphainteldesk.com", F(84), CYAN, fade(t, t0 + 0.5), "mm")
    a1 = fade(t, t0 + 0.9)
    box(sc, (150, 850, W - 150, 1010), a1, outline=TEXT, fill=(30, 44, 62), r=80, width=4)
    text(sc, (W // 2, 930), "Hit LIKE", F(70), TEXT, a1, "mm")
    a2 = fade(t, t0 + 1.4)
    box(sc, (150, 1060, W - 150, 1220), a2, outline=(255, 0, 0), fill=(204, 0, 0), r=80, width=4)
    text(sc, (W // 2, 1140), "SUBSCRIBE", F(76), (255, 255, 255), a2, "mm")
    text(sc, (W // 2, 1310), "@alphainteldesk", F(52), MUTED, fade(t, t0 + 1.8), "mm")


def frame(t):
    im = Image.new("RGBA", (W, H), BG + (255,))
    dr = ImageDraw.Draw(im)
    for gx in range(0, W, 90):
        dr.line([(gx, 0), (gx, H)], fill=(18, 28, 42))
    for gy in range(0, H, 90):
        dr.line([(0, gy), (W, gy)], fill=(18, 28, 42))
    if LOGO:
        im.alpha_composite(LOGO, (60, 70))
    text(im, (176, 86), "Alpha Intel Desk", F(46), TEXT)
    text(im, (176, 140), "THE DOSSIER · NO. 4 · OPINION", F(30), AMBER)
    sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # 1 hook 0-4
    a = fade(t, 0.1, 3.8)
    text(sc, (W // 2, 560), "DEC 15", F(230), CYAN, a, "mm", dy=(1 - a) * 40)
    para(sc, W // 2, 740, "Anthropic insiders can sell for the first time", F(72), TEXT, fade(t, 0.7, 3.8), 920, anchor="ma")
    text(sc, (W // 2, 1060), "Up to 303 million shares", F(56, False), AMBER, fade(t, 1.4, 3.8), "mm")

    # 2 history 4-10: unlock-day bars
    a = fade(t, 4.1, 9.9)
    if a > 0:
        text(sc, (W // 2, 470), "What unlock day did to others", F(58), TEXT, a, "mm")
        rows = (("Facebook", -6.3), ("Uber", -3.8), ("Rivian", -20.0), ("Arm", 2.1))
        zero, sc_px = 900, 25
        for i, (name, v) in enumerate(rows):
            ai = fade(t, 4.6 + i * 0.9, 9.9)
            y = 600 + i * 190
            grow = ease((t - (4.6 + i * 0.9)) / 0.7)
            col = GREEN if v > 0 else RED
            text(sc, (90, y + 40), name, F(54), TEXT, ai, "lm")
            lay = Image.new("RGBA", sc.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            wpx = abs(v) * sc_px * grow
            x0, x1 = (zero, zero + wpx) if v > 0 else (zero - wpx, zero)
            if wpx > 1 and ai > 0:
                ld.rounded_rectangle((x0, y + 10, x1, y + 70), 10, fill=col + (int(255 * ai),))
            sc.alpha_composite(lay)
            lab = ("+" if v > 0 else "−") + "%.0f%%" % abs(v)
            text(sc, (zero + 18 if v < 0 else zero + wpx + 16, y + 40), lab, F(52), col, fade(t, 5.1 + i * 0.9, 9.9), "lm")
        dr2 = ImageDraw.Draw(sc)
        dr2.line([(zero, 590), (zero, 1370)], fill=MUTED + (int(160 * a),), width=3)
        para(sc, W // 2, 1440, "Rivian: Ford sold into a falling stock. Arm: SoftBank held.", F(44, False), MUTED, fade(t, 8.2, 9.9), 900, anchor="ma")

    # 3 danger profile 10-15
    a = fade(t, 10.1, 14.9)
    text(sc, (W // 2, 470), "Hardest-hit stocks share 3 traits", F(56), TEXT, a, "mm")
    for i, (head, sub) in enumerate((("Wild price swings", "8–16% a day"), ("Big gains since IPO", "+28% from $83"), ("Small float", "13% counted by MSCI"))):
        ai = fade(t, 10.6 + i * 0.9, 14.9)
        y = 580 + i * 280
        box(sc, (80, y, W - 80, y + 240), ai, outline=AMBER)
        ck = Image.new("RGBA", sc.size, (0, 0, 0, 0))
        ImageDraw.Draw(ck).line([(135, y + 82), (163, y + 112), (210, y + 50)], fill=GREEN + (int(255 * ai),), width=14, joint="curve")
        sc.alpha_composite(ck)
        text(sc, (240, y + 80), head, F(62), TEXT, ai, "lm")
        text(sc, (240, y + 165), sub, F(46, False), AMBER, ai, "lm")
    text(sc, (W // 2, 1460), "Anthropic has all three.", F(72), CYAN, fade(t, 13.3, 14.9), "mm")

    # 4 tug of war 15-20.5
    a1, a2, a3 = fade(t, 15.1, 20.4), fade(t, 16.4, 20.4), fade(t, 17.8, 20.4)
    box(sc, (80, 470, W - 80, 760), a1, outline=RED)
    text(sc, (130, 520), "DEC 15", F(48), RED, a1)
    para(sc, 130, 600, "Insiders can sell", F(62), TEXT, a1, 860)
    box(sc, (80, 810, W - 80, 1100), a2, outline=GREEN)
    text(sc, (130, 860), "DEC 21 · NASDAQ-100", F(48), GREEN, a2)
    para(sc, 130, 940, "Index funds must buy", F(62), TEXT, a2, 860)
    box(sc, (80, 1150, W - 80, 1440), a3, outline=AMBER)
    text(sc, (130, 1200), "DEC 24–31", F(48), AMBER, a3)
    para(sc, 130, 1280, "Santa rally or the Grinch?", F(62), TEXT, a3, 860)

    # 5 the $2T math 20.5-26
    a = fade(t, 20.6, 25.9)
    if a > 0:
        box(sc, (60, 430, W - 60, 1330), a)
        text(sc, (110, 470), "ANTHROPIC (ANT) DAILY CLOSE", F(36), MUTED, a)
        x0, x1, y0, y1 = 170, W - 110, 1250, 600
        lo, hi = 70, 160
        X = lambda i: x0 + i * (x1 - x0 - 260) / (len(CLOSES) - 1)
        Y = lambda v: y0 - (v - lo) / (hi - lo) * (y0 - y1)
        lay = Image.new("RGBA", sc.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        for v in (80, 100, 120, 140, 160):
            ld.line([(x0, Y(v)), (x1, Y(v))], fill=LINE + (int(255 * a),), width=2)
            ld.text((x0 - 14, Y(v)), "$%d" % v, font=F(30, False), fill=MUTED + (int(255 * a),), anchor="rm")
        prog = ease((t - 21.0) / 2.0)
        n = max(2, int(round(1 + (len(CLOSES) - 1) * prog)))
        xy = [(X(i), Y(v)) for i, v in enumerate(CLOSES[:n])]
        ld.line(xy, fill=CYAN + (int(255 * a),), width=8, joint="curve")
        for p in xy:
            ld.ellipse((p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9), fill=CYAN + (int(255 * a),))
        at = fade(t, 23.0, 25.9)
        if at > 0:
            yy = Y(151.29)
            for xs in range(x0, x1, 34):
                ld.line([(xs, yy), (xs + 18, yy)], fill=AMBER + (int(255 * at),), width=6)
            ld.text((x1, yy - 16), "$2 TRILLION = $151", font=F(46), fill=AMBER + (int(255 * at),), anchor="rb")
            ld.text((xy[-1][0] + 20, xy[-1][1]), "$106", font=F(46), fill=CYAN + (int(255 * at),), anchor="lm")
        sc.alpha_composite(lay)
        text(sc, (W // 2, 1440), "Needs +42% in one month", F(66), TEXT, fade(t, 24.0, 25.9), "mm")

    # 6 the call 26-29.5
    a = fade(t, 26.1, 29.4)
    text(sc, (W // 2, 560), "OUR CALL", F(60), AMBER, a, "mm")
    para(sc, W // 2, 650, "Anthropic stays under $2 trillion this year.", F(96), TEXT, fade(t, 26.4, 29.4), 940, anchor="ma")
    text(sc, (W // 2, 1110), "Full Dossier: alphainteldesk.com", F(52), CYAN, fade(t, 27.2, 29.4), "mm")
    para(sc, W // 2, 1480, "Opinion, not financial advice. The author may hold positions in markets discussed.", F(34, False), MUTED, fade(t, 27.6, 29.4), 900, anchor="ma")

    cta(sc, t, 29.6)
    im.alpha_composite(sc, (0, 150))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, H - 14, int(W * t / DUR), H], fill=CYAN)
    return im.convert("RGB")


def audio(path):
    sr = 44100
    n = int(DUR * sr)
    tt = np.arange(n) / sr
    drone = 0.22 * np.sin(2 * np.pi * 55 * tt) + 0.12 * np.sin(2 * np.pi * 82.4 * tt) + 0.06 * np.sin(2 * np.pi * 110 * tt + 0.3 * np.sin(2 * np.pi * 0.2 * tt))
    drone *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * tt) ** 2
    pulse = np.zeros(n)
    for beat in np.arange(4.0, 26.0, 0.5):
        i = int(beat * sr); k = np.arange(int(0.12 * sr))
        pulse[i:i + len(k)] += 0.35 * np.sin(2 * np.pi * 60 * k / sr) * np.exp(-k / (0.03 * sr))
    hits = np.zeros(n)
    for h in [s for s, _ in SCENES]:
        i = int((h + 0.1) * sr); k = np.arange(int(1.4 * sr))
        seg = (0.9 * np.sin(2 * np.pi * 40 * k / sr) + 0.4 * np.random.default_rng(int(h * 10)).standard_normal(len(k)) * np.exp(-k / (0.02 * sr))) * np.exp(-k / (0.35 * sr))
        hits[i:i + len(k)] += seg[:max(0, min(len(k), n - i))]
    riser = np.where((tt > 22.0) & (tt < 23.0), (tt - 22.0), 0) * 0.25 * np.sin(2 * np.pi * (200 + 600 * np.clip(tt - 22.0, 0, 1.0)) * tt)
    mix = (drone + pulse + hits + riser) * np.clip(tt / 0.3, 0, 1) * np.clip((DUR - tt) / 2.5, 0, 1)
    mix = mix / np.max(np.abs(mix)) * 0.85
    wavfile.write(path, sr, (mix * 32767).astype(np.int16))


def render_scene(i, a, b, tmpdir):
    out = "%s/scene%d.mp4" % (tmpdir, i)
    tmp = out[:-4] + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp],
                         stdin=subprocess.PIPE)
    for f in range(int(round(a * FPS)), int(round(b * FPS))):
        p.stdin.write(frame(f / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)
    return out


if __name__ == "__main__":
    tmpdir = os.path.dirname(OUT) or "."
    os.makedirs(tmpdir, exist_ok=True)
    if ONLY == "stills":
        for t in (2.5, 9.0, 14.5, 19.5, 25.5, 28.8, 32.0):
            frame(t).save("%s/still_%04.1f.jpg" % (tmpdir, t), quality=90)
        sys.exit()
    parts = [render_scene(i, a, b, tmpdir) for i, (a, b) in enumerate(SCENES)]
    open(tmpdir + "/list.txt", "w").write("".join("file '%s'\n" % os.path.abspath(x) for x in parts))
    audio(tmpdir + "/audio.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", tmpdir + "/list.txt", "-c", "copy", tmpdir + "/video.mp4"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmpdir + "/video.mp4", "-i", tmpdir + "/audio.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT], check=True)
    print("wrote", OUT)
