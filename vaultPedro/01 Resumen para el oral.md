---
tags: [metrologia, resumen, oral]
---
# Resumen para el oral de Metrología

Junta todo lo del Taller de Metrología y Control de Calidad 2026 (profes Gustavo Flores y Pedro Azuaga). Cada tema enlaza a su nota completa. Volver a [[00 Inicio]].

## Cómo encarar una pregunta del oral
1. **Definir** el concepto en una frase.
2. **Explicar** cómo funciona o para qué sirve.
3. **Dar un ejemplo del taller**: una pieza, un instrumento, un número.
4. **Conectarlo** con otro tema. Por ejemplo, de patrones se pasa a trazabilidad y al INTI, y de tolerancia, a calibre pasa / no pasa.

> **Hilo conductor de la materia:** medir es comparar con un patrón. Ninguna medición es perfecta, así que se informa con su incerteza. Los patrones forman una cadena trazable hasta el SI, que en la Argentina custodia el INTI y regula la Ley 19.511. En la fábrica, todo eso sirve para que las piezas caigan dentro de la tolerancia y sean intercambiables.

---

## 1. Metrología y medición ([[Metrología y metrología dimensional]])
- **Metrología:** la ciencia de las mediciones. Tiene una rama **científica** (patrones), una **industrial** (calibración) y una **legal** (comercio y salud).
- **Metrología dimensional:** todo lo que se mide en unidades de **longitud**, más los ángulos. Es clave para la **intercambiabilidad**.
- **Medir:** comparar con un patrón conocido y aceptado, con un método comprobable.
- **Mensurable** es lo que se mide; **magnitud**, el atributo; **medida**, el número de veces que entra la unidad; **medición**, la operación.

## 2. Laboratorio ([[Laboratorio de metrología]])
- **Temperatura de referencia: 20 °C ± 0,5 °C**, con humedad del **50 %**, buena iluminación y sin vibraciones ni polvo.
- **ISO/IEC 17025, apartado 5.1:** el laboratorio tiene que tener condiciones ambientales acordes a lo que mide. Esas condiciones dependen del **tipo de medición** y de la **exactitud** buscada.
- **ISO 5725-1:** exactitud = **veracidad** (error sistemático) + **precisión** (incertidumbre, según la GUM).
- **Dilatación:** ΔL = α · L · Δt. El acero tiene un α de 11,5 µm/(m·°C). Por eso la **mano caliente** también es una fuente de error.

## 3. Unidades y ley ([[Unidades SI y SIMELA]], [[TP7 Ley 19.511 y SIMELA]])
- **SI:**
  - 7 unidades de base: **m, kg, s, A, K, mol y cd**;
  - 2 suplementarias: **rad y sr**;
  - prefijos de **exa a atto**.
- **SIMELA:** el sistema legal argentino. Está formado por el SI más algunas unidades admitidas (litro, tonelada, hora, bar…). Lo establece la **Ley 19.511** (1972) y es obligatorio.
- **Ley 19.511:**
  - **Instrumento de medición:** todo aparato que sirva para contar o determinar valores (art. 6).
  - **Controles:** aprobación de modelo, **verificación primitiva**, **verificación periódica** y vigilancia de uso.
  - **Son obligatorios en:** el comercio, el control de mercaderías, los servicios, la valoración del trabajo y las reparticiones públicas.
  - **Sanciones:** multa de 1 a 4000 salarios mínimos (el doble si hay reincidencia) y **comiso** del instrumento.
- **Escritura:** «5 m» y no «5 mts.»; «kg» y no «Kg»; espacio entre el número y la unidad; coma decimal.

## 4. Errores e incerteza ([[Errores de medición]])
| | Sistemático | Accidental (aleatorio) |
|---|---|---|
| Comportamiento | Constante, siempre igual | Varía, se compensa |
| Causas | El instrumento (cero), el operador, el método | El ambiente y el pulso, imposibles de controlar |
| Qué se hace | Se **corrige** (calibrando) | Se **repite y se promedia** |

