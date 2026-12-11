# Once Ideal · Manual de marca

Todo se genera con `python src/marca.py`. Si cambias un color o una fuente en `src/marca.py`, cambia en todo el canal: logos, miniaturas, pizarras y rótulos.

![Hoja de marca](hoja-de-marca.png)

## Logo

- **Isotipo:** el círculo central y la línea de medio campo forman una "O" y una "I", y el balón queda al centro. Es original, no usa escudos ni marcas de terceros.
- **Logotipo:** el isotipo junto a "ONCE" en gis e "IDEAL" en naranja.
- Archivos: `isotipo.png`, `isotipo-naranja.png`, `logo-horizontal.png`, `logo-horizontal-transparente.png` y sus SVG.
- Para redes: `foto-perfil.png` (800×800) y `banner-youtube.png` (2560×1440; el logo queda dentro de la zona segura).

## Paleta

| Nombre | Hex | Uso |
|---|---|---|
| Noche | `#0B1F17` | Fondo |
| Césped | `#14523A` | Cancha, tarjetas |
| Gis | `#F2EEE3` | Texto, líneas de pizarra |
| Naranja balón | `#FF6A1F` | Acento, nuestro equipo en la pizarra, lo importante |
| Azul rival | `#4FB3FF` | Rival en la pizarra |

## Tipografía

- **Montserrat** Black/ExtraBold: títulos y rótulos, siempre en mayúsculas.
- **Inter**: texto, subtítulos y fuentes.
- Las dos tienen licencia SIL OFL, así que se pueden usar comercialmente sin pagar.

## Semáforo de la verdad

Cada noticia lleva en pantalla su estado con un color fijo:

| Estado | Color |
|---|---|
| RUMOR | `#FFB020` |
| REPORTADO | `#4FB3FF` |
| CORROBORADO | `#9BE564` |
| CONFIRMADO | `#2ECC71` |
| DESMENTIDO | `#FF4D4D` |
| EXPIRADO | `#8A9490` |

Es parte de la identidad: la gente debe saber de un vistazo qué tan segura es cada noticia.

## Pizarra

- Cancha verde con franjas y líneas en gis.
- Fichas naranjas para el equipo del que hablamos y azules para el rival.
- **Carrera** = flecha punteada en gis. **Pase** = flecha sólida en naranja.
- Si no hay datos reales de posiciones, la pizarra lleva el rótulo **"Ilustración táctica · posiciones no exactas"**. El motor (`src/video.py`) lo agrega con `aviso_ilustracion()`.

## Miniaturas

- Pizarra a la izquierda y texto a la derecha.
- La pregunta va en mayúsculas, con una franja naranja para el formato ("¿ENCAJA O NO?").
- Siempre lleva el rótulo de estado de la noticia.
- Sin fotos de jugadores. Se pueden agregar solo si son fotos con licencia.
