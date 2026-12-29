#!/usr/bin/env python3
"""MOUSSA FIT – reel "I 5 alimenti più insidiosi durante le feste".
Stesso standard del reel "Il cerchio": 1.1x, immagini pop per ogni cosa citata, sottotitoli parola chiave gialla,
in più numero della posizione con colpo, classifica con le 5 linee che si compila, zoom punch sui tagli.

Uso: python3 render.py SRC_DIR IMG_DIR FONT_DIR SFX_DIR LOGO OUT.mp4 [--preview]
"""
import argparse, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

SPEED = 1.1
FPS = 30
W, H = 1080, 1920
YEL = (255, 199, 44, 255); WHITE = (255, 255, 255, 255); INK = (18, 18, 18, 255)
GREEN = (14, 138, 106, 255); RED = (227, 38, 43, 255)

# (clip, in, out) in secondi del file originale
SEGS = [
    ("IMG_3798", 0.00, 3.95),  # intro
    ("IMG_3779", 0.00, 5.66),  # 5
    ("IMG_3780", 0.36, 3.99),  # 4
    ("IMG_3799", 0.56, 6.84),  # 3
    ("IMG_3796", 0.44, 5.83),  # 2
    ("IMG_3793", 0.48, 5.65),  # 1
    ("IMG_3790", 1.84, 7.62),  # chiusura
    ("IMG_3792", 0.68, 2.86),  # CTA
]
RANK = {1: 5, 2: 4, 3: 3, 4: 2, 5: 1}
LABELS = {5: "PATATINE E SALATINI", 4: "FRITTURE", 3: "PANETTONE E PANDORO", 2: "ALCOLICI", 1: "AVANZI DI NATALE"}

# eventi per segmento, tempi nel file originale
NUM_AT = {1: 0.18, 2: 0.50, 3: 0.70, 4: 0.58, 5: 0.60}          # "quinto/quarto/..." -> numero
ROW_AT = {1: 1.22, 2: 1.40, 3: 1.62, 4: 1.52, 5: 1.50}          # nome dell'alimento -> riga compilata
CARDS = {  # seg: [(t, img, pos)]  pos: R = alto destra, C = alto centro
    1: [(1.10, "patatine.jpg", "R"), (4.10, "ciotola_vuota.jpg", "R")],
    2: [(1.32, "fritture.jpg", "R"), (2.78, "tavola.jpg", "R")],
    3: [(1.52, "panettone_pandoro.jpg", "R"), (3.58, "fetta_mezzo_chilo.jpg", "R")],
    4: [(1.44, "brindisi.jpg", "R")],
    5: [(1.40, "avanzi.jpg", "R"), (4.62, "epifania.jpg", "R")],
    6: [(1.92, "tavola.jpg", "C"), (5.42, "abitudini.jpg", "C")],
}
TITLE = [(0.00, "I 5 ALIMENTI", 92, WHITE), (1.02, "PIÙ INSIDIOSI", 104, YEL), (1.72, "DURANTE LE FESTE", 74, WHITE)]
TITLE_PILL = (2.64, "SECONDO UN PERSONAL TRAINER")
PANEL_IN = 2.0          # intro: la classifica entra
EYE_ZOOM = (4, 4.40)    # "ti tengo d'occhio" -> zoom su Moussa
SUBS = {
    1: [(0.00, 1.10, "Al *quinto* posto,"), (1.12, 2.52, "*patatine* e *salatini*."), (2.56, 3.36, "Ne prendi uno,"),
        (3.38, 4.70, "all'improvviso sparisce"), (4.70, 5.66, "tutta la *ciotola*.")],
    2: [(0.36, 1.32, "Al *quarto* posto,"), (1.32, 2.12, "*fritture*."), (2.12, 3.99, "Tanto è *Natale*, vero?")],
    3: [(0.56, 1.52, "Al *terzo* posto,"), (1.52, 2.94, "*panettone* e *pandoro*,"), (2.98, 3.98, "la famosa *fettina*"),
        (3.98, 5.40, "che pesa *mezzo chilo*."), (5.86, 6.84, "*Capirai*.")],
    4: [(0.44, 1.44, "Al *secondo* posto,"), (1.44, 2.22, "*alcolici*,"), (2.22, 3.88, "un *brindisi* per ogni parente."),
        (3.88, 5.83, "In questo ti tengo *d'occhio*!")],
    5: [(0.48, 1.30, "Al *primo* posto"), (1.30, 2.24, "gli *avanzi di Natale*"), (2.24, 2.95, "durano *un giorno*,"),
        (2.96, 4.60, "ma tu continui a *festeggiare*"), (4.60, 5.65, "fino all'*Epifania*!")],
    6: [(1.84, 2.70, "*Goditi* le feste,"), (2.70, 4.02, "non è un pranzo che compromette"), (4.02, 4.80, "i tuoi *risultati*,"),
        (4.80, 5.96, "ma sono le *abitudini*"), (5.96, 7.62, "che costruisci durante *tutto l'anno*.")],
    7: [(0.68, 1.50, "E se mi *segui*"), (1.50, 2.86, "hai scelto la *strada giusta*.")],
}
IG_AT = 0.95  # CTA: card Instagram su "segui"
HANDLE = "@moussa_cisse_personal_trainer"


