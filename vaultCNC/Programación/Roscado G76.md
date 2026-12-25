---
tipo: referencia
tags: [programacion, ciclos, roscado, g76]
fuente: "Carpeta digital, páginas 94 a 104 y 118 a 125; Mitsubishi C006S G012 y G036"
---

# Roscado con G76

> [!abstract] En una línea
> El **G75** hace la garganta y el **G76** hace la rosca. Primero el G75, después el G76.

## Formato

```
T0707
G97 S1590 M3
G00 X24 Z5
G76 P020060 Q160 R0.05
G76 X16.48 Z-25 R0 P1760 Q320 F2.5
G00 Z100
```

| Línea | Letra | Qué es | En el ejemplo (M20 x 2,5) |
|---|---|---|---|
| 1.ª | `P 02 00 60` | Pasadas de terminación, salida de rosca, ángulo del filete | 2 pasadas, sin salida (hay garganta), 60° |
| 1.ª | `Q` | Profundidad **mínima** de pasada, en micras | 0,16 mm |
| 1.ª | `R` | Sobrematerial para la terminación | 0,05 mm |
| 2.ª | `X` | Diámetro del núcleo (fondo) | 16,48 |
| 2.ª | `Z` | Final: **adentro de la garganta** | la garganta va de Z-22 a Z-28 |
| 2.ª | `R` | Conicidad | 0: rosca cilíndrica |
| 2.ª | `P` | Altura del filete, en micras | (20 − 16,48) / 2 × 1000 = 1760 |
| 2.ª | `Q` | Primera pasada: el doble del Q mínimo | 0,32 mm |
| 2.ª | `F` | Paso | 2,5 |

Con rosca Whitworth el ángulo es 55: `P020055`.

## Cuentas

- **Altura del filete** = (Ø exterior − Ø núcleo) / 2.
- **Broca para rosca interior:** métrica = Ø − paso. Whitworth = Ø − 1,1328 × paso.
- **Arranque:** 2 pasos antes de la rosca, y un poco por encima del diámetro.
- **RPM:** siempre G97. Con Vc 100 m/min, N = 100 × 1000 / (π × Ø).
- **Garganta:** 2 pasos de ancho o más, con el fondo por debajo del núcleo.
- **Q mínimo:** altura / (pasadas + 1), con las pasadas de la tabla de abajo.

## Medidas usadas

| Rosca | Paso | Núcleo | Altura | Pasadas (Mitsubishi G036) |
|---|---|---|---|---|
| M10 | 1,5 | 7,89 | 1,055 | 6 |
| M12 | 1,75 | 9,54 | 1,23 | 8 |
| M14 | 2 | 11,19 | 1,405 | 8 |
| M16 | 2 | 13,19 | 1,405 | 8 |
| M20 | 2,5 | 16,48 | 1,76 | 10 |
| M24 | 3 | 19,78 | 2,11 | 12 |
| W 3/4" x 10 h | 2,54 | 15,80 | 1,625 | 10 |

El núcleo sale de las tablas de la carpeta (p. 95 y 96). La plaquita de perfil completo de Mitsubishi corta un poco menos hondo (por ejemplo 1,53 mm en paso 2,5): si se usa esa plaquita, la profundidad es la del catálogo.

## Herramienta

- **Exterior:** porta MMTER2020K16-C con plaquita MMT16ER del paso, grado VP15TF: Vc 100 (60 a 140) m/min en acero aleado. Llega a paso 3; para 3,5 o más va la plaquita 22ER con mango de 25.
- La altura de la cuchilla en el proyecto tiene que ser mayor que la del filete.
- El ejemplo de la carpeta (M30 x 3,5 a 2500 rpm) da Vc 236 m/min: es más que el máximo de esta plaquita.

## La regla que faltaba

> [!danger] La rosca tiene que terminar dentro de la garganta
> Si el `Z` del G76 termina en pleno material, WinUnisoft marca colisión. Durante un mes se anotó como «limitación con pasos de 4 mm o más» (DP-6) y no lo era: los ejercicios 9 y 10 dan 0 colisiones cuando el Z final cae dentro de la garganta, sin cambiar el paso. Si la pieza no lleva garganta, hay que programar la salida de rosca (el segundo par de dígitos de la `P`); eso no se probó.

Reglas RO-1 a RO-6 en [[Errores y correcciones#Ciclos fijos y roscado]]. Piezas hechas: [[Práctica con ciclos fijos y roscas]]. Ver también [[Ciclos G90 G94 G71 G72 G70 G74]].
