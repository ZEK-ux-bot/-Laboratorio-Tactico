#!/usr/bin/env python3
"""Once Ideal · Radar de noticias: titulares RSS -> registro de noticias.

Busca titulares recientes del fútbol europeo (fichajes incluidos) y los da de alta
en data/noticias.json con su fuente y fecha, para que Zek elija qué trabajar.

Reglas:
- Un titular nunca entra como "confirmado": entra como "rumor" si su redacción es
  condicional ("podría", "estaría", "interesa"...) o si el medio no está en CONFIABLES,
  y como "reportado" solo si es firme y viene de un medio con historial.
- No se duplican notas (mismo enlace o mismo titular).
- Solo competiciones dentro de la cobertura de Once Ideal.
- Antes de agregar, caduca rumores y reportes sin novedades (14 días).
- Nada se publica: todo queda pendiente de aprobación.

    python src/radar.py            # consulta RSS y actualiza el registro
    python src/radar.py --dry-run  # muestra qué agregaría, sin guardar
"""
from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import html
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from urllib.parse import urlencode, urlparse

import noticias

CONSULTAS = [
    'fichajes ("Real Madrid" OR Barcelona OR Atlético) when:2d',
    'fichajes ("Premier League" OR "Manchester United" OR Chelsea OR Arsenal OR Liverpool) when:2d',
    'fichajes ("Serie A" OR Inter OR Milan OR Juventus OR Napoli) when:2d',
    'fichajes (Bundesliga OR Bayern OR Dortmund OR PSG OR "Ligue 1") when:2d',
    'futbol ("Champions League" OR "Europa League" OR "Conference League") when:2d',
]

# Palabras clave -> competición (la primera que coincida gana; orden importa).
PISTAS = [
    ("Champions League", ("champions",)),
    ("Europa League", ("europa league", "liga europa")),
    ("Conference League", ("conference league",)),
    ("Premier League", ("premier", "manchester", "chelsea", "arsenal", "liverpool",
                        "tottenham", "newcastle", "aston villa", "everton", "west ham")),
    ("LaLiga", ("laliga", "real madrid", "barcelona", "barça", "atlético", "atletico",
                "sevilla", "betis", "villarreal", "valencia", "athletic", "real sociedad")),
    ("Serie A", ("serie a", "inter ", "milan", "juventus", "napoli", "roma", "lazio",
                 "atalanta", "fiorentina", "como ")),
    ("Bundesliga", ("bundesliga", "bayern", "dortmund", "leverkusen", "leipzig", "stuttgart")),
    ("Ligue 1", ("ligue 1", "psg", "paris saint", "marsella", "marseille", "lyon", "mónaco", "monaco")),
]
CONDICIONAL = ("rumor", "podría", "podria", "estaría", "estaria", "interesa", "interés",
               "interes", "sondea", "suena", "apunta", "baraja", "se acerca", "tendría", "tendria",
               "habría", "habria", "negocia", "en la órbita", "en el radar", "¿")
BASURA = ("apuesta", "pronóstico", "pronostico", "cuotas", "en vivo", "dónde ver", "donde ver",
          "horario", "canal de tv", "alineaciones probables")


def limpiar(texto: str, limite: int = 160) -> str:
    texto = html.unescape(re.sub(r"<[^>]*>", " ", str(texto or "")))
    return re.sub(r"\s+", " ", texto).strip()[:limite]


def normalizar(texto: str) -> str:
    base = unicodedata.normalize("NFKD", texto.casefold())
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in base if not unicodedata.combining(c))).strip()


def url_feed(consulta: str) -> str:
    return "https://news.google.com/rss/search?" + urlencode(
        {"q": consulta, "hl": "es-419", "gl": "MX", "ceid": "MX:es-419"})


def competicion(titulo: str) -> str | None:
    low = " " + titulo.casefold() + " "
    for comp, pistas in PISTAS:
        if any(p in low for p in pistas):
            return comp
    return None


# Medios con historial (niveles 1-2 de MANUAL_GUIONES.md §19). Cualquier otro medio
# (agregadores, portales de traducción, cuentas sin historial) entra como "rumor".
CONFIABLES = {
    "the athletic", "bbc", "bbc sport", "sky sports", "sky sport", "espn", "espn deportes", "reuters",
    "associated press", "ap news", "efe", "agencia efe", "afp", "the guardian", "the times",
    "the telegraph", "talksport", "marca", "as", "diario as", "mundo deportivo", "sport", "relevo",
    "cadena ser", "cope", "el pais", "kicker", "bild", "sport bild", "lequipe", "rmc sport",
    "la gazzetta dello sport", "gazzetta", "corriere dello sport", "sky sport italia", "record",
    "a bola", "opta analyst", "the analyst", "goal", "goalcom", "fox sports", "tudn", "mediotiempo",
    "espn mexico", "espn argentina", "marca usa", "uefacom", "uefa", "france 24", "flashscore", "flashscorees",
    "bein sports", "dazn",
}