def ease_out_back(x, s=1.7):
    x = min(1, max(0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2

def ease_out(x):
    x = min(1, max(0, x)); return 1 - (1 - x) ** 3

def F(fd, w, s): return ImageFont.truetype(f"{fd}/Montserrat-{w}.ttf", s)

def rr_mask(w, h, r, ss=4):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), radius=r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)

def shadowed(img, blur, op=0.55, dy=0.0):
    pad = int(blur * 3)
    out = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    a = Image.new("L", out.size, 0); a.paste(img.split()[3], (pad, pad + int(dy)))
    a = a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0)); sh.putalpha(a)
    out.alpha_composite(sh); out.alpha_composite(img, (pad, pad))
    return out

def build_card(path, size):
    im = ImageOps.fit(Image.open(path).convert("RGB"), (size, size), Image.LANCZOS)
    b = int(size * 0.022); full = size + 2 * b
    card = Image.new("RGBA", (full, full), (0, 0, 0, 0))
    card.paste(Image.new("RGBA", (full, full), WHITE), (0, 0), rr_mask(full, full, int(full * 0.07)))
    card.paste(im, (b, b), rr_mask(size, size, int(size * 0.065)))
    return shadowed(card, full * 0.035, dy=full * 0.02)

def text_img(txt, font, fill, stroke=0, sfill=INK):
    l, t, r, b = font.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - t), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    return im

def render_sub(text, fd):
    fs = int(W * 0.058); font = F(fd, "900", fs); stroke = max(2, int(fs * 0.11)); maxw = int(W * 0.84)
    toks, hl = [], False
    for part in text.replace("*", "\x00*\x00").split("\x00"):
        if part == "*": hl = not hl; continue
        for w in part.split():
            w = w.strip(",.")
            if w: toks.append((w.upper(), hl))
    lines, cur = [], []
    for t in toks:
        if cur and font.getlength(" ".join(x[0] for x in cur + [t])) > maxw: lines.append(cur); cur = [t]
        else: cur.append(t)
    if cur: lines.append(cur)
    lh = int(fs * 1.18)
    img = Image.new("RGBA", (W, lh * len(lines) + stroke * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(img); sp = font.getlength(" ")
    for i, ln in enumerate(lines):
        x = (W - (sum(font.getlength(w) for w, _ in ln) + sp * (len(ln) - 1))) / 2; y = stroke * 2 + i * lh
        for w, h in ln:
            d.text((x, y), w, font=font, fill=YEL if h else WHITE, stroke_width=stroke, stroke_fill=INK); x += font.getlength(w) + sp
    sh = img.split()[3].filter(ImageFilter.GaussianBlur(fs * 0.12)).point(lambda v: int(v * 0.6))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0)); out.putalpha(sh); out.alpha_composite(img)
    return out

