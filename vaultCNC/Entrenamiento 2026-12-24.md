---
tipo: entrenamiento
tags: [entrenamiento, control, herramientas]
---
# Entrenamiento del 2026-12-24

Qué se practicó, cómo se controló y qué quedó. Sigue la lógica **proceso → control → aprobación o reintento**.

> [!success] Resultado
> - Herramientas: **20 de 20** elecciones válidas, hechas por cinco agentes que solo tenían la guía y los catálogos, sin el selector.
> - Programas: 187 piezas inventadas, **0 mordidas**; 3 dejaron material de más en un valle en V y el control las frena.
> - **Corrección del mismo día:** otras 8 de esas 187 tenían una pasada de acabado demasiado honda y no estaban contadas. Ya no pasa (RG-18).
> - Capturas: **30 de 30** juegos de capturas pasan el control (10 piezas en 3 marcas).
> - Los programas aprobados no se tocaron. Vueltos a controlar, pasan.

## 1. Elegir la herramienta

| Vuelta | Proceso | Control | Resultado |
|---|---|---|---|
| 1 | Tres agentes eligen con la guía: Kennametal en SAE 1045, Sandvik en AISI 304, Mitsubishi en GG25 | Comparar con `elegir_herramienta.py` | 12 de 12 válidas. La guía tenía huecos: cómo leer el avance de ranurado, cómo elegir entre dos rompevirutas, otros materiales |
| 2 | Se corrige la guía. Dos agentes de un modelo más chico, con piezas nuevas: Mitsubishi en AISI 304, Kennametal en SAE 4140 | El mismo | 8 de 8 válidas. Se aclararon «pared más empinada», «pared recta» y GS o GM |

> [!note] Qué quiere decir «válida»
> Pasa todas las reglas del selector. No siempre es la primera opción: 12 de las 20 lo fueron. El control es nuestro propio selector, no un profesor ni una prueba de corte.

## 2. Buscar errores en la programación

| Vuelta | Proceso | Control | Resultado |
|---|---|---|---|
| 1 | 300 piezas inventadas por el generador | Material y filos | 207 posibles, 7 fallas → FS-4, FS-5, RG-16 |
| 2 | Generador corregido, 300 piezas nuevas | Los mismos | 187 posibles, 0 mordidas, 3 con sobrante de 0,48 a 0,84 mm. Faltó contar 8 con pasadas hondas |
| 3 | Errores puestos a propósito en programas buenos | Los controles de forma | Encontraron 1 de cada 3: 21 de 63 |
| 4 | Control nuevo de líneas, `control_programa.py` | Los mismos errores | 29 de 42; con RG-17, 21 de 27. Los que se escapan son movimientos que no dañan la pieza |
| 5 | Generador corregido otra vez (RG-18), las 187 y 32 piezas nuevas | `control_filos.py` con el límite de HC-9 | De las 187 fallaban 11 y ahora 3; de las 32, 4 y ahora 1. Las que quedan son valles en V |

La lección: **que la forma dé bien no alcanza**. Un avance, una velocidad o un corrector mal puestos no cambian el dibujo final.

## 3. Elegir la captura del manual
- Encontrar el texto no alcanza: puede ser otra fila u otro material (CI-16, CI-17).
- Cada captura lleva la fila marcada, la página y un resultado: PASA, REVISAR o NO PASA.
- El último control frenó las cuatro fichas del TP2 en Mitsubishi: el gráfico de avance salía cortado. Cada fila del gráfico es un asiento, así que ahora se marca la del asiento de la plaquita.
- REVISAR se resuelve mirando la imagen y anotándolo. Se miró una muestra, no todas.

## 4. Verlo más lindo
- **Ficha por pieza** (`ficha_herramientas.py`): silueta, cuatro tarjetas, barras con el rango del catálogo y el valor del programa, y los recortes del manual. Queda local.
- **Portada** en tarjetas y dos esquemas propios: [[00 Inicio]].

## Lo que no resuelve
> [!warning] Límites
> - Los valles en V muy cerrados dejan de 0,5 a 1,1 mm. El control lo frena, pero hay que resolverlo a mano.
> - Con Korloy no se puede completar el ranurado y con ISCAR no se puede completar nada: a los manuales les faltan datos.
> - Los controles no ven choques del porta. Eso se mira en WinUnisoft.
> - Los rangos leídos de un gráfico son aproximados.

Reglas nuevas: FS-4, FS-5, RG-16 a RG-18, HC-9 a HC-13, CI-16, CI-17 y PR-1 a PR-4 en [[Errores y correcciones]].
