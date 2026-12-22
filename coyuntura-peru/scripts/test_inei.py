"""Pruebas del lector de publicaciones del INEI (sin red)."""
import importlib.util
import json
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("actualizar_inei", RAIZ / "actualizar_inei.py")
inei = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inei)

MUESTRA = '''
<h3><a class="text-primary" data-ga-label="x" href="/institucion/inei/noticias/1488245-produccion-nacional">Producción nacional creció 1,58% en octubre de 2026</a></h3>
<div class="z-10 relative">En octubre de 2026, la producción nacional se incrementó 1,58%... </div>
<a href="/institucion/inei/noticias/1488245-produccion-nacional">
<time class="block" datetime="2026-12-15 09:50:00.000">15 de diciembre de 2026</time>
<h3><a class="text-primary" href="/institucion/inei/noticias/1487573-volumen">Volumen importado subió 8,0%</a></h3>
<time class="block" datetime="2026-12-14 08:54:00.000">14 de diciembre</time>
'''


class TestInei(unittest.TestCase):
    def test_patron_lista(self):
        filas = inei.PATRON.findall(MUESTRA)
        self.assertEqual([f[1] for f in filas], ["1488245", "1487573"])
        self.assertEqual(filas[0][4][:16], "2026-12-15 09:50")
        self.assertIn("1,58%", inei.limpiar(inei.RESUMEN.search(filas[0][3]).group(1)))

    def test_datos_curados(self):
        d = json.loads((RAIZ.parent / "data" / "inei.json").read_text(encoding="utf-8"))
        temas = {t["id"] for t in d["temas"]}
        for x in d["indicadores"]:
            self.assertIn(x["tema"], temas, x["id"])
            self.assertRegex(x["publicado"], r"^\d{4}-\d{2}-\d{2}$", x["id"])
            self.assertTrue(x["u"].startswith("https://www.gob.pe/institucion/inei/noticias/"), x["id"])
            for k in ("k", "v", "periodo"):
                self.assertTrue(x.get(k), (x["id"], k))
        self.assertGreaterEqual(sum(1 for x in d["indicadores"] if x.get("dest")), 4)


if __name__ == "__main__":
    unittest.main()
