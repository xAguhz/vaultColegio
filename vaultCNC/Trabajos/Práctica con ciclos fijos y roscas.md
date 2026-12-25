---
tipo: trabajo
estado: práctica
tags: [cnc, winunisoft, ciclos-fijos, roscado, practica]
---

# Práctica con ciclos fijos y roscas

> [!abstract] Qué es
> Las 13 piezas de ajedrez del TP2 al TP5 programadas de nuevo con **G71 o G72, G70 y G75**, más nueve piezas nuevas con rosca (**G75 y G76**). Son copias para practicar: **los programas entregados no cambiaron**.

## Cómo queda un programa

| Orden | Herramienta | Ciclo | Qué hace |
|---|---|---|---|
| 1 | T0101 | G71 o G72 | Desbasta el contorno, con los valles tapados |
| 2 | T0303 | G70 | Termina ese mismo contorno (mismos P y Q) |
| 3 | T0505 | G75 | Abre las gargantas y los valles de fondo parejo. Las bajadas sueltas van con G94 |
| 4 | T0303 y T0404 | G01, G02 y G03 | Terminan las paredes de los valles |
| 5 | T0707 | G76 | Rosca, si la pieza lleva |
| 6 | T0505 | G01 | Tronzado |

## Piezas nuevas con rosca

| Pieza | Rosca | Para practicar |
|---|---|---|
| Tornillo | M20 x 2,5 | Caso básico: chaflán, rosca, garganta y cabeza |
| Espárrago | M16 x 2 y M24 x 3 | Dos roscas con dos gargantas en el mismo programa |
| Tapón | M24 x 3 | Pieza corta y ancha, buena para G72 |
| Tornillo Whitworth | 3/4" x 10 hilos | Filete de 55° y paso en pulgadas |
| Punta | M20 x 2,5 | La rosca no empieza en la cara: arranca en Z-11,5 |
| Tuerca | M20 x 2,5 interior | G74 (broca Ø17,5), G75 y G76 por dentro |
| Cuerpo de peón | espiga M10 x 1,5 | La cabeza se atornilla |
| Cuerpo de torre | espiga M12 x 1,75 | La corona se atornilla |
| Cuerpo de rey | espiga M14 x 2 | La cabeza se atornilla |

Las piezas de los TP no llevan rosca en el plano. Por eso el G76 va en estas variantes, que son un diseño de práctica y no el del TP.

## Resultados

WinUnisoft: **56 programas de estas piezas, 0 colisiones y 0 errores**, y las 55 siluetas medidas por fuera quedan a 0,24 mm del plano o menos (1 píxel).

### Piezas de ajedrez

| Pieza | Renglones G90 / G71 / G72 | Corte G90 / G71 / G72 (min) | Tiempo WinUnisoft G90 / G71 / G72 |
|---|---|---|---|
| TP2 alfil | 117 / 102 / 102 | 1,1 / 1,0 / 1,1 | 25:17 / 17:17 / 17:09 |
| TP2 peón | 100 / 98 / 98 | 0,9 / 0,9 / 1,0 | 21:07 / 15:45 / 15:41 |
| TP2 reina | 148 / 126 / 126 | 1,4 / 1,4 / 1,4 | 34:24 / 22:54 / 22:50 |
| TP2 torre | 106 / 76 / 76 | 1,0 / 0,9 / 1,0 | 23:10 / 2:32 / 2:34 |
| TP3 alfil | 152 / 130 / 130 | 1,9 / 1,9 / 2,0 | 38:13 / 31:03 / 30:55 |
| TP3 reina | 141 / 129 / 129 | 1,9 / 1,9 / 2,1 | 35:58 / 32:31 / 32:27 |
| TP3 rey | 181 / 154 / 154 | 2,1 / 2,1 / 2,3 | 41:23 / 36:24 / 36:22 |
| TP4 alfil | 185 / 146 / 146 | 2,0 / 1,9 / 2,0 | 46:32 / 33:27 / 33:14 |
| TP4 reina | 161 / 137 / 129 | 2,0 / 2,0 / 2,1 | 44:50 / 36:56 / 32:55 |
| TP4 rey | 146 / 115 / 115 | 1,5 / 1,5 / 1,6 | 31:38 / 3:43 / 3:40 |
| TP5 alfil | 188 / 142 / 142 | 1,8 / 1,7 / 1,8 | 37:47 / 29:12 / 28:31 |
| TP5 peón | 154 / 113 / 113 | 1,6 / 1,6 / 1,8 | 35:03 / 29:31 / 29:21 |
| TP5 rey | 165 / 158 / 158 | 2,2 / 2,2 / 2,3 | 42:58 / 32:34 / 32:43 |
| **Total** | **1944 / 1626 / 1618** | | |

- **Los ciclos ahorran renglones (16 % menos), no tiempo.** El tiempo de corte, calculado con el recorrido, el avance y las rpm, es casi igual. No cuenta los cambios de herramienta.
- **El tiempo de WinUnisoft no es el del torno:** da de 2 a 46 minutos para piezas que cortan en 1 a 2,3. No sirve para comparar programas.

### Piezas con rosca

| Pieza | G71 | G72 |
|---|---|---|
| Tornillo M20 x 2,5 | 2:12 | 2:16 |
| Espárrago M16 y M24 | 2:49 | 2:56 |
| Tapón M24 x 3 | 2:03 | 2:07 |
| Tornillo Whitworth 3/4" | 2:24 | 2:24 |
| Punta M20 x 2,5 | 2:23 | 2:27 |
| Peón con espiga M10 | 2:50 | 2:43 |
| Torre con espiga M12 | 2:30 | 2:29 |
| Rey con espiga M14 | 2:37 | 2:33 |
| Tuerca M20 (interior, sin G71) | 2:42 | — |

Tiempos de WinUnisoft.

## Cómo se repite

```
herramientas/ciclos_fijos.py <pieza.json> <salida> --desbaste g71
herramientas/sim_lote.py <capturas> <proyecto>
herramientas/silueta_wus.py <pieza.json> <captura.png>
```

Los programas están en `WinUnisoft/CICLOS/`, una carpeta por pieza. Las piezas con rosca traen también su `pieza.json`.

> [!warning] Límites
> - No se probó en el torno.
> - En G72, el G70 recorre el contorno desde la base hacia la punta. La T0303 corta así con el filo secundario; en el torno conviene el G71 para estas piezas largas.
> - `silueta_wus.py` mide por fuera, con 1 píxel = 0,24 mm. La rosca de la tuerca se miró solo en la captura.
> - Las separaciones del mango de la T0707 en el simulador son aproximadas.

Reglas que salieron: CF-1 a CF-7 y RO-1 a RO-6 en [[Errores y correcciones#Ciclos fijos y roscado]]. Teoría en [[Ciclos G90 G94 G71 G72 G70 G74]] y [[Roscado G76]].
