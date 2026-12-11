---
tags: [cnc, tp, ajedrez]
fecha: 2026-11-25
---
# TP Completacarrera: Peón, Alfil y Torre con herramientas en par

Segundo TP de piezas de ajedrez, de otra alumna (curso **Completacarrera**). El alumno pasó dos croquis sin medidas: un peón y un alfil. La torre la inventó la IA, con el mismo estilo de líneas rectas. El flujo es el mismo de [[00 Inicio]]: **JSON → plano en FreeCAD → proyecto WinUnisoft → simulación → informe**. La diferencia está en que las herramientas se usan en los dos sentidos.

## Medidas (corregidas y simétricas)
El croquis no es simétrico respecto del eje. Para cada diámetro se promediaron la mitad de arriba y la de abajo. Se tomó **Ø26** para la base y se escaló el resto con esa proporción, redondeando a 0,5 mm.

| Pieza | Largo | Perfil (de la punta a la base) |
|---|---|---|
| Peón | 36 | bola R4,5 → cono a collarín Ø14 (Z−14,5) → pared de atrás a cuello Ø8,5 (Z−16) → cuello hasta Z−21,5 → cono a Ø26 (Z−29,5) → base |
| Alfil | 47 | punta cónica hasta Ø9 (Z−5,5) → vástago Ø9 → collarín Ø16 en Z−22 → baja a Ø9 (Z−28,5) → cono a Ø26 (Z−41) → base |
| Torre | 38 | cara plana Ø18, chaflán a Ø20 → ranura de 4 mm a Ø16 (Z−2,5 a −6,5) → corona hasta Z−9 → pared de abajo a Ø12 (Z−10,5) → cuerpo Ø12 → cono a Ø26 (Z−32) → base |

> [!warning] Cambio respecto del croquis del alfil
> En el croquis, la punta del collarín del alfil se adelanta hacia la cabeza y queda colgando sobre el vástago: es una **pared socavada** (30° pasada la vertical). Ninguna herramienta exterior del catálogo llega ahí. Para tornearla haría falta un ángulo de posición de unos 120° más el despeje, y el portaherramientas más abierto (DVON) llega a 117,5°. Por eso la cara de adelante del collarín se hizo **radial** (vertical).

## Herramientas (catálogo Kennametal, grupo P)
| T | Portaherramienta | Inserto | Vc | Uso |
|---|---|---|---|---|
| T0101 | DCLN R 2020K12KC04 (A22) | CNMG120408RP KU30T (A10) | 150 | Refrentado, G90 y pasada de contorno |
| T0505 | **A4SM R 2020K0317** (A75), mango 20×20 | A4G0305M03U02GMN KU30T (A73) | 120 | Ranura a medida, valles con bajadas verticales y tronzado |
| T0303 | DVJN R 2020K16KC04 (A27) | VNMG160404FP KU10T (A14) | 200 | Acabado del perfil cortando hacia −Z |
| T0404 | **DVJN L** 2020K16KC04: la misma herramienta, invertida | VNMG160404FP | 200 | Acabado de las paredes que bajan de diámetro hacia la base, cortando hacia +Z |

- **Herramienta invertida en WinUnisoft:** igual que T0909/T1010 en los TP originales, la línea de la T4 es una copia de la T3 con `Quadrant=2` y código de forma 4.
- **Por qué no hay T0202 (DCLN L):** los valles quedan entre dos paredes, y desde la base no se puede entrar a desbastar.
- **Por qué no hay T0606:** el inserto A4 ranura y tornea en los dos sentidos, así que la misma T0505 vacía los valles hacia −Z y hacia +Z.

## Programa optimizado
Solo con los códigos de los TP originales: G00, G01, G02, G03, G90, G94, G96 y M3/M30. No se usan G71 ni G72.
- **T0101:**
  - **Primera pasada de G90:** Ø27,2. Deja 0,6 mm por lado sobre la base.
  - **Pasadas siguientes:** bajan **6 mm en diámetro** (3 mm por lado), con F0,4. El rompevirutas RP admite de 1,1 a 6,4 mm de profundidad y avances de 0,2 a 0,6.
  - **Contorno:** después la T0101 copia el perfil y deja 0,3 mm por lado. Se omiten los tramos donde su filo secundario (5°) tocaría material.
- **T0505:**
  - **Solo corta en X (bajadas verticales), nunca torneando en Z.** Desde el 11/12 vale para las ranuras rectas y los valles.
  - Cada bajada usa hasta el 80 % del largo útil de la cuchilla (17 mm del A4SM ..K0317, o sea 13,6 mm de radio) y no baja más de lo necesario.
  - Las bajadas se separan 2,9 mm como máximo (ancho 3,05 menos 0,15 de solape), repartidas parejas, y una cae en el punto más hondo del valle. Se agrega otra solo si queda un escalón de más de 2,2 mm para el acabado.
  - Con `"ranurado": "g90"` (TP2) cada bajada es `G01 X..` y sale con `G00`. Sin ese campo, cada bajada es un `G94 X.. Z..` con la misma Z de partida, así que el ciclo no corta en Z.
