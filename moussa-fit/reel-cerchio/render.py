#!/usr/bin/env python3
"""MOUSSA FIT – reel "Il cerchio": velocità 1.1x, immagini concetto con pop, sottotitoli.

Uso: python3 render.py SRC.mov IMG_DIR FONT_DIR POP.wav OUT.mp4 --width 1080 --fps 30
"""
import argparse, json, math, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

SPEED = 1.1
YELLOW = (255, 199, 44, 255)
WHITE = (255, 255, 255, 255)

# Ogni frase del "gioco" (più… / meno… / meglio…) = pop + immagine, già presente quando dice "più".
# (inizio frase nel video originale in s, file immagine). Lati alternati sx/dx a ogni pop.
CONCEPTS = [
    (0.00, "01_sollevi_pesante.png"),   # Più sollevi pesante
    (1.18, "02_forte.png"),             # più diventi forte
    (2.64, "02_forte.png"),             # Più diventi forte
    (3.90, "03_muscoli.png"),           # più costruisci i muscoli
    (5.56, "03_muscoli.png"),           # Più costruisci i muscoli
    (6.88, "04_calorie_riposo.png"),    # più bruci calorie a riposo
    (8.90, "04_calorie_riposo.png"),    # Più bruci calorie a riposo
    (10.56, "05_perdita_grasso.png"),   # più facile la perdita di grasso
    (13.00, "05_perdita_grasso.png"),   # Più facile la perdita di grasso
    (15.08, "06_insulina.png"),         # meglio la sensibilità all'insulina
    (17.72, "06_insulina.png"),         # Meglio la sensibilità all'insulina
    (19.58, "07_stoccaggio_grasso.png"),# meno stoccaggio del grasso
    (21.62, "07_stoccaggio_grasso.png"),# Meno stoccaggio del grasso
    (23.04, "08_infiammazione.png"),    # meno infiammazione
    (24.44, "08_infiammazione.png"),    # Meno infiammazione
    (25.58, "09_ormoni.png"),           # meglio i tuoi ormoni
    (27.04, "09_ormoni.png"),           # Meglio i tuoi ormoni
    (28.68, "10_energia.png"),          # più energia
    (30.00, "10_energia.png"),          # Più energia
    (30.76, "11_allenarti_duramente.png"), # più voglia di allenarti duramente
    (33.00, "11_allenarti_duramente.png"), # Più vuoi allenarti duramente
    (34.60, "12_sollevare_pesante.png"),   # più puoi sollevare pesante
    (36.80, "13_palestra.png"),            # Tutto il cerchio inizia in palestra
]
SYNC_LEAD = 0.12  # l'immagine è già piena sulla prima sillaba ("più")
CONCEPTS_END = 40.15
END_TEXT_FROM = 40.2  # da qui il video ha già testo in basso  # prima della card Instagram già presente nel video

# Sottotitoli: (inizio, fine, testo) nel tempo originale. *parola* = evidenziata in giallo
SUBS = [
    (0.00, 1.10, "Più sollevi *pesante*,"), (1.18, 2.50, "più diventi *forte*."),
    (2.64, 3.85, "Più diventi *forte*,"), (3.90, 5.50, "più costruisci i *muscoli*."),
    (5.56, 6.80, "Più costruisci i *muscoli*,"), (6.88, 8.80, "più bruci *calorie* a riposo."),
    (8.90, 10.50, "Più bruci *calorie* a riposo,"), (10.56, 12.95, "più facile diventa la *perdita di grasso*."),
    (13.00, 15.00, "Più facile diventa la *perdita di grasso*,"), (15.08, 17.65, "meglio sarà la tua *sensibilità all'insulina*."),
    (17.72, 19.50, "Meglio è la tua *sensibilità all'insulina*,"), (19.58, 21.55, "meno *stoccaggio del grasso*."),
    (21.62, 22.98, "Meno *stoccaggio del grasso*,"), (23.04, 24.38, "meno *infiammazione*."),
    (24.44, 25.50, "Meno *infiammazione*,"), (25.58, 27.00, "meglio sono i tuoi *ormoni*."),
    (27.04, 28.60, "Meglio sono i tuoi *ormoni*,"), (28.68, 29.95, "più *energia*."),
    (30.00, 30.70, "Più *energia*,"), (30.76, 32.95, "più hai voglia di allenarti *duramente*."),
    (33.00, 34.55, "Più vuoi allenarti *duramente*,"), (34.60, 36.70, "più puoi sollevare *pesante*."),
    (36.80, 38.60, "Tutto il *cerchio* inizia"), (38.64, 40.15, "in *palestra* e da *me*."),
    (40.22, 42.60, "E se mi segui, hai scelto la *strada giusta*."),
    (42.74, 43.62, "Scrivimi in *DM*"), (43.66, 45.30, "se vuoi un percorso *adatto a te*."),
]


