import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import noticias as n
import guion as g

MARCA = "Marca|https://www.marca.com/nota|2026-12-10"
AS = "AS|https://as.com/nota|2026-12-11"
CLUB = "Real Madrid|https://www.realmadrid.com/comunicado|2026-12-12|oficial"
NIEGA = "Real Madrid|https://www.realmadrid.com/aclaracion|2026-12-12|desmiente"


class TestRegistro(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.reg = n.Registro(Path(self.tmp.name) / "noticias.json")

    def tearDown(self):
        self.tmp.cleanup()

    def alta(self, estado="rumor"):
        return self.reg.agregar("El Madrid va por un central", [n.parse_fuente(MARCA)],
                                estado, "LaLiga", ["Real Madrid"])

    def test_alta_y_guardado(self):
        nota = self.alta()
        self.assertEqual(nota["id"], "N0001")
        self.reg.guardar()
        otro = n.Registro(self.reg.ruta)
        self.assertEqual(otro.obtener("N0001")["estado"], "rumor")

    def test_sin_fuente_no_entra(self):
        with self.assertRaises(n.ErrorEditorial):
            self.reg.agregar("Sin fuente", [], "rumor", "LaLiga")

    def test_no_nace_confirmada(self):
        with self.assertRaises(n.ErrorEditorial):
            self.reg.agregar("x", [n.parse_fuente(MARCA)], "confirmado", "LaLiga")

    def test_competicion_fuera_de_cobertura(self):
        with self.assertRaises(n.ErrorEditorial):
            self.reg.agregar("x", [n.parse_fuente(MARCA)], "rumor", "Liga MX")

    def test_enlace_inseguro(self):
        with self.assertRaises(n.ErrorEditorial):
            n.parse_fuente("Blog|http://blog.com|2026-12-10")

    def test_corroborado_exige_dos_medios(self):
        self.alta()
        with self.assertRaises(n.ErrorEditorial):
            self.reg.cambiar_estado("N0001", "corroborado")
        self.reg.agregar_fuente("N0001", n.parse_fuente(AS))
        self.assertEqual(self.reg.cambiar_estado("N0001", "corroborado")["estado"], "corroborado")

    def test_confirmado_exige_fuente_oficial(self):
        self.alta()
        self.reg.agregar_fuente("N0001", n.parse_fuente(AS))
        with self.assertRaises(n.ErrorEditorial):
            self.reg.cambiar_estado("N0001", "confirmado")
        self.reg.agregar_fuente("N0001", n.parse_fuente(CLUB))
        self.reg.cambiar_estado("N0001", "confirmado")
        with self.assertRaises(n.ErrorEditorial):  # final: ya no cambia
            self.reg.cambiar_estado("N0001", "desmentido")

    def test_desmentido_exige_fuente_que_desmienta(self):
        self.alta()
        with self.assertRaises(n.ErrorEditorial):
            self.reg.cambiar_estado("N0001", "desmentido")
        self.reg.agregar_fuente("N0001", n.parse_fuente(NIEGA))
        self.reg.cambiar_estado("N0001", "desmentido")
        self.assertIn("desmintió Real Madrid", n.etiqueta_guion(self.reg.obtener("N0001")))
        with self.assertRaises(n.ErrorEditorial):
            self.reg.aprobar("N0001")

    def test_rumores_viejos_expiran(self):
        self.alta()
        futuro = dt.date.today() + dt.timedelta(days=20)
        with patch.object(n, "hoy", return_value=futuro):
            self.assertEqual(self.reg.expirar_viejas(14), ["N0001"])
        self.assertEqual(self.reg.utilizables(), [])

    def test_rumor_nunca_suena_confirmado(self):
        etiqueta = n.etiqueta_guion(self.alta())
        self.assertIn("rumor", etiqueta)
        self.assertNotIn("oficial:", etiqueta)
        self.assertNotIn("confirmó", etiqueta)


class TestGuion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.reg = n.Registro(Path(self.tmp.name) / "noticias.json")
        self.nota = self.reg.agregar("El Madrid va por un central", [n.parse_fuente(MARCA)],
                                     "reportado", "LaLiga")

    def tearDown(self):
        self.tmp.cleanup()

    def test_cuatro_formatos_sin_huecos(self):
        for formato in g.FORMATOS:
            texto = g.armar(formato, self.nota, fecha=dt.date(2026, 12, 11))
            self.assertNotIn("{", texto.split("## Checklist")[0])
            self.assertNotIn("¿Qué onda?", texto)  # nunca saludo antes del gancho
            self.assertIn("BORRADOR", texto)
            self.assertIn("Marca", texto)

    def test_estado_dicho_en_guion(self):
        texto = g.armar("noticiero", self.nota)
        self.assertIn("Esto lo está reportando Marca, pero todavía no hay nada oficial.", texto)

    def test_noticiero_exige_nota(self):
        with self.assertRaises(n.ErrorEditorial):
            g.armar("noticiero")
        self.assertIn("tema atemporal", g.armar("pizarra", tema="La presión alta"))

    def test_nota_expirada_bloquea_guion(self):
        self.reg.cambiar_estado(self.nota["id"], "expirado")
        with self.assertRaises(n.ErrorEditorial):
            g.armar("encaja", self.nota)


if __name__ == "__main__":
    unittest.main()


class TestEtiquetaConContradiccion(unittest.TestCase):
    def test_reportado_no_nombra_al_que_desmiente(self):
        nota = {"estado": "reportado", "fuentes": [
            {"medio": "Daily Mail", "oficial": False, "desmiente": True},
            {"medio": "talkSPORT", "oficial": False, "desmiente": False}]}
        self.assertIn("talkSPORT", n.etiqueta_guion(nota))
        self.assertNotIn("Daily Mail", n.etiqueta_guion(nota))