- **Exactitud:** cerca del valor verdadero. **Precisión:** mediciones agrupadas entre sí. **Sensibilidad:** lo mínimo que el instrumento detecta (la menor división).
- Un instrumento **preciso pero no exacto** es, por ejemplo, un calibre con **error de cero**.
- **Error absoluto:** Δx = x − x₀, con unidades. **Error relativo:** Δx / x₀, en porcentaje. Sirve para comparar mediciones de distinto tamaño.
- Una medición es un **intervalo**: **(valor ± incerteza) unidad**. La medición más precisa es la de **menor incerteza relativa**.
- **Errores del operador:**
  - **paralaje:** hay que mirar perpendicular a la escala;
  - **fuerza excesiva:** por eso el micrómetro tiene matraca;
  - **mala posición** del instrumento.

## 5. Patrones ([[Patrones de medición]], [[TP8 Patrones de medición]])
- **Por su precisión:** prototipo internacional (Pt-Ir 10 %) → **primario** (uno por país de la Convención del Metro) → **secundario** → **de taller** (solo para verificar instrumentos).
- **Por su forma:** de trazos, de **caras paralelas (galgas Johansson)**, de **extremos esféricos** (más de 150 mm) y **cilíndricos** (discos, tampones y anillos).
- **Galgas:**
  - medida válida a **20 °C**;
  - se apilan **hasta 5**;
  - se arman empezando por el último decimal: 37,425 = 1,005 + 1,42 + 5 + 30;
  - se cuidan con **gamuza y vaselina neutra**, y se tocan lo menos posible con la mano.
- **Trazabilidad:** la cadena ininterrumpida de calibraciones desde el instrumento del taller hasta el patrón nacional (**INTI**) y el SI.

## 6. Instrumentos ([[Instrumentos de medición]], [[TP6 Calibre vernier]])
| Instrumento | Tipo | Apreciación | Clave para el oral |
|---|---|---|---|
| **Calibre vernier** | Directo | 0,1 / 0,05 / **0,02 mm**; 0,001″; 1/128″ | **Apreciación = menor división de la regla / divisiones del nonio.** Mide exteriores, interiores y profundidad. |
| **Micrómetro** | Directo | **0,01 mm** (0,001 con nonio) | Tornillo de **paso 0,5 mm** y tambor de **50 divisiones**. La **matraca** da una fuerza constante. Rango de 25 mm. Se verifica el **cero**. |
| **Comparador de carátula** | Indirecto (diferencial) | 0,01 o 0,001 mm | Se pone a cero con galgas y se lee la diferencia. Sirve para la excentricidad y el ovalamiento. Necesita soporte y mármol. |
| **Alesámetro** | Indirecto | Igual que el comparador | Mide **interiores**. Se pone a cero con un anillo patrón. |
| **Calibres pasa / no pasa** | Indirecto, de medida fija | — | **Lado «pasa» = medida máxima del eje; lado «no pasa» = mínima.** |
| **Goniómetro, rugosímetro, proyector, MMC** | — | — | Ángulos, rugosidad (punta de diamante), perfiles 2D sobre una sombra ampliada, medición 3D con palpador |

- **Leer un calibre de 0,02:** 17 mm enteros + la línea 28 del nonio × 0,02 = **17,56 mm**.
- **Leer un micrómetro:** 7,5 mm en el cilindro + 23 divisiones del tambor × 0,01 = **7,73 mm**.
- **Cuidados comunes:** limpiar, verificar el cero, medir con fuerza suave, perpendicular, a 20 °C, y no usar el micrómetro trabado como si fuera un calibre.

## 7. Ajustes y tolerancias ([[Ajustes y tolerancias]], [[Actividad 4 - Tolerancias parte 1]])
- **Producción en serie + intercambiabilidad = normalización** (ISO 286).
- **Tolerancia** = medida máxima − medida mínima. Puede ser **dimensional** o **geométrica** (de forma o de posición).
- **Ajustes:**
  - **con juego:** el eje es menor que el agujero; sirve para girar y lubricar;
  - **con aprieto:** el eje es mayor; se monta a presión o con calor y queda solidario;
  - **indeterminado:** puede quedar con juego o con aprieto.
- **Por qué se acepta imprecisión:** porque ni el mecanizado ni la medición son perfectos. Por eso, además, se **achica** la tolerancia.

