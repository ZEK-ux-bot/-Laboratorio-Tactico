#!/usr/bin/env python3
"""Short vertical · Noticiero: Barcelona 2-1 Manchester City (Champions, 8 dic 2026).

Ángulo: el Barça de Flick ya no solo ataca; Rodri le pone pausa y el lateral
izquierdo cuida antes de atacar. Hechos de Opta Analyst y Reuters; el veredicto
es opinión marcada. Escrito con MANUAL_GUIONES.md y revisado con src/revisor.py.

    python episodios/2026-12-short-barca-city/episodio.py --revisar        # cuadros
    python episodios/2026-12-short-barca-city/episodio.py --simular-voz    # prueba
    python episodios/2026-12-short-barca-city/episodio.py --voz --motor heygen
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
# Zona media: x de 28 a 81 m ocupa casi todo el ancho. El Barça ataca hacia la derecha.
C = v.Cancha(x0=90 - 28 * 17, y0=560, esc=17)
VENTANA = (60, 530, 960, 1110)
NAR = m.NARANJA
ROJO = "#FF4D4D"

AJUSTES_VOZ = {"exaggeration": 0.6, "cfg_weight": 0.3, "temperature": 0.75}

# Posiciones ilustrativas (m). No son las del partido: es una pizarra.
BARCA = {
    "ld": (52, 60), "dfc1": (40, 42), "dfc2": (40, 26), "li": (44, 10),
    "mc": (50, 34), "int1": (62, 44), "int2": (62, 22),
    "ext1": (74, 58), "ext2": (74, 10), "dc": (79, 34),
}
CITY = [(70, 34), (66, 46), (66, 22), (58, 34), (56, 50), (56, 18), (77, 44), (77, 24)]


# ------------------------------------------------------------ piezas
def cancha(alpha: float = 1.0) -> str:
    x, y, w, h = VENTANA
    return (f'<defs><clipPath id="vc"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="34"/></clipPath></defs>'
            f'<g clip-path="url(#vc)">{C.dibujar(alpha)}</g>'
            + m.t(W - 70, y + h + 36, "Ilustración táctica · posiciones no exactas", 24, m.GIS, 600,
                  m.TEXTO, anchor="end", opacity=0.7 * alpha))


def ficha(x, y, etiqueta="", color=NAR, nombre="", alpha=1.0, halo=0.0) -> str:
    return v.ficha(C, x, y, etiqueta, color, nombre, alpha, escala=1.35, halo=halo)


def barca(alpha=1.0, excluir=(), mover=None) -> str:
    out = []
    for k, (x, y) in BARCA.items():
        if k in excluir:
            continue
        if mover and k in mover:
            x, y = mover[k]
        out.append(ficha(x, y, alpha=alpha))
    return "".join(out)


def city(alpha=1.0, mover=None) -> str:
    out = []
    for i, (x, y) in enumerate(CITY):
        if mover and i in mover:
            x, y = mover[i]
        out.append(v.ficha(C, x, y, "", m.AZUL, "", alpha, escala=1.15))
    return "".join(out)


def balon(x, y, alpha=1.0) -> str:
    px, py = C.p(x, y)
    return (f'<circle cx="{px:.1f}" cy="{py:.1f}" r="15" fill="{m.GIS}" stroke="{m.NOCHE}" '
            f'stroke-width="4" opacity="{alpha:.3f}"/>')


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


def rotulo(texto: str, fs: float, alpha: float) -> str:
    """Rótulo grande sobre la pizarra, con fondo para que no se encime con las fichas."""
    ancho = m.ancho_texto(texto, fs, 900, spacing=2) + 80
    return (f'<g opacity="{alpha:.3f}"><rect x="{W / 2 - ancho / 2:.1f}" y="{1560 - fs * 0.95:.1f}" '
            f'width="{ancho:.1f}" height="{fs * 1.3:.1f}" rx="24" fill="{m.NOCHE}" opacity="0.92"/>'
            + m.t(W / 2, 1560, texto, fs, NAR, 900, anchor="middle", spacing=2) + "</g>")


def marcador(y: float, alpha: float = 1.0) -> str:
    out = f'<g opacity="{alpha:.3f}"><rect x="120" y="{y - 110}" width="840" height="170" rx="30" fill="{m.CESPED}"/>'
    out += m.t(300, y, "BARÇA", 64, m.GIS, 900, anchor="middle")
    out += m.t(W / 2, y + 8, "2–1", 110, NAR, 900, anchor="middle")
    out += m.t(780, y, "CITY", 64, m.GIS, 900, anchor="middle")
    return out + "</g>"


# ------------------------------------------------------------ escenas
def gancho(t):
    out = m.isotipo(W / 2 - 60, 230, 120)
    out += marcador(640, salida(t / 0.4))
    out += centrado([("EL CLAVE", 104, m.GIS), ("NO METIÓ GOL", 104, m.GIS)], 900, tramo(t, 0.6, 0.4))
    out += f'<g opacity="{tramo(t, 1.4, 0.4):.3f}"><rect x="240" y="1160" width="600" height="130" rx="24" fill="{NAR}"/>' \
           + m.t(W / 2, 1250, "FUE RODRI", 76, m.NOCHE, 900, anchor="middle") + '</g>'
    return out


def estado(t):
    out = cabecera("¿ES OFICIAL?", tramo(t, 0, 0.3))
    a = tramo(t, 0.3, 0.4)
    ancho = m.ancho_texto("CONFIRMADO", 64, 900, spacing=3.8) + 64 * 1.75 * 0.85 + 64 * 0.8
    out += f'<g opacity="{a:.3f}">' + m.chip_estado(W / 2 - ancho / 2, 620, "confirmado", "", 64) + '</g>'
    out += marcador(940, tramo(t, 0.8, 0.4))
    out += m.t(W / 2, 1110, "Champions · fase liga · 8 dic 2026", 42, m.GIS, 600, m.TEXTO, anchor="middle",
               opacity=tramo(t, 1.3, 0.4))
    out += m.t(W / 2, 1170, "Fermín 34' · Haaland 73' · Raphinha 78'", 40, m.GRIS, 600, m.TEXTO,
               anchor="middle", opacity=tramo(t, 1.8, 0.4))
    return out


def problema(t):
    out = cabecera("¿POR QUÉ IMPORTA?", tramo(t, 0, 0.3), "Sus dos últimas eliminaciones")
    a = salida((t - 0.4) / 0.5)
    out += m.t(W / 2, 1010, "6", 420, ROJO, 900, anchor="middle", opacity=max(a, 0))
    out += centrado([("MINUTOS GANANDO", 84, m.GIS)], 1140, tramo(t, 0.9, 0.4))
    out += m.t(W / 2, 1250, "entre los dos partidos", 44, m.GRIS, 600, m.TEXTO, anchor="middle",
               opacity=tramo(t, 1.3, 0.4))
    out += m.t(W / 2, 1310, "Semifinal 2025 vs Inter · cuartos 2026 vs Atlético", 34, m.GRIS, 600, m.TEXTO,
               anchor="middle", opacity=tramo(t, 1.7, 0.4))
    out += m.t(W / 2, 1380, "Fuente: Reuters", 30, m.GRIS, 500, m.TEXTO, anchor="middle",
               opacity=tramo(t, 1.9, 0.4))
    return out


def razon1(t):
    out = cabecera("1 · RODRI", 1.0, "le pone pausa al partido")
    out += cancha() + city() + barca(excluir=("mc",))
    # el balón llega rápido, Rodri lo frena y lo gira
    k = tramo(t, 0.4, 0.9)
    out += v.flecha(C, [(40, 26), (45, 30), (50, 34)], tramo(t, 0.3, 0.6), m.GIS, "pase", 7)
    bx, by = lerp((40, 26), (50, 34), k)
    if t > 1.3:
        ang = (t - 1.3) * 1.6
        bx, by = 50 + 1.6 * math.cos(ang), 34 + 1.6 * math.sin(ang)
    out += balon(bx, by)
    pulso = 0.5 + 0.5 * math.sin(t * 2)
    out += v.zona(C, 50, 34, 7, 7, NAR, tramo(t, 1.3, 0.5), pulso=t / 1.3)
    out += ficha(50, 34, "", NAR, "RODRI", 1.0, halo=pulso)
    out += rotulo("PAUSA", 110, tramo(t, 1.8, 0.4))
    return out


def razon2(t):
    out = cabecera("2 · UN CENTRAL DE LATERAL", 1.0, "Gerard Martín: suele ser central")
    k = tramo(t, 0.4, 1.4)
    li = lerp((44, 10), (40, 12), k)
    out += cancha() + city() + barca(mover={"li": li})
    # línea de tres que se forma atrás
    lx = [C.p(40, 12), C.p(40, 26), C.p(40, 42)]
    a = tramo(t, 1.4, 0.4)
    out += (f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in lx)}" fill="none" stroke="{NAR}" '
            f'stroke-width="8" stroke-dasharray="18 12" opacity="{a:.3f}"/>')
    px, py = C.p(*li)
    out += m.t(px, py + 70, "SE QUEDA", 34, NAR, 900, anchor="middle", opacity=a)
    out += v.flecha(C, [(77, 24), (62, 14), (48, 12)], tramo(t, 2.0, 0.8), ROJO, "carrera", 6)
    out += rotulo("CUIDA ANTES DE ATACAR", 60, tramo(t, 2.4, 0.4))
    return out


def _barra(y, valor, maximo, color, etiqueta, k, alpha):
    ancho = 760 * (valor / maximo) * k
    out = f'<g opacity="{alpha:.3f}">'
    out += m.t(160, y - 24, etiqueta, 48, m.GIS, 900)
    out += f'<rect x="160" y="{y}" width="{ancho:.1f}" height="90" rx="18" fill="{color}"/>'
    out += m.t(160 + ancho + 24, y + 70, str(round(valor * k)), 72, color, 900)
    return out + "</g>"


def razon3(t):
    out = cabecera("3 · EL RESULTADO", 1.0, "Tiros en el partido")
    k = salida((t - 0.5) / 1.0)
    k = max(k, 0)
    out += _barra(760, 16, 16, NAR, "BARÇA", k, tramo(t, 0.2, 0.3))
    out += _barra(1020, 8, 16, m.AZUL, "CITY", k, tramo(t, 0.2, 0.3))
    out += m.t(W / 2, 1300, "xG: 1.34 vs 0.82", 48, m.GIS, 700, m.TEXTO, anchor="middle", opacity=tramo(t, 1.6, 0.4))
    out += m.t(W / 2, 1370, "Fuente: Opta Analyst", 30, m.GRIS, 500, m.TEXTO, anchor="middle",
               opacity=tramo(t, 1.9, 0.4))
    return out


def riesgo(t):
    out = cabecera("PERO OJO", tramo(t, 0, 0.3))
    for i, (x, sub) in enumerate([(330, "Enzo Fernández"), (750, "Khusanov, al final")]):
        a = tramo(t, 0.4 + 0.6 * i, 0.4)
        out += f'<g opacity="{a:.3f}"><rect x="{x - 22}" y="640" width="44" height="560" rx="22" fill="{m.GIS}"/>'
        out += f'<circle cx="{x + 46}" cy="{760 + 40 * math.sin(t * 3 + i):.1f}" r="30" fill="{m.GIS}" ' \
               f'stroke="{m.NOCHE}" stroke-width="6"/>'
        out += m.t(x, 1270, "POSTE", 56, ROJO, 900, anchor="middle")
        out += m.t(x, 1330, sub, 34, m.GRIS, 600, m.TEXTO, anchor="middle") + "</g>"
    return out


def veredicto(t):
    out = cabecera("EL VEREDICTO", tramo(t, 0, 0.3))
    out += centrado([("YA NO SOLO", 104, m.GIS), ("ATACA.", 104, m.GIS)], 760, tramo(t, 0.3, 0.4))
    out += centrado([("TAMBIÉN", 120, NAR), ("SABE SUFRIR", 120, NAR)], 1080, tramo(t, 1.3, 0.4))
    out += m.t(W / 2, 1420, "Opinión de Once Ideal · 11 dic 2026", 30, m.GRIS, 500, m.TEXTO, anchor="middle",
               opacity=tramo(t, 2.0, 0.4))
    return out


def cierre(t):
    out = centrado([("¿TE CONVENCE", 104, m.GIS), ("O NO?", 104, m.GIS)], 560, tramo(t, 0, 0.3))
    out += m.t(W / 2, 800, "Te leo en los comentarios", 48, NAR, 800, anchor="middle", opacity=tramo(t, 0.5, 0.4))
    a = tramo(t, 1.0, 0.5)
    out += f'<g opacity="{a:.3f}">' + m.logotipo(W / 2 - 300, 940, 170) + '</g>'
    out += m.t(W / 2, 1240, "@onceidealfc", 52, m.GIS, 800, anchor="middle", opacity=tramo(t, 1.4, 0.4))
    return out


ESCENAS = [
    v.Escena("gancho", 3.5, gancho),
    v.Escena("estado", 4.0, estado),
    v.Escena("problema", 5.5, problema),
    v.Escena("razon1", 5.0, razon1),
    v.Escena("razon2", 5.0, razon2),
    v.Escena("razon3", 4.5, razon3),
    v.Escena("riesgo", 3.5, riesgo),
    v.Escena("veredicto", 4.0, veredicto),
    v.Escena("cierre", 4.5, cierre),
]

NARRACION = {
    "gancho": "El Barça le ganó al City… y el clave no metió gol. Fue Rodri. Aquí está el detalle.",
    "estado": "Barcelona dos, City uno. Ya es oficial: fue el martes, en la Champions.",
    "problema": "¿Por qué importa? Según Reuters, en sus dos últimas eliminaciones, el Barça fue ganando "
                "apenas seis minutos.",
    "razon1": "Por lo tanto, Flick cambió algo. Uno: Rodri. Cuando el partido se acelera, le pone pausa.",
    "razon2": "Dos: Gerard Martín, que suele ser central, jugó de lateral izquierdo. Según Reuters, para dar control.",
    "razon3": "Y tres: según Opta, el City tiró solo ocho veces. El Barça, dieciséis.",
    "riesgo": "Pero ojo: el City pegó dos veces en el poste.",
    "veredicto": "Por eso, para mí, este Barça ya no solo ataca. También sabe sufrir.",
    "cierre": "¿Te convence o no? Esto es Once Ideal. Nos vemos en el siguiente detalle.",
}
CLAVE = {"barça", "city", "rodri", "clave", "gol", "oficial", "champions", "seis", "minutos", "flick", "pausa",
         "uno", "dos", "tres", "gerard", "martín", "central", "cuida", "ocho", "dieciséis", "poste",
         "sufrir", "convence", "detalle", "once", "ideal"}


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
                    color = NAR if limpio in CLAVE or any(w in CLAVE for w in limpio.split(" ")) else m.GIS
                    partes.append(
                        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{m.TITULO}" font-weight="900" font-size="{fs}" '
                        f'fill="{color}" stroke="{m.NOCHE}" stroke-width="10" paint-order="stroke" '
                        f'opacity="{k:.3f}">{m.escape(p)}</text>')
                    x += m.ancho_texto(p + " ", fs, 900)
                return "".join(partes)
        return ""
    return capa


def miniatura() -> str:
    cuerpo = [cancha(0.9), city(0.9), barca(0.9, excluir=("mc",)), v.zona(C, 50, 34, 7, 7, NAR, 1.0),
              ficha(50, 34, "", NAR, "RODRI", 1.0, 1.0)]
    cuerpo.append(f'<rect width="{W}" height="520" fill="{m.NOCHE}"/>')
    cuerpo.append(centrado([("BARÇA 2–1 CITY", 104, m.GIS), ("EL CLAVE NO METIÓ GOL", 70, NAR)], 250))
    cuerpo.append(m.chip_estado(W / 2 - 200, 1700, "confirmado", "", 40))
    cuerpo.append(f'<rect x="190" y="1460" width="700" height="150" rx="28" fill="{NAR}"/>')
    cuerpo.append(m.t(W / 2, 1565, "LA PAUSA", 96, m.NOCHE, 900, anchor="middle"))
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
    final = voz.unir(mudo, pista, salida_dir / "barca_city_short_con_voz.mp4")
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
    ap.add_argument("--motor", choices=["chatterbox", "heygen", "elevenlabs", "azure", "piper"], default="heygen")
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
