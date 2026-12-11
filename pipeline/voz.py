"""Genera la locución con la voz genérica de Chatterbox (en español), frase a frase, con control de calidad.
Uso: python3 voz.py <carpeta>
Se puede cortar y relanzar: continúa donde lo dejó. Imprime VOZ_COMPLETA al terminar.

Control de calidad de cada frase (hasta 4 intentos, se queda con el mejor):
  - Recorta silencios y "colas" de ruido al principio y al final, con fundidos suaves (sin clics).
  - Iguala el volumen de todas las frases.
  - Detecta finales cortados de golpe.
  - Transcribe la frase con Whisper y la compara con el texto: si no dice lo que tiene que decir, la repite.
"""
import json, os, re, sys, time, unicodedata, difflib
import numpy as np, torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from faster_whisper import WhisperModel

torch.set_num_threads(os.cpu_count() or 2)
TARGET_DB = -19.0

def norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9ñ ]+", " ", t).split()

def similitud(dicho, *textos):
    a = norm(dicho)
    return max(difflib.SequenceMatcher(None, a, norm(t)).ratio() for t in textos if t)

def limpiar(w, sr):
    """Recorta silencios/colas, iguala volumen y aplica fundidos. Devuelve (audio, final_cortado)."""
    a = w.squeeze().numpy().astype(np.float32)
    fr = int(0.02 * sr); n = max(1, len(a) // fr)
    rms = np.array([np.sqrt(np.mean(a[i*fr:(i+1)*fr] ** 2)) + 1e-9 for i in range(n)])
    db = 20 * np.log10(rms / rms.max())
    voz = np.where(db > -32)[0]
    if len(voz) == 0: return a, True
    ini = max(0, voz[0] * fr - int(0.03 * sr)); fin = min(len(a), (voz[-1] + 1) * fr + int(0.08 * sr))
    cortado = db[-1] > -20 and fin >= len(a) - fr   # termina con energía alta: cortado de golpe
    a = a[ini:fin]
    g = 10 ** ((TARGET_DB - 20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-9)) / 20)
    a = np.clip(a * min(g, 8.0), -0.98, 0.98)
    fi, fo = int(0.012 * sr), int(0.05 * sr)
    a[:fi] *= np.linspace(0, 1, fi); a[-fo:] *= np.linspace(1, 0, fo)
    return a, cortado

def cortar_cola(a, sr, palabras, *textos):
    """Si la voz añade sílabas, palabras sueltas o repite la última palabra, corta justo donde termina la frase."""
    finales = {norm(t)[-1] for t in textos if t and norm(t)}
    cands = []
    for k, wd in enumerate(palabras):
        p = norm(wd.word)
        if p and any(p[-1] == f or difflib.SequenceMatcher(None, p[-1], f).ratio() > 0.75 for f in finales):
            sim = similitud(" ".join(x.word for x in palabras[:k + 1]), *textos)
            cands.append((round(sim, 3), -k))
    if not cands: return a, palabras
    k = -max(cands)[1]
    if k < len(palabras) - 1:
        fin = min(len(a), int((palabras[k].end + 0.09) * sr)); a = a[:fin].copy()
        fo = int(0.05 * sr); a[-fo:] *= np.linspace(1, 0, fo)
    return a, palabras[:k + 1]

d = sys.argv[1]; os.makedirs(os.path.join(d, "seg"), exist_ok=True)
lines = json.load(open(os.path.join(d, "guion.json"), encoding="utf-8"))["lineas"]
tp = os.path.join(d, "timings.json"); tm = json.load(open(tp)) if os.path.exists(tp) else {}
qp = os.path.join(d, "calidad.json"); q = json.load(open(qp)) if os.path.exists(qp) else {}
pend = [i for i in range(len(lines)) if str(i) not in tm]
if not pend: print("VOZ_COMPLETA"); sys.exit(0)
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
asr = WhisperModel("small", device="cpu", compute_type="int8")
for i in pend:
    txt = lines[i].get("tts", lines[i]["sub"]); best = None; t0 = time.time()
    for intento in range(4):
        torch.manual_seed(1000 * i + intento)
        w = m.generate(txt, language_id="es", exaggeration=0.5, cfg_weight=0.5, temperature=0.65)
        a, cortado = limpiar(w, m.sr)
        dur = len(a) / m.sr; r = dur / max(len(txt), 1)
        segs, _ = asr.transcribe(a, language="es", beam_size=1, vad_filter=False, word_timestamps=True)
        palabras = [wd for sg in segs for wd in (sg.words or [])]
        a, palabras = cortar_cola(a, m.sr, palabras, txt, lines[i]["sub"])
        dur = len(a) / m.sr; r = dur / max(len(txt), 1)
        dicho = " ".join(wd.word for wd in palabras)
        sim = similitud(dicho, txt, lines[i]["sub"])
        nota = sim - (0.3 if cortado else 0) - (0.2 if not (0.04 < r < 0.11) else 0)
        if best is None or nota > best[0]: best = (nota, a, dur, sim, dicho)
        if sim >= 0.85 and not cortado and 0.04 < r < 0.11: break
    import soundfile as sf
    sf.write(os.path.join(d, "seg", f"{i:03d}.wav"), best[1], m.sr)
    tm[str(i)] = best[2]; json.dump(tm, open(tp, "w"))
    q[str(i)] = {"similitud": round(best[3], 2), "oido": best[4].strip()}; json.dump(q, open(qp, "w"), ensure_ascii=False, indent=1)
    aviso = "  <-- REVISAR" if best[3] < 0.75 else ""
    print(f"{i}/{len(lines)-1} {best[2]:.1f}s sim={best[3]:.2f} ({time.time()-t0:.0f}s){aviso}", flush=True)
print("VOZ_COMPLETA")
