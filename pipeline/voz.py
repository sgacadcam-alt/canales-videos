"""Genera la locución con la voz genérica de Chatterbox (en español), frase a frase.
Uso: python3 voz.py <carpeta>
Se puede cortar y relanzar: continúa donde lo dejó. Imprime VOZ_COMPLETA al terminar.
Cada frase se comprueba por su duración y se repite (hasta 3 veces) si sale cortada o con balbuceos.
"""
import json, os, sys, time
import torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

torch.set_num_threads(os.cpu_count() or 2)
d = sys.argv[1]; os.makedirs(os.path.join(d, "seg"), exist_ok=True)
lines = json.load(open(os.path.join(d, "guion.json"), encoding="utf-8"))["lineas"]
tp = os.path.join(d, "timings.json"); tm = json.load(open(tp)) if os.path.exists(tp) else {}
pend = [i for i in range(len(lines)) if str(i) not in tm]
if not pend: print("VOZ_COMPLETA"); sys.exit(0)
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
for i in pend:
    txt = lines[i].get("tts", lines[i]["sub"]); best = None; t0 = time.time()
    for a in range(3):
        w = m.generate(txt, language_id="es", exaggeration=0.55, cfg_weight=0.45)
        dur = w.shape[-1] / m.sr; r = dur / max(len(txt), 1)
        if best is None or abs(r - 0.07) < abs(best[1] - 0.07): best = (w, r, dur)
        # frases cortas con pausas ("...") tienen más margen
        lo, hi = 0.045, (0.15 if len(txt) < 35 else 0.1)
        if lo < r < hi: break
    ta.save(os.path.join(d, "seg", f"{i:03d}.wav"), best[0], m.sr)
    tm[str(i)] = best[2]; json.dump(tm, open(tp, "w"))
    print(f"{i}/{len(lines)-1} {best[2]:.1f}s ({time.time()-t0:.0f}s)", flush=True)
print("VOZ_COMPLETA")
