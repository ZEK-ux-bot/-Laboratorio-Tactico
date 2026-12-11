import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import noticias
import radar

AHORA = dt.datetime(2026, 12, 11, 12, tzinfo=dt.timezone.utc)
XML = """<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>
<item><title>El Manchester United estaría interesado en Richarlison - talkSPORT</title>
<link>https://news.google.com/rss/articles/uno</link>
<pubDate>Thu, 10 Dec 2026 10:00:00 GMT</pubDate>
<source url="https://talksport.com">talkSPORT</source></item>
<item><title>El Bayern cierra la renovación de su capitán hasta 2029 - Kicker</title>
<link>https://news.google.com/rss/articles/dos</link>
<pubDate>Fri, 11 Dec 2026 08:00:00 GMT</pubDate>
<source url="https://kicker.de">Kicker</source></item>
<item><title>Pronóstico y cuotas del Real Madrid vs Sevilla de esta noche - Apuestas</title>
<link>https://news.google.com/rss/articles/tres</link>
<pubDate>Fri, 11 Dec 2026 08:00:00 GMT</pubDate></item>
<item><title>El América prepara tres altas para el Clausura 2027 - Récord</title>
<link>https://news.google.com/rss/articles/cuatro</link>
<pubDate>Fri, 11 Dec 2026 08:00:00 GMT</pubDate></item>
<item><title>El Barcelona y una noticia de hace una semana completa - AS</title>
<link>https://news.google.com/rss/articles/cinco</link>
<pubDate>Fri, 04 Dec 2026 08:00:00 GMT</pubDate></item>
</channel></rss>"""


class TestRadar(unittest.TestCase):
    def test_lectura_y_filtros(self):
        items = radar.leer_feed(XML, AHORA)
        self.assertEqual([i["url"][-3:] for i in items], ["uno", "dos"])
        uno, dos = items
        self.assertEqual(uno["titulo"], "El Manchester United estaría interesado en Richarlison")
        self.assertEqual(uno["medio"], "talkSPORT")
        self.assertEqual(uno["competicion"], "Premier League")
        self.assertEqual(uno["estado"], "rumor")       # redacción condicional
        self.assertEqual(dos["estado"], "reportado")
        self.assertEqual(dos["competicion"], "Bundesliga")

    def test_medio_sin_historial_entra_como_rumor(self):
        self.assertEqual(radar.estado_inicial("El United cierra el fichaje de Osimhen", "Vietnam.vn"), "rumor")
        self.assertEqual(radar.estado_inicial("El United cierra el fichaje de Osimhen", "The Athletic"), "reportado")
        self.assertEqual(radar.estado_inicial("El United cierra el fichaje de Osimhen", ""), "rumor")

    def test_nunca_confirmado_y_sin_duplicados(self):
        with tempfile.TemporaryDirectory() as tmp:
            reg = noticias.Registro(Path(tmp) / "n.json")
            items = radar.leer_feed(XML, AHORA)
            nuevas = radar.integrar(reg, items)
            self.assertEqual(len(nuevas), 2)
            self.assertTrue(all(n["estado"] in {"rumor", "reportado"} for n in nuevas))
            self.assertTrue(all(not n["aprobada_para_publicar"] for n in nuevas))
            self.assertEqual(radar.integrar(reg, items), [])   # segunda pasada: nada nuevo

    def test_xml_roto_no_truena(self):
        self.assertEqual(radar.leer_feed("<rss><channel>", AHORA), [])


if __name__ == "__main__":
    unittest.main()
