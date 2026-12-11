#!/usr/bin/env python3
"""Once Ideal · Registro de noticias con fuentes, fechas y estado verificable.

Cada nota (afirmación) guarda sus fuentes con fecha y un estado:

    rumor -> reportado -> corroborado -> confirmado
                 \\-> desmentido      \\-> expirado

Reglas que el código hace cumplir (no solo sugiere):
- Toda nota nace como "rumor" o "reportado" y necesita al menos una fuente.
- "corroborado" exige 2+ medios distintos.
- "confirmado" exige al menos una fuente oficial (club, liga, UEFA, jugador).
- "desmentido" exige una fuente que lo desmienta.
- Los rumores y reportes sin movimiento caducan ("expirado") tras N días.
- Una nota confirmada, desmentida o expirada ya no cambia de estado.
- La etiqueta para guion de un rumor NUNCA dice que está confirmado.

Uso rápido:
    python src/noticias.py agregar "El Madrid negocia con X" --estado rumor \\
        --competicion LaLiga --fuente "Marca|https://www.marca.com/...|2026-12-10"
    python src/noticias.py fuente N0001 "AS|https://as.com/...|2026-12-11"
    python src/noticias.py estado N0001 corroborado
    python src/noticias.py listar
    python src/noticias.py expirar --dias 14
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
REGISTRO = ROOT / "data" / "noticias.json"

ESTADOS = ("rumor", "reportado", "corroborado", "confirmado", "desmentido", "expirado")
INICIALES = {"rumor", "reportado"}
FINALES = {"confirmado", "desmentido", "expirado"}
TRANSICIONES = {
    "rumor": {"reportado", "corroborado", "confirmado", "desmentido", "expirado"},
    "reportado": {"corroborado", "confirmado", "desmentido", "expirado"},
    "corroborado": {"confirmado", "desmentido", "expirado"},
    "confirmado": set(),
    "desmentido": set(),
    "expirado": set(),
}
COMPETICIONES = (
    "Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1",
    "Championship", "LaLiga Hypermotion", "Serie B", "2. Bundesliga", "Ligue 2",
    "Champions League", "Europa League", "Conference League", "General",
)

# Cómo se nombra cada estado al hablar: tono "compa que sabe", sin exagerar.
ETIQUETA_GUION = {
    "rumor": "Ojo, esto todavía es rumor: nadie serio lo ha confirmado.",
    "reportado": "Esto lo está reportando {medio}, pero todavía no hay nada oficial.",
    "corroborado": "Ya lo cuentan varios medios ({medios}), aunque falta el anuncio oficial.",
    "confirmado": "Esto ya es oficial: lo confirmó {medio}.",
    "desmentido": "Y aquí la aclaración: esto lo desmintió {medio}.",
    "expirado": "",  # Una nota expirada no se usa en guiones.
}


class ErrorEditorial(ValueError):
    """Una acción rompería las reglas editoriales."""


def hoy() -> dt.date:
    return dt.date.today()


def _fecha(valor: str) -> str:
    try:
        return dt.date.fromisoformat(valor).isoformat()
    except ValueError as exc:
        raise ErrorEditorial(f"Fecha inválida '{valor}', usa AAAA-MM-DD") from exc


def nueva_fuente(medio: str, url: str, fecha: str, oficial: bool = False,
                 desmiente: bool = False) -> dict:
    medio = (medio or "").strip()
    if not medio:
        raise ErrorEditorial("La fuente necesita el nombre del medio")
    p = urlparse(url or "")
    if p.scheme != "https" or not p.hostname:
        raise ErrorEditorial(f"La fuente necesita un enlace https válido: '{url}'")
    return {"medio": medio, "url": url, "fecha": _fecha(fecha),
            "oficial": bool(oficial), "desmiente": bool(desmiente),
            "registrada": hoy().isoformat()}


def parse_fuente(texto: str) -> dict:
    """'Medio|https://...|AAAA-MM-DD[|oficial][|desmiente]' -> fuente."""
    partes = [p.strip() for p in texto.split("|")]
    if len(partes) < 3:
        raise ErrorEditorial("Formato de fuente: 'Medio|https://enlace|AAAA-MM-DD[|oficial][|desmiente]'")
    banderas = {p.lower() for p in partes[3:]}
    return nueva_fuente(partes[0], partes[1], partes[2],
                        oficial="oficial" in banderas, desmiente="desmiente" in banderas)


def medios_distintos(nota: dict) -> set[str]:
    return {f["medio"].lower() for f in nota["fuentes"] if not f.get("desmiente")}


def validar_estado(nota: dict, estado: str) -> None:
    if estado not in ESTADOS:
        raise ErrorEditorial(f"Estado desconocido '{estado}'. Válidos: {', '.join(ESTADOS)}")
    if estado == "corroborado" and len(medios_distintos(nota)) < 2:
        raise ErrorEditorial("Para 'corroborado' hacen falta al menos 2 medios distintos")
    if estado == "confirmado" and not any(f["oficial"] for f in nota["fuentes"]):
        raise ErrorEditorial("Para 'confirmado' hace falta una fuente oficial (club, liga, UEFA o el jugador)")
    if estado == "desmentido" and not any(f["desmiente"] for f in nota["fuentes"]):
        raise ErrorEditorial("Para 'desmentido' hace falta una fuente que lo desmienta")


class Registro:
    def __init__(self, ruta: Path = REGISTRO):
        self.ruta = Path(ruta)
        self.notas: list[dict] = []
        if self.ruta.exists():
            self.notas = json.loads(self.ruta.read_text(encoding="utf-8")).get("notas", [])

    def guardar(self) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        datos = {"version": 1, "notas": self.notas}
        self.ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def obtener(self, nota_id: str) -> dict:
        for nota in self.notas:
            if nota["id"] == nota_id:
                return nota
        raise ErrorEditorial(f"No existe la nota {nota_id}")

    def _siguiente_id(self) -> str:
        n = max((int(x["id"][1:]) for x in self.notas), default=0) + 1
        return f"N{n:04d}"

    def agregar(self, titulo: str, fuentes: list[dict], estado: str = "rumor",
                competicion: str = "General", equipos: list[str] | None = None,
                nota: str = "") -> dict:
        titulo = (titulo or "").strip()
        if not titulo:
            raise ErrorEditorial("La nota necesita un titular")
        if estado not in INICIALES:
            raise ErrorEditorial("Una nota nueva solo puede empezar como 'rumor' o 'reportado'")
        if not fuentes:
            raise ErrorEditorial("Ninguna nota entra sin al menos una fuente con fecha")
        if competicion not in COMPETICIONES:
            raise ErrorEditorial(f"Competición fuera de cobertura: '{competicion}'")
        ahora = hoy().isoformat()
        registro = {
            "id": self._siguiente_id(), "titulo": titulo, "competicion": competicion,
            "equipos": equipos or [], "estado": estado, "fuentes": list(fuentes),
            "historial": [{"fecha": ahora, "estado": estado, "motivo": "alta"}],
            "creada": ahora, "actualizada": ahora, "notas_editor": nota,
            "aprobada_para_publicar": False,
        }
        self.notas.append(registro)
        return registro

    def agregar_fuente(self, nota_id: str, fuente: dict) -> dict:
        nota = self.obtener(nota_id)
        if nota["estado"] in FINALES:
            raise ErrorEditorial(f"La nota {nota_id} está '{nota['estado']}' y ya no cambia")
        nota["fuentes"].append(fuente)
        nota["actualizada"] = hoy().isoformat()
        return nota

    def cambiar_estado(self, nota_id: str, estado: str, motivo: str = "") -> dict:
        nota = self.obtener(nota_id)
        if estado not in TRANSICIONES.get(nota["estado"], set()):
            raise ErrorEditorial(f"No se puede pasar de '{nota['estado']}' a '{estado}'")
        validar_estado(nota, estado)
        nota["estado"] = estado
        nota["actualizada"] = hoy().isoformat()
        nota["historial"].append({"fecha": nota["actualizada"], "estado": estado, "motivo": motivo})
        if estado in {"desmentido", "expirado"}:
            nota["aprobada_para_publicar"] = False
        return nota

    def aprobar(self, nota_id: str) -> dict:
        """Solo Zek aprueba. Una nota desmentida o expirada nunca se aprueba."""
        nota = self.obtener(nota_id)
        if nota["estado"] in {"desmentido", "expirado"}:
            raise ErrorEditorial("No se aprueba una nota desmentida o expirada")
        nota["aprobada_para_publicar"] = True
        nota["historial"].append({"fecha": hoy().isoformat(), "estado": nota["estado"],
                                  "motivo": "aprobada por Zek"})
        return nota

    def expirar_viejas(self, dias: int = 14) -> list[str]:
        limite = hoy() - dt.timedelta(days=dias)
        expiradas = []
        for nota in self.notas:
            if nota["estado"] in {"rumor", "reportado"} and \
                    dt.date.fromisoformat(nota["actualizada"]) < limite:
                self.cambiar_estado(nota["id"], "expirado", f"sin novedades en {dias} días")
                expiradas.append(nota["id"])
        return expiradas

    def utilizables(self) -> list[dict]:
        """Notas que pueden entrar a un guion (nunca las expiradas)."""
        return [n for n in self.notas if n["estado"] != "expirado"]


def etiqueta_guion(nota: dict) -> str:
    """Frase obligatoria para decir en el video el estado real de la nota."""
    if nota["estado"] == "expirado":
        raise ErrorEditorial("Una nota expirada no se usa en guiones")
    validas = [f for f in nota["fuentes"] if not f.get("desmiente")]
    oficiales = [f for f in validas if f["oficial"]]
    desmienten = [f for f in nota["fuentes"] if f.get("desmiente")]
    medio = (oficiales or desmienten or validas or [{"medio": "un medio"}])[0]["medio"]
    if nota["estado"] == "desmentido":
        medio = desmienten[0]["medio"]
    medios = ", ".join(sorted({f["medio"] for f in validas}))
    return ETIQUETA_GUION[nota["estado"]].format(medio=medio, medios=medios)


def bloque_fuentes(nota: dict) -> str:
    lineas = [f"- {f['medio']} ({f['fecha']}){' · OFICIAL' if f['oficial'] else ''}"
              f"{' · DESMIENTE' if f.get('desmiente') else ''}: {f['url']}"
              for f in nota["fuentes"]]
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Registro de noticias de Once Ideal")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("agregar", help="Dar de alta una nota")
    a.add_argument("titulo")
    a.add_argument("--fuente", action="append", required=True,
                   help="'Medio|https://enlace|AAAA-MM-DD[|oficial][|desmiente]'")
    a.add_argument("--estado", default="rumor", choices=sorted(INICIALES))
    a.add_argument("--competicion", default="General", choices=COMPETICIONES)
    a.add_argument("--equipo", action="append", default=[])
    a.add_argument("--nota", default="")
    f = sub.add_parser("fuente", help="Sumar una fuente a una nota")
    f.add_argument("id")
    f.add_argument("fuente")
    e = sub.add_parser("estado", help="Cambiar el estado de una nota")
    e.add_argument("id")
    e.add_argument("estado", choices=ESTADOS)
    e.add_argument("--motivo", default="")
    ap_ = sub.add_parser("aprobar", help="Aprobación de Zek para publicar")
    ap_.add_argument("id")
    x = sub.add_parser("expirar", help="Caducar rumores/reportes sin novedades")
    x.add_argument("--dias", type=int, default=14)
    sub.add_parser("listar", help="Ver todas las notas")
    args = ap.parse_args(argv)

    reg = Registro()
    try:
        if args.cmd == "agregar":
            nota = reg.agregar(args.titulo, [parse_fuente(s) for s in args.fuente],
                               args.estado, args.competicion, args.equipo, args.nota)
            print(f"{nota['id']} creada como '{nota['estado']}'")
        elif args.cmd == "fuente":
            reg.agregar_fuente(args.id, parse_fuente(args.fuente))
            print(f"Fuente agregada a {args.id}")
        elif args.cmd == "estado":
            reg.cambiar_estado(args.id, args.estado, args.motivo)
            print(f"{args.id} ahora está '{args.estado}'")
        elif args.cmd == "aprobar":
            reg.aprobar(args.id)
            print(f"{args.id} aprobada para publicar")
        elif args.cmd == "expirar":
            ids = reg.expirar_viejas(args.dias)
            print("Expiradas: " + (", ".join(ids) if ids else "ninguna"))
        elif args.cmd == "listar":
            for n in reg.notas:
                ok = "✔" if n["aprobada_para_publicar"] else " "
                print(f"[{ok}] {n['id']} · {n['estado']:<11} · {n['competicion']:<16} · {n['titulo']}")
            return 0
    except ErrorEditorial as exc:
        print("Bloqueado por regla editorial:", exc)
        return 1
    reg.guardar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
