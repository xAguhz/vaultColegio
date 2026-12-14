# Aplicación en los planos de CNC

Desde el 2026-12-11 los planos de los TP de torno (`vaultCNC/herramientas`) cumplen la IRAM 4502-24 con **grupo 0,5**:

| Elemento | Línea | Ancho | Dónde se configura |
|---|---|---|---|
| Contornos visibles de las 3 vistas | 01.2 | 0,5 | `plano_freecad.py`, `LineWidth` de las vistas |
| Ejes de simetría y cruz de centro | 04.1 (raya 6 · 0,75 · punto · 0,75) | 0,25 | `linea_eje()` + estándar ISO de TechDraw (`lineas_iram()`) |
| Cotas, auxiliares y flechas de radio | 01.1 | 0,25 | `nueva_cota()` |
| Recuadro y contorno del rótulo | — | 0,7 | `rotulo_eest3_A4.svg` |
| Líneas internas del rótulo | — | 0,35 / 0,25 | `rotulo_eest3_A4.svg` |
| DXF/DWG | tipo `IRAM_04_1` en los ejes y código 370 (50 / 25 / 70 / 35) | | `rotulo_dxf.py` |

## Qué estaba mal antes
- FreeCAD 26 usa por defecto el estándar de líneas **ASME**: el eje salía 6 / 3 / 3 / 3 (raya y trazo corto con huecos de 3 mm). Se pasó al estándar **ISO 128-20** (`LineStandard = 2`).
- Contornos en 0,7 (grupo 0,7, para formatos grandes) con cotas en 0,25: no respetaba la relación 1:2.
- Líneas internas del rótulo en 0,7 (la IRAM 4508 pide 0,35 o menos).
- En el DXF el eje era un tipo propio 8 / 1,5 / 1 / 1,5 y las vistas no tenían espesor.

## Vistas alineadas
Las tres vistas comparten los ejes de simetría:
- la vista parada y la frontal tienen el mismo eje vertical;
- la frontal y la recostada tienen el mismo eje horizontal.

Si la cadena de largos no entra debajo de la vista recostada, el generador la pone arriba de la pieza para no bajar la escala.
