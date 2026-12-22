---
tags: [trabajo, cnc]
tp: TP4
piezas: [alfil, reina, rey]
estado: aprobado
fecha_aprobado: 2026-12-16
---
# TP4: alfil, reina y rey (herramientas en par)

TP de otro alumno del curso Completacarrera. Ver [[TP Completacarrera - Rey, Alfil y Reina (2)]]. **Aprobado por el profe el 2026-12-16.**

## Piezas y medidas principales
- Barra Ø30 × 130; el croquis del rey traía cotas y se escaló ×0,65 (base Ø26). Reina y alfil medidos en el croquis.
- **Largos:** rey 72 mm, alfil 74 mm, reina 75 mm (desde el 2026-12-10).
- **Base común** (la del rey): disco Ø26 × 3,5, garganta R3 (6 mm, fondo Ø20), disco Ø26 × 3,5.
- **Rey:** cruz con disco Ø7, cuello Ø4 × 3,5 (ancho para la cuchilla de 3,05) y disco Ø8.
- **Alfil:** dos anillos de 1,5 mm (Ø24).
- **Tiempos WinUnisoft tras el último cambio (2026-12-16, 0 colisiones):** alfil 46:32, reina 44:50, rey 31:38.

## Decisiones propias de este TP
- Mismo método de la T0505 que el TP3: solo bajadas en X, un G94 por bajada. Bajadas: alfil 20, reina 19, rey 18.
- **Base común del rey** en las tres piezas (pedido del alumno, 2026-12-10).
- **Filo secundario de las plaquitas** (T0101 a 5°, T0303 y T0404 a 52°): el generador acorta los tramos para que no coman los anillos del alfil ni los cantos. Rincones del fondo de ranura terminados con una segunda pasada de la T0303, por eso hay 6 operaciones.
- **Ranuras redondas R3:** la T0404 termina justo en el fondo y la T0303 baja justo ahí, para que no quede una raya en el fondo.
- **Rey:** refrentado hasta X0 (sin piquito en la cara de la punta); primera bajada de la T0505 en Z-5,5 para no dejar una pestaña de 0,05 mm.
- Compensación del radio de punta, esquinas vivas con G01.

## Historial
- 2026-11-29: primera versión (rey, alfil, reina). [[Bitácora#2026-11-29: TP Completacarrera, Rey, Alfil y Reina de otro alumno]]
- 2026-12-10: base común en las tres piezas. [[Bitácora#2026-12-10: base común en el TP de rey, alfil y reina (segundo alumno)]]
- 2026-12-11: bajadas verticales G94, planos IRAM, menos bajadas. [[Bitácora#2026-12-11: corrección del ranurado y planos según IRAM 4502]], [[Bitácora#2026-12-11: menos bajadas de la T0505 (TP3 y TP4)]]
- 2026-12-13/14: esquinas, radios lisos, avance y ranurado como la carpeta del curso (tiempos de 42 a 59 min). [[Bitácora#2026-12-14: radios lisos y bajadas separadas (TP2, TP3 y TP4)]], [[Bitácora#2026-12-14: avance y ranurado como en la carpeta del curso (TP3 y TP4)]]
- 2026-12-15: anillos del alfil y filo secundario; rincones con la T0303; punta del rey; raya en las ranuras R3; refrentado a X0. [[Bitácora#2026-12-15: anillos del alfil del TP4, filo secundario y capturas de la hoja de proceso]], [[Bitácora#2026-12-15 (2): rincones del fondo de ranura con la T0303]], [[Bitácora#2026-12-15 (3): punta del rey del TP4 y recorrido completo en las capturas]], [[Bitácora#2026-12-15 (4): raya en el fondo de las ranuras redondas (TP4)]], [[Bitácora#2026-12-15 (5): refrentado hasta el eje y rincones vivos con la T0505]]
- 2026-12-16: la T0505 corta solo bajando en X (tiempos 31 a 47 min). [[Bitácora#2026-12-16: la T0505 corta solo bajando en X (TP3 y TP4)]]
- 2026-12-16: aprobado.

## Archivos
Las carpetas Piezas, Planos e Informes son solo locales.
- JSON: `Piezas/tp4_alfil.json`, `tp4_reina.json`, `tp4_rey.json`.
- Planos: `Planos/TP4 ALFIL/`, `TP4 REINA/`, `TP4 REY/`.
- WinUnisoft: `WinUnisoft/TP4 ALFIL/`, `TP4 REINA/`, `TP4 REY/` (en el simulador: `Proyectos/TP4`).
- Informes y capturas: `Informes/TP4 ALFIL/`, `TP4 REINA/`, `TP4 REY/`; `Informes/hoja_proceso_TP4_*.png`, `procesos_TP4_*.png`.

## Entregas
- Última entrega, 2026-12-16: Google Docs actualizados en el mismo documento celda por celda; zip nuevo en Drive (el anterior renombrado "versión anterior"); archivos al pendrive; mail con los 3 informes (docx y pdf), el zip y las imágenes de capturas.
- Entregas anteriores: pendrive 2026-12-09; Docs, zip y mails 2026-12-10, 11, 13, 14 y 15 (el zip del 15 va hasta "versión anterior 4").

## Pendientes
- Ninguno abierto. Aprobado.
- Para saber: el rey entregado tiene la primera bajada en Z-5.5; el generador corregido da Z-5.55 (RG-13). Son 0,05 mm en el disco de la punta. No se cambia un programa aprobado sin pedido.
