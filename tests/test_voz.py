import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import voz


class TestVoz(unittest.TestCase):
    def test_escena_se_alarga_si_la_frase_no_cabe(self):
        self.assertEqual(voz.duraciones_finales([4.0, 6.0], [2.0, 8.0]), [4.0, 8.0 + voz.ENTRADA + voz.COLA])

    def test_subtitulos_sin_palabras_sueltas_y_en_su_escena(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "s.srt"
            voz.subtitulos(["¿Encaja o no encaja? Esto es Once Ideal.", "Dos palabras"],
                           [3.0, 1.0], [4.0, 3.0], out)
            bloques = out.read_text(encoding="utf-8").strip().split("\n\n")
            textos = [b.split("\n")[2] for b in bloques]
            self.assertTrue(all(len(t.split()) >= 2 for t in textos))
            self.assertTrue(bloques[-1].split("\n")[1].startswith("00:00:04,350"))


if __name__ == "__main__":
    unittest.main()
