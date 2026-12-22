---
tipo: método
tags: [metodo, agentes, sesiones]
---
# Sesiones y equipo de agentes

Cómo se reparte el trabajo del vault CNC entre la sesión principal, las sesiones de trabajo y los agentes. La parte para la IA está en ASD-STE100.

## Resumen (castellano)
- **Sesión principal:** es la única que cambia este vault y la única que hace commit. Recibe los informes de las demás sesiones y los pasa a la [[Bitácora]], a [[Errores y correcciones]], al [[Procedimiento para IA (STE100)]] y a la nota del TP en [[00 Trabajos|Trabajos]].
- **Una sesión por alumno o TP nuevo**, solo cuando hay trabajo real para hacer. Arranca sin el historial: lee el vault y sigue el procedimiento. Al terminar cada etapa manda un informe a la sesión principal.
- **Agentes dentro de una sesión** para lo que se puede hacer en paralelo: leer catálogos, revisar, probar.
- El 2026-12-16 se aprobaron el TP2, el TP3 y el TP4, así que no se abrió ninguna sesión para ellos. El TP5 está en espera. Ver [[00 Trabajos]].

## Equipo de agentes (sesión principal)
| Rol | Qué hace | Escribe en |
|---|---|---|
| Fichador de catálogo | Lee un manual o una parte y arma las fichas según [[_FORMATO agentes]] | `Catálogos/<manual>/<su carpeta>/` |
| Documentador | Pasa la bitácora a errores, procedimiento y notas por TP | Notas que le asigna la sesión principal |
| Programador | Cambios acotados en `herramientas/` | Solo los archivos asignados |
| Probador | Simula los programas y revisa filos, tiempos y colisiones | Nada (scripts temporales) |
| Revisor | Revisa el diff antes del commit: errores y datos personales | Nada |

## Instructions for a work session (ASD-STE100)
Use this text as the brief when the main session starts a session for one TP.

```
You work on TP<N> of the CNC lathe course. You do not have the history of earlier work.
1. Read these notes first, in this order:
   vaultCNC/00 Inicio.md
   vaultCNC/Procedimiento para IA (STE100).md
   vaultCNC/Errores y correcciones.md
   vaultCNC/Trabajos/TP<N>.md
   vaultCNC/Catálogos/Elegir herramienta desde el plano.md
2. Follow the procedure step by step. Do not skip a step.
   Work in stages (section 0): process, then control. Do not start a stage if the control before it did not pass.
3. Do not change files in the vault (notes, Bitácora, Trabajos). Only the main session changes them.
4. You may change files of your TP: Piezas/<piece>.json, Planos/, Informes/, WinUnisoft/TP<N>*.
5. Do not use git. Do not commit. Do not push.
6. Do not send mail. Do not change Google Docs or Drive files without approval from the user.
7. Speak to the user in Spanish (castellano).
8. After the control of each stage, send a report to the main session.
   Use the report format in "Procedimiento para IA (STE100).md".
9. When you find an error, report it at once. Write what happened, how you found it and the correction.
```

## Report format (ASD-STE100)
```
REPORT TP<N> — <date>
Stage: <1 to 9> — Control: <PASA | BORRADOR | NO PASA> — Evidence: <what the control measured>
Changes: <list>
Errors found: <what happened, who found it>
Corrections: <what you did>
New rules: <rule that prevents the error>
Files changed: <paths>
Open items: <list>
```

## Instructions for the main session (ASD-STE100)
1. When a report comes in, update the vault at once. Do not wait for approval from the user.
2. Add a log entry to [[Bitácora]].
3. Add each new error to [[Errores y correcciones]].
4. Add each new rule to [[Procedimiento para IA (STE100)]].
5. Update `Trabajos/TP<N>.md` (history, status, open items).
6. Before a commit, search the diff for student names, teacher names, mails and phone numbers. Remove them.
