---
tags: [trabajo, cnc]
tp: TP2
piezas: [peón, alfil, reina]
estado: aprobado
fecha_aprobado: 2026-12-16
---
# TP2: peón, alfil y reina (herramientas en par)

TP de una alumna del curso Completacarrera. Nació como "TP Completacarrera, herramientas en par" (peón, alfil y torre); la torre se reemplazó por una reina el 2026-12-04. Ver [[TP Completacarrera - herramientas en par]]. **Aprobado por el profe el 2026-12-16.**

## Piezas y medidas principales
- Barra SAE 4140 Ø30 × 130, base Ø26. Herramientas: T0101, T0505, T0303, T0404 (DVJN derecha e izquierda). Solo códigos de los TP originales (G00, G01, G02, G03, G90, G96, M3, M30).
- **Peón:** largo 36,5 mm. Parte de arriba con bola, cuello y radio cóncavo R10; cuarto de círculo G02 R4 del cuello a Ø16,5 y desde ahí la base de la reina.
- **Alfil:** largo 43,25 mm. Mitra en punta, bola R4 (G03), cuello Ø10, collar con diagonales a Ø17; cuarto de círculo R3,25 a Ø16,5 y la base de la reina. Necesita T0404: 5 operaciones.
- **Reina:** largo 61 mm (medida en píxeles del plano de la alumna, base Ø26).
- **Base de la reina (común a las tres):** Ø16,5, escalón a Ø19 de 1,5 mm, cono hasta Ø26 en 4 mm, ranura en V hasta Ø23 (1,5 + 1,5 mm), Ø26 de 2,5 mm. Largo de la base 11 mm.
- Tiempos WinUnisoft (2026-12-15, 0 colisiones): peón 15:15, alfil 16:16, reina 19:34.

## Decisiones propias de este TP
- **Ranurado de la T0505 con G90** (campo `"ranurado": "g90"` en el JSON). El profe no quiere G94 en este TP. El ranurado ensancha con G90 de costado. Sigue así y fue aprobado, no hay que cambiarlo (los arreglos de la T0505 solo con bajadas son para TP3, TP4 y TP5).
- Los .nc salen idénticos a los entregados. El generador actual no reproduce línea por línea los .nc viejos, así que ante un cambio se parte del .nc y no se regenera todo.
- Base compartida entre las tres piezas, igual que la reina.
- Chaflán/ranura en V de la base (no hay panza como en el TP3).
- Sin la regla de ranuras con bajadas verticales; sin G94.
- Refrentado desde X-1.6 (la punta teórica llega al eje).

## Historial
- 2026-11-25: se crea el TP en par (peón, alfil, torre inventada). [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]]
- 2026-11-28: coordenadas a 0,1 mm y compensación del radio de punta. [[Bitácora#2026-11-28: coordenadas redondeadas (modo par)]]
- 2026-12-04: la torre se reemplaza por una reina; error del G00 de salida contra un anillo de 0,05 mm. [[Bitácora#2026-12-04: TP Completacarrera en par, la torre pasa a ser una reina]]
- 2026-12-07: planos de la reina rehechos (cotas apiladas, textos pisados). [[Bitácora#2026-12-07: planos de las reinas rehechos]]
- 2026-12-09: un solo F por comando; plano en la hoja de proceso. [[Bitácora#2026-12-09: un solo avance por comando en los programas]]
- 2026-12-10: pedido de no usar G94: vuelve el ranurado con G90. [[Bitácora#2026-12-10: TP2 vuelve al ranurado con G90]]
- 2026-12-11: peón y alfil rediseñados (R10, alfil abstracto, ejes IRAM) y luego con la base de la reina. [[Bitácora#2026-12-11: rediseño del peón y del alfil del TP2, ejes como línea de ejes]] y [[Bitácora#2026-12-11: TP2, peón y alfil con la base de la reina]]
- 2026-12-11: se aclara que las bajadas verticales no van en el TP2. [[Bitácora#2026-12-11: corrección del ranurado y planos según IRAM 4502]]
- 2026-12-13/14: esquinas sin arco y radios sin compensación probados; vuelve la compensación. [[Bitácora#2026-12-13: esquinas convexas en punta, sin arco de compensación (TP2, TP3 y TP4)]] y [[Bitácora#2026-12-14: radios lisos y bajadas separadas (TP2, TP3 y TP4)]]
- 2026-12-15: refrentado hasta el eje y capturas con el recorrido completo. [[Bitácora#2026-12-15 (5): refrentado hasta el eje y rincones vivos con la T0505]]
- 2026-12-16: aprobado.

## Archivos
Las carpetas Piezas, Planos e Informes son solo locales.
- JSON: `Piezas/tp2_peon.json`, `tp2_alfil.json`, `tp2_reina.json` (`tp2_torre.json` quedó de la torre reemplazada).
- Planos (PDF, DXF, DWG, FCStd): `Planos/TP2 PEON/`, `TP2 ALFIL/`, `TP2 REINA/` (`TP2 TORRE/` es la torre vieja).
- Proyectos WinUnisoft (.nc, .prj, .txt, .wmf): `WinUnisoft/TP2 PEON/`, `TP2 ALFIL/`, `TP2 REINA/`.
- Informes Word: `Informes/TP2 PEON/`, `TP2 ALFIL/`, `TP2 REINA/`.

## Entregas
- Drive: informes como Google Docs, planos PDF y DWG, zip de WinUnisoft. Los Docs se editaron siempre en el mismo documento, sin pisar lo que la alumna cambió. Última edición de Docs: 2026-12-15 (refrentado, capturas, zip nuevo; el anterior quedó como "versión anterior").
- Pendrive: primera copia 2026-12-09, reemplazos 2026-12-10. No se confirmó una copia posterior.
- Mail: planos e informes el 2026-12-11 y el 2026-12-15.

## Pendientes
- Ninguno de código. Si se vuelve a editar, mantener G90 en la T0505.
- Confirmar si el pendrive tiene la última versión (2026-12-15).
