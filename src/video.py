#!/usr/bin/env python3
"""Once Ideal · Motor de video: pizarras animadas y rótulos con la identidad del canal.

Cada escena es una función t -> SVG (t en segundos desde el inicio de la escena).
Los cuadros se dibujan en SVG, se rasterizan con rsvg-convert y FFmpeg arma el MP4.
Sin material de terceros y sin marca de agua.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import marca as m

W, H = 1920, 1080

# ------------------------------------------------------------------ tiempo
def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


def suave(x: float) -> float:
    """Ease in-out (0..1 -> 0..1)."""
    x = clamp(x)
    return x * x * (3 - 2 * x)


def salida(x: float) -> float:
    """Ease out cúbico."""
    x = clamp(x)
    return 1 - (1 - x) ** 3


def tramo(t: float, inicio: float, dur: float) -> float:
    return suave((t - inicio) / dur) if dur > 0 else float(t >= inicio)


def lerp(a, b, k):
    if isinstance(a, tuple):
        return tuple(lerp(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


# ------------------------------------------------------------------ cancha
@dataclass
class Cancha:
    """Cancha horizontal: x 0..105 m (izquierda->derecha), y 0..68 m (arriba->abajo)."""
    x0: float = 304
    y0: float = 150
    esc: float = 12.5

    def p(self, x: float, y: float) -> tuple[float, float]:
        return self.x0 + x * self.esc, self.y0 + y * self.esc

    def dibujar(self, alpha: float = 1.0) -> str:
        e, x0, y0 = self.esc, self.x0, self.y0
        w, h = 105 * e, 68 * e
        lw = 3
        c = [f'<g opacity="{alpha:.3f}">',
             f'<rect x="{x0 - 30}" y="{y0 - 30}" width="{w + 60}" height="{h + 60}" rx="26" fill="{m.CESPED}"/>']
        for i in range(0, 10, 2):  # franjas
            c.append(f'<rect x="{x0 + i * w / 10:.1f}" y="{y0}" width="{w / 10:.1f}" height="{h}" fill="{m.CESPED_2}"/>')
        s = f'fill="none" stroke="{m.GIS}" stroke-width="{lw}" stroke-opacity="0.8"'
        c.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" {s}/>')
        c.append(f'<line x1="{x0 + w/2}" y1="{y0}" x2="{x0 + w/2}" y2="{y0 + h}" {s}/>')
        c.append(f'<circle cx="{x0 + w/2}" cy="{y0 + h/2}" r="{9.15 * e:.1f}" {s}/>')
        for lado in (0, 1):
            xa = x0 if lado == 0 else x0 + w
            sg = 1 if lado == 0 else -1
            c.append(f'<rect x="{min(xa, xa + sg * 16.5 * e):.1f}" y="{y0 + (34 - 20.16) * e:.1f}" '
                     f'width="{16.5 * e:.1f}" height="{40.32 * e:.1f}" {s}/>')
            c.append(f'<rect x="{min(xa, xa + sg * 5.5 * e):.1f}" y="{y0 + (34 - 9.16) * e:.1f}" '
                     f'width="{5.5 * e:.1f}" height="{18.32 * e:.1f}" {s}/>')
            c.append(f'<circle cx="{xa + sg * 11 * e:.1f}" cy="{y0 + 34 * e:.1f}" r="3" fill="{m.GIS}" fill-opacity="0.8"/>')
            # arco del área
            ang = math.degrees(math.acos(5.5 / 9.15))
            r = 9.15 * e
            cx, cy = xa + sg * 11 * e, y0 + 34 * e
            a1, a2 = (-ang, ang) if lado == 0 else (180 - ang, 180 + ang)
            p1 = (cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1)))
            p2 = (cx + r * math.cos(math.radians(a2)), cy + r * math.sin(math.radians(a2)))
            c.append(f'<path d="M{p1[0]:.1f} {p1[1]:.1f} A{r:.1f} {r:.1f} 0 0 1 {p2[0]:.1f} {p2[1]:.1f}" {s}/>')
            gy = y0 + (34 - 3.66) * e
            c.append(f'<rect x="{xa - (12 if lado == 0 else 0):.1f}" y="{gy:.1f}" width="12" height="{7.32 * e:.1f}" {s}/>')
        c.append('</g>')
        return "".join(c)


def ficha(c: Cancha, x: float, y: float, etiqueta: str = "", color: str = m.NARANJA,
          nombre: str = "", alpha: float = 1.0, escala: float = 1.0, halo: float = 0.0) -> str:
    px, py = c.p(x, y)
    r = 22 * escala
    out = [f'<g opacity="{alpha:.3f}">']
    if halo > 0:
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r + 10 + 14 * halo:.1f}" fill="{color}" opacity="{0.28 * (1 - halo * 0.5):.3f}"/>')
    out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="{color}" stroke="{m.GIS}" stroke-width="4"/>')
    if etiqueta:
        tc = m.NOCHE if color in (m.NARANJA, m.AZUL, m.GIS) else m.GIS
        out.append(m.t(px, py + r * 0.36, etiqueta, r * 0.95, tc, 900, anchor="middle"))
    if nombre:
        wq = m.ancho_texto(nombre, 19, 700, m.TEXTO) + 18
        out.append(f'<rect x="{px - wq/2:.1f}" y="{py + r + 7:.1f}" width="{wq:.1f}" height="28" rx="8" fill="{m.NOCHE}" opacity="0.85"/>')
        out.append(m.t(px, py + r + 27, nombre, 19, m.GIS, 700, m.TEXTO, anchor="middle"))
    out.append('</g>')
    return "".join(out)


def flecha(c: Cancha, puntos: list[tuple[float, float]], progreso: float = 1.0,
           color: str = m.GIS, tipo: str = "carrera", grosor: float = 6) -> str:
    """Flecha que se dibuja progresivamente. tipo: 'carrera' (punteada) o 'pase' (sólida)."""
    if progreso <= 0:
        return ""
    pts = [c.p(*q) for q in puntos]
    # curva suave por Catmull-Rom muestreada
    muestras = []
    n = len(pts)
    for i in range(n - 1):
        p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[min(i + 2, n - 1)]
        for k in range(20):
            s = k / 20
            s2, s3 = s * s, s * s * s
            muestras.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * s +
                                         (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * s2 +
                                         (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * s3) for j in (0, 1)))
    muestras.append(pts[-1])
    largos = [0.0]
    for a, b in zip(muestras, muestras[1:]):
        largos.append(largos[-1] + math.dist(a, b))
    total = largos[-1] * clamp(progreso)
    visibles = [muestras[0]]
    for i in range(1, len(muestras)):
        if largos[i] <= total:
            visibles.append(muestras[i])
        else:
            a, b = muestras[i - 1], muestras[i]
            k = (total - largos[i - 1]) / max(largos[i] - largos[i - 1], 1e-6)
            visibles.append(lerp(a, b, k))
            break
    if len(visibles) < 2:
        return ""
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in visibles)
    dash = 'stroke-dasharray="16 13"' if tipo == "carrera" else ""
    out = f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{grosor}" stroke-linecap="round" stroke-linejoin="round" {dash}/>'
    (x1, y1), (x2, y2) = visibles[-2], visibles[-1]
    ang = math.atan2(y2 - y1, x2 - x1)
    L = 24
    a1 = (x2 - L * math.cos(ang - 0.45), y2 - L * math.sin(ang - 0.45))
    a2 = (x2 - L * math.cos(ang + 0.45), y2 - L * math.sin(ang + 0.45))
    out += f'<path d="M{x2:.1f} {y2:.1f} L{a1[0]:.1f} {a1[1]:.1f} L{a2[0]:.1f} {a2[1]:.1f} Z" fill="{color}"/>'
    return out


def zona(c: Cancha, x: float, y: float, rx: float, ry: float, color: str = m.NARANJA,
         alpha: float = 1.0, pulso: float = 0.0) -> str:
    px, py = c.p(x, y)
    k = 1 + 0.06 * math.sin(pulso * math.tau)
    return (f'<ellipse cx="{px:.1f}" cy="{py:.1f}" rx="{rx * c.esc * k:.1f}" ry="{ry * c.esc * k:.1f}" '
            f'fill="{color}" fill-opacity="{0.22 * alpha:.3f}" stroke="{color}" stroke-width="4" '
            f'stroke-dasharray="12 10" stroke-opacity="{alpha:.3f}"/>')


# ----------------------------------------------------------------- rótulos
def aviso_ilustracion(alpha: float = 1.0) -> str:
    return m.t(W - 60, H - 34, "Ilustración táctica · posiciones no exactas", 22, m.GIS, 600,
               m.TEXTO, anchor="end", opacity=0.75 * alpha)


def marca_esquina(alpha: float = 1.0) -> str:
    return f'<g opacity="{0.9 * alpha:.3f}">' + m.isotipo(56, 34, 64) + \
        m.t(136, 78, "ONCE IDEAL", 26, m.GIS, 900, spacing=1.5) + '</g>'


def titulo_escena(texto: str, alpha: float = 1.0, sub: str = "", y: float = 92) -> str:
    out = m.t(W / 2, y, texto, 44, m.GIS, 900, anchor="middle", spacing=1.5, opacity=alpha)
    if sub:
        out += m.t(W / 2, y + 40, sub, 26, m.GIS, 500, m.TEXTO, anchor="middle", opacity=0.8 * alpha)
    return out


def tarjeta(x, y, w, h, titulo, lineas, alpha=1.0, acento=m.NARANJA, desliz=0.0) -> str:
    dy = 40 * (1 - desliz)
    out = [f'<g opacity="{alpha:.3f}" transform="translate(0,{dy:.1f})">',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="26" fill="{m.CESPED}"/>',
           f'<rect x="{x}" y="{y}" width="12" height="{h}" rx="6" fill="{acento}"/>',
           m.t(x + 44, y + 70, titulo, 40, m.GIS, 900, spacing=1)]
    for i, (texto, peso, color) in enumerate(lineas):
        out.append(m.t(x + 44, y + 128 + i * 46, texto, 30, color, peso, m.TEXTO))
    out.append('</g>')
    return "".join(out)


# ----------------------------------------------------------------- render
@dataclass
class Escena:
    nombre: str
    duracion: float
    dibujar: Callable[[float], str]


def render(escenas: list[Escena], salida_mp4: Path, fps: int = 30, crf: int = 20,
           solo_cuadros: list[float] | None = None, carpeta_cuadros: Path | None = None,
           ancho: int = W, alto: int = H, capa: Callable[[float], str] | None = None) -> Path:
    """Renderiza las escenas (horizontal 1920x1080 por defecto; vertical con ancho=1080, alto=1920).

    `capa(seg)` dibuja encima de todo usando el tiempo global (p. ej. subtítulos).
    Con `solo_cuadros` exporta PNGs de esos segundos (revisión)."""
    salida_mp4 = Path(salida_mp4)
    tmp = Path(tempfile.mkdtemp(prefix="onceideal_"))
    try:
        def cuadro(seg: float) -> str:
            acum = 0.0
            for e in escenas:
                if seg < acum + e.duracion or e is escenas[-1]:
                    extra = capa(seg) if capa else ""
                    return m.svg(ancho, alto, e.dibujar(min(seg - acum, e.duracion)) + extra)
                acum += e.duracion
            raise ValueError
        if solo_cuadros is not None:
            carpeta = Path(carpeta_cuadros or salida_mp4.parent)
            carpeta.mkdir(parents=True, exist_ok=True)
            for seg in solo_cuadros:
                m.a_png(cuadro(seg), carpeta / f"cuadro_{seg:06.2f}.png")
            return carpeta
        total = sum(e.duracion for e in escenas)
        n = int(round(total * fps))
        for i in range(n):
            (tmp / f"{i:05d}.svg").write_text(cuadro(i / fps), encoding="utf-8")
        # Rasterizar en paralelo (2 procesos) con rsvg-convert.
        script = 'for f in "$@"; do rsvg-convert -f png -o "${f%.svg}.png" "$f"; done'
        archivos = sorted(str(p) for p in tmp.glob("*.svg"))
        mitad = len(archivos) // 2
        procs = [subprocess.Popen(["sh", "-c", script, "sh", *parte])
                 for parte in (archivos[:mitad], archivos[mitad:])]
        for p in procs:
            if p.wait() != 0:
                raise RuntimeError("Falló rsvg-convert")
        salida_mp4.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps),
                        "-i", str(tmp / "%05d.png"), "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(salida_mp4)], check=True)
        return salida_mp4
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
