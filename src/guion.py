#!/usr/bin/env python3
"""Once Ideal · Arma un borrador de guion a partir de una plantilla y una nota del registro.

    python src/guion.py noticiero --nota N0001
    python src/guion.py pizarra --tema "Por qué el Arsenal presiona tan arriba"

El borrador se guarda en output/guiones/ y SIEMPRE queda como borrador:
nada se publica sin la aprobación de Zek.
"""
from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path

import noticias

ROOT = Path(__file__).resolve().parents[1]
PLANTILLAS = ROOT / "plantillas"
SALIDA = ROOT / "output" / "guiones"
FORMATOS = {
    "noticiero": "noticiero.md",
    "encaja": "encaja.md",
    "pizarra": "pizarra.md",
    "historia": "historia.md",
    "short": "short.md",
}
# Los formatos que dependen de una noticia no arrancan sin una nota del registro.
REQUIEREN_NOTA = {"noticiero", "encaja", "short"}


def armar(formato: str, nota: dict | None = None, tema: str = "",
          fecha: dt.date | None = None) -> str:
    if formato not in FORMATOS:
        raise noticias.ErrorEditorial(f"Formato desconocido '{formato}'")
    if formato in REQUIEREN_NOTA and nota is None:
        raise noticias.ErrorEditorial(f"'{formato}' necesita una nota del registro (--nota)")
    texto = (PLANTILLAS / FORMATOS[formato]).read_text(encoding="utf-8")
    fecha = (fecha or dt.date.today()).isoformat()
    if nota is not None:
        titular = nota["titulo"]
        etiqueta = noticias.etiqueta_guion(nota)  # bloquea notas expiradas
        fuentes = noticias.bloque_fuentes(nota)
    else:
        titular = tema or "[tema]"
        etiqueta = "(no aplica: tema atemporal)"
        fuentes = "- [agregar fuentes con fecha]"
    return (texto.replace("{FECHA}", fecha).replace("{TITULAR}", titular)
                 .replace("{ETIQUETA_ESTADO}", etiqueta).replace("{FUENTES}", fuentes))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Borrador de guion de Once Ideal")
    ap.add_argument("formato", choices=sorted(FORMATOS))
    ap.add_argument("--nota", help="ID de la nota del registro, p. ej. N0001")
    ap.add_argument("--tema", default="", help="Tema libre para Pizarra o Historia")
    args = ap.parse_args(argv)
    try:
        nota = noticias.Registro().obtener(args.nota) if args.nota else None
        texto = armar(args.formato, nota, args.tema)
    except noticias.ErrorEditorial as exc:
        print("Bloqueado por regla editorial:", exc)
        return 1
    SALIDA.mkdir(parents=True, exist_ok=True)
    nombre = f"{dt.date.today().isoformat()}_{args.formato}_{args.nota or 'tema'}.md"
    (SALIDA / nombre).write_text(texto, encoding="utf-8")
    print(f"Borrador listo: output/guiones/{nombre}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
