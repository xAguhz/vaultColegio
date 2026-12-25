#!/usr/bin/env python3
"""Mide la pieza en la captura final de WinUnisoft y la compara con el plano (CF-6).

  silueta_wus.py <pieza.json> <captura.png> [...]

"0 colisiones" no prueba que la pieza este hecha: un G75 sin recorrido en Z o un G71 con un valle no cortan y no
avisan. Este control lee el borde de abajo de la vista de costado (sin trayectorias rojas), lo pasa a mm con el
diametro de la barra y revisa el perfil, el tronzado (salvo "tronzado": false en el .json) y la rosca. Precision: 1 pixel (unos 0,25 mm).
"""
import json, math, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_winunisoft as G


def medir(png, bruto_d, bruto_l):
    """(z, radio) por columna de la vista de costado, y la escala en px/mm."""
    im = np.asarray(Image.open(png).convert("RGB")).astype(int); H, W = im.shape[:2]
    x0, x1, y0, y1 = int(W * .4555), W - 137, 112, H - 180                       # vista de la derecha
    v = im[y0:y1, x0:x1]; rojo = (v[..., 0] > 200) & (v[..., 1] < 160) & (v[..., 2] < 160)
    mat = (v.min(2) < 250) & ~rojo
    if (im[int(H * .11):int(H * .13), W - 70:W - 10] == [255, 0, 0]).all(2).mean() > .5: raise SystemExit(png + ": no hay simulacion en la captura (SW-11)")
    n = mat.sum(0); cols = np.nonzero(n > 2)[0]; c0 = cols[0]; fin = cols[-1]
    while fin + 1 < len(n) and n[fin + 1]: fin += 1                              # una punta en X0 termina en 1 pixel
    barra = np.nonzero(mat[:, c0 + 5])[0]; esc = (barra[-1] - barra[0] + 1) / bruto_d; eje = (barra[-1] + barra[0] + 1) / 2
    ez = (fin - c0 + 1) / (bruto_l - 1)        # a lo largo: del fondo de la barra a la cara (Z0), mas preciso que el diametro
    R = []
    for c in range(c0, v.shape[1]):
        f = np.nonzero(mat[int(eje):int(eje + bruto_d * esc / 2 + 3), c])[0]
        R.append((-(bruto_l - 1) + (c - c0 + .5) / ez, (f[-1] + 1 + int(eje) - eje) / esc if len(f) else 0.0))
    return R, esc


def comparar(ruta_json, png, tol=0.45):
    d = json.load(open(ruta_json, encoding="utf8")); R, esc = medir(png, d["bruto"]["d"], d["bruto"]["l"]); L = d["largo"]
    pts = [q for s in G.prims_del_perfil(d["perfil"]) for q in s.muestras(0.05)]; F = []; peor = 0.0
    z = np.array([p[1] for p in pts]); r = np.array([p[0] / 2 for p in pts])
    ros = d.get("rosca", []); medida = {k: [] for k in range(len(ros))}
    for n, (zz, rr) in enumerate(R):
        if rr == 0 and 0 < n < len(R) - 1 and R[n - 1][1] > 1 and R[n + 1][1] > 1: continue   # costura del dibujo: 1 columna blanca
        if not -L + .4 < zz < -.4: continue
        k = next((k for k, q in enumerate(ros) if q["z1"] - .5 < zz < q["z0"] + .5), None)
        if k is not None:
            if ros[k]["z1"] + 1 < zz < ros[k]["z0"] - 2 * ros[k]["paso"]: medida[k].append(rr)
            continue
        s = abs(z - zz) <= .5; a, b = r[s].min(), r[s].max(); e = max(a - rr, rr - b, 0)
        if e > peor: peor = e
        if e > tol: F.append((zz, rr, a, b))
    out = ["Z%.1f: mide %.1f de diametro y van %.1f a %.1f" % (q[0], 2 * q[1], 2 * q[2], 2 * q[3]) for q in F[:: max(1, len(F) // 3)]]
    for k, q in enumerate(ros):
        m = medida[k]
        if not m or max(m) - min(m) < .4 * (q["d"] - q["nucleo"]) / 2 or abs(2 * max(m) - q["d"]) > .9:
            out.append("la rosca %g no esta tallada (mide %.1f a %.1f)" % (q["d"], 2 * min(m or [0]), 2 * max(m or [0])))
    if d.get("tronzado", True) and not any(rr == 0 for zz, rr in R if -L - 3.5 < zz < -L - .2): out.append("la pieza no esta tronzada")
    return peor, out, esc


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    mal = 0
    for p in sys.argv[2:]:
        e, F, esc = comparar(sys.argv[1], p); mal |= bool(F)
        print("%s: %s, peor diferencia %.2f mm (1 pixel = %.2f mm)" % (os.path.basename(p), "NO PASA" if F else "PASA", e, 1 / esc)); [print("  FALLA", x) for x in F]
    sys.exit(1 if mal else 0)
