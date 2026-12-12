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


class TestAzure(unittest.TestCase):
    def test_ssml_valido_y_escapado(self):
        import xml.etree.ElementTree as ET
        s = voz.ssml_azure("¿Richarlison & el United <ya>?", "es-MX-JorgeNeural", "+4%")
        raiz = ET.fromstring(s)
        self.assertEqual(raiz.attrib["{http://www.w3.org/XML/1998/namespace}lang"], "es-MX")
        self.assertIn("Richarlison & el United <ya>", "".join(raiz.itertext()))

    def test_sin_secretos_avisa_claro(self):
        import os
        viejo = {k: os.environ.pop(k, None) for k in ("AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION")}
        try:
            with tempfile.TemporaryDirectory() as tmp, self.assertRaises(RuntimeError) as ctx:
                voz._sintetizar_azure("hola", Path(tmp) / "x.wav")
            self.assertIn("AZURE_SPEECH_KEY", str(ctx.exception))
        finally:
            for k, v in viejo.items():
                if v is not None:
                    os.environ[k] = v


class TestHeyGen(unittest.TestCase):
    def test_audio_url_con_y_sin_data(self):
        self.assertEqual(voz.url_audio_heygen({"data": {"audio_url": "https://x/a.wav", "duration": 2.5}}),
                         ("https://x/a.wav", 2.5))
        self.assertEqual(voz.url_audio_heygen({"audio_url": "https://x/b.wav"}), ("https://x/b.wav", None))
        with self.assertRaises(RuntimeError):
            voz.url_audio_heygen({"data": {}})

    def test_sin_voz_avisa_como_listarlas(self):
        import os
        viejo = os.environ.pop("HEYGEN_VOZ", None)
        try:
            with tempfile.TemporaryDirectory() as tmp, self.assertRaises(RuntimeError) as ctx:
                voz._sintetizar_heygen("hola", Path(tmp) / "x.wav")
            self.assertIn("voces-heygen", str(ctx.exception))
        finally:
            if viejo is not None:
                os.environ["HEYGEN_VOZ"] = viejo


class TestEleccionAutomatica(unittest.TestCase):
    def test_prefiere_mexicana_masculina(self):
        filas = ["a1 · Lucía · female · castilian · es", "b2 · Diego · male · mexican · es",
                 "c3 · Sofía · female · mexican · es"]
        self.assertEqual(voz._elegir_auto(filas, "x"), "b2")

    def test_sin_voces_avisa(self):
        with self.assertRaises(RuntimeError):
            voz._elegir_auto([], "x")


class _Resp:
    def __init__(self, status, cuerpo):
        self.status_code, self._cuerpo, self.text = status, cuerpo, str(cuerpo)

    def json(self):
        return self._cuerpo


class TestElevenLabs(unittest.TestCase):
    def test_error_explica_el_motivo(self):
        e = voz.ErrorElevenLabs("(lista)", _Resp(401, {"detail": {"status": "missing_permissions", "message": "x"}}))
        self.assertEqual(e.status, 401)
        self.assertEqual(e.motivo, "missing_permissions")
        self.assertIn("permiso", str(e))
        self.assertEqual(voz.ErrorElevenLabs("(x)", _Resp(401, {"detail": {"status": "invalid_api_key"}})).motivo,
                         "invalid_api_key")

    def test_language_code_solo_donde_se_acepta(self):
        self.assertNotIn("language_code", voz.cuerpo_elevenlabs("hola", "eleven_multilingual_v2"))
        self.assertEqual(voz.cuerpo_elevenlabs("hola", "eleven_v4")["language_code"], "es")

    def test_mexicana_antes_que_latinoamericana(self):
        filas = ["a1 · Alcar · male · latin american · es", "b1 · Arturo · male · mexican · es"]
        self.assertEqual(voz._elegir_auto(filas, "x"), "b1")

    def test_plan_gratis_se_explica(self):
        e = voz.ErrorElevenLabs("(x)", _Resp(402, {"detail": {"status": "paid_plan_required"}}))
        self.assertEqual(e.motivo, "paid_plan_required")
        self.assertIn("plan gratis", str(e))