def confiable(medio: str) -> bool:
    return normalizar(medio) in {normalizar(c) for c in CONFIABLES}


def estado_inicial(titulo: str, medio: str = "") -> str:
    """'reportado' solo si la redacción es firme Y el medio tiene historial; si no, 'rumor'."""
    low = titulo.casefold()
    if any(p in low for p in CONDICIONAL):
        return "rumor"
    return "reportado" if confiable(medio) else "rumor"


def leer_feed(xml_texto: str, ahora: dt.datetime, max_dias: float = 2.5) -> list[dict]:
    """Convierte un RSS de Google Noticias en candidatos para el registro (sin dependencias)."""
    try:
        raiz = ET.fromstring(xml_texto)
    except ET.ParseError:
        return []
    salida = []
    for item in raiz.iter("item"):
        titulo = limpiar(item.findtext("title"), 200)
        enlace = (item.findtext("link") or "").strip()
        fuente_el = item.find("source")
        medio = limpiar(fuente_el.text if fuente_el is not None else "", 60)
        # Google agrega " - Medio" al final del titular.
        if medio and titulo.endswith(" - " + medio):
            titulo = titulo[: -len(" - " + medio)].strip()
        if len(titulo) < 20 or any(b in titulo.casefold() for b in BASURA):
            continue
        p = urlparse(enlace)
        if p.scheme != "https" or not p.hostname:
            continue
        try:
            fecha = email.utils.parsedate_to_datetime(item.findtext("pubDate") or "")
            if fecha.tzinfo is None:
                fecha = fecha.replace(tzinfo=dt.timezone.utc)
        except (TypeError, ValueError, IndexError):
            continue
        edad = (ahora - fecha).total_seconds()
        if edad < -3600 or edad > max_dias * 86400:
            continue
        comp = competicion(titulo)
        if comp is None:
            continue
        salida.append({"titulo": titulo, "url": enlace, "medio": medio or "Google Noticias",
                       "fecha": fecha.date().isoformat(), "competicion": comp,
                       "estado": estado_inicial(titulo, medio)})
    return salida


def integrar(registro: noticias.Registro, candidatos: list[dict]) -> list[dict]:
    """Da de alta los candidatos nuevos. Devuelve las notas creadas."""
    vistos_url = {f["url"] for n in registro.notas for f in n["fuentes"]}
    vistos_tit = {normalizar(n["titulo"]) for n in registro.notas}
    nuevas = []
    for c in candidatos:
        clave = normalizar(c["titulo"])
        if c["url"] in vistos_url or clave in vistos_tit:
            continue
        fuente = noticias.nueva_fuente(c["medio"], c["url"], c["fecha"])
        nota = registro.agregar(c["titulo"], [fuente], c["estado"], c["competicion"],
                                nota="Alta automática del radar RSS: verificar antes de trabajarla.")
        vistos_url.add(c["url"])
        vistos_tit.add(clave)
        nuevas.append(nota)
    return nuevas


def consultar(ahora: dt.datetime) -> list[dict]:
    import requests  # solo al consultar en vivo
    sesion = requests.Session()
    sesion.headers.update({"User-Agent": "OnceIdeal/1.0 (+radar editorial)"})
    candidatos = []
    for q in CONSULTAS:
        try:
            r = sesion.get(url_feed(q), timeout=20)
            r.raise_for_status()
            candidatos += leer_feed(r.text, ahora)
        except requests.RequestException as exc:
            print("Aviso: feed no disponible:", exc, file=sys.stderr)
    return candidatos


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Radar RSS -> registro de noticias de Once Ideal")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--dias-expirar", type=int, default=14)
    args = ap.parse_args(argv)
    ahora = dt.datetime.now(dt.timezone.utc)
    reg = noticias.Registro()
    expiradas = reg.expirar_viejas(args.dias_expirar)
    candidatos = consultar(ahora)
    nuevas = integrar(reg, candidatos)
    for n in nuevas:
        print(f"+ {n['id']} · {n['estado']:<9} · {n['competicion']:<16} · {n['titulo']}")
    print(f"Candidatos: {len(candidatos)} · nuevas: {len(nuevas)} · expiradas: {len(expiradas)}")
    if not args.dry_run:
        reg.guardar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
