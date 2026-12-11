import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import marca as m


class TestMarca(unittest.TestCase):
    def test_svgs_validos(self):
        for s in (m.hoja_de_marca(), m.svg(512, 512, m.isotipo(0, 0, 512)),
                  m.svg(800, 200, m.chip_estado(10, 10, "rumor", "talkSPORT & Co. <x>"))):
            ET.fromstring(s)  # debe ser XML válido (texto escapado)

    def test_todos_los_estados_tienen_color(self):
        import noticias
        self.assertEqual(set(m.ESTADO_COLOR), set(noticias.ESTADOS))


if __name__ == "__main__":
    unittest.main()
