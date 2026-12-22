---
tags: [suzuki-swift, 3d, simulador]
tipo: nota
actualizado: 2026-12-22
---
# Simulador 3D del Swift

> [!summary] Qué es
> Modelo 3D nuevo, hecho desde cero en Blender, del Swift 1.5 M15A de 2008 **adaptado a Argentina**: volante a la izquierda, caja manual de 5 marchas y gris plata. Tiene 145 piezas en 6 capas, mecanismos que se mueven, desmontaje y armado paso a paso, mantenimiento, diagnóstico y circuitos. Reemplaza en detalle a [[Despiece 3D interactivo]], que sigue disponible.

Volver a [[00 Suzuki Swift ZC21S]]

## Cómo abrirlo
- **En la web:** https://xaguhz.github.io/vaultColegio/vaultSuzuki/3D/simulador/index.html
- En la compu, desde el menú de aplicaciones: **Swift · Simulador 3D nuevo**.
- O con `vaultSuzuki/herramientas/simulador_swift.sh`.
- La primera vez necesita internet para la librería 3D. Después anda sin conexión.
- Si existe la carpeta local `vaultSuzukiPablo`, suma sus datos ampliados. Sin ella usa los textos propios, que están resumidos con nuestras palabras.

## Qué se puede hacer
- **Explorar:** tocar una pieza abre su ficha. Se puede aislar, ocultar, ver en rayos X, cortar el auto, separarlo con el deslizador de despiece o pintarlo por conjunto. El buscador encuentra piezas, síntomas, circuitos y tareas.
- **Desmontaje y armado:** cada paso muestra la herramienta, los tornillos y el par de apriete, y mueve la pieza. Se puede ir para adelante o para atrás.
- **Mecanismos:** motor, caja, embrague, dirección, suspensión, frenos, puertas y vidrios, limpiaparabrisas, acelerador, accesorios y tablero.
- **Mantenimiento, diagnóstico y circuitos:** cada uno marca en el auto las piezas que intervienen.
- **Calidad:** Alta, Media o Baja. En automático baja sola si la computadora no llega.

## Qué es aproximado
- Las relaciones de la caja manual, el largo de la biela, los momentos exactos de apertura de válvulas y varios recorridos: el manual no los da. El simulador lo avisa donde corresponde.
- La posición de algunos relés y módulos, y el camino y color de los mazos de cables.
- Las medidas de forma salen de fotos y planos generales. No sirve para fabricar piezas.

## Cómo se regenera
Todo está en `vaultSuzuki/herramientas/simulador/`:
1. `blender -b --factory-startup --python armar.py -- GRUPO` arma un grupo (`carroceria`, `chasis`, `motor`, `tren`, `rodado`, `interior`, `electrico`, `sensores`). Los `.blend` quedan en `~/.cache/swift_simulador/`.
2. `./exportar.sh CAPA` escribe la capa en `3D/simulador/capas/` (`exterior`, `chasis`, `motor`, `interior`, `electrico`, `mecanismos`).
3. `python3 laminas.py` saca las láminas desde el visor y `python3 datos_publicos.py` rearma `datos.json`. El primero necesita el Chromium de Playwright y el visor servido en el puerto 8795.

La compresión usa `libmeshoptimizer.so`, que viene con Blender 5.3. La ruta está en `glb.py`.
