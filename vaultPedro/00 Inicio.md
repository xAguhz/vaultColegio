---
tags: [metrologia, inicio]
---
# Taller de Metrología y Control de Calidad (7° 1°, 2026)

Vault de **toda la materia de metrología** del año. Hubo dos clases de Classroom:
- **«2026 lab. de metrologia 7 1»**, del profe **Gustavo Flores** (marzo a mayo): actividades 1 a 4.
- **«Metrologia y Control de Calidad 2026»**, del profe **Pedro Azuaga** (junio a noviembre): TP 1 a 8.

**Para estudiar:** empezá por [[01 Resumen para el oral]].

## Material teórico (resúmenes de los apuntes)
1. [[Metrología y metrología dimensional]]: qué es medir, mensurable, magnitud, sistemas de medida.
2. [[Laboratorio de metrología]]: 20 °C, humedad, ISO 17025 y ISO 5725, dilatación.
3. [[Unidades SI y SIMELA]]: unidades de base, suplementarias, prefijos y reglas de escritura.
4. [[Errores de medición]]: sistemáticos y accidentales, exactitud, precisión, incerteza.
5. [[Patrones de medición]]: prototipo, primario, secundario, de taller; galgas Johansson.
6. [[Instrumentos de medición]]: comparador, calibre, micrómetro, gramil, alesámetro, goniómetro, rugosímetro, proyector, MMC.
7. [[Ajustes y tolerancias]]: intercambiabilidad, tolerancia, juego y aprieto.

## Actividades del profe Flores (resueltas)
| Actividad | Tema | Estado en Classroom |
|---|---|---|
| [[Actividad 1 - Introducción a la metrología]] | Metrología dimensional, ISO 17025, SI | Asignada (sin entregar) |
| [[Actividad 2 - Determinación de errores]] | Errores, exactitud, precisión | Asignada (sin entregar) |
| [[Actividad 3 - Qué es medir]] | Historia, patrones, INTI, trazabilidad (resumen de un video) | Asignada (sin entregar) |
| [[Actividad 4 - Tolerancias parte 1]] | Intercambiabilidad, tolerancia, acoplamientos | Asignada (sin entregar) |

## TP del profe Azuaga
| TP | Tema | Estado |
|---|---|---|
| TP 1 a 4 | Entrega conjunta | Entregado |
| [[TP5 Mediciones experimentales]] | Incerteza, instrumento idóneo, método estadístico | Entregado |
| [[TP6 Calibre vernier]] | Lectura del calibre en mm y en pulgadas | Entregado (28/10) |
| [[TP7 Ley 19.511 y SIMELA]] | Ley de Metrología, SIMELA y SI | Entregado (24/11) |
| [[TP8 Patrones de medición]] | Patrones, galgas Johansson, cilíndricos | Entregado (24/11) |

## Fuentes (en Drive)
- **Flores:**
  - «Actividad 1», «2 metrologia dimensional», «Acondicionamiento de laboratorio de metrología»;
  - «metrologia act2» (técnicas vinculadas), «Actividad 2 errores», «DETERMINACIÓN DE ERRORES»;
  - «que es medir», «Actividad 4», «METROLOGÍA (4)» (ajustes y tolerancias).
- **Azuaga:**
  - apunte *Metrología dimensional* (F. Díaz del Castillo, FES Cuautitlán), METROLOGIA.pdf, cap. 1 a 8;
  - «3TP1 - Mediciones experimentales», «Calibre Vernier - Ejercicios»;
  - consigna del TP7 (Ley 19.511), cuestionario del TP8.

## Cómo se arma una entrega
1. Se escribe el TP en HTML simple en `Entregas/`. Esa carpeta no se sube al repo, porque tiene la carátula con datos personales.
2. Se convierte con `python3 herramientas/html2docx.py Entregas/tpN.html Entregas/tpN.docx "Pie de página"`.
3. Se sube el `.docx` a la carpeta de Drive «Metrologia y Control de Calidad 2026», que lo convierte en Google Docs y respeta el salto de página después de la carátula.
