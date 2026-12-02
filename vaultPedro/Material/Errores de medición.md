---
tags: [metrologia, errores, incerteza]
---
# Errores de medición e incerteza

Fuentes: apunte «Determinación de errores» (profe Flores), apunte *Metrología dimensional* (cap. 2.2) y TP de mediciones experimentales. Volver a [[00 Inicio]].

## Idea central
- Toda medición está afectada por **imprecisiones**: las del aparato y las de nuestros sentidos.
- Por eso **nunca se conoce el valor exacto**. Lo que se busca es acotar los **límites** dentro de los cuales está.
- Una medida puede ser:
  - **directa:** se compara la magnitud con el patrón o el instrumento;
  - **indirecta:** se calcula con una fórmula a partir de otras medidas. Por ejemplo, la velocidad, como distancia sobre tiempo.

## Clasificación de los errores
**Error** = diferencia entre el **valor verdadero** y el **valor medido**.

| Tipo | Cómo se comporta | Subtipos o causas | ¿Se corrige? |
|---|---|---|---|
| **Sistemático** | Es **constante** en todo el proceso: afecta a todas las mediciones de la misma manera y en el mismo sentido. | **Instrumental** (mala calibración, error de cero), **personal** (por ejemplo, un problema de visión), **de método** (un método que no sirve para esa medición). | Sí: con calibración o con un factor de corrección. |
| **Accidental (aleatorio)** | Varía entre una medición y otra, no se reproduce y sus causas no se controlan. Hay tantas desviaciones positivas como negativas. | Fluctuaciones del ambiente, del operador o del tiempo de reacción. | No se corrige, pero se reduce **repitiendo y promediando** (estadística). |

### Causas de error según el apunte de Pedro (cap. 2.2)
- **Del aparato:**
  - defectos de construcción (se compensan con un factor de corrección del fabricante);
  - juegos, falta de rectitud, falta de alineación;
  - deformación por desgaste o deformación elástica.
- **Del operador:**
  - **paralaje** (no mirar perpendicular a la escala);
  - **exceso de fuerza** al medir (aplasta las superficies de contacto);
  - **mala posición** del instrumento (tiene que estar perpendicular o paralelo a la superficie que se mide).
- **Del ambiente:** temperatura, humedad, polvo y vibraciones. Ver [[Laboratorio de metrología]].

## Exactitud, precisión y sensibilidad
| Concepto | Definición | En una frase |
|---|---|---|
| **Exactitud** | Grado de concordancia entre el valor **verdadero** y el **medido** | «Le pega al centro» |
| **Precisión** | Grado de concordancia entre **varias mediciones** de lo mismo, en las mismas condiciones | «Los tiros quedan agrupados» |
| **Sensibilidad** | **Valor mínimo** que el aparato puede detectar. En la práctica, se toma la **menor división** de la escala. | «Lo más chico que ve» |

- La exactitud **implica** precisión, pero **no al revés**: un aparato puede ser muy preciso y poco exacto si tiene un error sistemático, como un error de cero.
- Es más fácil conocer la precisión de un aparato que su exactitud.

## Error absoluto y error relativo
- **Error absoluto:** Δx = x − x₀ (medido menos verdadero). Tiene **unidades**.
- **Error relativo:** ε = Δx / x₀. **No tiene unidades**; se suele dar en porcentaje (× 100).
- **Expresión correcta de una medida:** **x ± Δx, con unidad**. Por ejemplo, (25,40 ± 0,02) mm.
- **Por qué importa el relativo:** 1 mm de error en 10 m es una medición excelente (0,01 %); 1 mm en 10 mm es pésima (10 %).

## Incerteza (TP de mediciones experimentales)
- Una medición siempre es un **intervalo**, no un punto. La **incerteza** es el ancho de ese intervalo, el rango donde con seguridad está el valor real.
- **Resultado = valor representativo ± incerteza, con unidad.**
- Las **condiciones óptimas** se dan cuando la **menor división** del instrumento es la única fuente de incerteza.
- La **medición más precisa** es la de **menor incerteza relativa** (e = ε / valor).
- **Método de máxima desviación:**
  - el valor representativo es el **promedio**;
  - la incerteza es la distancia |xᵢ − promedio| más grande;
  - nunca puede ser menor que la menor división del instrumento.
- Dos mediciones **coinciden** si sus intervalos se superponen.
- La incerteza es de la **medición**, no del instrumento, y no es una equivocación.

Ver [[TP5 Mediciones experimentales]] y [[Actividad 2 - Determinación de errores]].
