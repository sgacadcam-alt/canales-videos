"""Miniatura 1280x720 con el estilo del canal.
datos = {"arriba": "LE PAGAN", "titulo": "POR HACER COLA", "pegatina": "40 $", "pegatina_sub": "LA HORA"}
Uso suelto: python3 miniatura.py '<json>' salida.jpg
"""
import json, sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motor import font, wrap, F_BIG, Y, K, WH, OR

def crear(dt, path):
    W, H = 1280, 720
    im = Image.new("RGB", (W, H), Y); d = ImageDraw.Draw(im)
    x, y = 64, 64
    if dt.get("arriba"):
        d.text((x, y), dt["arriba"].upper(), font=font(F_BIG, 64), fill=K); y += 80
    size = 120
    while True:
        f = font(F_BIG, size); ls = wrap(d, dt["titulo"].upper(), f, 700)
        fits = len(ls) <= 3 and max(d.textlength(l, font=f) for l in ls) <= 700 and y + len(ls) * size * 0.98 <= 470
        if fits or size <= 60: break
        size -= 6
    for l in ls: d.text((x, y), l, font=f, fill=K); y += int(size * 0.98)
    if dt.get("pegatina"):
        st = Image.new("RGBA", (400, 270), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((10, 10, 390, 260), radius=32, fill=K)
        ps = 112
        while sd.textlength(dt["pegatina"], font=font(F_BIG, ps)) > 340: ps -= 6
        sd.text((200, 120 if dt.get("pegatina_sub") else 135), dt["pegatina"], font=font(F_BIG, ps), fill=Y, anchor="mm")
        if dt.get("pegatina_sub"): sd.text((200, 205), dt["pegatina_sub"].upper(), font=font(F_BIG, 40), fill=WH, anchor="mm")
        st = st.rotate(6, resample=Image.BICUBIC, expand=True)
        im.paste(st, (W - st.width - 50, 80), st)
    n, gap, bw = 9, 126, 92; x0 = W / 2 - (n * bw + (n - 1) * 34) / 2
    for k in range(n):
        cx = x0 + k * gap + bw / 2; col = OR if k == 3 else K
        d.ellipse((cx - 30, H - 210, cx + 30, H - 150), fill=col)
        d.rounded_rectangle((cx - 46, H - 140, cx + 46, H + 40), radius=36, fill=col)
        if k == 3:
            d.ellipse((cx - 32, H - 288, cx + 32, H - 224), fill=OR)
            d.text((cx, H - 256), "€", font=font(F_BIG, 38), fill=Y, anchor="mm")
    im.save(path, quality=92)

if __name__ == "__main__":
    crear(json.loads(sys.argv[1]), sys.argv[2])