def ease_out_back(x, s=1.9):
    x -= 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def build_card(path, size, radius_frac=0.07, border_frac=0.018):
    im = ImageOps.fit(Image.open(path).convert("RGB"), (size, size), Image.LANCZOS, centering=(0.5, 0.4))
    b = max(2, int(size * border_frac))
    full = size + 2 * b
    card = Image.new("RGBA", (full, full), (0, 0, 0, 0))
    m = Image.new("L", (full * 4, full * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, full * 4 - 1, full * 4 - 1), radius=int(full * radius_frac * 4), fill=255)
    m = m.resize((full, full), Image.LANCZOS)
    border = Image.new("RGBA", (full, full), WHITE)
    card.paste(border, (0, 0), m)
    mi = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mi).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), radius=int(size * radius_frac * 4 * 0.92), fill=255)
    mi = mi.resize((size, size), Image.LANCZOS)
    card.paste(im, (b, b), mi)
    # ombra
    pad = int(full * 0.12)
    out = Image.new("RGBA", (full + 2 * pad, full + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sm = Image.new("L", out.size, 0)
    sm.paste(m, (pad, pad + int(full * 0.03)))
    sm = sm.filter(ImageFilter.GaussianBlur(full * 0.04)).point(lambda v: int(v * 0.55))
    sh.putalpha(sm)
    out.alpha_composite(sh)
    out.alpha_composite(card, (pad, pad))
    return out


def render_sub(text, W, font_path):
    fs = int(W * 0.058)
    font = ImageFont.truetype(font_path, fs)
    stroke = max(2, int(fs * 0.11))
    maxw = int(W * 0.84)
    # token con flag evidenziazione
    toks, hl = [], False
    for part in text.replace("*", "\x00*\x00").split("\x00"):
        if part == "*":
            hl = not hl
            continue
        for w in part.split():
            w = w.strip(",.")
            if w:
                toks.append((w.upper(), hl))
    lines, cur = [], []
    for t in toks:
        trial = " ".join(x[0] for x in cur + [t])
        if cur and font.getlength(trial) > maxw:
            lines.append(cur); cur = [t]
        else:
            cur.append(t)
    if cur:
        lines.append(cur)
    lh = int(fs * 1.18)
    img = Image.new("RGBA", (W, lh * len(lines) + stroke * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    sp = font.getlength(" ")
    for i, ln in enumerate(lines):
        total = sum(font.getlength(w) for w, _ in ln) + sp * (len(ln) - 1)
        x = (W - total) / 2
        y = stroke * 2 + i * lh
        for w, h in ln:
            d.text((x, y), w, font=font, fill=YELLOW if h else WHITE, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
            x += font.getlength(w) + sp
    # leggera ombra
    shadow = img.split()[3].filter(ImageFilter.GaussianBlur(fs * 0.12)).point(lambda v: int(v * 0.6))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.putalpha(shadow)
    out.alpha_composite(img)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("imgdir"); ap.add_argument("fontdir"); ap.add_argument("pop"); ap.add_argument("out")
    ap.add_argument("--width", type=int, default=1080); ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=20); ap.add_argument("--preset", default="medium")
    ap.add_argument("--codec", default="libx264")
    a = ap.parse_args()

    W = a.width; H = W * 16 // 9
    dur_in = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.src]).decode())
    dur = dur_in / SPEED
    nframes = int(dur * a.fps)

    card_size = int(W * 0.30)
    cards = [(max(0.0, t - SYNC_LEAD) / SPEED, build_card(f"{a.imgdir}/{f}", card_size)) for t, f in CONCEPTS]
    end_t = CONCEPTS_END / SPEED
    top = int(H * 0.15)
    xs = [int(W * 0.24), int(W * 0.76)]  # sinistra / destra, alternate seguendo il dito
    subs = [(s / SPEED, e / SPEED, render_sub(txt, W, f"{a.fontdir}/Montserrat-900.ttf")) for s, e, txt in SUBS]
    sub_y = int(H * 0.645)
    sub_y_end = int(H * 0.50)

    POP_IN, POP_OUT = 0.16, 0.10

    vf = f"setpts=PTS/{SPEED},fps={a.fps},scale={W}:{H}:flags=lanczos,format=yuv420p[base];[base][1:v]overlay=0:0:format=auto,format=yuv420p[v]"
    delays = [int(t * 1000) for t, _ in cards]
    pops = "".join(f"[2:a]adelay={d}|{d},volume=0.9[p{i}];" for i, d in enumerate(delays))
    mix = "[0:a]atempo=1.1[sp];" + pops + "[sp]" + "".join(f"[p{i}]" for i in range(len(delays))) + f"amix=inputs={len(delays)+1}:normalize=0:duration=first,alimiter=limit=0.79:level=0[a]"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", a.src,
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-",
           "-i", a.pop,
           "-filter_complex", f"[0:v]{vf};{mix}", "-map", "[v]", "-map", "[a]",
           "-c:v", a.codec, "-preset", a.preset, "-crf", str(a.crf), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-t", f"{dur:.3f}", a.out]
    if a.codec == "libx265":
        cmd[cmd.index("-crf"):cmd.index("-crf")] = ["-tag:v", "hvc1"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    blank = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for n in range(nframes):
        t = n / a.fps
        fr = blank.copy()
        # immagine concetto attiva
        idx = None
        for i, (st, _) in enumerate(cards):
            if t >= st and t < end_t + POP_OUT:
                idx = i
        if idx is not None:
            st, card = cards[idx]
            cx = xs[idx % 2]
            side = -1 if idx % 2 == 0 else 1
            k = (t - st) / POP_IN
            if t >= end_t:
                q = 1 - (t - end_t) / POP_OUT
                scale, alpha = 0.6 + 0.4 * q, q
            elif k < 1:
                scale = 0.55 + 0.45 * ease_out_back(min(1, k))
                alpha = min(1, k * 2.5)
            else:
                scale, alpha = 1.0, 1.0
            if alpha > 0.01:
                c = card
                if abs(scale - 1) > 1e-3:
                    c = card.resize((max(1, int(card.width * scale)), max(1, int(card.height * scale))), Image.BILINEAR)
                if alpha < 1:
                    c = c.copy(); c.putalpha(c.split()[3].point(lambda v: int(v * alpha)))
                slide = int((1 - min(1, max(0, k))) * W * 0.06) * side if t < end_t else 0
                fr.alpha_composite(c, (cx + slide - c.width // 2, top + (card.height - c.height) // 2))
        for s, e, img in subs:
            if s <= t < e:
                # nel finale c'è già la scritta "INFO IN DM" in basso: sottotitolo più in alto
                fr.alpha_composite(img, (0, sub_y_end if s >= END_TEXT_FROM / SPEED else sub_y))
                break
        p.stdin.write(fr.tobytes())
        if n % (a.fps * 5) == 0:
            print(f"frame {n}/{nframes}", file=sys.stderr, flush=True)
    p.stdin.close()
    sys.exit(p.wait())


if __name__ == "__main__":
    main()
