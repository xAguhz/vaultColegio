#!/usr/bin/env python3
"""Encuadra las capturas de la hoja de proceso (op1.png ... opN.png de esquemas_wus.py).

WinUnisoft pega la punta de la pieza al borde derecho de la vista de corte, y en el informe la
captura se veia cortada. Aca se recortan todas las capturas de una pieza con el mismo marco:
la pieza entera (desde el tronzado de la ultima captura hasta la punta), unos mm de barra,
el recorrido rojo de las aproximaciones a la derecha de la punta, margen blanco y la proporcion del cuadro del informe (87,9 x 63,4 pt).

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


def rojo(im):
    """Pixeles del recorrido de las herramientas (lineas rojas)."""
    px = im.load()
    w, h = im.size
    return [[px[x, y][0] > 180 and px[x, y][1] < 90 and px[x, y][2] < 90 for x in range(w)] for y in range(h)]


RECORRIDO_MM = 15.0          # recorrido rojo que se muestra a la derecha de la punta (aproximaciones)


def marco(ultima):
    im = Image.open(ultima).convert("RGB")
    w, h = im.size
    m = mascara(im)
    # barra: alto del material cerca del borde izquierdo (diametro del bruto) y eje
    # columna de la barra: un poco a la derecha de su borde izquierdo (la vista puede estar alejada)
    medio = [x for x in range(w - 12) if any(m[y][x] for y in range(h // 3, 2 * h // 3))]
    cb = min(medio) + 10
    ys = [y for y in range(h // 6, h - h // 6) if m[y][cb]]
    y0, y1 = min(ys), max(ys)
    eje = (y0 + y1) / 2
    px_mm = (y1 - y0) / 30.0
    # punta: ultima columna con pieza dentro del alto de la barra (sin el marco de la vista)
    xmax = w - 12
    punta = max(x for x in range(xmax) if any(m[y][x] for y in range(y0, y1 + 1)))
    # tronzado: ultima columna sin material, a la izquierda de la punta
    vacio = [not any(m[y][x] for y in range(y0, y1 + 1)) for x in range(w)]
    # (hueco de 3 columnas o mas: en el fondo de una ranura en V la linea roja tapa la pieza y
    # deja una sola columna sin gris, que no es el tronzado)
    corte = max((x for x in range(int(punta - 120 * px_mm), punta)
                 if x - 2 > cb and vacio[x] and vacio[x - 1] and vacio[x - 2]), default=None)
    izq = (corte if corte is not None else punta - 90 * px_mm) - BARRA_MM * px_mm
    # el recorrido rojo cerca de la pieza tiene que entrar entero: aproximaciones a la derecha de
    # la punta (hasta RECORRIDO_MM) en la franja de la barra con 3 mm de mas
    r = rojo(im)
    f0, f1 = max(0, int(y0 - 3 * px_mm)), min(h - 1, int(y1 + 3 * px_mm))
    lim = min(xmax - 1, int(punta + RECORRIDO_MM * px_mm))
    der = max([x for x in range(punta, lim + 1) if any(r[y][x] for y in range(f0, f1 + 1))] + [punta])
    ancho = (der - izq) / (1 - 2 * MARGEN)
    izq -= ancho * MARGEN
    alto = ancho * PROP
    # el recorrido va por arriba de la pieza (eje X hacia arriba): el marco apoya abajo, con 4 mm
    # debajo de la barra, y deja el resto del alto para las lineas rojas
    abajo = min(y1 + 4 * px_mm, eje + alto / 2)
    return (int(izq), int(abajo - alto), int(izq + ancho), int(abajo))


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
