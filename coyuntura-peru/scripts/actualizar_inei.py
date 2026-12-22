#!/usr/bin/env python3
"""Actualiza la lista de publicaciones recientes del INEI para la vista #/datos.

Lee las notas de prensa del INEI en gob.pe (título, fecha, enlace y resumen) y
reescribe data/inei.json y data/inei.js. Los indicadores de data/inei.json son
curados a mano (cada uno con su nota fuente); este script no los toca, pero marca
cuántas notas son posteriores a su última revisión para que la web lo diga.
Si gob.pe no responde, conserva la lista anterior y termina sin error.
Solo usa la biblioteca estándar.
"""
import html
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
JSON = RAIZ / "data" / "inei.json"
JS = RAIZ / "data" / "inei.js"
BASE = "https://www.gob.pe"
LISTA = BASE + "/institucion/inei/noticias?sheet={}"
LIMA = timezone(timedelta(hours=-5))
MAX = 24

PATRON = re.compile(
    r'href="(/institucion/inei/noticias/(\d+)-[^"]+)">([^<]+)</a>(.*?)'
    r'<time[^>]*datetime="([\d-]+ [\d:]+)',
    re.S,
)
RESUMEN = re.compile(r'class="z-10 relative">([^<]*)</div>')


def bajar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (PeruInformado; +github.com/Willy4903/demo-taller-ia)"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")


def limpiar(t):
    return re.sub(r"\s+", " ", html.unescape(t or "")).strip().rstrip(". ").strip()


def leer_publicaciones():
    vistos, res = set(), []
    for hoja in (1, 2):
        s = bajar(LISTA.format(hoja))
        for ruta, nid, titulo, bloque, fecha in PATRON.findall(s):
            m = RESUMEN.search(bloque)
            resumen = m.group(1) if m else ""
            if nid in vistos:
                continue
            vistos.add(nid)
            t = datetime.strptime(fecha[:16], "%Y-%m-%d %H:%M").replace(tzinfo=LIMA)
            res.append({"id": nid, "titulo": limpiar(titulo), "resumen": limpiar(resumen)[:220],
                        "fecha": t.isoformat(), "u": BASE + ruta})
    res.sort(key=lambda x: x["fecha"], reverse=True)
    return res[:MAX]


def escribir(d):
    JSON.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    JS.write_text("/* Generado por scripts/actualizar_inei.py a partir de data/inei.json. No editar a mano. */\n"
                  "window.INEI = " + json.dumps(d, ensure_ascii=False) + ";\n", encoding="utf-8")


def main():
    d = json.loads(JSON.read_text(encoding="utf-8"))
    try:
        pubs = leer_publicaciones()
        if len(pubs) < 5:
            raise ValueError(f"solo {len(pubs)} notas: el formato de gob.pe pudo cambiar")
        d["publicaciones"] = pubs
        d["publicaciones_actualizado"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        print(f"INEI: {len(pubs)} notas; la más reciente del {pubs[0]['fecha'][:10]}")
    except Exception as e:  # noqa: BLE001
        print(f"INEI: no se pudo leer gob.pe ({e}); se conserva la lista anterior", file=sys.stderr)
    usados = {i["u"] for i in d["indicadores"]} | {d["regiones"]["u"]}
    d["sin_revisar"] = [p["id"] for p in d.get("publicaciones", [])
                        if p["fecha"][:10] > d["revisado"] and p["u"] not in usados]
    escribir(d)


if __name__ == "__main__":
    main()