- **T0303 y T0404:** sacan los 0,3 mm finales. La T0404 también termina el tramo de cuello pegado a la pared, adonde el porta de la T0303 no entra.
- **Control de profundidad:** el generador mide el espesor que corta cada herramienta, perpendicular a la pasada.

| Pieza | Profundidad máxima medida | Tiempo en WinUnisoft |
|---|---|---|
| Peón | T0101 3,2 · T0303 2,1 · T0404 1,9 mm | **8:16** (el TP anterior: 25:35) |
| Alfil | T0101 3,0 · T0303 3,3 (rincón del collarín) mm | **8:59** (antes: 29:32) |
| Torre | T0101 2,6 · T0303 1,6 · T0404 1,6 mm | **7:33** (antes: 18:23) |

Los tres se simularon en WinUnisoft, en la pantalla oculta: **sin colisiones ni errores**, y la forma final coincide con el plano.

Tiempos con las correcciones del profesor (G94 en los valles, 10/12). Reina: **13:03**.

## Correcciones del profesor (10/12)
- **Valles con G94** en lugar de G90 (ver arriba).
- **Cambio de herramienta:** `G00 Z100`, sin X100. La herramienta ya está en el X seguro y se aleja solo en Z.
- **G00 antes y después de cada ciclo:** cada G90 y G94 tiene antes un `G00 X.. Z..` al punto de partida y otro después, con las dos coordenadas. El ciclo vuelve solo al punto de partida, así que la trayectoria no cambia.

## Archivos
- **Piezas:** `Piezas/tp2_*.json`, con `"estrategia": "par"`. Quedan solo locales porque llevan el rótulo.
- **Proyectos WinUnisoft:** `WinUnisoft/TP2 PEON/`, `TP2 ALFIL/` y `TP2 TORRE/`.
- **Generador:** `generar_winunisoft.py`, función `generar_par`. Planos e informes: los mismos scripts; el informe detecta el modo par.
- **Captura del catálogo:** `T0505_2020_GMN.png` es la misma página A75, con la fila 2020K0317 resaltada.
- **Imágenes de WinUnisoft para el informe**, como en el TP original:
  - `esquemas_wus.py` tilda "Cambio Hta.", simula y captura la pieza en cada pausa (`op1.png`…). Esas imágenes van en la columna "Esquema de proceso".
  - Las fichas de cada herramienta se capturan desde Gestor → Herramientas. Van en una página por herramienta (`--fichas`).

## Regenerado con compensación y coordenadas redondeadas (28/11)
- Las tres piezas se regeneraron con la compensación del radio de punta y las coordenadas a 0,1 mm, igual que el TP del rey, alfil y reina.
- El peón y el alfil tardan unos 3 minutos más, por las pasadas previas de la terminación.
- Plano del peón: el empalme de la bola con el cono pasó de Ø6,71 en Z−7,5 a **Ø7,2 en Z−7,2**. Es el punto del mismo arco R4,5 donde las dos cotas son redondas.

## La torre se reemplazó por una reina (04/12)
- **Pedido:** la alumna pasó el plano de una reina (dibujo de otra escuela, con cotas que no cierran entre sí) para reemplazar la torre, con el plano en el formato de los demás TP.
- **Medidas:** las cotas del dibujo no son coherentes (Ø480 arriba y Ø380 en la base, aunque la copa se ve más angosta). Por eso se midió el contorno en píxeles y se escaló con la base en **Ø26**, como el peón y el alfil. Largo **61 mm**.
- **Perfil (de la punta a la base):** remate Ø3,5 → Ø6,5 (Z−2,5) → Ø5 (Z−4) → copa Ø16 con chaflán a Ø19 (Z−5,5) → cono a Ø12 (Z−16) → collar Ø18 (Z−18,5) → Ø13 (Z−20,5 a −21,5) → cintura Ø7 (Z−34,5) → cono a Ø16,5 (Z−50) → anillo Ø19 (Z−50 a −51,5) → cono a Ø26 (Z−55,5) → garganta en V Ø23 (Z−57) → Ø26 (Z−58,5) → base hasta Z−61.
- **Remate:** el dibujo lo angosta hasta Ø4,5 abajo; se dejó en **Ø5** para que el rincón con la copa no quede con 0,5 mm sin cortar (queda 0,43, el redondeo del inserto).
- **Simulación:** el primer programa daba una colisión al salir de la pasada final de la T0303 sobre el collar. Entre los dos valles quedaba un anillo de 0,05 mm que el mapa del generador daba por cortado y WinUnisoft no (la punta redondeada corta corrida hacia +Z), y el G00 de salida chocaba. **Arreglo en `salir()`:** la salida después de cada pasada es con G01 hasta el X seguro. Con eso simula **sin colisiones en 19:25 min**.
- **Archivos:** `Piezas/tp2_reina.json`, `WinUnisoft/TP2 REINA/`, `Planos/TP2 REINA/`, `Informes/TP2 REINA/`. La torre queda en sus carpetas, fuera del TP.
