#!/usr/bin/env python3
"""Once Ideal · Voz por escena y sincronía con el video.

Motores de voz (todos gratis y con licencia comercial):
- "chatterbox" (por defecto): Chatterbox de Resemble AI, licencia MIT. Usa el paquete
  de español de México/LATAM si carga; si no, el multilingüe v3. Si existe
  marca/voz_referencia.wav, clona esa voz (p. ej. la de Zek). Necesita torch.
- "heygen": HeyGen Voice (heygen-voice-1), la elegida por Zek. Muy natural; API de
  prepago (se recarga desde 5 USD). Necesita el secreto HEYGEN_API_KEY y la variable
  HEYGEN_VOZ con el voice_id (`python src/voz.py voces-heygen` lista voces en español).
- "elevenlabs": ElevenLabs (eleven_v4 por defecto). Muy natural, con voces mexicanas
  en su biblioteca. Plan gratis de 10 mil caracteres al mes (sin uso comercial);
  comercial desde el plan Starter. Secreto ELEVENLABS_API_KEY, variable ELEVENLABS_VOZ.
- "azure": voces neuronales de Microsoft Azure (es-MX). Muy naturales; gratis hasta
  500 mil caracteres al mes en el plan F0. Necesita AZURE_SPEECH_KEY y
  AZURE_SPEECH_REGION (secretos de GitHub). Voz: AZURE_VOZ (por defecto es-MX-JorgeNeural).
- "piper": voz es_MX-claude-high (Apache-2.0). Ligera pero robótica.

Cada escena tiene su frase. Se sintetiza,
se mide y la escena se alarga si la frase no cabe: así la voz nunca se corta ni
se acelera. Luego se arma una sola pista con cada frase en el arranque de su
escena y se generan subtítulos .srt con esos tiempos.

En entornos sin Piper se puede usar `simular=True` (silencios con la duración
estimada) para probar la sincronía sin descargar nada.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Nombres que nunca se parten entre dos subtítulos (se unen con espacio duro).
NO_PARTIR = ("Once Ideal", "Manchester United", "talkSPORT")
ENTRADA = 0.35      # segundos de aire antes de que empiece a hablar en cada escena
COLA = 0.6          # aire mínimo después de la frase
CPS_ESTIMADO = 14.5  # caracteres por segundo aproximados de Piper es_MX


def duracion(archivo: Path) -> float:
    salida = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                      "-of", "default=nw=1:nk=1", str(archivo)], text=True)
    return float(salida.strip())


# ------------------------------------------------------------------ Chatterbox
CB_BASE = "ResembleAI/chatterbox"
CB_ESMX = "ResembleAI/Chatterbox-Multilingual-es-mx-latam"
REFERENCIA = ROOT / "marca" / "voz_referencia.wav"
# Ajustes de estilo: tranquilo y natural ("compa que sabe").
CB_AJUSTES = {"exaggeration": 0.45, "cfg_weight": 0.35, "temperature": 0.7}
_CB = None


def _chatterbox():
    """Carga Chatterbox una sola vez. Devuelve (modelo, nombre_de_la_variante)."""
    global _CB
    if _CB is not None:
        return _CB
    import torch
    from huggingface_hub import hf_hub_download
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    torch.manual_seed(11)
    carpeta = ROOT / ".cache" / "chatterbox"
    carpeta.mkdir(parents=True, exist_ok=True)

    def bajar(repo: str, nombre: str, como: str | None = None) -> Path:
        destino = carpeta / (como or nombre)
        if not destino.exists():
            shutil.copy(hf_hub_download(repo_id=repo, filename=nombre, token=os.getenv("HF_TOKEN")), destino)
        return destino

    for nombre in ("ve.pt", "s3gen.pt", "grapheme_mtl_merged_expanded_v1.json", "conds.pt"):
        bajar(CB_BASE, nombre)
    intentos = []
    # 1) Paquete mexicano/LATAM con su decodificador v3
    try:
        bajar(CB_ESMX, "t3_es_mx_latam.safetensors")
        bajar(CB_ESMX, "s3gen_v3.pt", "s3gen_esmx.pt")
        dir_esmx = carpeta / "esmx"
        dir_esmx.mkdir(exist_ok=True)
        for nombre in ("ve.pt", "grapheme_mtl_merged_expanded_v1.json", "conds.pt", "t3_es_mx_latam.safetensors"):
            if not (dir_esmx / nombre).exists():
                shutil.copy(carpeta / nombre, dir_esmx / nombre)
        if not (dir_esmx / "s3gen.pt").exists():
            shutil.copy(carpeta / "s3gen_esmx.pt", dir_esmx / "s3gen.pt")
        intentos.append(("es-MX/LATAM (decodificador v3)", dir_esmx, "t3_es_mx_latam.safetensors"))
        intentos.append(("es-MX/LATAM", carpeta, "t3_es_mx_latam.safetensors"))
    except Exception as exc:  # noqa: BLE001 - si el paquete no baja, seguimos con v3
        print("Aviso: paquete es-MX no disponible:", exc, file=sys.stderr)
    # 2) Multilingüe v3
    bajar(CB_BASE, "t3_mtl23ls_v3.safetensors")
    intentos.append(("multilingüe v3", carpeta, "t3_mtl23ls_v3.safetensors"))
    for nombre, directorio, t3 in intentos:
        try:
            modelo = ChatterboxMultilingualTTS.from_local(directorio, "cpu", t3_model=t3)
            print(f"Chatterbox cargado: {nombre}")
            _CB = (modelo, nombre)
            return _CB
        except Exception as exc:  # noqa: BLE001
            print(f"Aviso: no cargó {nombre}: {exc}", file=sys.stderr)
    raise RuntimeError("No se pudo cargar ninguna variante de Chatterbox")


def _sintetizar_chatterbox(texto: str, salida: Path, ajustes: dict | None = None) -> None:
    import torchaudio
    modelo, _ = _chatterbox()
    ref = str(REFERENCIA) if REFERENCIA.exists() else None
    wav = modelo.generate(texto, language_id="es", audio_prompt_path=ref, **{**CB_AJUSTES, **(ajustes or {})})
    torchaudio.save(str(salida), wav, modelo.sr)


# ------------------------------------------------------------------ Azure
AZURE_VOZ = "es-MX-JorgeNeural"
AZURE_VELOCIDAD = "+4%"   # un poco más ágil que lo normal, sin sonar acelerado


def ssml_azure(texto: str, voz: str = AZURE_VOZ, velocidad: str = AZURE_VELOCIDAD) -> str:
    from xml.sax.saxutils import escape, quoteattr
    idioma = "-".join(voz.split("-")[:2]) if voz.count("-") >= 2 else "es-MX"
    return (f"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='{idioma}'>"
            f"<voice name={quoteattr(voz)}><prosody rate={quoteattr(velocidad)}>{escape(texto)}</prosody>"
            f"</voice></speak>")


def _sintetizar_azure(texto: str, salida: Path) -> None:
    import time
    import requests
    clave = os.getenv("AZURE_SPEECH_KEY", "").strip()
    region = os.getenv("AZURE_SPEECH_REGION", "").strip()
    if not clave or not region:
        raise RuntimeError("Faltan los secretos AZURE_SPEECH_KEY y AZURE_SPEECH_REGION")
    voz = os.getenv("AZURE_VOZ", "").strip() or AZURE_VOZ
    velocidad = os.getenv("AZURE_VELOCIDAD", "").strip() or AZURE_VELOCIDAD
    url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
    cabeceras = {"Ocp-Apim-Subscription-Key": clave, "Content-Type": "application/ssml+xml",
                 "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm", "User-Agent": "OnceIdeal"}
    cuerpo = ssml_azure(texto, voz, velocidad).encode("utf-8")
    for intento in range(4):
        r = requests.post(url, headers=cabeceras, data=cuerpo, timeout=60)
        if r.status_code == 200 and r.content[:4] == b"RIFF":
            salida.write_bytes(r.content)
            return
        if r.status_code in (429, 500, 502, 503) and intento < 3:
            time.sleep(2 ** intento * 2)
            continue
        raise RuntimeError(f"Azure respondió {r.status_code}: {r.text[:200]}")


def voces_azure(prefijo: str = "es-MX") -> list[str]:
    """Lista las voces disponibles de un idioma (para elegir AZURE_VOZ)."""
    import requests
    region = os.environ["AZURE_SPEECH_REGION"].strip()
    r = requests.get(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/voices/list",
                     headers={"Ocp-Apim-Subscription-Key": os.environ["AZURE_SPEECH_KEY"].strip()}, timeout=30)
    r.raise_for_status()
    return [f"{v['ShortName']} · {v.get('Gender', '')} · {v.get('VoiceType', '')}"
            for v in r.json() if v.get("Locale", "").startswith(prefijo)]


# ------------------------------------------------------------------ HeyGen
HEYGEN_API = "https://api.heygen.com"
HEYGEN_VELOCIDAD = 1.05  # rango permitido 0.75–1.25


def _heygen_clave() -> str:
    clave = os.getenv("HEYGEN_API_KEY", "").strip()
    if not clave:
        raise RuntimeError("Falta el secreto HEYGEN_API_KEY")
    return clave


def url_audio_heygen(respuesta: dict) -> tuple[str, float | None]:
    """Saca audio_url y duración, venga o no envuelta en "data"."""
    datos = respuesta.get("data", respuesta) if isinstance(respuesta, dict) else {}
    if isinstance(datos, list):
        datos = datos[0] if datos else {}
    url = datos.get("audio_url") or respuesta.get("audio_url")
    if not url:
        raise RuntimeError(f"HeyGen no devolvió audio_url: {str(respuesta)[:200]}")
    return url, datos.get("duration")


def _sintetizar_heygen(texto: str, salida: Path) -> None:
    import time
    import requests
    voz = os.getenv("HEYGEN_VOZ", "").strip()
    if not voz and os.getenv("VOZ_AUTOMATICA") == "1":
        voz = _elegir_auto(voces_heygen(), "HeyGen")
    if not voz:
        raise RuntimeError("Falta la variable HEYGEN_VOZ (voice_id). Lista voces con: python src/voz.py voces-heygen")
    try:
        velocidad = float(os.getenv("HEYGEN_VELOCIDAD", "") or HEYGEN_VELOCIDAD)
    except ValueError:
        velocidad = HEYGEN_VELOCIDAD
    velocidad = min(1.25, max(0.75, velocidad))
    modelo = os.getenv("HEYGEN_MODELO", "").strip() or "heygen-voice-1"
    cuerpo = {"voice_id": voz, "text": texto, "model": modelo, "language": "es", "speed": velocidad}
    cab = {"X-Api-Key": _heygen_clave(), "Content-Type": "application/json"}
    for intento in range(4):
        r = requests.post(f"{HEYGEN_API}/v3/models/audio/tts", headers=cab, json=cuerpo, timeout=180)
        if r.status_code == 200:
            url, _ = url_audio_heygen(r.json())
            audio = requests.get(url, timeout=120)
            audio.raise_for_status()
            crudo = salida.with_suffix(".heygen")
            crudo.write_bytes(audio.content)
            # Normaliza a WAV pase lo que pase con el formato que devuelva.
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(crudo), "-ac", "1", "-ar", "44100",
                            str(salida)], check=True)
            crudo.unlink(missing_ok=True)
            return
        if r.status_code in (409, 429, 500, 502, 503) and intento < 3:
            time.sleep(2 ** intento * 3)
            continue
        raise RuntimeError(f"HeyGen respondió {r.status_code}: {r.text[:300]}")


def voces_heygen() -> list[str]:
    """Voces públicas de HeyGen en español (voice_id · nombre · género · idioma)."""
    import requests
    cab = {"X-Api-Key": _heygen_clave()}
    filas, cursor = [], None
    for _ in range(15):
        params = {"type": "public", "limit": 100}
        if cursor:
            params["token"] = cursor
        r = requests.get(f"{HEYGEN_API}/v3/models/audio/voices", headers=cab, params=params, timeout=30)
        r.raise_for_status()
        js = r.json()
        datos = js.get("data", js)
        lista = datos.get("voices", datos.get("items", [])) if isinstance(datos, dict) else datos
        for vz in lista or []:
            texto = " ".join(str(vz.get(k, "")) for k in ("language", "languages", "locale", "accent", "name")).lower()
            if any(x in texto for x in ("spanish", "español", "es-", "'es'", " es ", "mexic", "latam")) or vz.get("language") == "es":
                filas.append(" · ".join(str(vz.get(k, "")) for k in ("voice_id", "name", "gender", "language", "accent")))
        cursor = (js.get("next_token") or js.get("next_cursor") or
                  (datos.get("next_token") if isinstance(datos, dict) else None))
        if not cursor:
            break
    return filas


def _elegir_auto(filas: list[str], servicio: str) -> str:
    """Prefiere una voz masculina mexicana; si no, la primera en español."""
    if not filas:
        raise RuntimeError(f"{servicio}: no encontré voces en español")
    def puntos(f: str) -> int:
        b = f.lower()
        return (4 * any(x in b for x in ("mexic", "es-mx")) + 2 * any(x in b for x in ("latam", "latin"))
                + ("male" in b and "female" not in b))
    elegida = max(filas, key=puntos)
    print(f"{servicio}: voz elegida automáticamente -> {elegida}")
    return elegida.split(" · ")[0].strip()


# ------------------------------------------------------------------ ElevenLabs
ELEVEN_API = "https://api.elevenlabs.io"


def _eleven_clave() -> str:
    clave = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not clave:
        raise RuntimeError("Falta el secreto ELEVENLABS_API_KEY")
    return clave


class ErrorElevenLabs(RuntimeError):
    """Error de la API con el motivo que da ElevenLabs (nunca incluye la clave)."""

    def __init__(self, donde: str, r) -> None:
        try:
            detalle = r.json().get("detail", r.text)
        except ValueError:
            detalle = r.text
        self.status = r.status_code
        self.motivo = detalle.get("status", "") if isinstance(detalle, dict) else ""
        pista = {
            "invalid_api_key": "la clave no es válida: revisa que el secreto ELEVENLABS_API_KEY tenga la clave completa",
            "missing_permissions": "la clave no tiene permiso para este endpoint: en ElevenLabs -> API Keys, dale acceso a Voices (lectura) y Text to Speech",
            "api_key_id_used_as_api_key": "se pegó el ID de la clave, no la clave: la clave empieza con 'sk_' y solo se ve al crearla",
            "quota_exceeded": "se acabaron los créditos del mes",
            "paid_plan_required": "el plan gratis no deja usar voces de la biblioteca por API: usa una voz de tu cuenta o un plan de pago",
        }.get(self.motivo, "")
        super().__init__(f"ElevenLabs {donde} respondió {r.status_code}: {str(detalle)[:300]}"
                         + (f" -> {pista}" if pista else ""))


# Voz prediseñada (multilingüe) para cuando la clave no puede listar voces.
ELEVEN_VOZ_RESPALDO = "JBFqnCBsd6RMkjVDRZzb"
ELEVEN_MODELO_RESPALDO = "eleven_multilingual_v2"


def voces_elevenlabs() -> list[str]:
    """Voces en español: biblioteca compartida (mexicanas primero) y las de tu cuenta."""
    import requests
    cab = {"xi-api-key": _eleven_clave()}
    filas = []
    r = requests.get(f"{ELEVEN_API}/v1/shared-voices", headers=cab,
                     params={"language": "es", "page_size": 100}, timeout=30)
    if r.ok:
        for vz in r.json().get("voices", []):
            filas.append(" · ".join(str(vz.get(k, "")) for k in ("voice_id", "name", "gender", "accent", "language")))
    else:
        print("Aviso:", ErrorElevenLabs("(biblioteca compartida)", r), file=sys.stderr)
    r = requests.get(f"{ELEVEN_API}/v2/voices", headers=cab, params={"page_size": 100}, timeout=30)
    if not r.ok:
        raise ErrorElevenLabs("(lista de voces)", r)
    for vz in r.json().get("voices", []):
        etiquetas = vz.get("labels") or {}
        texto = " ".join(str(x) for x in etiquetas.values()).lower()
        if "spanish" in texto or "mexic" in texto or etiquetas.get("language") == "es":
            filas.append(" · ".join([vz.get("voice_id", ""), vz.get("name", ""), str(etiquetas.get("gender", "")),
                                     str(etiquetas.get("accent", "")), "cuenta"]))
    return filas


def cuerpo_elevenlabs(texto: str, modelo: str) -> dict:
    """language_code no lo acepta multilingual_v2 (docs de /v1/text-to-speech)."""
    cuerpo = {"text": texto, "model_id": modelo}
    if not modelo.startswith("eleven_multilingual"):
        cuerpo["language_code"] = "es"
    return cuerpo


def _sintetizar_elevenlabs(texto: str, salida: Path) -> None:
    import time
    import requests
    voz = os.getenv("ELEVENLABS_VOZ", "").strip()
    if not voz and os.getenv("VOZ_AUTOMATICA") == "1":
        try:
            voz = _elegir_auto(voces_elevenlabs(), "ElevenLabs")
        except ErrorElevenLabs as exc:
            if exc.motivo != "missing_permissions":
                raise
            print(f"{exc}\nElevenLabs: uso la voz prediseñada {ELEVEN_VOZ_RESPALDO} para la prueba.")
            voz = ELEVEN_VOZ_RESPALDO
    if not voz:
        raise RuntimeError("Falta la variable ELEVENLABS_VOZ (voice_id). Lista voces con: python src/voz.py voces-elevenlabs")
    modelo = os.getenv("ELEVENLABS_MODELO", "").strip() or "eleven_v4"
    cab = {"xi-api-key": _eleven_clave(), "Content-Type": "application/json"}
    intento = 0
    while True:
        r = requests.post(f"{ELEVEN_API}/v1/text-to-speech/{voz}", headers=cab, json=cuerpo_elevenlabs(texto, modelo),
                          params={"output_format": "mp3_44100_128"}, timeout=180)
        if r.status_code == 200 and r.content:
            print(f"ElevenLabs: voz {voz} · modelo {modelo}")
            crudo = salida.with_suffix(".mp3")
            crudo.write_bytes(r.content)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(crudo), "-ac", "1", "-ar", "44100",
                            str(salida)], check=True)
            crudo.unlink(missing_ok=True)
            return
        if (r.status_code == 402 and voz != ELEVEN_VOZ_RESPALDO and not os.getenv("ELEVENLABS_VOZ", "").strip()
                and ErrorElevenLabs("", r).motivo == "paid_plan_required"):
            print(f"Aviso: {ErrorElevenLabs('(voz ' + voz + ')', r)}; uso la voz prediseñada {ELEVEN_VOZ_RESPALDO}")
            voz = ELEVEN_VOZ_RESPALDO
            continue
        if r.status_code in (400, 422) and modelo != ELEVEN_MODELO_RESPALDO:
            print(f"Aviso: {ErrorElevenLabs('(modelo ' + modelo + ')', r)}; reintento con {ELEVEN_MODELO_RESPALDO}")
            modelo = ELEVEN_MODELO_RESPALDO
            continue
        if r.status_code in (429, 500, 502, 503) and intento < 3:
            time.sleep(2 ** intento * 3)
            intento += 1
            continue
        raise ErrorElevenLabs("(texto a voz)", r)


def muestra(textos: list[str], salida: Path, motor: str) -> Path:
    """Una sola llamada con toda la narración: para comparar voces gastando lo mínimo."""
    os.environ.setdefault("VOZ_AUTOMATICA", "1")
    sintetizar(" ".join(textos), salida, motor=motor)
    return salida


def sintetizar(texto: str, salida: Path, simular: bool = False, motor: str = "chatterbox",
               ajustes: dict | None = None) -> float:
    """`ajustes` cambia el estilo de Chatterbox (p. ej. más energía para Shorts)."""
    salida.parent.mkdir(parents=True, exist_ok=True)
    if simular:
        seg = max(1.0, len(texto) / CPS_ESTIMADO)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=22050:cl=mono", "-t", f"{seg:.2f}", str(salida)], check=True)
        return duracion(salida)
    if motor == "chatterbox":
        _sintetizar_chatterbox(texto, salida, ajustes)
        return duracion(salida)
    if motor == "azure":
        _sintetizar_azure(texto, salida)
        return duracion(salida)
    if motor == "heygen":
        _sintetizar_heygen(texto, salida)
        return duracion(salida)
    if motor == "elevenlabs":
        _sintetizar_elevenlabs(texto, salida)
        return duracion(salida)
    if motor != "piper":
        raise ValueError(f"Motor de voz desconocido: {motor}")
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


def _palabras(texto: str) -> list[str]:
    for nombre in NO_PARTIR:
        texto = texto.replace(nombre, nombre.replace(" ", "\u00a0"))
    return [w for w in texto.split(" ") if w]


def bloques(textos: list[str], voz: list[float], duraciones: list[float],
            palabras_por_bloque: int = 7) -> list[tuple[float, float, str]]:
    """(inicio, fin, texto) de cada bloque de subtítulo, en tiempo global del video."""
    out, inicio_escena = [], 0.0
    for texto, v, d in zip(textos, voz, duraciones):
        palabras = _palabras(texto)
        nb = max(1, -(-len(palabras) // palabras_por_bloque))
        tam = -(-len(palabras) // nb)
        grupos = [palabras[i:i + tam] for i in range(0, len(palabras), tam)]
        pesos = [sum(len(w) for w in b) for b in grupos]
        t = inicio_escena + ENTRADA
        for b, p in zip(grupos, pesos):
            fin = t + v * p / max(sum(pesos), 1)
            out.append((t, fin, " ".join(b)))
            t = fin
        inicio_escena += d
    return out


def subtitulos(textos: list[str], voz: list[float], duraciones: list[float], salida: Path,
               palabras_por_bloque: int = 7) -> Path:
    """SRT: cada frase dentro del tramo real de su escena, repartida por bloques de palabras."""
    lineas, n, inicio_escena = [], 1, 0.0
    for texto, v, d in zip(textos, voz, duraciones):
        palabras = _palabras(texto)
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


if __name__ == "__main__":  # python src/voz.py voces | voces-heygen
    if sys.argv[1:] == ["voces"]:
        for linea in voces_azure():
            print(linea)
    elif sys.argv[1:] == ["voces-elevenlabs"]:
        filas = voces_elevenlabs()
        print(f"{len(filas)} voces en español:")
        for linea in filas:
            print(linea)
    elif sys.argv[1:] == ["voces-heygen"]:
        filas = voces_heygen()
        print(f"{len(filas)} voces en español:")
        for linea in filas:
            print(linea)
