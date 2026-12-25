---
tags: [trabajo, cnc]
tp: TP5
piezas: [rey, alfil, peón]
estado: en espera
fecha_aprobado: 
---
# TP5: rey, alfil y peón

TP de otro alumno, a partir de un croquis a mano. **En espera por decisión del usuario.** Sin aprobación.

## Piezas y medidas principales
- La base mide 208 px en el croquis y se tomó como Ø26 (8 px por mm). Resto medido fila por fila.
- **Largos:** rey 83,5 mm, alfil 72,5 mm, peón 65,5 mm. Diámetro máximo Ø28,5 (borde de la corona del rey), dentro de la barra Ø30.
- **Base común** (del cuello): Ø19 × 1,5, Ø21 × 1, disco Ø26 con dos R1,5 (4,5 mm), ranura en V hasta Ø23 (chaflán de 1,5 mm), Ø26 × 3,5. Largo de la base 12 mm.
- **Rey:** punta en cono desde Ø1, cúpula R17, corona en punta, copa y cuello cóncavo R80.
- **Alfil:** bola R2,5, mitra, anillo, collar con diagonales, cuello Ø8,5.
- **Peón:** botón Ø4, bola R11, collar R1,5, cuello Ø12, empalme R4. Las piezas se nombraron por la forma.
- **Tiempos WinUnisoft (2026-12-15, 0 colisiones):** rey 49:02, alfil 43:37, peón 48:20.

## Decisiones propias de este TP
- Programas en modo par con las reglas del TP3 y TP4 de ese día: G94 de la T0505 con F0,1, `G00 X Z` antes y después de cada ciclo, un avance por herramienta, refrentado desde X-1.6, rincones vivos con la T0505. 5 operaciones: T0101, T0505, T0303, T0404 y tronzado.
- Sobrante máximo 0,45 mm en el fondo vivo de la ranura en V de la base (el radio de la plaquita no llega).
- Cota de radio grande (R80) con `lineNumber` en FreeCAD 26.x.

## Historial
- 2026-12-15: planos (PDF y DWG) desde el croquis, enviados por mail. [[Bitácora#2026-12-15 (6): planos del TP5 (rey, alfil y peón) desde un croquis]]
- 2026-12-15: programas e informes de las tres piezas. [[Bitácora#2026-12-15 (7): TP5, programas e informes (rey, alfil y peón)]]
- 2026-12-16: el arreglo de la T0505 (una bajada por G94) se aplicó solo a TP3 y TP4. [[Bitácora#2026-12-16: la T0505 corta solo bajando en X (TP3 y TP4)]]
- 2026-12-25: programas e informes rehechos con una bajada por G94. Pasan los dos controles. Tiempos: rey 42:58, alfil 37:47, peón 35:03; 0 colisiones y silueta a 0,24 mm o menos. [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]]

## Archivos
Las carpetas Piezas, Planos e Informes son solo locales.
- JSON: `Piezas/tp5_rey.json`, `tp5_alfil.json`, `tp5_peon.json`.
- Planos: `Planos/TP5 REY/`, `TP5 ALFIL/`, `TP5 PEON/`.
- WinUnisoft: `WinUnisoft/TP5 REY/`, `TP5 ALFIL/`, `TP5 PEON/`.
- Informes: `Informes/TP5 REY/`, `TP5 ALFIL/`, `TP5 PEON/`; `Informes/hoja_proceso_TP5_*.png`. Capturas de proceso en `sc_esq/TP5_*`.

## Entregas
- 2026-12-15: planos por mail al alumno. Después, carpeta propia en Drive con los Docs, los planos y el zip de WinUnisoft, y mail con los informes Word y PDF, el zip y las capturas.
- No está en el pendrive.

## Pendientes
- Lo enviado al alumno el 2026-12-15 es la versión vieja, con G94 encadenados. La corregida está en el vault y no se mandó.
- Esperar la orden del usuario para retomar.
