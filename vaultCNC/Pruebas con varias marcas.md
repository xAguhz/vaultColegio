---
tipo: entrenamiento
tags: [entrenamiento, control, herramientas, catalogos]
---
# Pruebas con varias marcas

Las 13 piezas del TP2 al TP5 se hicieron de nuevo, en copias, con portas y plaquitas de Mitsubishi, Sandvik, Kennametal y Korloy. **Los programas entregados no se tocaron.**

> [!success] Resultado del 2026-12-24
> | 117 pruebas | |
> |---|---|
> | Pasan todos los controles | **69** |
> | Frenadas al elegir (el catálogo o la forma no sirven para esa pieza) | 36 |
> | Frenadas al controlar el programa (queda material sin cortar) | 12 |
> | WinUnisoft | **69 de 69 con 0 colisiones y 0 errores** |

> [!tip] Qué conviene
> **Plaquita de 35° (V35) para terminar.** Con V35 salió bien en 63 de 65 pruebas; las otras 2 fueron por una cuchilla de 4 mm en un canal de 3,5. Con 55° (D55) salió bien en 6 de 52: no entra en los cuellos.

## Los nueve juegos

| Juego | Desbaste T0101 | Acabado T0303 / T0404 | Ranurado T0505 | Pasan |
|---|---|---|---|---|
| Mitsubishi V35 | DCLNR2020K12 + CNMG120408-RP | PVJNR/L2020K16 + VNMG160404-LP | GYHR2020K00-M25R, lama GYM25RA-F20 + GY2M0300F020N-GS (3 mm) | 13 de 13 |
| Kennametal V35 | DWLNR2020K06KC04 + WNMG060408RP | DVJNR/L2020K16KC04 + VNMG160404FP | A4SMR2020K0317 + A4G0305M03U04GMN (3,05 mm) | 13 de 13 |
| Sandvik V35, 3 mm | DCLNR2020K12 + CNMG120408-PR | DVJNR/L + VNMG160404-PF, o SVJBR/L + VBMT160404-PF / -PM | RF123G20-2020B + N123G2-0300-0002-GF | 13 de 13 |
| Sandvik V35, 4 mm | igual | igual | RF123H25-2020BM + N123H2-0400-0004-GF | 12 de 13 |
| Korloy + Mitsubishi | DCLNR2020-K12 + CNMG120408-VM | DVJNR/L + VNMG160404-VL, o SVJCR/L + VCMT160404-MP | GYHR2020K00-M25R, lama GYM25RA-G25 + GY2M0400G020N-GS (4 mm) | 12 de 13 |
| Sandvik D55, 3 mm | DWLNR2020K06 + WNMG060408-PR | SDJCR/L2020K11 + DCMT11T304-PF | RF123G20-2020B + N123G2-0300-0002-GF | 2 de 13 |
| Mitsubishi D55, 2,5 mm | DWLNR2020K08 + WNMG080408-RP | DDJNR/L2020K11 + DNMG110404-LP | GYHR2020K00-M25R, lama GYM25RA-E20 + GY2M0250E020N-GM | 2 de 13 |
| Korloy + Sandvik D55 | DWLNR2020-K08 + WNMG080408-VM | SDJCR/L2020-K11 + DCMT11T304-MP | RF123G20-2020B + N123G2-0300-0004-GF | 2 de 13 |
| Kennametal D55 | — | — | A4G R0,2 | 0 de 13 |

- En Kennametal D55 la plaquita de ranurar de R0,2 pide bajar a F0,07, y el curso usa F0,1 (HC-10).
- Con D55 salen la torre del TP2 y el rey del TP3 (Mitsubishi, Sandvik y Korloy).
- El juego Sandvik D55 empezó con cuchilla de 2 mm. WinUnisoft marcó choque del mango al tronzar: el porta RF123E15 llega a 15 mm y hacen falta 15,5 (HC-17). Se cambió por la de 3 mm.

## Qué marca alcanza sola

| Marca | Torneado | Ranurado | ¿Sola? |
|---|---|---|---|
| Kennametal, Mitsubishi, Sandvik | sí | sí | **Sí** |
| Korloy | sí | El catálogo no da anchos, profundidad, avance ni código completo del porta | No: se completó con otra marca |
| ISCAR | No hay portas ni opción de desbaste y acabado | parcial | No |

En los tres primeros, el porta de torneado de 20×20 tiene la misma cota F = 25 mm.

## Cómo se controló

1. `elegir_herramienta.py` elige con las diez reglas.
2. Se genera el programa.
3. `control_filos.py` y `control_programa.py`.
4. Se miden las pasadas y los avances del programa y **se repiten las diez reglas**. En 12 pruebas la plaquita no cumplió; se eligió otra y pasó en la segunda vuelta (HC-15).
5. WinUnisoft.

Comando: `herramientas/probar_marcas.py <salida> <pieza.json> --juegos san-v,mit-v`.

> [!warning] Límites
> - Velocidades: 150, 200 y 120 m/min, las del curso; en Mitsubishi, 180 y 210 en torneado (el mínimo de su rango). En Sandvik queda muy por debajo del valor de tabla.
> - En el simulador, el mango lleva separaciones aproximadas, menores que las reales (2,5 mm en T0303/T0404, contra 5 mm del porta).
> - No se probó en el torno.

Errores que aparecieron: FS-6, RG-19, HC-15, HC-16 y HC-17 en [[Errores y correcciones]]. Ver también [[Entrenamiento 2026-12-24]] y [[Elegir herramienta desde el plano]].

> [!success] Repetido el 2026-12-25
> El simulador por lotes podía dar un «OK» falso (SW-10 y SW-11), así que se simularon de nuevo las 69 pruebas con el control corregido: **69 de 69 con 0 colisiones**, y las siluetas a 0,24 mm del plano o menos.
