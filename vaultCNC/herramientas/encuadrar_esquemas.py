#!/usr/bin/env python3
"""Encuadra las capturas de la hoja de proceso (op1.png ... opN.png de esquemas_wus.py).

WinUnisoft pega la punta de la pieza al borde derecho de la vista de corte, y en el informe la
captura se veia cortada. Aca se recortan todas las capturas de una pieza con el mismo marco:
la pieza entera (desde el tronzado de la ultima captura hasta la punta), unos mm de barra,
margen blanco a la derecha y la proporcion del cuadro del informe (87,9 x 63,4 pt).

Uso: encuadrar_esquemas.py <carpeta_capturas> <carpeta_salida>
"""
import glob
import os
import sys

from PIL import Image

PROP = 63.4 / 87.9          # alto / ancho del cuadro del informe
BARRA_MM = 10.0              # barra que se ve a la izquierda del tronzado
MARGEN = 0.07                # margen a cada lado, en fraccion del ancho


def mascara(im):
    """Pixeles de la pieza (gris), sin el blanco del fondo ni las lineas rojas."""
    px = im.load()
    w, h = im.size
    m = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            m[y][x] = abs(r - g) < 14 and abs(g - b) < 14 and r < 250
    return m


def marco(ultima):
    im = Image.open(ultima).convert("RGB")
    w, h = im.size
    m = mascara(im)
    # barra: alto del material cerca del borde izquierdo (diametro del bruto) y eje
    ys = [y for y in range(h // 6, h - h // 6) if m[y][40]]
    y0, y1 = min(ys), max(ys)
    eje = (y0 + y1) / 2
    px_mm = (y1 - y0) / 30.0
    # punta: ultima columna con pieza dentro del alto de la barra (sin el marco de la vista)
    xmax = w - 12
    punta = max(x for x in range(xmax) if any(m[y][x] for y in range(y0, y1 + 1)))
    # tronzado: ultima columna sin material, a la izquierda de la punta
    vacio = [not any(m[y][x] for y in range(y0, y1 + 1)) for x in range(w)]
    corte = max((x for x in range(int(punta - 120 * px_mm), punta) if x > 40 and vacio[x]), default=None)
    izq = (corte if corte is not None else punta - 90 * px_mm) - BARRA_MM * px_mm
    ancho = (punta - izq) / (1 - 2 * MARGEN)
    izq -= ancho * MARGEN
    alto = ancho * PROP
    return (int(izq), int(eje - alto / 2), int(izq + ancho), int(eje + alto / 2))


def encuadrar(carpeta, salida):
    fs = sorted(glob.glob(os.path.join(carpeta, "op*.png")), key=lambda f: int(os.path.basename(f)[2:-4]))
    if not fs:
        sys.exit("no hay op*.png en " + carpeta)
    caja = marco(fs[-1])
    os.makedirs(salida, exist_ok=True)
    for f in fs:
        im = Image.open(f).convert("RGB")
        im.paste((255, 255, 255), (im.size[0] - 12, 0, im.size[0], im.size[1]))   # borde de la vista
        fondo = Image.new("RGB", (caja[2] - caja[0], caja[3] - caja[1]), "white")
        fondo.paste(im, (-caja[0], -caja[1]))       # lo que cae afuera de la captura queda blanco
        fondo.save(os.path.join(salida, os.path.basename(f)))
    return caja


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(encuadrar(sys.argv[1], sys.argv[2]))