## 8. Mediciones experimentales ([[TP5 Mediciones experimentales]])
- El **instrumento idóneo** no siempre es el más preciso, sino el **adecuado al propósito**. Para la pista, es la cinta métrica, por su alcance.
- **Trasladar** un instrumento corto **acumula** incerteza.
- **Repetir y promediar** mejora la medición del **tiempo**, pero no la de una longitud fija.
- **Método de máxima desviación:** el valor es el promedio; la incerteza, la mayor |xᵢ − promedio|, y nunca es menor que la menor división.
- **Coinciden** dos mediciones cuyos intervalos se superponen.

---

## Preguntas probables y respuesta corta
| Pregunta | Respuesta en una línea |
|---|---|
| ¿Qué es medir? | Comparar una magnitud con otra de la misma especie tomada como unidad o patrón. |
| ¿Por qué 20 °C? | Porque los cuerpos se dilatan, y todos los instrumentos y patrones están ajustados a esa temperatura de referencia internacional. |
| ¿Diferencia entre exactitud y precisión? | Exactitud es acercarse al valor verdadero; precisión es repetir valores parecidos. Se puede ser preciso sin ser exacto (error de cero). |
| ¿Se puede eliminar el error? | No. El sistemático se corrige; el aleatorio se reduce promediando. Siempre queda una incerteza. |
| ¿Qué es la trazabilidad? | Poder relacionar una medición con el patrón nacional a través de una cadena ininterrumpida de calibraciones con incertidumbre conocida. |
| ¿Qué es el INTI? | El Instituto Nacional de Tecnología Industrial: el instituto nacional de metrología. Custodia los patrones y calibra. |
| ¿Qué es el SIMELA? | El Sistema Métrico Legal Argentino, de la Ley 19.511: el SI más algunas unidades admitidas. Es obligatorio. |
| ¿Para qué sirve un patrón de taller? | Para verificar instrumentos, nunca para medir piezas. |
| ¿Cuántas galgas se apilan? | Hasta 5, porque cada adherencia y cada galga suman error. |
| ¿Cómo se calcula la apreciación del calibre? | Menor división de la regla / divisiones del nonio. Por ejemplo, 1 mm / 50 = 0,02 mm. |
| ¿Por qué el micrómetro lee 0,01 mm? | Porque el paso del tornillo es 0,5 mm y el tambor tiene 50 divisiones: 0,5 / 50 = 0,01. |
| ¿Para qué es la matraca? | Para aplicar siempre la misma fuerza de medición y no deformar la pieza ni el instrumento. |
| ¿El comparador mide? | No: compara. Da la diferencia respecto de un patrón con el que se lo puso a cero. |
| ¿Qué es la tolerancia? | La diferencia entre la medida máxima y la mínima admitidas. |
| ¿Juego o aprieto? | Juego: el eje es menor y puede moverse. Aprieto: el eje es mayor y queda fijo. |
| ¿Qué pide la ISO 17025 en el 5.1? | Instalaciones y condiciones ambientales acordes al tipo de medición o ensayo. |

## Números para memorizar
| Dato | Valor |
|---|---|
| Temperatura de referencia | **20 °C** (± 0,5 °C) |
| Humedad del laboratorio | **50 %** |
| Prototipo del metro | Pt-Ir con **10 % de Ir**, 31 construidos |
| Diferencia de los primarios con el prototipo | ≤ **0,003 mm** |
| Galgas apiladas | máximo **5** |
| Varillas de extremos esféricos | más de **150 mm**, hasta 2 m |
| Dureza de los patrones de taller | **60–64 HRC** |
| Calibre | 0,1 / 0,05 / **0,02 mm**; error máximo ±0,02 mm hasta 300 mm |
| Micrómetro | paso **0,5 mm**, **50** divisiones; en pulgadas, 40 hilos y 25 divisiones |
| Acero | α = **11,5 × 10⁻⁶ /°C** |
| Metro (luz) | 1/**299 792 458** s |
| Segundo (cesio) | **9 192 631 770** períodos |
| Ley de metrología | **19.511** (1972) |
| Convención del Metro | **1875** |
