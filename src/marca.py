#!/usr/bin/env python3
"""Once Ideal · Identidad visual en código.

Todo gráfico del canal (logo, miniaturas, pizarras, rótulos) sale de aquí para
que se vea igual siempre. Se dibuja en SVG y se convierte a PNG con rsvg-convert.
Fuentes: Montserrat (títulos) e Inter (texto), ambas con licencia SIL OFL.

    python src/marca.py          # exporta logos y la hoja de marca a marca/
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
CARPETA = ROOT / "marca"

# ---------------------------------------------------------------- paleta
NOCHE = "#0B1F17"      # fondo: noche de estadio
CESPED = "#14523A"     # cancha y bloques
CESPED_2 = "#18603F"   # franjas del césped
GIS = "#F2EEE3"        # blanco gis: textos y líneas de pizarra
NARANJA = "#FF6A1F"    # acento: el balón, lo importante, nuestro equipo
AZUL = "#4FB3FF"       # rival / movimientos secundarios
GRIS = "#8A9490"       # texto secundario

# Semáforo de la verdad: cada estado de una noticia tiene su color fijo.
ESTADO_COLOR = {
    "rumor": "#FFB020",
    "reportado": "#4FB3FF",
    "corroborado": "#9BE564",
    "confirmado": "#2ECC71",
    "desmentido": "#FF4D4D",
    "expirado": "#8A9490",
}
ESTADO_TEXTO = {
    "rumor": "RUMOR", "reportado": "REPORTADO", "corroborado": "CORROBORADO",
    "confirmado": "CONFIRMADO", "desmentido": "DESMENTIDO", "expirado": "EXPIRADO",
}

TITULO = "Montserrat"   # pesos 800-900, mayúsculas
TEXTO = "Inter"         # pesos 400-700


def ancho_texto(texto: str, size: float, weight: int = 900, family: str = TITULO,
                spacing: float = 0.0) -> float:
    """Mide el ancho real del texto con la fuente instalada (para rótulos que no se desborden)."""
    from PIL import ImageFont
    clave = (family, weight, round(size))
    fuente = _FUENTES.get(clave)
    if fuente is None:
        ruta = subprocess.run(["fc-match", "-f", "%{file}", f"{family}:weight={_FC_PESO.get(weight, 200)}"],
                              capture_output=True, text=True).stdout
        fuente = ImageFont.truetype(ruta, round(size))
        try:  # fuentes variables (Montserrat[wght])
            fuente.set_variation_by_axes([weight])
        except (OSError, AttributeError):
            pass
        _FUENTES[clave] = fuente
    return fuente.getlength(texto) * size / round(size) + spacing * len(texto)


_FUENTES: dict = {}
_FC_PESO = {400: 80, 500: 100, 600: 180, 700: 200, 800: 205, 900: 210}


def t(x, y, texto, size, fill=GIS, weight=800, family=TITULO, anchor="start",
      spacing=0.0, opacity=1.0) -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-weight="{weight}" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'letter-spacing="{spacing}" opacity="{opacity:.3f}">{escape(texto)}</text>')


def isotipo(x: float, y: float, s: float, fondo: str = CESPED, linea: str = GIS,
            balon: str = NARANJA) -> str:
    """El escudo: círculo central + línea de medio campo = "O" + "I". Balón al centro."""
    r = s * 0.22
    w = s * 0.075
    return (f'<g transform="translate({x:.1f},{y:.1f})">'
            f'<rect width="{s:.1f}" height="{s:.1f}" rx="{s*0.22:.1f}" fill="{fondo}"/>'
            f'<circle cx="{s/2:.1f}" cy="{s/2:.1f}" r="{r*1.25:.1f}" fill="none" stroke="{linea}" stroke-width="{w:.1f}"/>'
            f'<rect x="{s/2 - w/2:.1f}" y="{s*0.14:.1f}" width="{w:.1f}" height="{s*0.72:.1f}" rx="{w/2:.1f}" fill="{linea}"/>'
            f'<circle cx="{s/2:.1f}" cy="{s/2:.1f}" r="{s*0.085:.1f}" fill="{balon}" stroke="{fondo}" stroke-width="{w*0.7:.1f}"/>'
            f'</g>')


def logotipo(x: float, y: float, alto: float, color: str = GIS, acento: str = NARANJA,
             fondo_iso: str = CESPED) -> str:
    """Isotipo + "ONCE IDEAL". `alto` es la altura del isotipo."""
    fs = alto * 0.42
    return (isotipo(x, y, alto, fondo=fondo_iso) +
            t(x + alto * 1.22, y + alto * 0.47, "ONCE", fs, color, 900, spacing=fs * 0.04) +
            t(x + alto * 1.22, y + alto * 0.93, "IDEAL", fs, acento, 900, spacing=fs * 0.04))


def chip_estado(x: float, y: float, estado: str, detalle: str = "", size: float = 30) -> str:
    """Rótulo de estado de la noticia, obligatorio en pantalla al presentarla."""
    color = ESTADO_COLOR[estado]
    label = ESTADO_TEXTO[estado]
    h = size * 1.75
    w1 = h * 0.85 + ancho_texto(label, size, 900, spacing=size * 0.06) + size * 0.8
    out = (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w1:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{color}"/>'
           f'<circle cx="{x + h*0.5:.1f}" cy="{y + h/2:.1f}" r="{size*0.22:.1f}" fill="{NOCHE}"/>'
           + t(x + h * 0.85, y + h * 0.68, label, size, NOCHE, 900, spacing=size * 0.06))
    if detalle:
        out += t(x + w1 + size * 0.6, y + h * 0.68, detalle, size * 0.9, GIS, 600, TEXTO)
    return out


def svg(w: int, h: int, cuerpo: str, fondo: str | None = NOCHE) -> str:
    bg = f'<rect width="{w}" height="{h}" fill="{fondo}"/>' if fondo else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">{bg}{cuerpo}</svg>')


def a_png(svg_texto: str, salida: Path, ancho: int | None = None) -> Path:
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["rsvg-convert", "-f", "png", "-o", str(salida)]
    if ancho:
        cmd += ["-w", str(ancho)]
    subprocess.run(cmd, input=svg_texto.encode("utf-8"), check=True)
    return salida


# ----------------------------------------------------------- hoja de marca
def hoja_de_marca() -> str:
    W, H = 1920, 1080
    c = []
    c.append(t(120, 140, "IDENTIDAD VISUAL", 28, GRIS, 800, spacing=4))
    c.append(logotipo(120, 190, 200))
    c.append(t(120, 470, "Las noticias del fútbol europeo explicadas como nadie.", 34, GIS, 600, TEXTO))
    # Variantes del isotipo
    c.append(t(120, 570, "ISOTIPO", 24, GRIS, 800, spacing=3))
    c.append(isotipo(120, 600, 140))
    c.append(isotipo(290, 600, 140, fondo=NARANJA, linea=NOCHE, balon=GIS))
    c.append(isotipo(460, 600, 140, fondo=GIS, linea=CESPED))
    # Paleta
    c.append(t(120, 820, "PALETA", 24, GRIS, 800, spacing=3))
    paleta = [("Noche", NOCHE), ("Césped", CESPED), ("Gis", GIS), ("Naranja balón", NARANJA), ("Azul rival", AZUL)]
    for i, (nombre, hexa) in enumerate(paleta):
        x = 120 + i * 190
        c.append(f'<rect x="{x}" y="845" width="170" height="110" rx="18" fill="{hexa}" stroke="#2A3F35" stroke-width="2"/>')
        c.append(t(x, 990, nombre, 22, GIS, 700, TEXTO))
        c.append(t(x, 1020, hexa, 20, GRIS, 500, TEXTO))
    # Tipografía
    c.append(t(1100, 140, "TIPOGRAFÍA", 24, GRIS, 800, spacing=3))
    c.append(t(1100, 220, "MONTSERRAT BLACK", 56, GIS, 900))
    c.append(t(1100, 260, "Títulos, rótulos y miniaturas · siempre en mayúsculas", 24, GRIS, 500, TEXTO))
    c.append(t(1100, 330, "Inter · texto y subtítulos", 44, GIS, 600, TEXTO))
    c.append(t(1100, 370, "Fuentes libres (SIL OFL)", 24, GRIS, 500, TEXTO))
    # Semáforo de la verdad
    c.append(t(1100, 470, "SEMÁFORO DE LA VERDAD", 24, GRIS, 800, spacing=3))
    for i, estado in enumerate(ESTADO_COLOR):
        c.append(chip_estado(1100 + (i % 2) * 380, 500 + (i // 2) * 80, estado, size=24))
    c.append(t(1100, 790, "Cada noticia muestra su estado en pantalla. Sin excepción.", 24, GIS, 500, TEXTO))
    # Pizarra
    c.append(t(1100, 870, "PIZARRA", 24, GRIS, 800, spacing=3))
    c.append(f'<rect x="1100" y="895" width="700" height="130" rx="18" fill="{CESPED}"/>')
    c.append(f'<circle cx="1180" cy="960" r="26" fill="{NARANJA}" stroke="{GIS}" stroke-width="4"/>')
    c.append(t(1180, 970, "9", 26, NOCHE, 900, anchor="middle"))
    c.append(f'<circle cx="1290" cy="960" r="26" fill="{AZUL}" stroke="{GIS}" stroke-width="4"/>')
    c.append(f'<path d="M1340 960 C1420 900 1500 900 1570 950" fill="none" stroke="{GIS}" stroke-width="6" stroke-dasharray="14 12" stroke-linecap="round"/>')
    c.append(f'<path d="M1600 960 L1740 960" stroke="{NARANJA}" stroke-width="6" stroke-linecap="round"/>')
    c.append(f'<path d="M1740 960 l-22 -14 v28 z" fill="{NARANJA}"/>')
    c.append(t(1455, 1010, "carrera", 20, GIS, 600, TEXTO, anchor="middle"))
    c.append(t(1670, 1010, "pase", 20, GIS, 600, TEXTO, anchor="middle"))
    return svg(W, H, "".join(c))


def exportar() -> None:
    CARPETA.mkdir(exist_ok=True)
    piezas = {
        "isotipo": (svg(512, 512, isotipo(0, 0, 512), fondo=None), 512),
        "isotipo-naranja": (svg(512, 512, isotipo(0, 0, 512, fondo=NARANJA, linea=NOCHE, balon=GIS), fondo=None), 512),
        "logo-horizontal": (svg(1200, 300, logotipo(40, 40, 220)), 1200),
        "logo-horizontal-transparente": (svg(1200, 300, logotipo(40, 40, 220), fondo=None), 1200),
        "foto-perfil": (svg(800, 800, isotipo(100, 100, 600), fondo=NOCHE), 800),
        "banner-youtube": (svg(2560, 1440, logotipo(830, 560, 300) +
                               t(1280, 1000, "NOTICIAS · TÁCTICA · HISTORIAS DEL FÚTBOL EUROPEO", 40, GRIS, 800,
                                 anchor="middle", spacing=6)), 2560),
        "hoja-de-marca": (hoja_de_marca(), 1920),
    }
    for nombre, (s, ancho) in piezas.items():
        (CARPETA / f"{nombre}.svg").write_text(s, encoding="utf-8")
        a_png(s, CARPETA / f"{nombre}.png", ancho)
        print("marca/" + nombre + ".png")


if __name__ == "__main__":
    exportar()
