"""Dossier No. 5 YouTube Short: is the future arriving faster? 1080x1920, 30 fps, ~34 s.
Same look as the Dossier No. 4 Short. Animated cards only, no photos of real people. Facts as in the Dossier (Dec 3, 2026).
Renders one encoded file per scene, joins them, then adds the sound (video-making rules)."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy.io import wavfile

REPO = "/home/claude/alphainteldesk-droid.github.io"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/short5/future-arriving-faster-short.mp4"
ONLY = sys.argv[2] if len(sys.argv) > 2 else None          # "stills" = draw test frames only
W, H, FPS = 1080, 1920, 30
F = lambda n, b=True: ImageFont.truetype(REPO + "/fonts/SpaceGrotesk-%s.ttf" % ("Bold" if b else "Medium"), n)
BG, PANEL, LINE = (11, 17, 28), (17, 29, 45), (36, 58, 82)
CYAN, AMBER, TEXT, MUTED, GREEN, RED = (63, 219, 230), (255, 179, 71), (232, 240, 248), (149, 168, 188), (62, 232, 138), (255, 107, 107)
LOGO = Image.open("/tmp/logo.png").convert("RGBA").resize((96, 96)) if os.path.exists("/tmp/logo.png") else None
SCENES = [(0, 4.0), (4.0, 11.0), (11.0, 16.5), (16.5, 21.5), (21.5, 26.5), (26.5, 30.0), (30.0, 34.0)]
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
    text(im, (176, 140), "THE DOSSIER · NO. 5 · OPINION", F(30), AMBER)
    sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # 1 hook 0-4
    a = fade(t, 0.1, 3.8)
    text(sc, (W // 2, 520), "IMPOSSIBLE?", F(150), CYAN, a, "mm", dy=(1 - a) * 40)
    para(sc, W // 2, 680, "Is the future arriving faster every day?", F(72), TEXT, fade(t, 0.7, 3.8), 920, anchor="ma")
    text(sc, (W // 2, 1020), "Alarmism, or legit?", F(64), AMBER, fade(t, 1.6, 3.8), "mm")

    # 2 the last three months 4-11
    a = fade(t, 4.1, 10.9)
    text(sc, (W // 2, 450), "In under three months", F(60), TEXT, a, "mm")
    rows = (("SEP 8", "OpenAI claims a $1M math prize problem", CYAN), ("NOV 20", "Riemann Hypothesis proof claimed with Claude", CYAN),
            ("DEC 1", "Theoretical crack in post-quantum encryption", AMBER), ("DEC 2", "NSA: switch to post-quantum, now", AMBER),
            ("DEC 3", "Bitcoin falls to a two-year low", RED))
    for i, (d, s, col) in enumerate(rows):
        ai = fade(t, 4.6 + i * 1.0, 10.9)
        y = 540 + i * 190
        box(sc, (70, y, W - 70, y + 165), ai, outline=col)
        text(sc, (110, y + 82), d, F(48), col, ai, "lm")
        para(sc, 320, y + 30, s, F(44), TEXT, ai, 680, lh=1.15)

    # 3 the clock is speeding up 11-16.5
    a = fade(t, 11.1, 16.4)
    text(sc, (W // 2, 460), "AI's progress keeps doubling", F(58), TEXT, a, "mm")
    text(sc, (W // 2, 530), "and the doubling keeps getting faster", F(46, False), MUTED, a, "mm")
    bars = (("2019–2024", 7.0, CYAN), ("Since 2023", 4.3, CYAN), ("Latest", 3.6, AMBER))
    for i, (lab, v, col) in enumerate(bars):
        ai = fade(t, 11.6 + i * 0.9, 16.4)
        y = 660 + i * 230
        grow = ease((t - (11.6 + i * 0.9)) / 0.8)
        text(sc, (90, y), lab, F(46), TEXT, ai, "la")
        lay = Image.new("RGBA", sc.size, (0, 0, 0, 0))
        wpx = v / 7.0 * 700 * grow
        if wpx > 1 and ai > 0:
            ImageDraw.Draw(lay).rounded_rectangle((90, y + 70, 90 + wpx, y + 150), 12, fill=col + (int(255 * ai),))
        sc.alpha_composite(lay)
        text(sc, (110 + wpx, y + 110), "%g months" % v, F(50), col, fade(t, 12.2 + i * 0.9, 16.4), "lm")
    text(sc, (W // 2, 1400), "Time for AI to double what it can do", F(42, False), MUTED, fade(t, 13.5, 16.4), "mm")
    text(sc, (W // 2, 1460), "Source: METR", F(34, False), MUTED, fade(t, 13.5, 16.4), "mm")

    # 4 but the panic is early 16.5-21.5
    a1, a2, a3 = fade(t, 16.6, 21.4), fade(t, 17.6, 21.4), fade(t, 18.8, 21.4)
    text(sc, (W // 2, 470), "But the Bitcoin panic is early", F(62), AMBER, a1, "mm")
    box(sc, (80, 570, W - 80, 820), a1, outline=LINE)
    para(sc, 130, 610, "Nobody has shown a Bitcoin key being cracked. The crack is theoretical.", F(52), TEXT, a1, 820)
    box(sc, (80, 870, W - 80, 1120), a2, outline=LINE)
    para(sc, 130, 910, "The real test: Satoshi's ~1.1M coins moving.", F(52), TEXT, a2, 820)
    box(sc, (80, 1170, W - 80, 1400), a3, outline=CYAN)
    text(sc, (130, 1220), "SATOSHI MOVES BTC IN 2026?", F(40), CYAN, a3)
    text(sc, (130, 1320), "About 5¢ YES", F(76), TEXT, a3, "lm")
    text(sc, (W - 130, 1320), "Polymarket · Kalshi", F(34, False), MUTED, a3, "rm")

    # 5 where Algorand stands 21.5-26.5
    a = fade(t, 21.6, 26.4)
    text(sc, (W // 2, 460), "Where Algorand stands", F(66), CYAN, a, "mm")
    pts = (("2022", "Post-quantum signatures on its State Proofs"), ("AUG 2026", "Any account can switch to post-quantum keys"),
           ("TODAY", "Most mature setup among the major chains"))
    for i, (d, s) in enumerate(pts):
        ai = fade(t, 22.1 + i * 0.9, 26.4)
        y = 570 + i * 280
        box(sc, (80, y, W - 80, y + 250), ai, outline=GREEN)
        text(sc, (130, y + 52), d, F(44), GREEN, ai, "lm")
        para(sc, 130, y + 95, s, F(50), TEXT, ai, 840, lh=1.15)
    para(sc, W // 2, 1430, "The home of Alpha Arcade. Switching is opt-in.", F(42, False), MUTED, fade(t, 24.6, 26.4), 900, anchor="ma")

    # 6 our take 26.5-30
    a = fade(t, 26.6, 29.9)
    text(sc, (W // 2, 540), "OUR TAKE", F(60), AMBER, a, "mm")
    para(sc, W // 2, 630, "Legit. Not alarmism.", F(104), TEXT, fade(t, 26.9, 29.9), 940, anchor="ma")
    para(sc, W // 2, 960, "What's impossible today may not last the year.", F(56, False), TEXT, fade(t, 27.4, 29.9), 900, anchor="ma")
    text(sc, (W // 2, 1200), "Full Dossier: alphainteldesk.com", F(52), CYAN, fade(t, 27.8, 29.9), "mm")
    para(sc, W // 2, 1480, "Opinion, not financial advice. The author may hold positions in markets discussed.", F(34, False), MUTED, fade(t, 28.0, 29.9), 900, anchor="ma")

    cta(sc, t, 30.1)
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
    for beat in np.arange(4.0, 26.5, 0.5):
        i = int(beat * sr); k = np.arange(int(0.12 * sr))
        pulse[i:i + len(k)] += 0.35 * np.sin(2 * np.pi * 60 * k / sr) * np.exp(-k / (0.03 * sr))
    hits = np.zeros(n)
    for h in [s for s, _ in SCENES]:
        i = int((h + 0.1) * sr); k = np.arange(int(1.4 * sr))
        seg = (0.9 * np.sin(2 * np.pi * 40 * k / sr) + 0.4 * np.random.default_rng(int(h * 10)).standard_normal(len(k)) * np.exp(-k / (0.02 * sr))) * np.exp(-k / (0.35 * sr))
        hits[i:i + len(k)] += seg[:max(0, min(len(k), n - i))]
    riser = np.where((tt > 25.5) & (tt < 26.5), (tt - 25.5), 0) * 0.25 * np.sin(2 * np.pi * (200 + 600 * np.clip(tt - 25.5, 0, 1.0)) * tt)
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
        for t in (2.5, 10.5, 15.8, 20.8, 25.8, 29.4, 33.0):
            frame(t).save("%s/still_%04.1f.jpg" % (tmpdir, t), quality=90)
        sys.exit()
    parts = [render_scene(i, a, b, tmpdir) for i, (a, b) in enumerate(SCENES)]
    open(tmpdir + "/list.txt", "w").write("".join("file '%s'\n" % os.path.abspath(x) for x in parts))
    audio(tmpdir + "/audio.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", tmpdir + "/list.txt", "-c", "copy", tmpdir + "/video.mp4"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmpdir + "/video.mp4", "-i", tmpdir + "/audio.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT], check=True)
    print("wrote", OUT)
