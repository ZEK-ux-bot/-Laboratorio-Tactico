# Once Ideal — Identidad del canal

*Antes "Laboratorio Táctico". Definido por Zek el 11 de diciembre de 2026.*

## Concepto

> **Las noticias del fútbol europeo explicadas como nadie: qué pasó, por qué pasó y qué significa en la cancha.**

Tomamos la energía de un noticiero de fútbol y le sumamos lo que casi nadie hace: explicar la táctica. Una noticia como "X equipo ficha a tal jugador" no se queda en el dato. También contamos dónde va a jugar, qué hueco le tapa al equipo y si le encaja al técnico.

## Cuentas

| Red | Usuario |
|---|---|
| YouTube | @onceidealfc |
| TikTok | @onceidealfc |
| Instagram | @onceideal.fc |

## Formatos

| Formato | Duración | Táctica | Cuándo |
|---|---|---|---|
| **Noticiero diario** | 5–8 min | Ligera: un remate táctico de 20–30 s por nota | Cuando hay noticias que valgan la pena |
| **¿Encaja o no encaja?** | 8–12 min | Mitad noticia, mitad táctica | 1–2 por semana, sobre todo en mercado de fichajes |
| **La Pizarra** | 10–15 min | Táctica pura | Después de las jornadas importantes |
| **Historias** | 10–20 min | Contexto táctico de la época | Cuando hay pocas noticias |

Las plantillas de guion están en [`plantillas/`](plantillas/). Meta: **un video de calidad al día, sin forzar ninguno**. Si no hay noticias relevantes, se hace una Historia o una Pizarra, o no se publica nada.

## Tono: "el compa que sabe"

Natural, mexicano y tranquilo, como un amigo que te explica el fútbol en la sobremesa.

- **Sí:** "fíjate", "mira", "ojo", "aquí está el detalle", "ahora bien". Úsalos con naturalidad, sin volverlos muletilla.
- **No:** gritos, "BOMBAZO", "humilló", "destrozó", exclamaciones en cadena ni verdades absolutas.
- Cada concepto táctico se define la primera vez que aparece: "presión tras pérdida, es decir…".
- Las opiniones van como opinión: "para mí encaja, y te digo por qué".

Ejemplo: *"A ver, ¿por qué el Barça no puede salir jugando? Fíjate en esto…"*

### Tono v2 (después del estudio de referentes, dic 2026)

Lo que aprendimos de Charlie Carrillo, el Leoncito del Fútbol y Cracks (detalle en [`ESTUDIO_REFERENTES.md`](ESTUDIO_REFERENTES.md)):

- **El gancho va primero.** La primera frase es el título dicho en voz alta: una opinión clara, un dato que pega o un "pero no por lo que tú piensas". Nada de "hola, bienvenidos" antes.
- **Firma propia.** Momento táctico: **"aquí está el detalle"**. Cierre: **"Esto es Once Ideal. Nos vemos en el siguiente detalle."**
- **Listas numeradas** ("uno, dos y tres") para ordenar la explicación.
- **Lo vertical primero:** cada tema sale como Short o Reel de 30 a 60 segundos, con subtítulos grandes en pantalla y la palabra clave en naranja. Si pega, se hace la versión larga.
- **Opinión con seguridad**, siempre con el estado de la noticia dicho en voz alta.
- **Una voz con identidad.** La mejor opción es la voz de Zek, grabada o clonada con su permiso (`marca/voz_referencia.wav`).

## Cobertura

Arrancamos con las cinco grandes ligas y la Champions League. El sistema ya contempla las segundas divisiones de esas ligas, la Europa League y la Conference League, para crecer sin rehacer nada.

## Reglas editoriales (no negociables)

1. **Un rumor nunca se presenta como confirmado.** Cada nota lleva un estado: rumor, reportado, corroborado, confirmado, desmentido o expirado. El estado se dice en voz alta en el video.
2. **Fuentes con fecha.** Ninguna nota entra al registro sin al menos una fuente con enlace y fecha.
3. **Verificar antes de producir.** "Corroborado" exige dos o más medios distintos. "Confirmado" exige una fuente oficial: club, liga, UEFA o el propio jugador.
4. **Nada de contenido de terceros sin autorización.** Nada de clips de TV, fotos ajenas ni música sin licencia. Los gráficos son propios y no llevan marca de agua.
5. **Zek aprueba antes de publicar.** Todo sale como borrador.
6. **Presupuesto cero al inicio.** Hasta 15 USD al mes solo cuando el canal ya esté probado.

