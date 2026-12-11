"""Revisor automático de guiones de Once Ideal.

Lee lo que dice la voz en un guion y marca las fallas que se pueden medir
según MANUAL_GUIONES.md (sección 23). No reemplaza la revisión de Zek: el
empaque, el contraste del gancho y la zona de anclaje los juzga una persona.

Uso:
    python src/revisor.py episodios/2026-12-short-richarlison
    python src/revisor.py episodios/2026-12-encaja-richarlison/guion.md --formato encaja
    python src/revisor.py <ruta> --json
    python src/revisor.py <ruta> --estricto      # sale con error si la nota < 80

Fuentes de texto que entiende:
  * carpeta con episodio.py → el diccionario NARRACION (un bloque por escena)
  * guion.md con tabla "| # | Escena | Frase |" → la columna Frase
  * guion.md normal → los párrafos bajo cada "## " hasta la sección de fuentes
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass, asdict, field
from pathlib import Path

PALABRAS_POR_MINUTO = 155  # planeación; la voz del Short midió 174 (MANUAL §1, paso 1)
MAX_PALABRAS_FRASE = 20

# segundos (mínimo, máximo) por formato
DURACIONES = {
    "short": (15, 60),
    "noticiero": (300, 480),
    "encaja": (480, 720),
    "pizarra": (600, 900),
    "historia": (600, 1200),
}

PESO = {"alta": 10, "media": 4, "baja": 1}

SALUDOS = re.compile(
    r"^\s*(¿?\s*qu[ée] onda|hola\b|bienvenid|¿?\s*c[óo]mo est[áa]n|buenas\b|"
    r"qu[ée] tal\b|esto es once ideal|aqu[íi] en once ideal|banda,|raza,)",
    re.IGNORECASE,
)
Y_LUEGO = re.compile(r"\by\s+(luego|despu[ée]s)\b", re.IGNORECASE)
FUENTE_AL_FINAL = re.compile(r",\s*seg[úu]n\s+[^,.;:]+[.!?…]*\s*$", re.IGNORECASE)
FRASES_HECHAS = [
    "cabe destacar", "cabe mencionar", "a todas luces", "en lo que respecta",
    "el elenco", "sin lugar a dudas", "es importante mencionar", "dicho esto",
    "hoy en día", "a nivel de", "de cara a", "en aras de", "ni más ni menos",
]
CIERRE_RESUMEN = re.compile(
    r"\b(en resumen|para resumir|resumiendo|en conclusi[óo]n|como vimos|recapitulando)\b",
    re.IGNORECASE,
)
ANUNCIA_FINAL = re.compile(r"\b(ya para terminar|antes de irme|para ir cerrando|y ya para acabar)\b",
                           re.IGNORECASE)
MULETILLAS = ["mira", "fíjate", "ojo", "aquí está el detalle"]
TEMA_FICHAJE = re.compile(
    r"\b(fichar|fichaje|lo quiere|lo quieren|en su lista|interesa|traspaso|llegar[íi]a|va por)\b",
    re.IGNORECASE,
)
MARCA_ESTADO = re.compile(
    r"\b(rumor|report[óoa]|reportado|corroborado|confirmad[oa]|oficial|desmenti|seg[úu]n)\b",
    re.IGNORECASE,
)
OPINION = re.compile(
    r"\b(s[íi] encaja|no encaja|encaja\b|deber[íi]a|tiene que fichar|es el mejor|es un error|"
    r"es un acierto|no le sirve|s[íi] le sirve)",
    re.IGNORECASE,
)
MARCA_OPINION = re.compile(
    r"\b(para m[íi]|creo|en mi opini[óo]n|yo lo|a mi parecer|me late|yo dir[íi]a|depende)\b",
    re.IGNORECASE,
)


@dataclass
class Falla:
    regla: str
    gravedad: str  # alta | media | baja
    bloque: str
    texto: str
    consejo: str


@dataclass
class Informe:
    origen: str
    formato: str
    bloques: int
    palabras: int
    segundos_estimados: int
    nota: int
    fallas: list[Falla] = field(default_factory=list)

    def a_dict(self) -> dict:
        d = asdict(self)
        d["fallas"] = [asdict(f) for f in self.fallas]
        return d


# ---------------------------------------------------------------- lectura

def _limpiar_md(linea: str) -> str:
    linea = re.sub(r"\*\*(.+?)\*\*", r"\1", linea)
    linea = re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"\1", linea)
    linea = re.sub(r"`([^`]*)`", r"\1", linea)
    linea = re.sub(r"^\s*(\d+\.|[-•])\s+", "", linea)
    return linea.strip()


def _bloques_tabla(md: str) -> list[tuple[str, str]] | None:
    filas = md.splitlines()
    for i, fila in enumerate(filas):
        celdas = [c.strip() for c in fila.strip().strip("|").split("|")]
        if fila.lstrip().startswith("|") and "Frase" in celdas:
            col = celdas.index("Frase")
            nombre_col = celdas.index("Escena") if "Escena" in celdas else 0
            bloques = []
            for f in filas[i + 2:]:
                if not f.lstrip().startswith("|"):
                    break
                c = [x.strip() for x in f.strip().strip("|").split("|")]
                if len(c) > col:
                    bloques.append((c[nombre_col], _limpiar_md(c[col])))
            return bloques
    return None


FIN_HABLADO = re.compile(r"fuentes|verificar|pendiente|notas de producci|descripci|checklist|versi[óo]n corta|qu[ée] cambi",
                         re.IGNORECASE)


def _bloques_md(md: str) -> list[tuple[str, str]]:
    """Usa la prosa bajo "## "; si hay tabla con columna Frase, gana la que tenga más palabras."""
    prosa = _bloques_prosa(md)
    tabla = _bloques_tabla(md) or []
    peso = lambda bs: sum(contar_palabras(t) for _, t in bs)
    return tabla if peso(tabla) > peso(prosa) else prosa


def _bloques_prosa(md: str) -> list[tuple[str, str]]:
    bloques: list[tuple[str, str]] = []
    actual, textos = None, []
    for linea in md.splitlines():
        s = linea.strip()
        if s.startswith("## "):
            if actual and textos:
                bloques.append((actual, " ".join(textos)))
            actual, textos = s[3:].strip(), []
            if FIN_HABLADO.search(actual):
                actual = None
            continue
        if actual is None or not s:
            continue
        if s.startswith(("#", ">", "|", "---", "*[", "[")) or re.match(r"^\*\*[^*]+:\*\*", s):
            continue
        textos.append(_limpiar_md(s))
    if actual and textos:
        bloques.append((actual, " ".join(textos)))
    return bloques


def _bloques_py(py: Path) -> list[tuple[str, str]]:
    arbol = ast.parse(py.read_text(encoding="utf-8"))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "NARRACION" for t in nodo.targets
        ):
            datos = ast.literal_eval(nodo.value)
            return [(str(k), str(v)) for k, v in datos.items()]
    raise ValueError(f"{py} no tiene NARRACION")


def leer(ruta: Path) -> list[tuple[str, str]]:
    ruta = Path(ruta)
    if ruta.is_dir():
        if (ruta / "episodio.py").exists():
            try:
                return _bloques_py(ruta / "episodio.py")
            except ValueError:
                pass
        ruta = ruta / "guion.md"
    if ruta.suffix == ".py":
        return _bloques_py(ruta)
    return _bloques_md(ruta.read_text(encoding="utf-8"))


def adivinar_formato(ruta: Path) -> str:
    nombre = str(ruta).lower()
    for f in DURACIONES:
        if f in nombre:
            return f
    return "encaja"


# ---------------------------------------------------------------- reglas

def frases(texto: str) -> list[str]:
    partes = re.split(r"(?<=[.!?])\s+|(?<=…)\s+(?=[A-ZÁÉÍÓÚÑ¿¡])", texto)
    return [p.strip() for p in partes if p.strip()]


def contar_palabras(texto: str) -> int:
    return len(re.findall(r"[\wáéíóúñü]+", texto, re.IGNORECASE))


def _corto(t: str, n: int = 90) -> str:
    return t if len(t) <= n else t[: n - 1] + "…"


def revisar(bloques: list[tuple[str, str]], formato: str = "encaja", origen: str = "") -> Informe:
    fallas: list[Falla] = []
    todo = " ".join(t for _, t in bloques)

    if bloques:
        nombre, texto = bloques[0]
        primera = frases(texto)[0] if frases(texto) else ""
        if SALUDOS.search(primera):
            fallas.append(Falla("saludo_antes_del_gancho", "alta", nombre, _corto(primera),
                                "Empieza con el gancho; la firma va al cierre (regla 3)."))

    for nombre, texto in bloques:
        for fr in frases(texto):
            n = contar_palabras(fr)
            if n > MAX_PALABRAS_FRASE:
                fallas.append(Falla("frase_larga", "media", nombre, _corto(fr),
                                    f"{n} palabras: pártela en dos (máximo {MAX_PALABRAS_FRASE})."))
            if FUENTE_AL_FINAL.search(fr):
                fallas.append(Falla("fuente_al_final", "media", nombre, _corto(fr),
                                    'La fuente va primero: "Según X, …".'))
            if OPINION.search(fr) and not fr.rstrip().endswith("?") and not MARCA_OPINION.search(fr):
                fallas.append(Falla("opinion_sin_marca", "baja", nombre, _corto(fr),
                                    'Si es opinión, márcala ("para mí…") — si es un hecho, ignora.'))
        numeros = sorted(set(re.findall(r"\d+(?:[-–/.,]\d+)*|[%&+/€£$]", texto)))
        if numeros:
            fallas.append(Falla("numero_para_la_voz", "baja", nombre, ", ".join(numeros[:8]),
                                'Escríbelos en letra ("cuatro, dos, tres, uno", "por ciento").'))
        for m in Y_LUEGO.finditer(texto):
            fallas.append(Falla("y_luego", "media", nombre, m.group(0),
                                'Cámbialo por "pero" o "por lo tanto" (regla 6).'))
        bajo = texto.lower()
        for frase_hecha in FRASES_HECHAS:
            if frase_hecha in bajo:
                fallas.append(Falla("frase_hecha", "baja", nombre, frase_hecha,
                                    "Dilo con tus palabras (§17)."))
        for mul in MULETILLAS:
            veces = len(re.findall(rf"\b{re.escape(mul)}\b", bajo))
            if veces > 1:
                fallas.append(Falla("muletilla_repetida", "baja", nombre, f'"{mul}" ×{veces}',
                                    "Una muletilla por bloque como máximo."))
        if ANUNCIA_FINAL.search(texto):
            fallas.append(Falla("anuncia_el_final", "media", nombre,
                                ANUNCIA_FINAL.search(texto).group(0),
                                "No anuncies el final: la gente se va (§15)."))

    if bloques:
        nombre, texto = bloques[-1]
        if CIERRE_RESUMEN.search(texto):
            fallas.append(Falla("cierre_con_resumen", "media", nombre,
                                CIERRE_RESUMEN.search(texto).group(0),
                                "El cierre es pregunta o invitación, no resumen (regla 10)."))
        if "?" not in texto:
            fallas.append(Falla("cierre_sin_pregunta", "baja", nombre, _corto(texto),
                                "Cierra con una pregunta concreta para comentar."))

    if TEMA_FICHAJE.search(todo) and not MARCA_ESTADO.search(todo):
        fallas.append(Falla("rumor_sin_estado", "alta", "(todo)", _corto(TEMA_FICHAJE.search(todo).group(0)),
                            "Di el estado en voz alta y la fuente (regla 11)."))

    palabras = contar_palabras(todo)
    segundos = round(palabras / PALABRAS_POR_MINUTO * 60)
    minimo, maximo = DURACIONES.get(formato, (0, 10 ** 6))
    if segundos > maximo * 1.1:
        fallas.append(Falla("demasiado_largo", "media", "(todo)", f"≈{segundos} s",
                            f"{formato}: {minimo}–{maximo} s. Recorta."))
    elif segundos < minimo * 0.8:
        fallas.append(Falla("demasiado_corto", "baja", "(todo)", f"≈{segundos} s",
                            f"{formato}: {minimo}–{maximo} s."))

    nota = max(0, 100 - sum(PESO[f.gravedad] for f in fallas))
    return Informe(origen, formato, len(bloques), palabras, segundos, nota, fallas)


def revisar_ruta(ruta: Path, formato: str | None = None) -> Informe:
    ruta = Path(ruta)
    return revisar(leer(ruta), formato or adivinar_formato(ruta), str(ruta))


# ---------------------------------------------------------------- salida

def texto_informe(inf: Informe) -> str:
    m, s = divmod(inf.segundos_estimados, 60)
    lineas = [
        f"Revisor Once Ideal · {inf.origen}",
        f"Formato: {inf.formato} · {inf.bloques} bloques · {inf.palabras} palabras · ≈{m}:{s:02d}",
        f"Nota automática: {inf.nota}/100"
        + ("  ✅ lista para revisión de Zek" if inf.nota >= 80
           else "  ⚠️ corregir" if inf.nota >= 65 else "  ❌ reescribir"),
    ]
    if not inf.fallas:
        lineas.append("Sin fallas detectables. Falta la revisión humana (empaque, contraste, anclaje).")
    orden = {"alta": 0, "media": 1, "baja": 2}
    for f in sorted(inf.fallas, key=lambda f: orden[f.gravedad]):
        lineas.append(f"  [{f.gravedad}] {f.regla} · {f.bloque}: {f.texto}\n          → {f.consejo}")
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("rutas", nargs="+", type=Path)
    p.add_argument("--formato", choices=sorted(DURACIONES))
    p.add_argument("--json", action="store_true")
    p.add_argument("--estricto", action="store_true", help="código de salida 1 si alguna nota < 80")
    a = p.parse_args(argv)
    informes = [revisar_ruta(r, a.formato) for r in a.rutas]
    if a.json:
        print(json.dumps([i.a_dict() for i in informes], ensure_ascii=False, indent=2))
    else:
        print("\n\n".join(texto_informe(i) for i in informes))
    return 1 if a.estricto and any(i.nota < 80 for i in informes) else 0


if __name__ == "__main__":
    sys.exit(main())
