#!/usr/bin/env python3
"""Piloto · ¿Encaja o no encaja? Richarlison al Manchester United de Pochettino.

Versión resumida (≈75 s, 1920x1080) + miniatura, con o sin voz.

    python episodios/2026-12-encaja-richarlison/episodio.py                 # sin voz
    python episodios/2026-12-encaja-richarlison/episodio.py --voz           # voz Chatterbox (es-MX)
    python episodios/2026-12-encaja-richarlison/episodio.py --voz --motor piper
    python episodios/2026-12-encaja-richarlison/episodio.py --voz-grabada   # tu propia voz
    python episodios/2026-12-encaja-richarlison/episodio.py --simular-voz   # prueba de sincronía
    python episodios/2026-12-encaja-richarlison/episodio.py --revisar       # cuadros de muestra
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "src"))
import marca as m  # noqa: E402
import video as v  # noqa: E402
from video import tramo, lerp, salida  # noqa: E402

C = v.Cancha()
W, H = v.W, v.H

# --------------------------------------------------------- once del United
# Posiciones ilustrativas (metros). Sin balón -> con balón (idea de Pochettino:
# laterales dan amplitud, extremos por dentro, un 9 que fije a los centrales).
UNITED = {
    "Lammens":    ((6, 34), (10, 34), "1"),
    "Dalot":      ((32, 58), (64, 62), "2"),
    "Yoro":       ((30, 43), (40, 44), "15"),
    "Maguire":    ((30, 25), (40, 24), "5"),
    "Shaw":       ((32, 10), (64, 6), "23"),
    "Tielemans":  ((44, 40), (52, 40), "MC"),
    "Santos":     ((44, 28), (52, 28), "MC"),
    "Mbeumo":     ((60, 56), (74, 46), "19"),
    "Fernandes":  ((60, 38), (73, 40), "8"),
    "Delantero":  ((70, 33), (80, 30), "7"),   # el más adelantado baja a recibir: el área queda vacía
    "Cunha":      ((60, 12), (74, 22), "10"),
}
RIVAL = [(102, 34), (90, 14), (89, 27), (89, 41), (90, 54), (82, 27), (82, 41)]


def once(k: float, alpha: float = 1.0, nombres: bool = False, excluir=()) -> str:
    out = []
    for nombre, (a, b, num) in UNITED.items():
        if nombre in excluir:
            continue
        x, y = lerp(a, b, k)
        out.append(v.ficha(C, x, y, "", m.NARANJA, nombre if nombres else "", alpha))
    return "".join(out)


def rivales(alpha: float = 1.0, mover=None) -> str:
    out = []
    for i, (x, y) in enumerate(RIVAL):
        if mover and i in mover:
            x, y = mover[i]
        out.append(v.ficha(C, x, y, "", m.AZUL, "", alpha, escala=0.85))
    return "".join(out)


def balon(x, y, alpha=1.0) -> str:
    px, py = C.p(x, y)
    return (f'<circle cx="{px:.1f}" cy="{py:.1f}" r="11" fill="{m.GIS}" stroke="{m.NOCHE}" '
            f'stroke-width="3" opacity="{alpha:.3f}"/>')


def leyenda(texto: str, alpha: float) -> str:
    if alpha <= 0:
        return ""
    wq = m.ancho_texto(texto, 34, 800) + 70
    x = W / 2 - wq / 2
    return (f'<g opacity="{alpha:.3f}"><rect x="{x:.1f}" y="40" width="{wq:.1f}" height="70" rx="35" '
            f'fill="{m.NOCHE}" stroke="{m.NARANJA}" stroke-width="3"/>'
            + m.t(W / 2, 87, texto, 34, m.GIS, 800, anchor="middle") + '</g>')


def ventana(t, a, b, fade=0.4) -> float:
    """1 entre a y b, con fundido de entrada y salida."""
    return min(tramo(t, a, fade), 1 - tramo(t, b - fade, fade))


# ------------------------------------------------------------- escenas
def intro(t: float) -> str:
    k = salida(t / 0.9)
    s = 210 * (0.7 + 0.3 * k)
    x = W / 2 - s / 2
    out = f'<g opacity="{k:.3f}">' + m.isotipo(x, 300 - (s - 210) / 2, s) + '</g>'
    a2 = tramo(t, 0.9, 0.6)
    out += m.t(W / 2, 640, "¿ENCAJA O", 96, m.GIS, 900, anchor="middle", spacing=3, opacity=a2)
    out += m.t(W / 2, 750, "NO ENCAJA?", 96, m.NARANJA, 900, anchor="middle", spacing=3, opacity=tramo(t, 1.3, 0.6))
    out += m.t(W / 2, 830, "ONCE IDEAL", 30, m.GRIS, 800, anchor="middle", spacing=8, opacity=tramo(t, 1.8, 0.6))
    return out


def titular(t: float) -> str:
    out = v.marca_esquina()
    out += m.t(160, 380, "RICHARLISON", 150, m.GIS, 900, spacing=2, opacity=tramo(t, 0, 0.6))
    out += m.t(160, 520, "¿AL MANCHESTER UNITED?", 92, m.NARANJA, 900, spacing=2, opacity=tramo(t, 0.4, 0.6))
    a = tramo(t, 1.2, 0.5)
    out += f'<g opacity="{a:.3f}">' + m.chip_estado(160, 600, "reportado", "Fuente original: talkSPORT (nov. 2026)", 34) + '</g>'
    out += m.t(160, 760, "Varios medios lo repiten, pero casi todo sale del mismo reporte.", 36, m.GIS, 500,
               m.TEXTO, opacity=tramo(t, 2.2, 0.6))
    out += m.t(160, 812, "Que el United lo quiera de verdad todavía no está confirmado.", 36, m.GRIS, 500,
               m.TEXTO, opacity=tramo(t, 2.8, 0.6))
    return out


def contexto(t: float) -> str:
    out = v.marca_esquina() + v.titulo_escena("EL CONTEXTO", tramo(t, 0, 0.4))
    tarjetas = [
        ("SESKO", [("Lesionado. Su regreso", 600, m.GIS), ("se espera entre enero", 600, m.GIS),
                   ("y principios de febrero.", 600, m.GIS), ("ESPN · Flashscore", 500, m.GRIS)]),
        ("RICHARLISON", [("Sin minutos con Spurs", 600, m.GIS), ("desde la jornada 1", 600, m.GIS),
                         ("de agosto de 2026.", 600, m.GIS), ("FootballTransfers · SI", 500, m.GRIS)]),
        ("POCHETTINO", [("Dijo que las pláticas", 600, m.GIS), ("por un 9 para enero", 600, m.GIS),
                        ("llegan en días o semanas.", 600, m.GIS), ("BBC Sport", 500, m.GRIS)]),
    ]
    for i, (tit, lin) in enumerate(tarjetas):
        k = tramo(t, 0.5 + i * 1.6, 0.6)
        out += v.tarjeta(90 + i * 600, 330, 540, 320, tit, lin, k, desliz=k)
    out += m.t(W / 2, 790, "El United necesita gol mientras regresa su 9 titular.", 38, m.GIS, 600, m.TEXTO,
               anchor="middle", opacity=tramo(t, 6.0, 0.6))
    return out


def sin_nueve(t: float) -> str:
    out = C.dibujar(tramo(t, 0, 0.5)) + v.aviso_ilustracion(tramo(t, 0, 0.5))
    k = tramo(t, 2.0, 3.0)
    out += rivales(tramo(t, 0.3, 0.6))
    out += once(k, tramo(t, 0.3, 0.6))
    # flechas del movimiento con balón
    if 2.0 < t < 6.5:
        al = ventana(t, 2.0, 6.5)
        for nombre in ("Dalot", "Shaw", "Mbeumo", "Cunha", "Delantero"):
            a, b, _ = UNITED[nombre]
            out += f'<g opacity="{al:.3f}">' + v.flecha(C, [a, b], tramo(t, 2.0, 2.4), m.GIS, "carrera", 5) + '</g>'
    out += leyenda("POCHETTINO · 4-2-3-1", ventana(t, 0.6, 2.4))
    out += leyenda("LATERALES DAN AMPLITUD · TODOS VIENEN POR DENTRO", ventana(t, 2.6, 7.4))
    a9 = tramo(t, 7.6, 0.6)
    out += v.zona(C, 88, 34, 6.5, 6.5, m.NARANJA, a9, pulso=t / 1.4)
    px, py = C.p(88, 34)
    out += m.t(px, py + 26, "?", 74, m.NARANJA, 900, anchor="middle", opacity=a9)
    out += leyenda("Y ARRIBA… NADIE FIJA A LOS CENTRALES", ventana(t, 8.0, 16.2))
    if t > 10:
        for i in (2, 3):
            x, y = RIVAL[i]
            out += v.zona(C, x, y, 3.2, 3.2, m.AZUL, tramo(t, 10, 0.6), pulso=t / 1.4)
        out += leyenda("", 0)
    return out


def con_richarlison(t: float) -> str:
    out = C.dibujar() + v.aviso_ilustracion()
    # Richarlison ocupa el lugar del delantero más adelantado.
    excl = ("Delantero", "Dalot") if 6.0 < t < 12.2 else ("Delantero",)
    out += once(1.0, excluir=excl)
    # Richarlison: entra, luego tres ideas
    r_alpha = tramo(t, 0.2, 0.6)
    if t < 6.0:  # 1 · ataca la espalda
        k = tramo(t, 3.2, 1.6)
        rx, ry = lerp((85, 35), (99, 29.5), k)
        mov = {2: lerp((89, 27), (93, 29), tramo(t, 3.4, 1.6)), 3: lerp((89, 41), (93, 39), tramo(t, 3.4, 1.6))}
        out += rivales(mover=mov)
        out += v.flecha(C, [(85, 35), (92, 34), (99, 29.5)], tramo(t, 2.0, 1.0), m.GIS, "carrera")
        out += v.flecha(C, [(73, 40), (86, 36), (98, 30)], tramo(t, 3.4, 0.9), m.NARANJA, "pase")
        out += balon(*lerp((74, 40.5), (98.5, 30), tramo(t, 3.5, 1.2)))
        out += leyenda("1 · ATACA LA ESPALDA DE LOS CENTRALES", ventana(t, 1.2, 6.0))
    elif t < 12.2:  # 2 · primer palo en los centros
        tt = t - 6.0
        dx, dy = lerp((64, 62), (86, 62), tramo(tt, 0.2, 1.4))
        out += v.ficha(C, dx, dy, "", m.NARANJA)
        rx, ry = lerp((88, 38), (97, 41), tramo(tt, 2.6, 1.2))
        out += rivales()
        out += v.flecha(C, [(86, 62), (93, 52), (98, 42)], tramo(tt, 2.2, 0.9), m.NARANJA, "pase")
        out += v.flecha(C, [(88, 38), (93, 40), (97, 41)], tramo(tt, 1.8, 0.9), m.GIS, "carrera")
        out += balon(*lerp((86.5, 61), (97.5, 41.5), tramo(tt, 2.4, 1.1)))
        out += leyenda("2 · ATACA EL PRIMER PALO EN LOS CENTROS", ventana(tt, 0.4, 6.2))
    else:  # 3 · presiona la salida
        tt = t - 12.2
        rx, ry = lerp((88, 34), (91, 30.5), tramo(tt, 1.8, 1.2))
        out += rivales()
        out += balon(90.5, 27 + 0.4 * math.sin(tt * 3))
        out += v.flecha(C, [(88, 34), (92, 33), (91.5, 30)], tramo(tt, 1.2, 1.0), m.GIS, "carrera")
        out += f'<g opacity="{tramo(tt, 2.8, 0.5):.3f}">' + \
            v.flecha(C, [(89, 28), (89, 34), (89, 39.5)], 1.0, "#FF4D4D", "pase", 5) + '</g>'
        px, py = C.p(89, 34)
        out += m.t(px + 40, py + 10, "✕", 44, "#FF4D4D", 900, opacity=tramo(tt, 3.0, 0.4))
        out += leyenda("3 · PRIMER DEFENSOR: CORTA LA SALIDA", ventana(tt, 0.4, 6.0))
    out += v.ficha(C, rx, ry, "9", m.NARANJA, "RICHARLISON", r_alpha, halo=0.5 + 0.5 * math.sin(t * 2))
    return out


def riesgo(t: float) -> str:
    out = v.marca_esquina()
    out += m.t(160, 340, "EL RIESGO", 110, "#FF4D4D", 900, spacing=3, opacity=tramo(t, 0, 0.5))
    puntos = [
        "Casi cuatro meses sin jugar con el primer equipo.",
        "Su contrato con Spurs termina en el verano de 2027.",
        "Cuando vuelva Sesko, ¿le alcanza para ser algo más que suplente?",
    ]
    for i, p in enumerate(puntos):
        a = tramo(t, 0.8 + i * 1.6, 0.5)
        y = 500 + i * 130
        out += f'<circle cx="185" cy="{y - 14}" r="12" fill="{m.NARANJA}" opacity="{a:.3f}"/>'
        out += m.t(230, y, p, 46, m.GIS, 600, m.TEXTO, opacity=a)
    return out


def veredicto(t: float) -> str:
    out = v.marca_esquina() + v.titulo_escena("EL VEREDICTO", tramo(t, 0, 0.4))
    x0, x1, y = 360, 1560, 520
    out += f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#FF4D4D"/>' \
           f'<stop offset="0.5" stop-color="#FFB020"/><stop offset="1" stop-color="#2ECC71"/></linearGradient></defs>'
    out += f'<rect x="{x0}" y="{y - 14}" width="{x1 - x0}" height="28" rx="14" fill="url(#g)" opacity="{tramo(t, 0.2, 0.5):.3f}"/>'
    out += m.t(x0, y + 80, "NO ENCAJA", 34, m.GIS, 900, opacity=tramo(t, 0.3, 0.5))
    out += m.t(x1, y + 80, "ENCAJA", 34, m.GIS, 900, anchor="end", opacity=tramo(t, 0.3, 0.5))
    k = salida((t - 1.0) / 1.8)
    nx = x0 + (x1 - x0) * lerp(0.5, 0.68, max(k, 0) + 0.04 * math.sin(max(t - 1, 0) * 9) * (1 - max(k, 0)))
    out += f'<g opacity="{tramo(t, 0.6, 0.4):.3f}"><path d="M{nx:.1f} {y - 26} l-22 -40 h44 z" fill="{m.GIS}"/>' \
           f'<circle cx="{nx:.1f}" cy="{y}" r="22" fill="{m.GIS}" stroke="{m.NOCHE}" stroke-width="6"/></g>'
    out += m.t(W / 2, 340, "ENCAJA… CON MATICES", 88, m.NARANJA, 900, anchor="middle", spacing=2,
               opacity=tramo(t, 2.6, 0.5))
    out += m.t(W / 2, 760, "Como solución mientras vuelve Sesko, sí.", 40, m.GIS, 600, m.TEXTO,
               anchor="middle", opacity=tramo(t, 3.4, 0.5))
    out += m.t(W / 2, 820, "Como apuesta para el proyecto, no.", 40, m.GIS, 600, m.TEXTO,
               anchor="middle", opacity=tramo(t, 4.2, 0.5))
    out += m.t(W / 2, 900, "Opinión de Once Ideal con base en lo reportado al 11 de diciembre de 2026.", 24,
               m.GRIS, 500, m.TEXTO, anchor="middle", opacity=tramo(t, 4.8, 0.5))
    return out


def cierre(t: float) -> str:
    out = m.t(W / 2, 360, "¿TÚ QUÉ DICES?", 110, m.GIS, 900, anchor="middle", spacing=3, opacity=tramo(t, 0, 0.5))
    out += m.t(W / 2, 450, "¿Encaja o no encaja? Te leo en los comentarios.", 40, m.GIS, 500, m.TEXTO,
               anchor="middle", opacity=tramo(t, 0.5, 0.5))
    a = tramo(t, 1.0, 0.6)
    out += f'<g opacity="{a:.3f}">' + m.logotipo(W / 2 - 330, 560, 190) + '</g>'
    out += m.t(W / 2, 880, "YouTube y TikTok @onceidealfc  ·  Instagram @onceideal.fc", 32, m.GRIS, 600,
               m.TEXTO, anchor="middle", opacity=tramo(t, 1.6, 0.6))
    return out


ESCENAS = [
    v.Escena("intro", 4.0, intro),
    v.Escena("titular", 6.5, titular),
    v.Escena("contexto", 9.5, contexto),
    v.Escena("sin_nueve", 16.5, sin_nueve),
    # Las tres ideas de Richarlison van en escenas separadas para que cada una
    # espere a su frase; si la voz tarda más, la imagen se queda en el final del tramo.
    v.Escena("espalda", 6.0, lambda t: con_richarlison(min(t, 5.95))),
    v.Escena("primer_palo", 6.2, lambda t: con_richarlison(6.0 + min(t, 6.15))),
    v.Escena("presion", 6.3, lambda t: con_richarlison(12.2 + min(t, 6.3))),
    v.Escena("riesgo", 7.5, riesgo),
    v.Escena("veredicto", 8.0, veredicto),
    v.Escena("cierre", 5.0, cierre),
]


# Una frase por escena, escrita como se dice (la voz sintética lee números tal cual).
NARRACION = {
    "intro": "¿Encaja o no encaja? Un delantero que no juega desde agosto… al Manchester United.",
    "titular": "Según talkSPORT, el United tiene a Richarlison en su lista. Ojo: varios medios lo repiten, "
               "pero todavía no hay nada oficial.",
    "contexto": "Fíjate en el contexto. Sesko está lesionado hasta enero o febrero. Richarlison no juega con "
                "Tottenham desde agosto. Y Pochettino quiere un nueve para enero.",
    "sin_nueve": "El United de Pochettino juega cuatro, dos, tres, uno. Los laterales dan amplitud y los de "
                 "arriba se meten por dentro. Pero sin Sesko, el más adelantado baja a recibir, y arriba nadie "
                 "fija a los centrales.",
    "espalda": "Ahí es donde Richarlison te da tres cosas. Uno: ataca la espalda de los centrales.",
    "primer_palo": "Dos: va al primer palo cuando le mandan el centro.",
    "presion": "Y tres: cuando el rival sale jugando, es el primero en ir a presionar.",
    "riesgo": "Ahora, el riesgo. Lleva casi cuatro meses sin jugar con el primer equipo, y su contrato se "
              "termina en el verano.",
    "veredicto": "Para mí, encaja con matices. Como solución mientras vuelve Sesko, sí. Como apuesta para "
                 "el proyecto, no.",
    "cierre": "¿Tú lo firmas o no? Esto es Once Ideal. Nos vemos en el siguiente detalle.",
}


# ------------------------------------------------------------- miniatura
def miniatura() -> str:
    MW, MH = 1280, 720
    c = v.Cancha(x0=-310, y0=70, esc=9.0)  # medio campo de ataque a la izquierda
    cuerpo = [c.dibujar(0.9)]
    for (x, y) in RIVAL[1:5]:
        cuerpo.append(v.ficha(c, x, y, "", m.AZUL, escala=0.75))
    cuerpo.append(v.zona(c, 87, 34, 7, 7, m.NARANJA, 1.0))
    cuerpo.append(v.ficha(c, 87, 34, "9", m.NARANJA, escala=1.25))
    cuerpo.append(v.flecha(c, [(76, 46), (86, 42), (96, 36)], 1.0, m.GIS, "carrera", 6))
    cuerpo.append(f'<rect x="560" y="0" width="720" height="720" fill="{m.NOCHE}"/>')
    cuerpo.append(f'<path d="M560 0 L620 0 L560 720 Z" fill="{m.NOCHE}"/>')
    # Tamaño de letra calculado para que nada se salga del panel (600..1240 px).
    fs = 84
    while m.ancho_texto("¿RICHARLISON", fs, 900, spacing=1) > 630:
        fs -= 2
    cuerpo.append(m.t(600, 200, "¿RICHARLISON", fs, m.GIS, 900, spacing=1))
    cuerpo.append(m.t(600, 200 + fs * 1.1, "AL UNITED?", fs, m.GIS, 900, spacing=1))
    fs2 = 60
    caja = m.ancho_texto("¿ENCAJA O NO?", fs2, 900, spacing=1) + 60
    y2 = 200 + fs * 1.1 + 50
    cuerpo.append(f'<rect x="600" y="{y2:.0f}" width="{caja:.0f}" height="96" rx="18" fill="{m.NARANJA}"/>')
    cuerpo.append(m.t(600 + caja / 2, y2 + 70, "¿ENCAJA O NO?", fs2, m.NOCHE, 900, anchor="middle", spacing=1))
    cuerpo.append(m.chip_estado(600, y2 + 140, "reportado", "", 30))
    cuerpo.append(m.isotipo(1150, 600, 90))
    return m.svg(MW, MH, "".join(cuerpo))


def con_voz(salida_dir: Path, simular: bool, grabada: bool = False, motor: str = "chatterbox") -> Path:
    import voz
    clips_dir = salida_dir / "voz"
    textos = [NARRACION[e.nombre] for e in ESCENAS]
    clips = [clips_dir / f"{i:02d}_{e.nombre}.wav" for i, e in enumerate(ESCENAS)]
    if grabada:  # Zek grabó cada frase: salida/voz/00_intro.wav, 01_titular.wav, ...
        faltan = [c.name for c in clips if not c.exists()]
        if faltan:
            raise SystemExit("Faltan grabaciones en salida/voz/: " + ", ".join(faltan))
        dur_voz = [voz.duracion(c) for c in clips]
    else:
        dur_voz = [voz.sintetizar(t, c, simular, motor) for t, c in zip(textos, clips)]
    dur = voz.duraciones_finales([e.duracion for e in ESCENAS], dur_voz)
    escenas = [v.Escena(e.nombre, d, e.dibujar) for e, d in zip(ESCENAS, dur)]
    for e, dv, d in zip(ESCENAS, dur_voz, dur):
        print(f"  {e.nombre:<16} voz {dv:5.1f} s · escena {e.duracion:5.1f} -> {d:5.1f} s")
    mudo = v.render(escenas, salida_dir / "_video_mudo.mp4")
    pista = voz.armar_pista(clips, dur, salida_dir / "voz_completa.wav")
    final = voz.unir(mudo, pista, salida_dir / "richarlison_con_voz.mp4")
    voz.subtitulos(textos, dur_voz, dur, salida_dir / "subtitulos.srt")
    (salida_dir / "narracion.txt").write_text("\n\n".join(textos) + "\n", encoding="utf-8")
    mudo.unlink(missing_ok=True)
    return final


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--revisar", action="store_true", help="Solo cuadros de muestra")
    ap.add_argument("--voz", action="store_true", help="Narración con voz sintética (ver --motor)")
    ap.add_argument("--motor", choices=["chatterbox", "heygen", "elevenlabs", "azure", "piper"], default="chatterbox",
                    help="Motor de voz: chatterbox (natural, por defecto) o piper (ligero)")
    ap.add_argument("--simular-voz", action="store_true", help="Silencios con duración estimada")
    ap.add_argument("--voz-grabada", action="store_true",
                    help="Usa tus grabaciones en salida/voz/NN_escena.wav (ver narracion.txt)")
    args = ap.parse_args()
    salida_dir = AQUI / "salida"
    salida_dir.mkdir(exist_ok=True)
    m.a_png(miniatura(), salida_dir / "miniatura.png")
    if args.revisar:
        acum, muestras = 0.0, []
        for e in ESCENAS:
            muestras += [acum + e.duracion * f for f in (0.45, 0.9)]
            acum += e.duracion
        v.render(ESCENAS, salida_dir / "x.mp4", solo_cuadros=muestras, carpeta_cuadros=salida_dir / "revision")
        print("Cuadros en", salida_dir / "revision")
        return 0
    if args.voz or args.simular_voz or args.voz_grabada:
        final = con_voz(salida_dir, simular=args.simular_voz, grabada=args.voz_grabada, motor=args.motor)
        print("Video con voz:", final)
        return 0
    v.render(ESCENAS, salida_dir / "animatic_richarlison.mp4")
    print("Video:", salida_dir / "animatic_richarlison.mp4")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
