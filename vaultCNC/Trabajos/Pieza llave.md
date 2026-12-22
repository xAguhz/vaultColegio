---
tags: [trabajo, cnc]
piezas: [llave]
estado: borrador
---
# Pieza «llave» (borrador)

Pieza a partir de un boceto sin medidas: base, cuello curvo y cabeza redondeada. **Las medidas son supuestas.** No es un TP aprobado ni para entregar.

## Medidas supuestas
- Largo 40 mm, barra Ø30, SAE 4140.
- Base: dos anillos Ø26 × 4 con una ranura Ø18 × 5. Escalón Ø18 × 2. Cuello R10 (Ø10 en lo más fino). Cabeza Ø24 × 9, frente R30 y borde R5.
- El alumno escribió «base cuadrada». El borrador la hace redonda. Si es cuadrada, hay que fresarla.

## Control del 2026-12-21
| Etapa | Resultado | Qué se midió |
|---|---|---|
| 1 Datos | borrador | ninguna medida ni regla confirmada |
| 2 JSON | bien | valores redondos, entra en la barra |
| 3 Plano | bien | PDF y DWG con las mismas cotas; rótulo sin curso ni lámina |
| 4 Herramientas | bien | radios 0,8 / 0,4 / 0,2, cuchilla 3,05, porta 2020K0317 |
| 5 Programa | con dos fallas | el `.nc` tiene un arreglo a mano que el generador no tiene; el mail decía «sin compensación» y el programa la tiene |
| 6 Material y filos | bien | sin mordidas ni sobrantes de más de 0,05 mm |
| 7 WinUnisoft | bien, según la sesión que lo hizo | 0 colisiones, 27:18 |
| 8 y 9 | no correspondían | se hicieron igual, por pedido del usuario, con aviso de borrador |

## Pendientes
- Datos del alumno: medidas, base redonda o cuadrada, G90 o G94, compensación, curso, número de TP, profesor y fecha.
- Aclararle que el programa **sí** tiene compensación de radio de punta.
- El generador ya está corregido (RG-13 y RG-15). Cuando lleguen los datos, generar el programa de nuevo, sin arreglos a mano.

Bitácora: [[Bitácora#2026-12-21 (2): sistema proceso y control, y control del borrador de una pieza]]
