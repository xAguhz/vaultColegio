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


def dialogo(im):
    """Altura de la barra azul de un cartel de error en el medio de la pantalla (0 si no hay). Vale para
    cualquier tamano: antes se miraba un solo punto y con 1280x1024 un cartel abierto daba "OK" (SW-10)."""
    for y in range(int(im.height * .3), int(im.height * .6)):
        fila = [im.getpixel((x, y)) for x in range(im.width // 2 + 40, im.width // 2 + 160, 10)]
        if all(p[2] > 200 and p[0] < 120 for p in fila):
            return y
    return 0


def sin_simular(im):
    """Motivo si la captura no es de una simulacion terminada: Estado en rojo o tiempo 000:00:00 (SW-11)."""
    if im.width != 1280: return ""
    if sum(im.getpixel((x, 122)) == (255, 0, 0) for x in range(1200, 1270, 5)) > 7: return "NO SIMULO: no hay proyecto abierto"
    caja = im.convert("L").crop((1226, 372, 1277, 387)); neg = [[caja.getpixel((x, y)) < 128 for y in range(15)] for x in range(51)]
    dig, act = [], []
    for c in neg + [[False] * 15]:
        if any(c): act.append(tuple(c))
        elif act: dig.append(tuple(act)); act = []
    dig = [q for q in dig if len(q) > 1]
    return "" if len(set(dig)) > 1 else "NO SIMULO: el tiempo quedo en 0:00"


def main(out, lista):
    os.makedirs(out, exist_ok=True); malas = []
    for item in lista:
        sub, nom = item.split("/")
        t0 = time.time()
        try:
            err = w.simular(sub, nom + ".prj", espera_max=900)
        except SystemExit as e:
            err = "FALLO: %s" % e
        im = w.imagen(w.buscar("Wine Desktop")).convert("RGB")
        im.save(os.path.join(out, nom.replace(" ", "_") + ".png"))
        y = dialogo(im)
        if y:
            err = "DIALOGO DE ERROR " + err
            w.clic(im.width // 2, y + 210)
        mal = sin_simular(im)
        if mal: err = mal + " | " + err; malas.append(nom)
        print(nom, round(time.time() - t0), (err.strip() or "OK").replace("\n", " | ")[:400], flush=True)
        if len(malas) >= 2 and malas[-1] == nom:
            sys.exit("WinUnisoft no responde: cerralo, abrilo con winunisoft_oculto.sh y repeti desde " + malas[0])


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
