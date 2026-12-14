"""Huecos de YouTube de ¿Y Eso Da Dinero?

Buffer (plan gratis) solo deja 2 vídeos de YouTube en cualquier periodo de 24 h.
Por eso cada vídeo de YouTube sale 12 h y 1 minuto después del anterior, con el
ciclo LARGO, SHORT, SHORT, SHORT, SHORT. La hora se retrasa 2 minutos al día.

La configuración está en ritmo.json:
  t0        primer hueco del ciclo (hora de Madrid)
  paso_min  minutos entre huecos (721 = 12 h 1 min)
  ciclo     tipos de hueco en orden

Reajuste (cuando el hueco de la noche pase de las 23:30): elige un nuevo t0 a las
07:00 o 09:00 de un día cuyo hueco anterior quede al menos 24 h antes, ponlo en
ritmo.json y haz push. Se pierde un hueco, nada más.

Uso:
  python3 pipeline/calendario.py --desde-horas 2 --hasta-horas 26
  python3 pipeline/calendario.py --dias 3          # vista rápida
Imprime una línea JSON por hueco: {"k", "tipo", "hora_madrid", "hora_utc"}.
"""
import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

MADRID = ZoneInfo("Europe/Madrid")
AQUI = os.path.dirname(os.path.abspath(__file__))


def cargar():
    with open(os.path.join(AQUI, "..", "ritmo.json"), encoding="utf-8") as f:
        r = json.load(f)
    # en UTC: así el cambio de hora de marzo/octubre no acorta ningún hueco
    t0 = datetime.fromisoformat(r["t0"]).replace(tzinfo=MADRID).astimezone(timezone.utc)
    return t0, timedelta(minutes=r["paso_min"]), r["ciclo"]


def huecos(desde, hasta):
    t0, paso, ciclo = cargar()
    k = max(0, int((desde - t0) / paso))
    while True:
        t = t0 + k * paso
        if t > hasta:
            return
        if t > desde:
            yield {"k": k, "tipo": "LARGO" if ciclo[k % len(ciclo)] == "L" else "SHORT",
                   "hora_madrid": t.astimezone(MADRID).isoformat(timespec="minutes"),
                   "hora_utc": t.astimezone(timezone.utc).isoformat(timespec="minutes")}
        k += 1


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--desde-horas", type=float, default=0)
    p.add_argument("--hasta-horas", type=float)
    p.add_argument("--dias", type=float)
    a = p.parse_args()
    ahora = datetime.now(timezone.utc)
    hasta = a.hasta_horas if a.hasta_horas is not None else (a.dias or 2) * 24
    for h in huecos(ahora + timedelta(hours=a.desde_horas), ahora + timedelta(hours=hasta)):
        print(json.dumps(h, ensure_ascii=False))