def paste_scaled(fr, img, cx, cy, scale, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    if abs(scale - 1) > 1e-3: img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    if alpha < 1: img = img.copy(); img.putalpha(img.split()[3].point(lambda v: int(v * alpha)))
    fr.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


class Panel:
    """Classifica: 5 linee (1 in alto, 5 in basso) che si compilano dal 5 all'1."""
    X0, Y0, PW = 54, 1268, 850
    HEAD, ROWH = 74, 78

    def __init__(self, fd):
        self.fd = fd; self.PH = self.HEAD + 5 * self.ROWH + 26
        bg = Image.new("RGBA", (self.PW, self.PH), (0, 0, 0, 0))
        bg.paste(Image.new("RGBA", (self.PW, self.PH), (18, 18, 18, 215)), (0, 0), rr_mask(self.PW, self.PH, 26))
        d = ImageDraw.Draw(bg)
        third = self.PW // 3
        for i, c in enumerate((GREEN, RED, YEL)):
            d.rectangle((i * third, self.HEAD - 8, (i + 1) * third if i < 2 else self.PW, self.HEAD - 2), fill=c)
        f1 = F(fd, "900i", 34); f2 = F(fd, "800", 20)
        d.text((30, 18), "TOP 5", font=f1, fill=YEL)
        d.text((30 + f1.getlength("TOP 5 ") + 6, 26), "ALIMENTI INSIDIOSI DELLE FESTE", font=f2, fill=WHITE)
        self.bg = shadowed(bg, 18, 0.5); self.pad = (self.bg.width - self.PW) // 2
        self.fl = F(fd, "900i", 44); self.fn = F(fd, "900", 40)
        self.labels = {n: text_img(LABELS[n], self.fl, WHITE) for n in LABELS}
        self.nums = {}
        for n in range(1, 6):
            for on in (0, 1):
                b = Image.new("RGBA", (58, 58), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
                bd.rounded_rectangle((0, 0, 57, 57), 14, fill=YEL if on else (255, 255, 255, 40), outline=None if on else (255, 255, 255, 110), width=2)
                t = str(n); fw = self.fn.getlength(t)
                bd.text(((58 - fw) / 2, 4), t, font=self.fn, fill=INK if on else (255, 255, 255, 200))
                self.nums[(n, on)] = b

    def draw(self, fr, t, fill_times, active, appear_t=None, exit_t=None, glow_t=None):
        dy, alpha = 0, 1.0
        if appear_t is not None:
            if t < appear_t: return
            k = (t - appear_t) / 0.45; dy = int((1 - ease_out(k)) * 260); alpha = min(1, k * 2)
        if exit_t is not None and t >= exit_t:
            k = (t - exit_t) / 0.35
            if k >= 1: return
            dy = int(ease_out(k) * 300); alpha = 1 - k
        layer = Image.new("RGBA", (self.bg.width, self.bg.height), (0, 0, 0, 0))
        layer.alpha_composite(self.bg)
        d = ImageDraw.Draw(layer); p = self.pad
        for n in range(1, 6):
            y = p + self.HEAD + 12 + (n - 1) * self.ROWH
            ft = fill_times.get(n)
            filled = ft is not None and t >= ft
            # linea: si disegna in entrata (intro) sfalsata
            lk = 1.0 if appear_t is None else ease_out((t - appear_t - 0.25 - (5 - n) * 0.07) / 0.35)
            if n == active and filled:
                hk = min(1, (t - ft) / 0.25)
                hl = Image.new("RGBA", (self.PW - 28, self.ROWH - 10), (255, 199, 44, int(46 * hk)))
                layer.alpha_composite(hl, (p + 14, y - 4))
                d.rectangle((p + 14, y - 4, p + 20, y + self.ROWH - 15), fill=YEL)
            if glow_t is not None and t >= glow_t + (5 - n) * 0.09:
                gk = (t - glow_t - (5 - n) * 0.09) / 0.5
                if gk < 1:
                    hl = Image.new("RGBA", (self.PW - 28, self.ROWH - 10), (255, 199, 44, int(70 * math.sin(math.pi * gk))))
                    layer.alpha_composite(hl, (p + 14, y - 4))
            nb = self.nums[(n, 1 if filled else 0)]
            if filled and t - ft < 0.3:
                s = 0.6 + 0.4 * ease_out_back((t - ft) / 0.3, 2.4)
                nb = nb.resize((int(58 * s), int(58 * s)), Image.BILINEAR)
            layer.alpha_composite(nb, (p + 30 + (58 - nb.width) // 2, y + (58 - nb.height) // 2))
            lx0, lx1, ly = p + 112, p + self.PW - 34, y + 50
            if not filled:
                d.rectangle((lx0, ly, lx0 + int((lx1 - lx0) * max(0, lk)), ly + 3), fill=(255, 255, 255, 120))
            else:
                k = ease_out((t - ft) / 0.38)
                lab = self.labels[n]
                cw = int(lab.width * k)
                if cw > 0:
                    layer.alpha_composite(lab.crop((0, 0, cw, lab.height)), (lx0 + int((1 - k) * 30), y + 6))
                d.rectangle((lx0, ly + 4, lx1, ly + 6), fill=(255, 199, 44, 150))
        if alpha < 1: layer.putalpha(layer.split()[3].point(lambda v: int(v * alpha)))
        fr.alpha_composite(layer, (self.X0 - p, self.Y0 - p + dy))


def number_img(n, fd):
    f = F(fd, "900i", 250); num = text_img(f"{n}°", f, YEL, 12)
    lab = text_img("POSTO", F(fd, "900i", 44), WHITE)
    pill = Image.new("RGBA", (lab.width + 40, lab.height + 22), (0, 0, 0, 0))
    pill.paste(Image.new("RGBA", pill.size, INK), (0, 0), rr_mask(pill.width, pill.height, 14))
    pill.alpha_composite(lab, (20, 11))
    w = max(num.width, pill.width); out = Image.new("RGBA", (w + 80, num.height + pill.height + 80), (0, 0, 0, 0))
    if n == 1:  # oro: alone
        g = Image.new("L", out.size, 0); ImageDraw.Draw(g).ellipse((10, 0, out.width - 10, num.height + 60), fill=200)
        g = g.filter(ImageFilter.GaussianBlur(40)); glow = Image.new("RGBA", out.size, (255, 199, 44, 0)); glow.putalpha(g.point(lambda v: int(v * 0.55)))
        out.alpha_composite(glow)
    out.alpha_composite(num, ((out.width - num.width) // 2, 20))
    out.alpha_composite(pill, ((out.width - pill.width) // 2, 20 + num.height - 30))
    return shadowed(out, 16, 0.6)


def ig_card(fd, logo):
    cw, ch = 900, 300
    c = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    c.paste(Image.new("RGBA", (cw, ch), (18, 18, 18, 235)), (0, 0), rr_mask(cw, ch, 34))
    d = ImageDraw.Draw(c)
    for i, col in enumerate((GREEN, RED, YEL)):
        d.rectangle((i * cw // 3, ch - 14, (i + 1) * cw // 3, ch - 1), fill=col)
    c.paste(Image.new("RGBA", (cw, ch), (0, 0, 0, 0)), (0, 0), Image.eval(rr_mask(cw, ch, 34), lambda v: 255 - v))
    lg = Image.open(logo).convert("RGBA").resize((190, 190), Image.LANCZOS); c.alpha_composite(lg, (40, 46))
    d.text((260, 62), "SEGUIMI SU INSTAGRAM", font=F(fd, "800", 30), fill=YEL)
    d.text((260, 108), "MOUSSAFIT", font=F(fd, "900i", 66), fill=WHITE)
    d.text((262, 190), HANDLE, font=F(fd, "800", 29), fill=WHITE)
    return shadowed(c, 24, 0.6)


def main():
    ap = argparse.ArgumentParser()
    for k in ("src", "img", "fonts", "sfx", "logo", "out"): ap.add_argument(k)
    ap.add_argument("--preview", action="store_true"); ap.add_argument("--crf", type=int, default=17)
    a = ap.parse_args(); fd = a.fonts

    # timeline in uscita
    starts, t = [], 0.0
    for c, i, o in SEGS:
        starts.append(t); t += (o - i) / SPEED
    total = t; N = int(round(total * FPS))
    def T(seg, x): return starts[seg] + (x - SEGS[seg][1]) / SPEED

    fill_times = {RANK[s]: T(s, ROW_AT[s]) for s in RANK}
    panel = Panel(fd)
    nums = {s: (T(s, NUM_AT[s]), number_img(RANK[s], fd)) for s in RANK}
    card_size = 340
    cache = {}
    cards = []
    for s, lst in CARDS.items():
        for x, f, pos in lst:
            if f not in cache: cache[f] = build_card(f"{a.img}/{f}", card_size if pos == "R" else 380)
            cards.append((s, T(s, x) - 0.10, cache[f], pos))
    subs = [(T(s, b), T(s, e), render_sub(txt, fd)) for s, lst in SUBS.items() for b, e, txt in lst]
    title = [(T(0, x), text_img(txt, F(fd, "900i", sz), col, 8)) for x, txt, sz, col in TITLE]
    pl = text_img(TITLE_PILL[1], F(fd, "800", 30), WHITE)
    pill = Image.new("RGBA", (pl.width + 44, pl.height + 24), (0, 0, 0, 0))
    pill.paste(Image.new("RGBA", pill.size, GREEN), (0, 0), rr_mask(pill.width, pill.height, 20)); pill.alpha_composite(pl, (22, 12))
    title.append((T(0, TITLE_PILL[0]), shadowed(pill, 10, 0.5)))
    ig = (T(7, IG_AT), ig_card(fd, a.logo))
    panel_in = T(0, PANEL_IN); panel_out = starts[7] + 0.05; glow_t = starts[6] + 0.15
    eye_t = T(*EYE_ZOOM)

    # audio
    sfx = []  # (time, file, vol)
    for s in range(1, len(SEGS)): sfx.append((starts[s] - 0.20, "whoosh.wav", 0.55))
    for s, (tt, _) in nums.items(): sfx.append((tt - 0.03, "hit.wav", 0.9))
    for _, tt, _, _ in cards: sfx.append((tt, "pop.wav", 0.85))
    for n, tt in fill_times.items(): sfx.append((tt + 0.05, "ding.wav", 0.32))
    for tt, _ in title: sfx.append((tt, "pop.wav", 0.75))
    sfx.append((ig[0], "pop.wav", 0.85)); sfx.append((glow_t, "ding.wav", 0.3))
    sfx = [(max(0, x), f, v) for x, f, v in sfx if x < total]
    ain, flt = [], []
    for k, (c, i, o) in enumerate(SEGS):
        ain += ["-ss", f"{i:.3f}", "-t", f"{o - i:.3f}", "-i", f"{a.src}/{c}.mov"]
        flt.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atempo={SPEED},afade=t=in:d=0.015,areverse,afade=t=in:d=0.025,areverse[s{k}]")
    nseg = len(SEGS)
    flt.append("".join(f"[s{k}]" for k in range(nseg)) + f"concat=n={nseg}:v=0:a=1[voice]")
    for j, (x, f, v) in enumerate(sfx):
        ain += ["-i", f"{a.sfx}/{f}"]; ms = int(x * 1000)
        flt.append(f"[{nseg + j}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v},adelay={ms}|{ms}[x{j}]")
    flt.append("[voice]" + "".join(f"[x{j}]" for j in range(len(sfx))) + f"amix=inputs={len(sfx) + 1}:normalize=0:duration=first,alimiter=limit=0.79:level=0[a]")
    wav = a.out + ".wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ain, "-filter_complex", ";".join(flt), "-map", "[a]", "-t", f"{total:.3f}", wav], check=True)

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast" if a.preview else "slow",
                            "-crf", str(a.crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
                            "-frames:v", str(N), a.out], stdin=subprocess.PIPE)
    n = 0
    for s, (c, i, o) in enumerate(SEGS):
        seg_n = int(round(starts[s + 1] * FPS)) - n if s + 1 < nseg else N - n
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{i:.3f}", "-i", f"{a.src}/{c}.mov", "-t", f"{o - i + 0.2:.3f}",
                                "-vf", f"setpts=PTS/{SPEED},fps={FPS},scale={W}:{H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               stdout=subprocess.PIPE)
        last = None
        for _ in range(seg_n):
            buf = dec.stdout.read(W * H * 3)
            if len(buf) == W * H * 3: last = buf
            t = n / FPS; lt = t - starts[s]
            base = Image.frombuffer("RGB", (W, H), last)
            # zoom: punch sul taglio + lenta spinta + zoom "d'occhio" + scossa sul numero
            z = 1.0 + 0.025 * lt / max(0.1, (o - i) / SPEED)
            if s > 0: z += 0.09 * (1 - ease_out(lt / 0.28))
            if s == 4 and t >= eye_t: z += 0.13 * ease_out((t - eye_t) / 0.35)
            sx = sy = 0
            if s in nums and 0 <= t - nums[s][0] < 0.25:
                k = (t - nums[s][0]) / 0.25; amp = 16 * (1 - k)
                sx = amp * math.sin(k * 40); sy = amp * math.cos(k * 33); z += 0.03 * (1 - k)
            if z > 1.001 or sx or sy:
                cw, ch = W / z, H / z; cx, cy = W / 2 + sx, H * 0.40 + sy
                x0 = min(max(0, cx - cw * 0.5), W - cw); y0 = min(max(0, cy - ch * 0.40), H - ch)
                base = base.transform((W, H), Image.AFFINE, (cw / W, 0, x0, 0, ch / H, y0), Image.BILINEAR)
            fr = base.convert("RGBA")
            # titolo intro
            if s == 0:
                ys = [150, 262, 384, 470]
                for (tt, im), y in zip(title, ys):
                    if t >= tt: paste_scaled(fr, im, W / 2, y, 0.4 + 0.6 * ease_out_back((t - tt) / 0.22), min(1, (t - tt) * 8))
            # numero posizione
            if s in nums:
                tt, im = nums[s]
                if t >= tt:
                    k = (t - tt) / 0.22
                    paste_scaled(fr, im, W * 0.235, 300, 2.3 - 1.3 * ease_out(k) if k < 1 else 1.0, min(1, k * 3))
            # immagini
            act = None
            for cs, tt, im, pos in cards:
                if cs == s and t >= tt: act = (tt, im, pos)
            if act:
                tt, im, pos = act; k = (t - tt) / 0.18
                cx = W * 0.72 if pos == "R" else W / 2
                slide = (1 - ease_out(k)) * 60
                paste_scaled(fr, im, cx + slide, 300 if pos == "R" else 300, 0.55 + 0.45 * ease_out_back(k, 1.9), min(1, k * 2.5))
            # classifica
            if s < 7 or t < panel_out + 0.4:
                active = RANK.get(s)
                panel.draw(fr, t, fill_times, active, appear_t=panel_in if s == 0 else None,
                           exit_t=panel_out if s == 7 else None, glow_t=glow_t if s >= 6 else None)
            # card instagram
            if s == 7 and t >= ig[0]:
                paste_scaled(fr, ig[1], W / 2, 1440, 0.5 + 0.5 * ease_out_back((t - ig[0]) / 0.25, 1.8), min(1, (t - ig[0]) * 6))
            # sottotitoli
            for b, e, im in subs:
                if b <= t < e:
                    fr.alpha_composite(im, (0, 1062)); break
            enc.stdin.write(fr.convert("RGB").tobytes()); n += 1
            if n % 150 == 0: print(f"frame {n}/{N}", file=sys.stderr, flush=True)
        dec.stdout.close(); dec.wait()
    enc.stdin.close(); sys.exit(enc.wait())


if __name__ == "__main__":
    main()
