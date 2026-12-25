---
tipo: tp
tags: [cnc, winunisoft, ciclos-fijos, dpm3]
---

# DPM III: continuidad pedagógica y ejercicios de programación

Son dos cuadernillos del profe para 6.° año, que el alumno hace en 7°1.

- **Continuidad pedagógica (10 ejercicios):**
  - 1 y 2: coordenadas absolutas e incrementales.
  - 3 y 4: Vc y N.
  - 5 a 10: cilindrados y frenteados con G01, T0101 y T0202, con radios R5 y R6 en G03.
- **Ejercicios de programación (10 ejercicios):**
  - 1 a 6: G90/G94 en el orden que pide cada consigna, cono con G01, ranurado con G94 y perforado con picado G01-G00.
  - 7 a 10: ciclos fijos G71/G72, G70, G75, G74 y G76.

## Cómo se arma
- `herramientas/ejercicios_dpm3.py` escribe los 16 proyectos (`Ejercicio NN`) en `WinUnisoft/DPM3 CP` y `WinUnisoft/DPM3 EJ`. Con `--wine` también los copia a `Proyectos/DPM3CP` y `DPM3EJ`.
- `herramientas/sim_lote.py` simula varios proyectos en la pantalla oculta y guarda la captura de cada uno.
- Cambio de herramienta con `G00 X150 Z100`, como en los TP. No se usa G28: mueve X y Z a la vez en rápido y la consigna no lo pide. En G90/G94 solo se escribe la coordenada que cambia, y el avance F solo cuando cambia.
- `herramientas/proyecto_wus.py` arma el `.prj` con el bruto, el cero pieza y las herramientas. Incluye la broca (Type=DRILL), que el torno de WinUnisoft acepta.
  - **Ojo con la broca:** en el torno, WinUnisoft la corre un diámetro en X: con X0, una broca de Ø11 queda a 11 mm de radio del eje y abre una ranura de costado. Se corrige en el `.prj` con el desgaste en X `_DesgR = -D`. El programa sigue con X0 y el agujero sale centrado.
- `herramientas/informe_dpm3.py` genera los dos informes (.docx). Cada uno tiene la consigna, el plano, los cálculos, la estrategia, el programa en tres columnas y la captura con el tiempo.
- **Desbaste:**
  - El sobrematerial es una "caja" de 1 mm en el diámetro y 1 mm en Z.
  - Cada pasada frena donde el perfil más el sobrematerial llega a su altura, así que en conos y radios quedan escalones.
  - Las gargantas se rellenan para T01 y después las abre T05.
- **T05:** la referencia es la esquina izquierda. Para los radios del lado derecho se programa Z = cota − 3.

## Lo que se aprendió de WinUnisoft
- **Colisiones:** la línea que informa el .ERR es la de **dos bloques antes** del movimiento que choca.
- **G00 en diagonal:** las colisiones venían de rapidos que cruzaban la pieza. Ahora cada aproximación usa `ir()`: sube a un X seguro, se mueve en Z y recién después baja.
- **Velocidad máxima:** el torno Apolo llega a 4000 rpm y WinUnisoft rechaza un S mayor con "Valor de S superior al permitido". Si el cálculo da más, se programa S4000 y el informe lo explica.
- **Ciclos fijos:** con P/Q hay que numerar el primer bloque, el último y **uno más después del último**. Si falta ese, WinUnisoft da "No existe el bloque/etiqueta". Numerar todo también sirve.
- **G76 de los ejercicios 9 y 10:** el aviso de colisión aparece porque la rosca termina en pleno material. Con el Z final dentro de la garganta (Z-45 y Z-72) da 0 colisiones. No depende del paso, como se creía. Corregido en los dos ejercicios el 2026-12-25; lo que está en Drive es la versión vieja. Ver [[Roscado G76]].
- **Final de la rosca:** la rosca termina 2 mm antes de la salida para que el flanco de la cuchilla no toque.
- **Tiempo en pantalla:** el reloj de WinUnisoft puede mostrar "07:60", que equivale a 8:00.

Ver [[Bitácora]].
