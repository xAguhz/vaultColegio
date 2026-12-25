---
tags: [trabajo, cnc]
tp: DPM3
piezas: [16 ejercicios de programación]
estado: entregado
fecha_aprobado: 
---
# DPM III: continuidad pedagógica y ejercicios de programación

Dos cuadernillos del profe para 6.° año, que un alumno de 7°1 hace completos: 20 ejercicios, 16 con programa. Ver [[DPM III - Continuidad pedagógica y ejercicios de programación]]. Sin fecha de aprobación en la bitácora.

## Piezas y medidas principales
- Continuidad pedagógica: 10 ejercicios (coordenadas absolutas e incrementales, Vc y N, cilindrados y frenteados con G01, T0101 y T0202, radios R5 y R6 con G03).
- Ejercicios de programación: 10 ejercicios (G90/G94, cono, ranurado con G94, perforado con picado, G71/G72, G70, G75, G74 y G76).
- Torno Apolo hasta 4000 rpm.

## Decisiones propias de este TP
- Cambio de herramienta con `G00 X150 Z100`, sin G28 (la consigna no lo usa).
- En G90 y G94 solo va la coordenada que cambia; F solo cuando cambia.
- Desbaste con "caja" de 1 mm en diámetro y 1 mm en Z.
- S máximo 4000: si el cálculo da más, se programa S4000 y el informe lo explica.
- Broca con desgaste `_DesgR = -D` para que el agujero salga centrado.
- G00 en diagonal reemplazado por subir a un X seguro, mover en Z y bajar.

## Historial
- 2026-11-28: se crean los dos cuadernillos; errores de G00, .ERR, rpm, ciclos y ejercicio 5. [[Bitácora#2026-11-28: DPM III, continuidad pedagógica y ejercicios de programación]]
- 2026-11-30: broca descentrada, corregida. [[Bitácora#2026-11-30: DPM III, broca descentrada]]
- 2026-12-01: sin G28, programas más limpios, archivos renombrados `Ejercicio NN`. [[Bitácora#2026-12-01: DPM III, sin G28 y nombres claros]]
- 2026-12-04: DWG y zip de proyectos (16 ejercicios). [[Bitácora#2026-12-04: planos en DWG y proyectos de WinUnisoft en Drive]]

## Archivos
Las carpetas Piezas, Planos e Informes son solo locales.
- Proyectos: `WinUnisoft/DPM3 CP/` y `WinUnisoft/DPM3 EJ/` (`Ejercicio NN.nc`, `.prj`, `.txt`, `.wmf`).
- Informes PDF: `Informes/DPM3/`.
- Herramientas: `herramientas/ejercicios_dpm3.py`, `proyecto_wus.py`, `informe_dpm3.py`, `sim_lote.py`.

## Entregas
- 2026-11-28 a 2026-12-01: los dos informes en la carpeta de Drive del alumno, con PDF; 2026-12-04: zip con los 16 ejercicios.
- No está en el pendrive.

## Pendientes
- Ejercicios 9 y 10: el G76 da aviso de colisión porque la rosca termina en pleno material. Con el Z final dentro de la garganta da 0 (corregido el 2026-12-25 en copias; lo entregado no se tocó). Ver [[Roscado G76]].
