#!/usr/bin/env python3
"""Simula varios proyectos de WinUnisoft (pantalla oculta :99) y guarda la captura final de cada uno.

Uso: DISPLAY=:99 python3 sim_lote.py <carpeta_salida> "<subcarpeta>/<nombre sin .prj>" ...
Imprime: nombre, segundos, resultado del .ERR ("OK" si no hubo colisiones ni errores).
Si queda abierto un diálogo de error ("Errores en cálculo"), lo informa y lo cierra.
Ojo: la línea que informa el .ERR es la de dos bloques antes del movimiento que choca.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_argv, sys.argv = sys.argv, ["x"]
import wusctl as w  # noqa: E402
sys.argv = _argv


def main(out, lista):
    os.makedirs(out, exist_ok=True)
    for item in lista:
        sub, nom = item.split("/")
        t0 = time.time()
        try:
            err = w.simular(sub, nom + ".prj", espera_max=900)
        except SystemExit as e:
            err = "FALLO: %s" % e
        im = w.imagen(w.buscar("Wine Desktop")).convert("RGB")
        im.save(os.path.join(out, nom.replace(" ", "_") + ".png"))
        px = im.getpixel((960, 430))
        if px[2] > 200 and px[0] < 120:          # barra azul de un diálogo de error
            err = "DIALOGO DE ERROR " + err
            w.clic(960, 640)
        print(nom, round(time.time() - t0), (err.strip() or "OK").replace("\n", " | ")[:400], flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
