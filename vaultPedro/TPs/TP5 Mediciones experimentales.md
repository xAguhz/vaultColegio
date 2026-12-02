---
tags: [metrologia, tp, incerteza]
---
# TP5: Mediciones experimentales (longitud de una pista y tiempo de una bolita)

Clase de Pedro Azuaga, entregado. La consigna es «3TP1 - Mediciones experimentales»: medir el largo de una pista con varios instrumentos y el tiempo que tarda una bolita en recorrerla, y analizar la **incerteza**. Teoría en [[Errores de medición]]. Volver a [[00 Inicio]].

## Respuestas conceptuales
- **Patrón propio:** se elige un objeto (por ejemplo, un lápiz) y se lo subdivide a ojo en mitades y cuartos. La pista mide (8,50 ± 0,50) lápices.
- **Instrumento idóneo:** la **cinta métrica**. Su alcance de 5 m cubre toda la pista de una sola vez, así que no hay que trasladarla.
- **Si el alcance no alcanza**, cambian las condiciones de medición: hay que **reiterar** el instrumento, y en cada traslado se acumulan errores de posición.
- **Un instrumento flexible sin fijar** sobre algo rígido se pandea o se deforma, y la lectura cambia.
- **Los bordes de la pista** inciden si están rotos, gastados o más altos que el instrumento.
- **Condiciones óptimas:** cuando la **menor división** del instrumento es la única fuente de incerteza.
- **Comparar intervalos:** la medición en «lápices» no se puede comparar sin convertirla a cm. Para comparar, los ejes tienen que tener el **mismo origen y la misma escala**.
- **Repetir la medición** sirve para el **tiempo**, porque el tiempo de reacción cambia en cada intento. **No sirve para la longitud**, porque es fija y el mismo método da siempre la misma lectura.
- **Las 10 repeticiones** se hacen en las **mismas condiciones**, para que la variación sea solo aleatoria.
- **Valor representativo:** el **promedio**.
- **Para hallar la distancia al promedio:** el **valor absoluto de la diferencia**, |tᵢ − t̄|.
- **¿Cuenta la menor división en el método estadístico?** Sí: la incerteza nunca puede ser menor que la menor división del instrumento.

## Resultados (datos de la simulación, recalculados)
| Medición | Resultado | Incerteza relativa |
|---|---|---|
| Con el patrón (lápiz) | (8,50 ± 0,50) lápices | 0,059 |
| Regla en pulgadas, con traslados | (43,0 ± 1,0) in ≈ (109,2 ± 2,5) cm | 0,023 |
| Regla de 20 cm, 10 traslados | (109,4 ± 0,6) cm | 0,0055 |
| Cinta métrica | (109,2 ± 0,2) cm | **0,0018**, la más precisa |
| Tiempo, una sola medición | (1,15 ± 0,20) s | 0,17 |
| Tiempo, promedio de 10 | (1,16 ± 0,12) s | **0,10**, la más precisa |

- Los intervalos en cm se superponen entre 109,0 y 109,4 cm, así que las mediciones **coinciden**.
- La más precisa es la de la **cinta métrica**, porque no necesitó traslados.
- En el tiempo, **promediar baja la incerteza relativa** (0,10 contra 0,17).

> **Revisión de la versión entregada:** tenía algunas cuentas mal. Para el oral, conviene saberse los valores corregidos.
> - La cinta figuraba como ±0,2 en la tabla, pero en la cuenta se usó 0,4.
> - La regla en pulgadas daba 39,187 in, que son unos 99,5 cm, y no coincidía con las otras mediciones.
> - La zona común figuraba como «199–200 cm».
> - Las incertezas relativas del tiempo estaban mal: 0,0465 y 0,0257, cuando son **0,17 y 0,10**.
>
> La conclusión era correcta.
