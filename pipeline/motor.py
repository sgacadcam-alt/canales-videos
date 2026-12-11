"""Motor de vídeo de ¿Y Eso Da Dinero?
Uso:
  python3 motor.py <carpeta> stills [indices...]   -> fotogramas de prueba en <carpeta>/stills
  python3 motor.py <carpeta> render                -> <carpeta>/video_mudo.mp4
  python3 motor.py <carpeta> timeline              -> imprime duración y capítulos
La carpeta contiene guion.json (ver INSTRUCCIONES.md) y, tras la voz, timings.json.
"""
import json, math, os, subprocess, sys, random
from PIL import Image, ImageDraw, ImageFont

Y, K, WH, OR = (255, 211, 26), (17, 17, 17), (255, 255, 255), (255, 122, 61)
FONTDIRS = ["/usr/share/fonts/truetype/google-fonts/ofl", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")]
def findfont(*names):
    for d in FONTDIRS:
        for root, _, files in os.walk(d):
            for n in names:
                if n in files: return os.path.join(root, n)
    raise SystemExit(f"Falta la fuente {names}")
F_BIG = findfont("ArchivoBlack-Regular.ttf")
F_TXT = findfont("FiraSans-Bold.ttf")
F_SEMI = findfont("FiraSans-SemiBold.ttf")
_fc = {}
def font(p, s):
    if (p, s) not in _fc: _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]

FPS = 30
LAYOUTS = {
    "largo": dict(W=1920, H=1080, maxw=1600, big=150, big_y=470, big_y_sm=430, sm=54, num=260, num_y=400, num_sm_top=585,
                  list_title_y=150, list_x=480, list_y=330, list_step=120, list_font=72, title_font=64,
                  sub_font=44, sub_bottom=1040, sub_maxw=1500, q_base=860, q_n=11, q_gap=125, q_scale=1.0, q_text_y=330,
                  tab_x1=360, tab_x2=1560, tab_y=260, tab_step=118, cmp_w=680, cmp_gap=780, cmp_x=230, cmp_y=290, head=30, logo=150),
    "short": dict(W=1080, H=1920, maxw=940, big=118, big_y=760, big_y_sm=700, sm=56, num=230, num_y=720, num_sm_top=880,
                  list_title_y=430, list_x=110, list_y=600, list_step=130, list_font=66, title_font=58,
                  sub_font=48, sub_bottom=1560, sub_maxw=900, q_base=1300, q_n=7, q_gap=140, q_scale=1.0, q_text_y=600,
                  tab_x1=70, tab_x2=1010, tab_y=600, tab_step=130, cmp_w=440, cmp_gap=480, cmp_x=60, cmp_y=640, head=34, logo=96),
}

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def back(x):
    x = max(0, min(1, x)); c = 1.4
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def wrap(d, text, f, maxw):
    ls, cur = [], ""
    for w in text.split():
        c = (cur + " " + w).strip()
        if d.textlength(c, font=f) <= maxw or not cur: cur = c
        else: ls.append(cur); cur = w
    if cur: ls.append(cur)
    return ls

def text_block(text, path, size, color, maxw, maxlines=3, lh=1.08):
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    while True:
        f = font(path, size); ls = wrap(tmp, text, f, maxw)
        if (len(ls) <= maxlines and max(tmp.textlength(l, font=f) for l in ls) <= maxw) or size < 36: break
        size -= 6
    asc, desc = f.getmetrics(); lhp = int((asc + desc) * lh)
    wmax = int(max(tmp.textlength(l, font=f) for l in ls)) + 20
    im = Image.new("RGBA", (wmax, lhp * len(ls) + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for j, l in enumerate(ls): d.text((wmax / 2, 10 + j * lhp), l, font=f, fill=color, anchor="ma")
    return im

def fade(im, a):
    if a >= 0.999: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im

def paste_anim(fr, im, cx, cy, p, scale_from=0.86, dy=0):
    if p <= 0: return
    s = scale_from + (1 - scale_from) * back(p) if scale_from != 1 else 1
    if abs(s - 1) > 0.004: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
    im = fade(im, ease(p * 1.6))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2 + dy * (1 - ease(p)))))