## Herramientas (etapa 1)

```bash
# Registrar una nota con su fuente
python src/noticias.py agregar "El Madrid va por un central" --estado rumor \
    --competicion LaLiga --fuente "Marca|https://www.marca.com/...|2026-12-10"

# Sumar fuentes y subir de estado (el sistema bloquea lo que rompa las reglas)
python src/noticias.py fuente N0001 "AS|https://as.com/...|2026-12-11"
python src/noticias.py estado N0001 corroborado
python src/noticias.py fuente N0001 "Real Madrid|https://www.realmadrid.com/...|2026-12-12|oficial"
python src/noticias.py estado N0001 confirmado

# Ver el registro, caducar rumores viejos y aprobar
python src/noticias.py listar
python src/noticias.py expirar --dias 14
python src/noticias.py aprobar N0001

# Armar un borrador de guion
python src/guion.py noticiero --nota N0001
python src/guion.py encaja --nota N0001
python src/guion.py pizarra --tema "Por qué el Arsenal presiona tan arriba"
python src/guion.py historia --tema "El Ajax de Cruyff"
```

El registro vive en `data/noticias.json` (queda versionado en el repo, como bitácora) y los borradores se guardan en `output/guiones/`.

## Identidad visual

Logo, paleta, tipografía, semáforo de la verdad y estilo de pizarra: [`marca/MARCA.md`](marca/MARCA.md). Todo se genera con `python src/marca.py`.

## Radar de noticias (automático)

Todos los días a las 07:40 (hora de Ciudad de México), el workflow `radar.yml` revisa titulares RSS del fútbol europeo, fichajes incluidos, y los agrega al registro como **rumor** (si la redacción es condicional) o **reportado**. Nunca los agrega como confirmados ni duplica notas. Nada se publica: tú eliges qué trabajar con `python src/noticias.py listar`.

Para correrlo a mano: `python src/radar.py --dry-run`.

## Episodios

Cada episodio vive en `episodios/<fecha>-<formato>-<tema>/` con su `guion.md` y un `episodio.py` que genera el video y la miniatura con el motor `src/video.py`.

- **Piloto:** [`episodios/2026-12-encaja-richarlison/`](episodios/2026-12-encaja-richarlison/), "¿Encaja o no encaja?" sobre Richarlison y el Manchester United.

## Voz

Cada episodio tiene una frase por escena (`NARRACION` en su `episodio.py`). Hay dos formas de ponerle voz:

0. **HeyGen Voice (la elegida, dic 2026):** la voz más natural que probamos. API de prepago (se recarga desde 5 USD; un Short de 50 s cuesta centavos). Requiere el secreto `HEYGEN_API_KEY` y la variable `HEYGEN_VOZ` con el `voice_id`; el workflow imprime las voces en español disponibles. Velocidad opcional con `HEYGEN_VELOCIDAD` (0.75–1.25, por defecto 1.05).
0. **Voz de Azure (alternativa gratis):** voces neuronales mexicanas de Microsoft, gratis hasta 500 mil caracteres al mes (plan F0). Requiere los secretos `AZURE_SPEECH_KEY` y `AZURE_SPEECH_REGION` en GitHub. La voz se cambia con la variable `AZURE_VOZ` (por defecto `es-MX-JorgeNeural`); el workflow imprime la lista de voces mexicanas disponibles.
1. **Otras voces sintéticas (gratis):** en GitHub ve a **Actions → "Once Ideal · Episodio con voz" → Run workflow** y elige el motor. Genera la narración con Piper (voz mexicana `es_MX-claude-high`), alarga cada escena si la frase no cabe para que la voz nunca se corte ni se acelere, y deja en **Artifacts** el MP4 con voz, la pista `.wav`, los subtítulos `.srt` y la miniatura.
2. **Tu propia voz:** graba cada frase como `salida/voz/00_intro.wav`, `01_titular.wav`… (la lista está en el guion) y corre `python <episodio>/episodio.py --voz-grabada`. El video se ajusta igual a tus tiempos.

Para la descripción en YouTube con voz sintética, agrega: "Voz sintética: Piper es_MX-claude-high (dataset Apache-2.0)".
