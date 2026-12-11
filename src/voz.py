#!/usr/bin/env python3
"""Once Ideal · Voz por escena y sincronía con el video.

Cada escena tiene su frase. Se sintetiza con Piper (voz es_MX, local y gratis),
se mide y la escena se alarga si la frase no cabe: así la voz nunca se corta ni
se acelera. Luego se arma una sola pista con cada frase en el arranque de su
escena y se generan subtítulos .srt con esos tiempos.

En entornos sin Piper se puede usar `simular=True` (silencios con la duración
estimada) para probar la sincronía sin descargar nada.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRADA = 0.35      # segundos de aire antes de que empiece a hablar en cada escena
COLA = 0.6          # aire mínimo después de la frase
CPS_ESTIMADO = 14.5  # caracteres por segundo aproximados de Piper es_MX


def duracion(archivo: Path) -> float:
    salida = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                      "-of", "default=nw=1:nk=1", str(archivo)], text=True)
    return float(salida.strip())


def sintetizar(texto: str, salida: Path, simular: bool = False) -> float:
    salida.parent.mkdir(parents=True, exist_ok=True)
    if simular:
        seg = max(1.0, len(texto) / CPS_ESTIMADO)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=22050:cl=mono", "-t", f"{seg:.2f}", str(salida)], check=True)
        return duracion(salida)
    sys.path.insert(0, str(ROOT / "src"))
    import free_pipeline  # descarga la voz Piper es_MX-claude-high (gratis, Apache-2.0)
    modelo, _ = free_pipeline.voice_files(ROOT / ".cache" / "piper")
    subprocess.run([sys.executable, "-m", "piper", "--model", str(modelo),
                    "--output_file", str(salida), "--", texto], check=True, timeout=300)
    return duracion(salida)


def duraciones_finales(base: list[float], voz: list[float]) -> list[float]:
    """La escena dura lo que diga el diseño, o más si la frase lo necesita."""
    return [max(b, ENTRADA + v + COLA) for b, v in zip(base, voz)]


def armar_pista(clips: list[Path], duraciones: list[float], salida: Path) -> Path:
    """Una pista: cada frase empieza ENTRADA s después del inicio de su escena."""
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for c in clips:
        cmd += ["-i", str(c)]
    partes = []
    for i, d in enumerate(duraciones):
        partes.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,"
                      f"adelay={int(ENTRADA * 1000)},apad,atrim=0:{d:.3f}[a{i}]")
    filtro = ";".join(partes) + ";" + "".join(f"[a{i}]" for i in range(len(clips))) + \
        f"concat=n={len(clips)}:v=0:a=1,loudnorm=I=-16:TP=-1.5:LRA=11[out]"
    cmd += ["-filter_complex", filtro, "-map", "[out]", "-ar", "44100", str(salida)]
    subprocess.run(cmd, check=True)
    return salida


def _tc(seg: float) -> str:
    ms = int(round(seg * 1000))
    h, ms = divmod(ms, 3600000)
    mi, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{mi:02d}:{s:02d},{ms:03d}"


def subtitulos(textos: list[str], voz: list[float], duraciones: list[float], salida: Path,
               palabras_por_bloque: int = 7) -> Path:
    """SRT: cada frase dentro del tramo real de su escena, repartida por bloques de palabras."""
    lineas, n, inicio_escena = [], 1, 0.0
    for texto, v, d in zip(textos, voz, duraciones):
        palabras = texto.split()
        # Bloques parejos: nunca una palabra suelta al final.
        nb = max(1, -(-len(palabras) // palabras_por_bloque))
        tam = -(-len(palabras) // nb)
        bloques = [palabras[i:i + tam] for i in range(0, len(palabras), tam)]
        pesos = [sum(len(w) for w in b) for b in bloques]
        t = inicio_escena + ENTRADA
        for b, p in zip(bloques, pesos):
            fin = t + v * p / max(sum(pesos), 1)
            lineas += [str(n), f"{_tc(t)} --> {_tc(fin)}", " ".join(b), ""]
            n += 1
            t = fin
        inicio_escena += d
    salida.write_text("\n".join(lineas), encoding="utf-8")
    return salida


def unir(video: Path, audio: Path, salida: Path) -> Path:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", "-movflags", "+faststart", str(salida)], check=True)
    return salida