def fg_of(bg): return K if bg == Y else WH
def acc_of(bg): return K if bg == Y else Y

class Video:
    def __init__(self, folder):
        self.dir = folder
        g = json.load(open(os.path.join(folder, "guion.json"), encoding="utf-8"))
        self.fmt = g.get("formato", "largo"); self.L = LAYOUTS[self.fmt]; self.W, self.H = self.L["W"], self.L["H"]
        self.brand = g.get("marca", "¿Y ESO DA DINERO?")
        self.secs = {k: (v.get("label", ""), Y if v.get("fondo", "amarillo") == "amarillo" else K) for k, v in g["secciones"].items()}
        self.lines = g["lineas"]; self.cache = {}
        rnd = random.Random(7)
        self.dots = [(rnd.uniform(0, self.W), rnd.uniform(0, self.H), rnd.uniform(8, 26), rnd.uniform(-12, 12)) for _ in range(22)]
        self.tl, self.total = self.timeline()

    def timeline(self):
        tm = {}; p = os.path.join(self.dir, "timings.json")
        if os.path.exists(p): tm = json.load(open(p))
        t, out = 0.4, []
        for i, l in enumerate(self.lines):
            if i > 0 and self.lines[i - 1]["s"] != l["s"]: t += 0.45
            d = tm.get(str(i), 0.065 * len(l.get("tts", l["sub"])) + 0.3)
            out.append((t, d)); t += d + 0.25
        return out, t + 1.2

    def cached(self, key, fn):
        if key not in self.cache: self.cache[key] = fn()
        return self.cache[key]

    def person(self, d, x, y, col, s, bob):
        r = int(26 * s); y += bob
        d.ellipse((x - r, y - 150 * s - r, x + r, y - 150 * s + r), fill=col)
        d.rounded_rectangle((x - 38 * s, y - 115 * s, x + 38 * s, y), radius=int(30 * s), fill=col)

    def queue(self, fr, t, bg, night):
        L = self.L; d = ImageDraw.Draw(fr); col = fg_of(bg); hi = OR if bg == Y else Y
        n, gap, base = L["q_n"], L["q_gap"], L["q_base"]; x0 = self.W / 2 - (n - 1) * gap / 2
        shift = (t * 18) % gap; mid = n // 2
        for k in range(n + 1):
            x = x0 + k * gap - shift
            if x < 80 or x > self.W - 80: continue
            bob = int(4 * math.sin(t * 3 + k)); self.person(d, x, base, hi if k == mid else col, L["q_scale"], bob)
            if k == mid:
                d.ellipse((x - 34, base - 270 + bob, x + 34, base - 202 + bob), fill=hi)
                d.text((x, base - 236 + bob), "€", font=font(F_BIG, 46), fill=bg, anchor="mm")
        if night:
            mx = self.W - 300; d.ellipse((mx, 160, mx + 120, 280), fill=Y if bg == K else K); d.ellipse((mx + 35, 145, mx + 155, 265), fill=bg)

    def spec(self, fr, i, v, t, bg):
        L = self.L; W = self.W; fg, ac = fg_of(bg), acc_of(bg); p = t / 0.4; typ = v["t"]
        if typ == "big":
            big = self.cached(("big", i), lambda: text_block(v["text"], F_BIG, L["big"], fg, L["maxw"], 3))
            has = bool(v.get("small")); cy = L["big_y_sm"] if has else L["big_y"]
            paste_anim(fr, big, W / 2, cy - (40 if has else 0), p)
            if has:
                sm = self.cached(("sm", i), lambda: text_block(v["small"], F_SEMI, L["sm"], fg, L["maxw"] - 100, 2))
                paste_anim(fr, sm, W / 2, cy + big.height / 2 + 30, (t - 0.25) / 0.4, 1, dy=30)
        elif typ == "num":
            val = float(v["val"]) * ease(t / 0.9); s = v.get("fmt", "{:.0f}").format(val)
            if v.get("comma"): s = s.replace(".", ",")
            d = ImageDraw.Draw(fr); size = L["num"]
            while d.textlength(s, font=font(F_BIG, size)) > L["maxw"] and size > 80: size -= 10
            d.text((W / 2, L["num_y"]), s, font=font(F_BIG, size), fill=fg, anchor="mm")
            bw = int(min(500, W * 0.45) * ease((t - 0.1) / 0.6)); yb = L["num_y"] + 145
            d.rectangle((W / 2 - bw / 2, yb, W / 2 + bw / 2, yb + 12), fill=OR if bg == Y else Y)
            if v.get("small"):
                sm = self.cached(("sm", i), lambda: text_block(v["small"], F_SEMI, L["sm"] + 2, fg, L["maxw"] - 150, 2))
                paste_anim(fr, sm, W / 2, L["num_sm_top"] + sm.height / 2, (t - 0.3) / 0.4, 1, dy=30)
        elif typ == "list":
            tt = self.cached(("lt", i), lambda: text_block(v["title"], F_BIG, L["title_font"], fg, L["maxw"], 2))
            fr.alpha_composite(tt, (int(W / 2 - tt.width / 2), L["list_title_y"]))
            items = v["items"][:v.get("n", len(v["items"]))]; f = font(F_TXT, L["list_font"])
            for k, it in enumerate(items):
                stag = v.get("stagger", False); new = stag or k == len(items) - 1
                q = ease((t - (k * 0.5 if stag else 0)) / 0.35) if new else 1
                if q <= 0: continue
                box = Image.new("RGBA", (W - L["list_x"], 110), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
                bd.rounded_rectangle((0, 0, 80, 80), radius=18, fill=ac if bg == K else K)
                bd.text((40, 40), str(k + 1), font=font(F_BIG, 46), fill=bg, anchor="mm")
                bd.text((110, 40), it, font=f, fill=fg, anchor="lm")
                fr.alpha_composite(fade(box, q), (L["list_x"] - int(60 * (1 - q)), L["list_y"] + k * L["list_step"]))
        elif typ == "table":
            tt = self.cached(("tt", v.get("title", "")), lambda: text_block(v.get("title", ""), F_BIG, L["title_font"] - 6, fg, L["maxw"] + 100, 2))
            fr.alpha_composite(tt, (int(W / 2 - tt.width / 2), L["tab_y"] - tt.height - 30))
            rows = v["rows"]; n = v.get("n", len(rows)); x1, x2 = L["tab_x1"], L["tab_x2"]
            f1 = font(F_TXT, 62 if self.fmt == "largo" else 52); f2 = font(F_BIG, 70 if self.fmt == "largo" else 58)
            for k in range(n):
                last = k == n - 1; q = ease(t / 0.35) if last else 1
                row = Image.new("RGBA", (x2 - x1, 104), (0, 0, 0, 0)); rd = ImageDraw.Draw(row)
                rd.rounded_rectangle((0, 0, x2 - x1, 100), radius=22, fill=(0, 0, 0, 22) if bg == Y else (255, 255, 255, 26))
                rd.text((36, 50), rows[k][0], font=f1, fill=fg, anchor="lm")
                rd.text((x2 - x1 - 36, 50), rows[k][1], font=f2, fill=((200, 70, 20) if bg == Y else Y) if last else fg, anchor="rm")
                fr.alpha_composite(fade(row, q), (x1 + int(80 * (1 - q)), L["tab_y"] + k * L["tab_step"]))
        elif typ == "queue":
            self.queue(fr, t, bg, v.get("night"))
            big = self.cached(("big", i), lambda: text_block(v["text"], F_BIG, int(L["big"] * 0.75), fg, L["maxw"], 3))
            paste_anim(fr, big, W / 2, L["q_text_y"], p)
        elif typ == "compare":
            tt = self.cached(("ct", v["title"]), lambda: text_block(v["title"], F_BIG, L["title_font"] + 6, fg, L["maxw"] + 100, 2))
            fr.alpha_composite(tt, (int(W / 2 - tt.width / 2), L["cmp_y"] - tt.height - 40))
            cw = L["cmp_w"]; sc = cw / 680
            for k, (lab, val, sub) in enumerate([v["a"], v["b"]][:v.get("show", 2)]):
                q = ease(t / 0.4) if k == v.get("show", 2) - 1 else 1
                if q <= 0: continue
                bx = Image.new("RGBA", (cw, int(440 * sc)), (0, 0, 0, 0)); bd = ImageDraw.Draw(bx)
                fill, tc = ((40, 40, 40), WH) if k == 0 else (Y if bg == K else K, K if bg == K else Y)
                bd.rounded_rectangle((0, 0, cw, int(440 * sc)), radius=36, fill=fill)
                bd.text((cw / 2, 80 * sc), lab, font=font(F_TXT, int(52 * sc)), fill=tc, anchor="mm")
                vs = int(130 * sc)
                while bd.textlength(val, font=font(F_BIG, vs)) > cw - 40: vs -= 6
                bd.text((cw / 2, 220 * sc), val, font=font(F_BIG, vs), fill=tc, anchor="mm")
                bd.text((cw / 2, 350 * sc), sub, font=font(F_SEMI, int(46 * sc)), fill=tc, anchor="mm")
                fr.alpha_composite(fade(bx, q), (L["cmp_x"] + k * L["cmp_gap"], L["cmp_y"] + int(50 * (1 - q))))
        elif typ in ("logo", "end"):
            big = self.cached(("logo",), lambda: text_block(self.brand, F_BIG, L["logo"], fg, L["maxw"] + 100, 2))
            cy = self.H * (0.35 if typ == "end" else 0.43); paste_anim(fr, big, W / 2, cy, p)
            if typ == "end":
                d = ImageDraw.Draw(fr); q = ease((t - 0.4) / 0.4)
                if q > 0:
                    bw, bh = 640, 130; x0 = W / 2 - bw / 2; y0 = cy + big.height / 2 + 40 + int(30 * (1 - q))
                    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=65, fill=(230, 30, 30))
                    d.text((W / 2, y0 + bh / 2), "SUSCRÍBETE", font=font(F_BIG, 64), fill=WH, anchor="mm")
                    sm = self.cached(("endsm",), lambda: text_block(v.get("small", "un trabajo que no sabías que existía, cada semana"), F_SEMI, 50, fg, L["maxw"], 2))
                    paste_anim(fr, sm, W / 2, y0 + bh + 40 + sm.height / 2, (t - 0.8) / 0.4, 1, dy=20)

    def sub(self, fr, text, bg, q):
        if q <= 0: return
        L = self.L; d = ImageDraw.Draw(fr); f = font(F_SEMI, L["sub_font"])
        ls = wrap(d, text, f, L["sub_maxw"])[:3]; lh = int(L["sub_font"] * 1.27); h = lh * len(ls) + 28
        wmax = max(d.textlength(l, font=f) for l in ls) + 60; y0 = L["sub_bottom"] - h
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.rounded_rectangle((int(self.W / 2 - wmax / 2), y0, int(self.W / 2 + wmax / 2), L["sub_bottom"]), radius=18,
                             fill=(17, 17, 17, int(225 * q)) if bg == Y else (255, 255, 255, int(235 * q)))
        tc = (255, 255, 255, int(255 * q)) if bg == Y else (17, 17, 17, int(255 * q))
        for j, l in enumerate(ls): od.text((self.W / 2, y0 + 14 + j * lh + lh / 2), l, font=f, fill=tc, anchor="mm")
        fr.alpha_composite(ov)

    def frame(self, T):
        lines, tl = self.lines, self.tl; idx = 0
        for k, (s, _) in enumerate(tl):
            if T >= s - 0.05: idx = k
        sec = lines[idx]["s"]; label, bg = self.secs[sec]
        first = next(k for k in range(len(lines)) if lines[k]["s"] == sec)
        prev = self.secs[lines[first - 1]["s"]][1] if first > 0 else None
        fr = Image.new("RGBA", (self.W, self.H)); d = ImageDraw.Draw(fr)
        d.rectangle((0, 0, self.W, self.H), fill=bg)
        ts = T - (tl[first][0] - 0.3)
        if prev is not None and prev != bg and ts < 0.4: d.rectangle((int(self.W * ease(ts / 0.4)), 0, self.W, self.H), fill=prev)
        dc = (240, 196, 10) if bg == Y else (34, 34, 34)
        for (x, y, r, vx) in self.dots:
            xx = (x + vx * T) % self.W; d.ellipse((xx - r, y - r, xx + r, y + r), fill=dc)
        fg = fg_of(bg); top = 52 if self.fmt == "largo" else 110
        d.text((60, top), self.brand, font=font(F_BIG, self.L["head"]), fill=fg)
        if label and self.fmt == "largo": d.text((self.W - 60, top), label, font=font(F_TXT, 32), fill=fg, anchor="ra")
        s, du = tl[idx]; t = max(T - s, 0)
        self.spec(fr, idx, lines[idx]["v"], t, bg)
        q = min(1, max(0, (T - s + 0.05) / 0.12))
        if T > s + du + 0.15 and idx + 1 < len(tl): q = 0
        if lines[idx]["v"]["t"] != "end": self.sub(fr, lines[idx]["sub"], bg, q)
        return fr.convert("RGB")

    def render(self):
        parts = os.path.join(self.dir, "parts"); os.makedirs(parts, exist_ok=True)
        secs = []
        for k, l in enumerate(self.lines):
            if not secs or secs[-1][0] != l["s"]: secs.append([l["s"], k])
        files = []
        for j, (sec, k) in enumerate(secs):
            st = 0 if j == 0 else self.tl[k][0] - 0.3
            en = self.total if j == len(secs) - 1 else self.tl[secs[j + 1][1]][0] - 0.3
            out = os.path.join(parts, f"{j:02d}_{sec}.mp4"); tmp = out + ".tmp.mp4"; files.append(out)
            if os.path.exists(out): continue
            n0, n1 = round(st * FPS), round(en * FPS)
            p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.W}x{self.H}",
                                  "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp],
                                 stdin=subprocess.PIPE)
            for n in range(n0, n1): p.stdin.write(self.frame(n / FPS).tobytes())
            p.stdin.close()
            if p.wait() == 0: os.replace(tmp, out); print("ok", out, flush=True)
            else: raise SystemExit("ffmpeg falló en " + out)
        lst = os.path.join(self.dir, "list.txt")
        open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(self.dir, "video_mudo.mp4")], check=True)

if __name__ == "__main__":
    v = Video(sys.argv[1]); mode = sys.argv[2]
    if mode == "stills":
        os.makedirs(os.path.join(v.dir, "stills"), exist_ok=True)
        idx = list(map(int, sys.argv[3:])) or list(range(len(v.lines)))
        for k in idx:
            s, du = v.tl[k]; v.frame(s + min(du * 0.7, 2.0)).save(os.path.join(v.dir, "stills", f"s{k:02d}.jpg"), quality=85)
    elif mode == "render": v.render()
    elif mode == "timeline": print(json.dumps({"total": v.total, "tl": v.tl}))
