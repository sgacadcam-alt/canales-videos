"""Monta el vídeo final cuando la voz está completa.
Uso: python3 montar.py <carpeta> <nombre-salida-sin-extension>
Crea: <nombre>.mp4, <nombre>.srt, capitulos.txt y miniatura.jpg (si guion.json tiene "miniatura").
"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motor import Video
import miniatura

d, name = sys.argv[1], sys.argv[2]
v = Video(d); g = json.load(open(os.path.join(d, "guion.json"), encoding="utf-8"))
assert len(json.load(open(os.path.join(d, "timings.json")))) == len(v.lines), "La voz no está completa"
# audio
sr = sf.info(os.path.join(d, "seg", "000.wav")).samplerate
out = np.zeros(int((v.total + 0.5) * sr), dtype=np.float32)
for i, (s, du) in enumerate(v.tl):
    a, _ = sf.read(os.path.join(d, "seg", f"{i:03d}.wav"), dtype="float32")
    if a.ndim > 1: a = a.mean(1)
    k = int(s * sr); out[k:k + len(a)] += a[:len(out) - k]
sf.write(os.path.join(d, "voz.wav"), out, sr)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(d, "voz.wav"), "-af",
                "highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=9",
                "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", os.path.join(d, "voz.m4a")], check=True)
# vídeo
v.render()
final = os.path.join(d, name + ".mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(d, "video_mudo.mp4"), "-i", os.path.join(d, "voz.m4a"),
                "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", "-movflags", "+faststart", final], check=True)
# subtítulos y capítulos
def ts(x): return f"{int(x//3600):02d}:{int(x%3600//60):02d}:{int(x%60):02d},{int((x%1)*1000):03d}"
with open(os.path.join(d, name + ".srt"), "w", encoding="utf-8") as f:
    for i, (s, du) in enumerate(v.tl): f.write(f"{i+1}\n{ts(s)} --> {ts(s+du+0.15)}\n{v.lines[i]['sub']}\n\n")
cap, seen = [], set()
for i, (s, du) in enumerate(v.tl):
    sec = v.lines[i]["s"]
    if sec in seen: continue
    seen.add(sec); t = 0 if not cap else s - 0.3
    nombre = g["secciones"][sec].get("capitulo") or g["secciones"][sec].get("label") or sec
    cap.append(f"{int(t//60)}:{int(t%60):02d} {nombre}")
open(os.path.join(d, "capitulos.txt"), "w", encoding="utf-8").write("\n".join(cap))
if g.get("miniatura"): miniatura.crear(g["miniatura"], os.path.join(d, "miniatura.jpg"))
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", final], capture_output=True, text=True).stdout)
print(json.dumps({"video": final, "duracion": round(dur, 1), "capitulos": cap}, ensure_ascii=False))
