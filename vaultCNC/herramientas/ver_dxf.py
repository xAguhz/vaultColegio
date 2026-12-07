#!/usr/bin/env python3
"""Dibuja un DXF de plano (hoja A4, mm) en un PNG para revisarlo sin CAD.

Uso: python3 ver_dxf.py <plano.dxf> <salida.png>
Sirve para controlar un DWG: pasarlo antes a DXF con ODA File Converter.
Dibuja LINE, CIRCLE, ARC, SPLINE/LWPOLYLINE (por puntos), SOLID, TEXT y los bloques de las
DIMENSION/INSERT. Los textos usan la letra de PIL: el tamaño no es el real.
"""
import math
import sys

from PIL import Image, ImageDraw


def leer(ruta):
    L = [l.strip() for l in open(ruta, errors="replace")]
    pares = list(zip(L[0::2], L[1::2]))
    ents, cur = [], None
    for c, v in pares:
        if c == "0":
            if cur:
                ents.append(cur)
            cur = [v, []]
        elif cur:
            cur[1].append((c, v))
    if cur:
        ents.append(cur)
    bloques, modelo, modo, blq = {}, [], None, None
    for t, g in ents:
        d = dict(reversed(g))
        if t == "SECTION":
            modo = d.get("2")
        elif modo == "BLOCKS":
            if t == "BLOCK":
                blq = d.get("2")
                bloques[blq] = []
            elif t == "ENDBLK":
                blq = None
            elif blq is not None:
                bloques[blq].append((t, g))
        elif modo == "ENTITIES" and t != "ENDSEC":
            modelo.append((t, g))
    return modelo, bloques


def main(ruta, salida, S=5):
    modelo, bloques = leer(ruta)
    W, H = int(210 * S), int(297 * S)
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)

    def pt(x, y):
        return (x * S, H - y * S)

    def dibujar(lista, ox=0.0, oy=0.0, nivel=0):
        for t, g in lista:
            d = dict(reversed(g))

            def f(c, dv=0.0):
                return float(d.get(c, dv))
            if t == "LINE":
                dr.line([pt(f("10") + ox, f("20") + oy), pt(f("11") + ox, f("21") + oy)], fill="black")
            elif t == "CIRCLE":
                x, y, r = f("10") + ox, f("20") + oy, f("40")
                dr.ellipse([pt(x - r, y + r), pt(x + r, y - r)], outline="black")
            elif t == "ARC":
                x, y, r = f("10") + ox, f("20") + oy, f("40")
                a0, a1 = f("50"), f("51")
                a1 += 360 if a1 < a0 else 0
                dr.line([pt(x + r * math.cos(math.radians(a0 + (a1 - a0) * k / 24)),
                            y + r * math.sin(math.radians(a0 + (a1 - a0) * k / 24))) for k in range(25)],
                        fill="black")
            elif t in ("SPLINE", "LWPOLYLINE"):
                xs = [float(v) for c, v in g if c == "10"]
                ys = [float(v) for c, v in g if c == "20"]
                if len(xs) > 1:
                    dr.line([pt(a + ox, b + oy) for a, b in zip(xs, ys)], fill="blue")
            elif t == "SOLID":
                dr.polygon([pt(f("10") + ox, f("20") + oy), pt(f("11") + ox, f("21") + oy),
                            pt(f("13") + ox, f("23") + oy), pt(f("12") + ox, f("22") + oy)], fill="black")
            elif t in ("TEXT", "MTEXT"):
                x, y, h = f("10") + ox, f("20") + oy, f("40", 2.5)
                if d.get("72") in ("1", "2", "4") and "11" in d:
                    x, y = f("11") + ox, f("21") + oy
                txt = d.get("1", "")
                xx, yy = pt(x, y)
                if d.get("72") == "1":
                    xx -= len(txt) * h * 0.6 * S / 2
                dr.text((xx, yy - h * S), txt, fill="red")
            elif t in ("DIMENSION", "INSERT") and nivel < 3 and d.get("2") in bloques:
                dx, dy = (f("10"), f("20")) if t == "INSERT" else (0.0, 0.0)
                dibujar(bloques[d["2"]], ox + dx, oy + dy, nivel + 1)

    dibujar(modelo)
    im.save(salida)
    print("%d entidades, %d bloques -> %s" % (len(modelo), len(bloques), salida))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
