---
tags: [metrologia, laboratorio, iso17025]
---
# Laboratorio de metrología

Fuentes: apunte *Metrología dimensional* (cap. 1.2 y 2.2.3) y texto «Acondicionamiento para metrología» (profe Flores). Volver a [[00 Inicio]].

## Requisito normativo
- Para que un laboratorio de metrología dimensional funcione de manera **óptima**, hay que **controlar las condiciones ambientales** y mantenerlas **estables en el tiempo**, dentro de rangos estrechos.
- Lo exige la norma **ISO/IEC 17025**, *Requisitos generales para la competencia de los laboratorios de ensayo y calibración*. En su **apartado 5.1** pide instalaciones y condiciones ambientales acordes al tipo de medición o ensayo que se hace.
- El acondicionamiento ambiental **depende del tipo de mediciones y del grado de exactitud** buscado. Por eso el proyecto del laboratorio parte de esos dos datos.

## Exactitud según ISO 5725-1
- **Exactitud = veracidad + precisión.**
  - La **veracidad** se relaciona con el **error sistemático**.
  - La **precisión** se relaciona con la **incertidumbre combinada**, que se evalúa con la **ISO GUM**.
- El **error sistemático** depende:
  - de la exactitud del equipamiento, de los **errores máximos admisibles** que declara el fabricante y de la **calidad de los patrones**;
  - de la **estabilidad de la temperatura** de referencia.

## Las cuatro condiciones del laboratorio (cap. 1.2)
| Condición | Valor o recomendación | Por qué |
|---|---|---|
| **Temperatura** | **20 °C ± 0,5 °C** (recomendación ISO R1). En la práctica alcanza con una variación de 1 °C. Se logra con aire acondicionado. | Todos los cuerpos cambian de tamaño con la temperatura, y los instrumentos están ajustados a 20 °C. |
| **Humedad** | Alrededor del **50 %** de humedad relativa | Con exceso de humedad, las piezas y los equipos se corroen. |
| **Iluminación** | Adecuada y sin calor directo sobre los equipos | Con mala luz, el operador se cansa y comete más errores. Las lámparas y el sol calientan las piezas. |
| **Sin vibraciones ni polvo** | Montaje elástico, o la sala en un subsuelo. Aire filtrado. | Las vibraciones desajustan los aparatos, y el polvo se deposita sobre las superficies de medición. |

Otras recomendaciones:
- Piso de material ahulado (linóleo), no de cemento, porque el cemento genera polvo.
- Mesas rígidas.
- Usar guantes o empuñaduras aisladas, porque el **calor de la mano** dilata los instrumentos y las galgas.

## Corrección por temperatura (cap. 2.2.3)
- Si la pieza y el patrón tienen el mismo coeficiente: **Lt = L20 · [1 + α (t − 20)]**.
- Variación de longitud: **ΔL = α · L · Δt**.
- Coeficientes α (×10⁻⁶ /°C):
  - acero: 11,5;
  - acero templado: 12;
  - aluminio: 22;
  - cobre: 16;
  - latón: 18;
  - invar: 1,3.
- **Ejemplo:** una pieza de acero de 100 mm medida a 25 °C mide 100 · 11,5×10⁻⁶ · 5 = **0,00575 mm** más, casi 6 µm. Con un micrómetro de 0,01 mm ya empieza a notarse.
- En las **mediciones relativas** (por comparación), lo importante es que la pieza y el patrón estén a la **misma** temperatura, aunque no sea 20 °C.

Ver [[Errores de medición]] y [[Metrología y metrología dimensional]].
