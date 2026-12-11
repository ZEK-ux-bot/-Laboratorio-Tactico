import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
import revisor as r


def reglas(bloques, formato="short"):
    return {f.regla for f in r.revisar(bloques, formato).fallas}


BUENO = [
    ("gancho", "Un delantero que no juega desde agosto… ¿al United? Suena a locura. Pero aquí está el detalle."),
    ("estado", "Según talkSPORT, el United lo tiene en su lista. Ojo: no es oficial."),
    ("cuerpo", "Uno: ataca la espalda. Dos: llega al primer palo. Y tres: presiona."),
    ("veredicto", "Por eso, para mí, encaja… pero solo como parche."),
    ("cierre", "¿Tú lo firmas o no? Esto es Once Ideal. Nos vemos en el siguiente detalle."),
]


class TestReglas(unittest.TestCase):
    def test_guion_limpio(self):
        inf = r.revisar(BUENO, "short")
        self.assertEqual(inf.fallas, [], [f.regla for f in inf.fallas])
        self.assertEqual(inf.nota, 100)

    def test_saludo_antes_del_gancho(self):
        for saludo in ["¿Qué onda? Hoy hablamos del Madrid.", "Hola a todos, bienvenidos.",
                       "Esto es Once Ideal y hoy…"]:
            self.assertIn("saludo_antes_del_gancho", reglas([("g", saludo)] + BUENO[1:]))

    def test_frase_larga(self):
        larga = " ".join(["palabra"] * 21) + "."
        self.assertIn("frase_larga", reglas(BUENO[:-1] + [("x", larga)] + BUENO[-1:]))
        justa = " ".join(["palabra"] * 20) + "."
        self.assertNotIn("frase_larga", reglas(BUENO[:-1] + [("x", justa)] + BUENO[-1:]))

    def test_y_luego(self):
        self.assertIn("y_luego", reglas(BUENO + [("x", "Recibe y luego tira.")]))
        self.assertNotIn("y_luego", reglas(BUENO + [("x", "Después salieron más cosas.")]))

    def test_rumor_sin_estado(self):
        b = [("g", "El United quiere fichar a Richarlison."), ("c", "¿Lo firmas?")]
        self.assertIn("rumor_sin_estado", reglas(b))
        b2 = [("g", "Según Marca, el Madrid quiere fichar a un central."), ("c", "¿Lo firmas?")]
        self.assertNotIn("rumor_sin_estado", reglas(b2))

    def test_fuente_al_final(self):
        self.assertIn("fuente_al_final", reglas(BUENO + [("x", "El United lo quiere, según talkSPORT.")]))

    def test_numeros_para_la_voz(self):
        inf = r.revisar(BUENO + [("x", "Juega 4-2-3-1 y ganó 3-1, con 60% de posesión.")], "short")
        nums = [f for f in inf.fallas if f.regla == "numero_para_la_voz"]
        self.assertEqual(len(nums), 1)  # una falla por bloque, no por número
        self.assertIn("4-2-3-1", nums[0].texto)

    def test_opinion_sin_marca_ignora_preguntas(self):
        self.assertIn("opinion_sin_marca", reglas(BUENO + [("x", "Richarlison sí encaja.")]))
        self.assertNotIn("opinion_sin_marca", reglas(BUENO + [("x", "¿Encaja o no encaja?")]))

    def test_cierre(self):
        malo = BUENO[:-1] + [("cierre", "En resumen, encaja para mí. Nos vemos.")]
        rs = reglas(malo)
        self.assertIn("cierre_con_resumen", rs)
        self.assertIn("cierre_sin_pregunta", rs)

    def test_anuncia_final_y_muletillas(self):
        rs = reglas(BUENO + [("x", "Mira, ya para terminar. Mira esto.")])
        self.assertIn("anuncia_el_final", rs)
        self.assertIn("muletilla_repetida", rs)

    def test_duracion(self):
        largo = [("x", "Frase corta de cinco palabras. " * 40)] + BUENO[-1:]
        self.assertIn("demasiado_largo", reglas(largo, "short"))
        self.assertIn("demasiado_corto", reglas(BUENO, "encaja"))


class TestLectura(unittest.TestCase):
    def test_tabla_frase(self):
        md = "# T\n\n| # | Escena | Frase |\n|---|---|---|\n| 00 | gancho | **Hola** mundo. |\n| 01 | cierre | ¿Sí? |\n"
        self.assertEqual(r._bloques_md(md), [("gancho", "Hola mundo."), ("cierre", "¿Sí?")])

    def test_prosa_salta_acotaciones_y_fuentes(self):
        md = ("# T\n**Formato:** x\n\n## Gancho\n\nTexto **dicho**.\n\n*[Pantalla: algo]*\n\n"
              "1. **Uno.** Explicación.\n\n## Fuentes\n\n- Marca\n")
        self.assertEqual(r._bloques_md(md), [("Gancho", "Texto dicho. Uno. Explicación.")])

    def test_episodio_py(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "episodio.py").write_text('NARRACION = {"a": "Uno.", "b": "¿Dos?"}\n', encoding="utf-8")
            self.assertEqual(r.leer(Path(d)), [("a", "Uno."), ("b", "¿Dos?")])

    def test_formato_por_nombre(self):
        self.assertEqual(r.adivinar_formato(Path("episodios/2026-12-short-x")), "short")
        self.assertEqual(r.adivinar_formato(Path("otra/cosa")), "encaja")


class TestEpisodiosReales(unittest.TestCase):
    def test_short_richarlison_pasa(self):
        inf = r.revisar_ruta(RAIZ / "episodios/2026-12-short-richarlison")
        self.assertGreaterEqual(inf.nota, 80, r.texto_informe(inf))
        self.assertLessEqual(inf.segundos_estimados, 60)

    def test_cli_estricto(self):
        self.assertEqual(r.main([str(RAIZ / "episodios/2026-12-short-richarlison"), "--estricto"]), 0)


if __name__ == "__main__":
    unittest.main()
