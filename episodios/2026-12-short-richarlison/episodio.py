#!/usr/bin/env python3
"""Short vertical · ¿Encaja o no encaja? Richarlison al Manchester United.

Versión 9:16 (1080x1920) para TikTok, Reels y Shorts, con lo aprendido de los
referentes (ESTUDIO_REFERENTES.md): gancho en el primer segundo, lista numerada,
subtítulos grandes en pantalla, frases cortas de plática y firma propia.

    python episodios/2026-12-short-richarlison/episodio.py --voz            # Chatterbox
    python episodios/2026-12-short-richarlison/episodio.py --simular-voz    # prueba
    python episodios/2026-12-short-richarlison/episodio.py --revisar        # cuadros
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

W, H = 1080, 1920
# Medio campo de ataque, en grande: x de 52 a 105 m ocupa casi todo el ancho.
C = v.Cancha(x0=90 - 52 * 17, y0=560, esc=17)
VENTANA = (60, 530, 960, 1110)  # x, y, ancho, alto visibles de la cancha
NAR = m.NARANJA

# Más energía que el video largo: es un Short.
AJUSTES_VOZ = {"exaggeration": 0.6, "cfg_weight": 0.3, "temperature": 0.75}

ARRIBA = {  # posiciones ilustrativas del United con balón (m)
    "Cunha": (74, 22), "Fernandes": (73, 40), "Mbeumo": (74, 46),
    "Shaw": (64, 6), "Dalot": (64, 62), "Tielemans": (60, 40), "Santos": (60, 28),
}
RIVAL = [(102, 34), (90, 14), (89, 27), (89, 41), (90, 54), (82, 27), (82, 41)]


# ------------------------------------------------------------ piezas
def cancha(alpha: float = 1.0) -> str:
    x, y, w, h = VENTANA
    return (f'<defs><clipPath id="vc"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="34"/></clipPath></defs>'
            f'<g clip-path="url(#vc)">{C.dibujar(alpha)}</g>'
            + m.t(W - 70, y + h + 36, "Ilustración táctica · posiciones no exactas", 24, m.GIS, 600,
                  m.TEXTO, anchor="end", opacity=0.7 * alpha))


def ficha(x, y, etiqueta="", color=NAR, nombre="", alpha=1.0, halo=0.0) -> str:
    return v.ficha(C, x, y, etiqueta, color, nombre, alpha, escala=1.35, halo=halo)


def equipo(alpha=1.0, excluir=(), mover=None) -> str:
    out = []
    for nombre, (x, y) in ARRIBA.items():
        if nombre in excluir:
            continue
        if mover and nombre in mover:
            x, y = mover[nombre]
        out.append(ficha(x, y, alpha=alpha))
    return "".join(out)


def rivales(alpha=1.0, mover=None) -> str:
    out = []
    for i, (x, y) in enumerate(RIVAL):
        if mover and i in mover:
            x, y = mover[i]
        out.append(v.ficha(C, x, y, "", m.AZUL, "", alpha, escala=1.15))
    return "".join(out)


def balon(x, y, alpha=1.0) -> str:
    px, py = C.p(x, y)
    return f'<circle cx="{px:.1f}" cy="{py:.1f}" r="15" fill="{m.GIS}" stroke="{m.NOCHE}" stroke-width="4" opacity="{alpha:.3f}"/>'


def cabecera(texto: str, alpha: float = 1.0, sub: str = "") -> str:
    out = m.isotipo(W / 2 - 40, 150, 80)
    fs = 78
    while m.ancho_texto(texto, fs, 900, spacing=1) > W - 120:
        fs -= 2
    out += m.t(W / 2, 360, texto, fs, m.GIS, 900, anchor="middle", spacing=1, opacity=alpha)
    if sub:
        out += m.t(W / 2, 430, sub, 36, NAR, 800, anchor="middle", opacity=alpha)
    return out


def centrado(lineas: list[tuple[str, float, str]], y0: float, alpha=1.0, gap=1.12) -> str:
    out, y = "", y0
    for texto, fs, color in lineas:
        while m.ancho_texto(texto, fs, 900, spacing=1) > W - 110:
            fs -= 2
        out += m.t(W / 2, y, texto, fs, color, 900, anchor="middle", spacing=1, opacity=alpha)
        y += fs * gap
    return out


# ------------------------------------------------------------ escenas
def gancho(t):
    a = salida(t / 0.4)
    out = m.isotipo(W / 2 - 60, 260, 120)
    out += centrado([("¿RICHARLISON", 118, m.GIS), ("AL UNITED?", 118, m.GIS)], 640, a)
    out += f'<g opacity="{tramo(t, 0.5, 0.4):.3f}"><rect x="140" y="860" width="800" height="130" rx="24" fill="{NAR}"/>' \
           + m.t(W / 2, 950, "SUENA A LOCURA…", 64, m.NOCHE, 900, anchor="middle") + '</g>'
    out += m.t(W / 2, 1110, "…pero aquí está el detalle", 50, NAR, 800, anchor="middle", opacity=tramo(t, 1.6, 0.4))
    return out


def estado(t):
    out = cabecera("¿ES OFICIAL?", tramo(t, 0, 0.3))
    a = tramo(t, 0.3, 0.4)
    ancho = m.ancho_texto("REPORTADO", 64, 900, spacing=3.8) + 64 * 1.75 * 0.85 + 64 * 0.8
    out += f'<g opacity="{a:.3f}">' + m.chip_estado(W / 2 - ancho / 2, 620, "reportado", "", 64) + '</g>'
    out += centrado([("NO. TODAVÍA NO.", 72, m.GIS)], 900, tramo(t, 0.9, 0.4))
    out += m.t(W / 2, 1010, "Lo reportó talkSPORT (nov. 2026).", 42, m.GIS, 600, m.TEXTO, anchor="middle",
               opacity=tramo(t, 1.5, 0.4))
    out += m.t(W / 2, 1070, "Varios lo repiten; nadie lo ha confirmado.", 42, m.GRIS, 600, m.TEXTO,
               anchor="middle", opacity=tramo(t, 2.1, 0.4))
    return out


def problema(t):
    out = cabecera("EL PROBLEMA", tramo(t, 0, 0.3), "Sin Sesko, el área se queda vacía")
    out += cancha(tramo(t, 0, 0.4)) + rivales(tramo(t, 0.2, 0.4))
    k = tramo(t, 0.8, 1.6)
    # el más adelantado baja a recibir
    dx, dy = lerp((86, 32), (77, 31), k)
    out += equipo(tramo(t, 0.2, 0.4)) + ficha(dx, dy, alpha=tramo(t, 0.2, 0.4))
    out += v.flecha(C, [(86, 32), (81, 31.5), (78, 31)], tramo(t, 0.8, 1.2), m.GIS, "carrera", 7)
    a9 = tramo(t, 2.4, 0.5)
    out += v.zona(C, 89, 34, 6, 6, NAR, a9, pulso=t / 1.3)
    px, py = C.p(89, 34)
    out += m.t(px, py + 34, "?", 100, NAR, 900, anchor="middle", opacity=a9)
    return out


def _richarlison(x, y, t, alpha=1.0):
    return ficha(x, y, "9", NAR, "RICHARLISON", alpha, halo=0.5 + 0.5 * math.sin(t * 2))


def razon1(t):
    out = cabecera("1 · ATACA LA ESPALDA", 1.0, "de los centrales")
    mov = {2: lerp((89, 27), (93, 29), tramo(t, 1.4, 1.2)), 3: lerp((89, 41), (93, 39), tramo(t, 1.4, 1.2))}
    out += cancha() + rivales(mover=mov) + equipo()
    out += v.flecha(C, [(85, 35), (92, 34), (99, 29.5)], tramo(t, 0.6, 0.9), m.GIS, "carrera", 7)
    out += v.flecha(C, [(73, 40), (86, 36), (98, 30)], tramo(t, 1.4, 0.8), NAR, "pase", 7)
    out += balon(*lerp((74, 40.5), (98.5, 30), tramo(t, 1.5, 1.1)))
    out += _richarlison(*lerp((85, 35), (99, 29.5), tramo(t, 1.3, 1.4)), t, tramo(t, 0, 0.3))
    return out


def razon2(t):
    out = cabecera("2 · PRIMER PALO", 1.0, "en cada centro")
    dx, dy = lerp((64, 62), (86, 62), tramo(t, 0.2, 1.2))
    out += cancha() + rivales() + equipo(excluir=("Dalot",)) + ficha(dx, dy)
    out += v.flecha(C, [(86, 62), (93, 52), (98, 42)], tramo(t, 1.6, 0.8), NAR, "pase", 7)
    out += v.flecha(C, [(88, 38), (93, 40), (97, 41)], tramo(t, 1.3, 0.8), m.GIS, "carrera", 7)
    out += balon(*lerp((86.5, 61), (97.5, 41.5), tramo(t, 1.8, 1.0)))
    out += _richarlison(*lerp((88, 38), (97, 41), tramo(t, 2.0, 1.0)), t)
    return out


def razon3(t):
    out = cabecera("3 · PRESIONA PRIMERO", 1.0, "cuando el rival sale jugando")
    out += cancha() + rivales() + equipo()
    out += balon(90.5, 27 + 0.4 * math.sin(t * 3))
    out += v.flecha(C, [(88, 34), (92, 33), (91.5, 30)], tramo(t, 0.8, 0.9), m.GIS, "carrera", 7)
    a = tramo(t, 2.0, 0.4)
    out += f'<g opacity="{a:.3f}">' + v.flecha(C, [(89, 28), (89, 34), (89, 39.5)], 1.0, "#FF4D4D", "pase", 6) + '</g>'
    px, py = C.p(89, 34)
    out += m.t(px + 50, py + 16, "✕", 70, "#FF4D4D", 900, opacity=tramo(t, 2.2, 0.3))
    out += _richarlison(*lerp((88, 34), (91, 30.5), tramo(t, 1.2, 1.0)), t)
    return out


def riesgo(t):
    out = cabecera("PERO OJO", tramo(t, 0, 0.3))
    a = salida((t - 0.3) / 0.5)
    out += m.t(W / 2, 980, "4", 420, "#FF4D4D", 900, anchor="middle", opacity=max(a, 0))
    out += centrado([("MESES SIN JUGAR", 84, m.GIS)], 1120, tramo(t, 0.7, 0.4))
    out += m.t(W / 2, 1230, "con el primer equipo de Spurs", 42, m.GRIS, 600, m.TEXTO, anchor="middle",
               opacity=tramo(t, 1.1, 0.4))
    return out


def veredicto(t):
    out = cabecera("EL VEREDICTO", tramo(t, 0, 0.3))
    x0, x1, y = 140, 940, 820
    out += f'<defs><linearGradient id="gv" x1="0" x2="1"><stop offset="0" stop-color="#FF4D4D"/>' \
           f'<stop offset="0.5" stop-color="#FFB020"/><stop offset="1" stop-color="#2ECC71"/></linearGradient></defs>'
    out += f'<rect x="{x0}" y="{y - 18}" width="{x1 - x0}" height="36" rx="18" fill="url(#gv)"/>'
    k = salida((t - 0.4) / 1.2)
    nx = x0 + (x1 - x0) * lerp(0.5, 0.68, max(k, 0))
    out += f'<path d="M{nx:.1f} {y - 32} l-26 -46 h52 z" fill="{m.GIS}"/><circle cx="{nx:.1f}" cy="{y}" r="26" fill="{m.GIS}" stroke="{m.NOCHE}" stroke-width="7"/>'
    out += m.t(x0, y + 90, "NO ENCAJA", 40, m.GIS, 900)
    out += m.t(x1, y + 90, "ENCAJA", 40, m.GIS, 900, anchor="end")
    out += centrado([("ENCAJA…", 120, NAR), ("COMO PARCHE", 92, m.GIS)], 1120, tramo(t, 1.4, 0.4))
    out += m.t(W / 2, 1380, "mientras vuelve Sesko", 46, m.GRIS, 700, m.TEXTO, anchor="middle", opacity=tramo(t, 2.0, 0.4))
    out += m.t(W / 2, 1450, "Opinión de Once Ideal · 11 dic 2026", 30, m.GRIS, 500, m.TEXTO, anchor="middle",
               opacity=tramo(t, 2.4, 0.4))
    return out


def cierre(t):
    out = centrado([("¿TÚ LO FIRMAS", 104, m.GIS), ("O NO?", 104, m.GIS)], 560, tramo(t, 0, 0.3))
    out += m.t(W / 2, 800, "Te leo en los comentarios", 48, NAR, 800, anchor="middle", opacity=tramo(t, 0.5, 0.4))
    a = tramo(t, 1.0, 0.5)
    out += f'<g opacity="{a:.3f}">' + m.logotipo(W / 2 - 300, 940, 170) + '</g>'
    out += m.t(W / 2, 1240, "@onceidealfc", 52, m.GIS, 800, anchor="middle", opacity=tramo(t, 1.4, 0.4))
    return out


ESCENAS = [
    v.Escena("gancho", 3.5, gancho),
    v.Escena("estado", 5.0, estado),
    v.Escena("problema", 7.5, problema),
    v.Escena("razon1", 4.5, razon1),
    v.Escena("razon2", 4.5, razon2),
    v.Escena("razon3", 4.5, razon3),
    v.Escena("riesgo", 5.0, riesgo),
    v.Escena("veredicto", 6.0, veredicto),
    v.Escena("cierre", 5.0, cierre),
]

# Frases como se dicen: cortas, de plática, con la firma de Once Ideal.
NARRACION = {
    # v2 (MANUAL_GUIONES.md): gancho que suma un dato, fuente primero, "por lo tanto" / "pero".
    "gancho": "Un delantero que no juega desde agosto… ¿al Manchester United? Suena a locura. "
              "Pero aquí está el detalle.",
    "estado": "Según talkSPORT, el United lo tiene en su lista. Pero el Daily Mail dice que no. Ojo: nada es oficial.",
    "problema": "¿Por qué lo querrían? Mira: sin Sesko, el que juega más adelante baja a recibir. "
                "Por lo tanto, el área se queda vacía… y nadie se pelea con los centrales.",
    "razon1": "Y Richarlison hace justo lo contrario. Uno: ataca la espalda de los centrales.",
    "razon2": "Dos: llega al primer palo en cada centro.",
    "razon3": "Y tres: cuando el rival sale jugando, es el primero en presionar.",
    "riesgo": "Pero ojo: lleva casi cuatro meses sin jugar. Y eso pesa.",
    "veredicto": "Por eso, para mí, encaja… pero solo como parche, mientras vuelve Sesko.",
    "cierre": "¿Tú lo firmas o no? Esto es Once Ideal. Nos vemos en el siguiente detalle.",
}
CLAVE = {"richarlison", "united", "sesko", "agosto", "locura", "lista", "oficial", "talksport", "vacía", "uno", "dos", "tres",
         "espalda", "primer", "palo", "presionar", "cuatro", "meses", "encaja", "parche", "firmas",
         "detalle", "once", "ideal"}


def capa_subtitulos(bloques):
    """Subtítulos grandes al estilo Reels: 3-4 palabras, la clave en naranja."""
    def capa(seg: float) -> str:
        for ini, fin, texto in bloques:
            if ini <= seg < fin:
                k = salida((seg - ini) / 0.12)
                palabras = texto.split(" ")
                fs = 66
                total = sum(m.ancho_texto(p + " ", fs, 900) for p in palabras)
                while total > W - 100:
                    fs -= 2
                    total = sum(m.ancho_texto(p + " ", fs, 900) for p in palabras)
                x = W / 2 - total / 2
                y = 1840 - 12 * (1 - k)
                partes = []
                for p in palabras:
                    limpio = p.strip("¿?¡!.,…:;").lower()
                    color = NAR if limpio in CLAVE or any(w in CLAVE for w in limpio.split("\u00a0")) else m.GIS
                    partes.append(
                        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{m.TITULO}" font-weight="900" font-size="{fs}" '
                        f'fill="{color}" stroke="{m.NOCHE}" stroke-width="10" paint-order="stroke" '
                        f'opacity="{k:.3f}">{m.escape(p)}</text>')
                    x += m.ancho_texto(p + " ", fs, 900)
                return "".join(partes)
        return ""
    return capa


def miniatura() -> str:
    cuerpo = [cancha(0.9), rivales(0.9), ficha(89, 34, "9", NAR, "", 1.0, 1.0),
              v.zona(C, 89, 34, 6, 6, NAR, 1.0)]
    cuerpo.append(f'<rect width="{W}" height="520" fill="{m.NOCHE}"/>')
    cuerpo.append(centrado([("¿RICHARLISON", 112, m.GIS), ("AL UNITED?", 112, m.GIS)], 250))
    cuerpo.append(m.chip_estado(W / 2 - 190, 1700, "reportado", "", 40))
    cuerpo.append(f'<rect x="130" y="1460" width="820" height="150" rx="28" fill="{NAR}"/>')
    cuerpo.append(m.t(W / 2, 1565, "¿ENCAJA O NO?", 86, m.NOCHE, 900, anchor="middle"))
    return m.svg(W, H, "".join(cuerpo))


def con_voz(salida_dir: Path, simular: bool, motor: str) -> Path:
    import voz
    clips_dir = salida_dir / "voz"
    textos = [NARRACION[e.nombre] for e in ESCENAS]
    clips = [clips_dir / f"{i:02d}_{e.nombre}.wav" for i, e in enumerate(ESCENAS)]
    dur_voz = [voz.sintetizar(t, c, simular, motor, AJUSTES_VOZ) for t, c in zip(textos, clips)]
    dur = voz.duraciones_finales([e.duracion for e in ESCENAS], dur_voz)
    escenas = [v.Escena(e.nombre, d, e.dibujar) for e, d in zip(ESCENAS, dur)]
    for e, dv, d in zip(ESCENAS, dur_voz, dur):
        print(f"  {e.nombre:<10} voz {dv:5.1f} s · escena {e.duracion:5.1f} -> {d:5.1f} s")
    capa = capa_subtitulos(voz.bloques(textos, dur_voz, dur, palabras_por_bloque=4))
    mudo = v.render(escenas, salida_dir / "_mudo.mp4", ancho=W, alto=H, capa=capa)
    pista = voz.armar_pista(clips, dur, salida_dir / "voz_completa.wav")
    final = voz.unir(mudo, pista, salida_dir / "richarlison_short_con_voz.mp4")
    voz.subtitulos(textos, dur_voz, dur, salida_dir / "subtitulos.srt")
    (salida_dir / "narracion.txt").write_text("\n\n".join(textos) + "\n", encoding="utf-8")
    mudo.unlink(missing_ok=True)
    return final


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--revisar", action="store_true")
    ap.add_argument("--voz", action="store_true")
    ap.add_argument("--simular-voz", action="store_true")
    ap.add_argument("--muestra", action="store_true",
                    help="Solo audio: toda la narración en una llamada (para comparar voces gratis)")
    ap.add_argument("--motor", choices=["chatterbox", "heygen", "elevenlabs", "azure", "piper"], default="chatterbox")
    args = ap.parse_args()
    out = AQUI / "salida"
    out.mkdir(exist_ok=True)
    m.a_png(miniatura(), out / "miniatura.png")
    if args.muestra:
        import voz
        destino = voz.muestra([NARRACION[e.nombre] for e in ESCENAS], out / f"muestra_{args.motor}.wav", args.motor)
        print("Muestra:", destino, f"({voz.duracion(destino):.1f} s)")
        return 0
    if args.revisar:
        import voz
        textos = [NARRACION[e.nombre] for e in ESCENAS]
        est = [len(x) / voz.CPS_ESTIMADO for x in textos]
        dur = voz.duraciones_finales([e.duracion for e in ESCENAS], est)
        escenas = [v.Escena(e.nombre, d, e.dibujar) for e, d in zip(ESCENAS, dur)]
        capa = capa_subtitulos(voz.bloques(textos, est, dur, 4))
        acum, muestras = 0.0, []
        for d in dur:
            muestras.append(acum + d * 0.8)
            acum += d
        v.render(escenas, out / "x.mp4", solo_cuadros=muestras, carpeta_cuadros=out / "revision",
                 ancho=W, alto=H, capa=capa)
        print("Cuadros en", out / "revision", "· duración estimada", round(acum, 1), "s")
        return 0
    if args.voz or args.simular_voz:
        print("Video con voz:", con_voz(out, args.simular_voz, args.motor))
        return 0
    print("Usa --voz, --simular-voz o --revisar")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
