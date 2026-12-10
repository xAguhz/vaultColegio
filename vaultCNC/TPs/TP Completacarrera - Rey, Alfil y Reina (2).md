---
tags: [cnc, tp, ajedrez]
fecha: 2026-11-29
---
# TP Completacarrera: Rey, Alfil y Reina (segundo alumno)

Otro alumno del curso Completacarrera pasó un croquis a mano con un rey, una reina y un alfil. Se hizo con el mismo flujo y las mismas herramientas en par que [[TP Completacarrera - Rey, Alfil y Reina]]: compensación del radio de punta y coordenadas a 0,1 mm.

## Medidas
El croquis del rey trae cotas reales (Ø40, Ø30, Ø36, Ø12, 20, 55, 15 y 10). Con la barra de Ø30 x 130 todo se escaló con factor 0,65, así que la base queda en Ø26. La reina y el alfil no traen cotas (solo el "40" del cuello de la reina), por eso se midieron en el croquis con la misma escala.

| Pieza | Largo | Perfil (de la punta a la base) |
|---|---|---|
| Rey | 72 | cruz: disco Ø7, cuello Ø4 × 3,5, disco Ø8 → cono a Ø22 → anillo semicircular R2 (Ø26) → cono a vástago Ø19,5 → cono a base Ø26 con garganta R3 |
| Alfil | 74 | bola R2,5 → cono a Ø24 → corona con garganta R2,5 → empalme R6 a vástago Ø12 → empalme R7 a la base común |
| Reina | 75 | punta cónica → Ø5 → cono a corona Ø18 con garganta R3 → cono a vástago Ø10 → empalme R8 a la base común |

**Base común (2026-12-10):** a pedido del alumno, las tres piezas tienen la misma base, la del rey: disco Ø26 × 3,5, garganta R3 (6 mm, fondo Ø20) y disco Ø26 × 3,5 (13 mm en total). El rey no cambió. En el alfil se sacó la ranura recta; en la reina, el anillo semicircular. El vástago de la reina termina en Z-54, igual que el del alfil.

Decisiones para que se pueda tornear:
- **Cruz del rey:** el croquis tiene un cuello muy fino. Se dejó de 3,5 mm de ancho, para que entre la cuchilla de 3,05.

## Resultados
- **Verificador:** sobrante máximo de 0,38 mm en los rincones de la reina (el radio del inserto) y exceso menor que 0,08 mm.
- **WinUnisoft:** las tres piezas simulan sin colisiones.

| Pieza | Tiempo en WinUnisoft |
|---|---|
| Rey | 17:04 |
| Alfil | 28:18 |
| Reina | 22:48 |

## Archivos
- `Piezas/tp4_*.json` (solo locales).
- `WinUnisoft/TP4 REY/`, `TP4 ALFIL/` y `TP4 REINA/`. En el simulador están en `Proyectos/TP4`.
