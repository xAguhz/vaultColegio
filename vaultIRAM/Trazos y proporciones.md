# Trazos y proporciones

Medidas de los elementos de cada línea, en función del ancho **d** (ISO 128-20, tabla 3, que la IRAM 4502-20 adopta):

| Elemento | Largo |
|---|---|
| Punto | ≤ 0,5 d |
| Hueco | 3 d |
| Trazo corto | 6 d |
| Trazo (línea de trazos 02) | 12 d |
| Raya larga (líneas 04 y 05) | 24 d |

## Las que usamos (grupo 0,5)
| Línea | d | Patrón |
|---|---|---|
| 02.1 de trazos fina | 0,25 | trazo 3 · hueco 0,75 |
| **04.1 eje** | 0,25 | **raya 6 · hueco 0,75 · punto · hueco 0,75** (ciclo 7,5 mm) |
| 05.1 doble punto | 0,25 | raya 6 · hueco 0,75 · punto · hueco 0,75 · punto · hueco 0,75 |

> [!warning] Error frecuente
> El "trazo largo y trazo corto" con huecos grandes (por ejemplo 6 / 3 / 3 / 3, el *Center* de ASME o el CENTER de AutoCAD) **no** es la línea 04.1. En AutoCAD el equivalente es **ACAD_ISO04W100** con escala según el ancho.

Ver [[Reglas de uso]].
