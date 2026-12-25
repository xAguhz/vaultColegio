---
tipo: índice
materia: Diseño y Procesamiento Mecánico (CNC)
curso: 6° 1° Electromecánica — EEST N°3, Padua
ciclo: 2025
actualizado: 2026-12-25
tags: [moc, cnc, torno]
cssclasses: [portada-cnc]
---

# vaultCNC: programación de torno CNC

Del plano a la pieza simulada: piezas de ajedrez en torno CNC, con **WinUnisoft** y control Fanuc. Vault de **Diseño y Procesamiento Mecánico** de la EEST N°3.

> [!tablero] Tablero
> > [!example] Quiero hacer una pieza
> > 1. [[Procedimiento para IA (STE100)|Procedimiento paso a paso]]
> > 2. [[Elegir herramienta desde el plano]]
> > 3. [[01 Método de trabajo]]
>
> > [!abstract] Quiero entender el programa
> > - [[Estructura de un programa]]
> > - [[Códigos G]] y [[Códigos M]]
> > - [[Ciclos G90 G94 G71 G72 G70 G74]]
> > - [[Roscado G76]]
> > - [[Fórmulas de corte]]
>
> > [!danger] Quiero no repetir errores
> > - [[Errores y correcciones]]
> > - [[Entrenamiento 2026-12-24]]
>
> > [!success] Quiero ver los trabajos
> > - [[00 Trabajos]]: TP2, TP3 y TP4 **aprobados**
> > - [[TP5]]: en espera
> > - [[Pieza llave]]: borrador
> > - [[Práctica con ciclos fijos y roscas]]
>
> > [!info] Quiero saber del torno
> > - [[Torno y control]]
> > - [[Formato de archivos WinUnisoft]]
> > - [[Herramientas y plaquitas]]
>
> > [!quote] Quiero saber qué pasó
> > - [[Bitácora]]
> > - [[Sesiones y equipo de agentes]]
> > - [[02 Glosario]]

## Cómo se trabaja

![[etapas-proceso-control.svg]]

Cada etapa termina en un control que se puede repetir. Si no pasa, se corrige y se controla de nuevo. El detalle está en la sección 0 del [[Procedimiento para IA (STE100)]].

## Qué herramienta para qué pared

![[filos-plaquitas.svg]]

La explicación y las diez reglas para descartar una herramienta están en [[Elegir herramienta desde el plano]].

## Los comandos

> [!tip] Elegir y mostrar las herramientas
> | Comando | Qué responde |
> |---|---|
> | `alcance.py pieza.json` | ¿Las plaquitas llegan a toda la pieza? |
> | `elegir_herramienta.py pieza.json --marca mit` | ¿Qué porta, plaquita y calidad, y por qué? |
> | `capturas_manual.py pieza.json --marca mit` | La página del manual con el dato marcado |
> | `ficha_herramientas.py pieza.json --marca mit` | Todo junto en una lámina |
> | `probar_marcas.py salida pieza.json` | ¿Con qué marcas y formas de plaquita sale la pieza? Ver [[Pruebas con varias marcas]] |

> [!example] Hacer la pieza
> | Comando | Qué hace |
> |---|---|
> | `plano.sh pieza.json carpeta` | Plano IRAM 4502 en PDF (el DWG, con `plano_dwg.sh`) |
> | `generar_winunisoft.py pieza.json carpeta` | Proyecto de WinUnisoft: `.prj .nc .txt .wmf` |
> | `ciclos_fijos.py pieza.json carpeta --desbaste g71` | Práctica con G71 o G72, G70, G75 y G76 |
> | `informe_tp.py` | Informe del TP |

> [!success] Controlar
> | Comando | Qué encuentra |
> |---|---|
> | `control_tp.py carpeta etapa` | Las nueve etapas, en orden |
> | `control_programa.py programa.nc` | F, Vc, corrector y retiro mal puestos |
> | `control_filos.py pieza.json programa.nc` | Mordidas, restos y pasadas de más |
> | `simular_nc.py programa.nc` | Perfil y rápidos contra el material |
> | `silueta_wus.py pieza.json captura.png` | La pieza simulada no coincide con el plano |
> | `entrenar_programa.py carpeta --n 100` | Errores del generador, con piezas inventadas |

Todos están en `herramientas/` y terminan en `PASA` o `NO PASA`.

> [!warning] Lo que ningún control reemplaza
> Mirar la simulación en WinUnisoft (choques del porta), el plano y cada página del informe.

## Lo que todavía no sabemos

- El **modelo real del torno** de la escuela: no figura en ninguna fuente.
- Las piezas salen como **SAE 4140** y en una fuente como «Acero Inoxidable (M)»: se trabaja con 4140 (HC-1).

> [!note]- Para quien edita el vault
> - Solo la sesión principal lo cambia. Las demás mandan informes ([[Sesiones y equipo de agentes]]).
> - `Piezas/*.json`, planos, informes, fichas de catálogos y capturas del manual quedan en la compu: tienen nombres o copyright.
> - Muchos informes de Drive los corrigieron los alumnos a mano. Se editan en el lugar, sin pisar lo suyo.
> - Otras notas: [[TP Peón]], [[TP Alfil]], [[Rótulo EEST3]], [[00 Catálogos]].
