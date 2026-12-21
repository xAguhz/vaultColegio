---
tags: [trabajo, cnc]
tp: TP3
piezas: [alfil, reina, rey]
estado: aprobado
fecha_aprobado: 2026-12-16
---
# TP3: alfil, reina y rey (herramientas en par)

TP de un alumno del curso Completacarrera. Ver [[TP Completacarrera - Rey, Alfil y Reina]]. **Aprobado por el profe el 2026-12-16.**

## Piezas y medidas principales
- Barra Ø30 × 130, base Ø26, tres piezas con la misma base.
- **Largos:** alfil 84 mm, reina 77,5 mm, rey 84 mm.
- **Base común** (del cuello hacia el plato): cuello Ø13, cono hasta Ø26 en 13 mm, 6 mm a Ø26, panza R3 convexa (G03, diámetro máximo 28,7), 5 mm a Ø26 y chaflán 1,5 × 45° (Ø26 a Ø23). Largo de la base 30,5 mm.
- **Rey:** redondeos R1 en las aristas vivas exteriores y bola R2,5 en la punta ("Redondeos R1" en el rótulo).
- **Alfil:** arco debajo del anillo R3,5.
- **Tiempos WinUnisoft tras el último cambio (2026-12-16, 0 colisiones):** alfil 38:13, reina 35:56, rey 41:23.

## Decisiones propias de este TP
- **T0505 corta solo bajando en X:** cada bajada es un G94 propio que arranca en su misma Z, sin líneas encadenadas que solo cambian Z. Paso en Z de 2,9 mm (cuchilla 3,05, solape 0,15), largo útil 13,6 mm de radio (80 % de 17 mm). Bajadas: alfil 20, reina 21, rey 27.
- Entre dos G94 seguidos va un solo `G00 X Z`; antes y después de cada ciclo hay un `G00 X Z`.
- Un solo F por herramienta (F0,1 en la T0505).
- Panza hacia afuera en la base (no ranura): pedido del alumno.
- Chaflán de 1,5 × 45° agregado a la base de las tres piezas.
- Compensación del radio de punta en el programa, esquinas vivas con G01 sin arcos chicos.
- Rincones vivos con la T0505 en el rey (Z-4, Z-8,5 y Z-28,6); el R1 del borde Ø13 no se toca.
- Refrentado desde X-1.6.
- Planos IRAM 4502, escala 1:1, ejes alineados en las tres vistas.

## Historial
- 2026-11-28: primera versión (rey, alfil, reina), compensación de punta. [[Bitácora#2026-11-28: TP Completacarrera, Rey, Alfil y Reina]]
- 2026-12-10: correcciones del profe (G94 en el ranurado, posicionamiento, redondeos del rey, cotas, ejes). [[Bitácora#2026-12-10: correcciones del profesor (G94, posicionamiento, redondeos, cotas y ejes)]]
- 2026-12-11: bajadas verticales G94 y planos IRAM; luego misma base que la reina; luego menos bajadas. [[Bitácora#2026-12-11: corrección del ranurado y planos según IRAM 4502]], [[Bitácora#2026-12-11: TP3, alfil y rey con la base de la reina]], [[Bitácora#2026-12-11: menos bajadas de la T0505 (TP3 y TP4)]]
- 2026-12-12: misma base con chaflán. [[Bitácora#2026-12-12: TP3, misma base en las tres piezas con chaflán]]
- 2026-12-13: ranura de la base pasa a panza R3. [[Bitácora#2026-12-13: TP3, la ranura de la base pasa a ser una panza hacia afuera]]
- 2026-12-14: sin compensación, después radios lisos; luego G94 en una tanda como la carpeta del curso (tiempos de más de una hora). [[Bitácora#2026-12-14: radios del plano sin compensación del radio de punta (TP2, TP3 y TP4)]], [[Bitácora#2026-12-14: radios lisos y bajadas separadas (TP2, TP3 y TP4)]], [[Bitácora#2026-12-14: avance y ranurado como en la carpeta del curso (TP3 y TP4)]]
- 2026-12-15: refrentado a X0 y rincones vivos del rey. [[Bitácora#2026-12-15 (5): refrentado hasta el eje y rincones vivos con la T0505]]
- 2026-12-16: la T0505 corta solo bajando en X; el tiempo baja de más de una hora a 36 a 41 min. [[Bitácora#2026-12-16: la T0505 corta solo bajando en X (TP3 y TP4)]]
- 2026-12-16: aprobado.

## Archivos
Las carpetas Piezas, Planos e Informes son solo locales.
- JSON: `Piezas/tp3_alfil.json`, `tp3_reina.json`, `tp3_rey.json`.
- Planos: `Planos/TP3 ALFIL/`, `TP3 REINA/`, `TP3 REY/`.
- WinUnisoft: `WinUnisoft/TP3 ALFIL/`, `TP3 REINA/`, `TP3 REY/`.
- Informes Word y capturas: `Informes/TP3 ALFIL/`, `TP3 REINA/`, `TP3 REY/`; hojas de proceso `Informes/hoja_proceso_TP3_*.png`, `procesos_TP3_*.png`.

## Entregas
- Última entrega, 2026-12-16: Google Docs actualizados en el mismo documento celda por celda (el programa está en una tabla de tres columnas y un borrado no cruza celdas); zip nuevo en Drive (el anterior renombrado "versión anterior"); archivos copiados al pendrive (programas e informes Word y PDF exportados de los Docs); mail con los 3 informes (docx y pdf), el zip y las imágenes de capturas.
- Entregas anteriores: 2026-12-09 (pendrive), 2026-12-11 y 2026-12-12/13 (Docs, zip, planos, mail), 2026-12-14 y 2026-12-15 (Docs, zip, mail).

## Pendientes
- Ninguno abierto. Aprobado.
