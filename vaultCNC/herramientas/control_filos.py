#!/usr/bin/env python3
"""Control del material con la forma real de cada plaquita (punta, radio y filo secundario).

Uso: control_filos.py <pieza.json> <programa.nc> [--tol 0.25] [--dibujo salida.png]

Compara el material que queda con el perfil del JSON.
Sale con codigo 1 si falta material en la pieza (mordida) o sobra mas que la tolerancia.
No reemplaza a WinUnisoft: no controla el portaherramienta ni las colisiones.
"""
import argparse, json, math, os, re, sys
import numpy as np

PASO = 0.02
# herramienta: (radio de punta, angulo del filo secundario, lado: +1 derecha, -1 izquierda, 0 neutra)
PLAQ = {1: (0.8, 5.0, 1), 3: (0.4, 52.0, 1), 4: (0.4, 52.0, -1), 9: (0.4, 72.5, 0)}
ANCHO_T5 = 3.05
RADIO_T5 = 0.4      # si no hay .prj al lado del .nc


def radio_t5(nc):
    """Radio de punta de la T0505, del .prj que esta al lado del programa."""
    p = os.path.splitext(nc)[0] + ".prj"
    m = re.search(r"^Tool=T5\^.*?\sr=([\d.]+)", open(p, encoding="latin-1").read(), re.M) if os.path.isfile(p) else None
    return float(m[1]) if m else RADIO_T5


def plaquitas(nc):
    """Radio y angulo del filo secundario de la T01, la T03 y la T04, del .prj (otras marcas y formas)."""
    p = os.path.splitext(nc)[0] + ".prj"
    if os.path.isfile(p):
        for m in re.finditer(r"^Tool=T([134])\^.*?\sOrient\.=([\d.]+).*?\sr=([\d.]+)", open(p, encoding="latin-1").read(), re.M):
            t = int(m[1])
            PLAQ[t] = (float(m[3]) or PLAQ[t][0], float(m[2]), PLAQ[t][2])


def ancho_t5(nc):
    """Ancho de la T0505, del .prj que esta al lado del programa."""
    p = os.path.splitext(nc)[0] + ".prj"
    m = re.search(r"^Tool=T5\^.*?\sIC=([\d.]+)", open(p, encoding="latin-1").read(), re.M) if os.path.isfile(p) else None
    return float(m[1]) if m else ANCHO_T5


def arco(x0, z0, x1, z1, r, cw, n=80):
    """Puntos (radio, z) del arco G02/G03 de menos de 180 grados."""
    a, b, c, d = z0, x0 / 2, z1, x1 / 2
    L = math.hypot(c - a, d - b)
    if L > 2 * r + 0.02:
        raise ValueError("arco imposible: R%s con cuerda %.2f" % (r, L))
    h = math.sqrt(max(r * r - L * L / 4, 0))
    s = 1 if not cw else -1
    zc, rc = (a + c) / 2 - s * h * (d - b) / L, (b + d) / 2 + s * h * (c - a) / L
    t0, t1 = math.atan2(b - rc, a - zc), math.atan2(d - rc, c - zc)
    dt = -((t0 - t1) % (2 * math.pi)) if cw else (t1 - t0) % (2 * math.pi)
    return [(rc + r * math.sin(t0 + dt * k / n), zc + r * math.cos(t0 + dt * k / n)) for k in range(n + 1)]


def cuchilla(rn, ang, lado):
    """Altura del filo sobre la punta teorica, por celda desde la punta hacia atras."""
    t = math.radians(ang)
    c = rn if lado else 0.0      # la neutra (codigo de forma 8) se programa en el medio de la punta
    ztan = c + rn * math.sin(t)
    htan = rn - rn * math.cos(t)
    out = []
    k = 0
    while k * PASO < 60:
        d = k * PASO
        h = rn - math.sqrt(max(rn * rn - (d - c) ** 2, 0)) if d < ztan else htan + (d - ztan) * math.tan(t)
        if h > 18:
            break
        out.append(h)
        k += 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json"); ap.add_argument("nc")
    ap.add_argument("--tol", type=float, default=0.45, help="sobrante maximo por lado (0,45 mm: lo aceptado en T3-8)")
    ap.add_argument("--dibujo")
    a = ap.parse_args()
    d = json.load(open(a.json, encoding="utf8"))
    L, D = float(d["largo"]), float(d["bruto"]["d"])
    zt, zb = 3.0, -L - 12
    N = int(round((zt - zb) / PASO))
    Z = [zt - i * PASO for i in range(N + 1)]
    R = np.array([D / 2 if z <= 0.5 else 0.0 for z in Z])
    # perfil: minimo y maximo por celda (los escalones tienen los dos valores)
    pmin, pmax = [None] * (N + 1), [None] * (N + 1)
    P = d["perfil"]
    for p, q in zip(P, P[1:]):
        if "arco" in q:
            pts = arco(p["x"], p["z"], q["x"], q["z"], q["arco"]["r"], q["arco"]["g"] == "G02", 400)
        else:
            m = max(2, int(abs(q["z"] - p["z"]) / PASO * 2))
            pts = [((p["x"] + (q["x"] - p["x"]) * k / m) / 2, p["z"] + (q["z"] - p["z"]) * k / m) for k in range(m + 1)]
        for r, z in pts:
            for i in {int(math.floor((zt - z) / PASO)), int(math.ceil((zt - z) / PASO))}:
                if 0 <= i <= N:
                    pmin[i] = r if pmin[i] is None else min(pmin[i], r)
                    pmax[i] = r if pmax[i] is None else max(pmax[i], r)
    plaquitas(a.nc)
    forma = {t: np.array(cuchilla(*v)) for t, v in PLAQ.items()}
    r5 = radio_t5(a.nc)
    global ANCHO_T5
    ANCHO_T5 = ancho_t5(a.nc)
    quien = [None] * (N + 1)
    fallas = []

    def toca(t, r, z, linea):
        r = max(r, 0.0)
        prof = 0.0
        if t == 5:
            i = np.arange(max(0, math.ceil((zt - z - ANCHO_T5) / PASO - 1e-6)), min(N, math.floor((zt - z) / PASO + 1e-6)) + 1)
            # el radio de punta redondea los dos extremos del filo
            u = np.maximum(0.0, r5 - np.maximum(0.0, np.minimum(zt - i * PASO - z, z + ANCHO_T5 - zt + i * PASO)))
            h = r + r5 - np.sqrt(np.maximum(r5 * r5 - u * u, 0))
        else:
            lado = PLAQ[t][2]
            i0 = (math.floor((zt - z) / PASO + 1e-6) if lado > 0 else math.ceil((zt - z) / PASO - 1e-6))
            q = np.arange(len(forma[t]))
            i, h = (i0 - lado * q, forma[t]) if lado else (np.r_[i0 - q, i0 + q[1:]], np.r_[forma[t], forma[t][1:]])
            v = (i >= 0) & (i <= N)
            i, h = i[v], r + h[v]
        c = h < R[i] - 1e-6
        if c.any():
            i, h = i[c], h[c]
            prof = float((R[i] - h).max())
            R[i] = h
            for k in i.tolist():
                quien[k] = (t, linea)
        return prof

    pasada = {}
    tool = modo = None; x, z = 100.0, 100.0; cx = cz = None
    for n, l in enumerate(open(a.nc, encoding="latin-1").read().splitlines(), 1):
        w = dict((k, float(v)) for k, v in re.findall(r"([XZRT])\s*(-?(?:\d+\.?\d*|\.\d+))", l))
        for g in re.findall(r"G0*(\d+)", l):
            if int(g) in (0, 1, 2, 3, 90, 94):
                modo = int(g); cx = cz = None
        if "T" in w:
            tool = int(w["T"]) // 100
            if tool != 5 and tool not in PLAQ:
                print("La T%02d no esta en este control (linea %d): agregala en PLAQ." % (tool, n)); return 2
        if modo is None or not ("X" in w or "Z" in w):
            continue
        X, ZZ = w.get("X", x), w.get("Z", z)
        if modo in (90, 94):
            if modo == 94 and "Z" in w and cz is not None and "G" not in l:
                fallas.append("linea %d: el G94 sigue en otra Z sin un G94 nuevo (RG-10)" % n)
            cx, cz = w.get("X", cx), w.get("Z", cz)
            pts = [(x / 2, z), (cx / 2, z), (cx / 2, cz), (x / 2, cz)] if modo == 90 else [(x / 2, z), (x / 2, cz), (cx / 2, cz), (cx / 2, z)]
            rapido = [True, False, False]
        elif modo in (2, 3):
            pts = arco(x, z, X, ZZ, w["R"], modo == 2); rapido = [False] * (len(pts) - 1)
        else:
            pts = [(x / 2, z), (X / 2, ZZ)]; rapido = [modo == 0]
        mide = tool in PLAQ and modo in (1, 2, 3) and z > ZZ + 0.05 or tool == 4 and modo in (1, 2, 3) and ZZ > z + 0.05 or tool == 1 and modo == 90
        antes = R.copy() if mide else None
        for (r0, z0), (r1, z1), rap in zip(pts, pts[1:], rapido):
            m = max(1, int(math.hypot(r1 - r0, z1 - z0) / (PASO * 2)))
            c = max((toca(tool, r0 + (r1 - r0) * k / m, z0 + (z1 - z0) * k / m, n) for k in range(m + 1)), default=0) if (min(z0, z1) < 4 and tool) else 0
            if rap and c > 0.03 and not modo in (90, 94):
                fallas.append("linea %d: G00 corta %.2f mm de material (T%02d)" % (n, c, tool))
        if mide:
            # espesor normal al avance; tiene que darse en 1 mm de largo (si no, es la cara de un escalon)
            q = float(np.sort(antes - R)[::-1][int(1.0 / PASO)])
            if modo != 90: q *= abs(ZZ - z) / math.hypot(ZZ - z, (X - x) / 2)
            if q > pasada.get(tool, (0, 0))[0]: pasada[tool] = (q, n)
        if modo not in (90, 94):
            x, z = X, ZZ
    R = R.tolist()
    mord, sobra = [], []
    for i, zz in enumerate(Z):
        if pmin[i] is None or not (-L + 0.03 < zz < -0.01):
            continue
        # contra una pared se admite una celda de error
        lo = min(v for v in pmin[max(0, i - 2):i + 3] if v is not None)
        hi = max(v for v in pmax[max(0, i - 2):i + 3] if v is not None)
        if lo - R[i] > 0.05: mord.append((lo - R[i], zz, quien[i]))
        if R[i] - hi > 0.05: sobra.append((R[i] - hi, zz, quien[i]))

    def zonas(v):
        g = []
        for e in v:
            if g and abs(g[-1][-1][1] - e[1]) < 0.1: g[-1].append(e)
            else: g.append([e])
        return g
    print("Pieza %s, largo %g" % (d.get("nombre", ""), L))
    for tit, v in (("MORDIDAS (falta material)", mord), ("SOBRANTES (no se llega)", sobra)):
        print(tit + ":" + ("" if v else " ninguna de mas de 0,05 mm"))
        for g in zonas(v):
            m = max(g, key=lambda e: e[0]); q = m[2]
            print("  Z%.2f a Z%.2f: hasta %.2f mm por lado en Z%.2f%s" % (g[0][1], g[-1][1], m[0], m[1], " (T%02d, linea %d)" % q if q else ""))
    print("Pasada maxima por lado: " + ", ".join("T%02d %.2f mm (linea %d)" % (t, *v) for t, v in sorted(pasada.items())))
    for t, v in sorted(pasada.items()):
        lim = {1: 4.0, 3: 2.6, 4: 2.6}.get(t)      # T01: 1 mm mas que el paso normal; T03/T04: VNMG-FP, 2,5
        if lim and v[0] > lim: fallas.append("linea %d: la T%02d corta %.2f mm por lado y el limite es %g (HC-9)" % (v[1], t, v[0], lim))
    for f in fallas: print("FALLA", f)
    mal = bool(fallas) or any(e[0] > 0.21 for e in mord) or any(e[0] > a.tol for e in sobra)
    print("RESULTADO:", "NO PASA" if mal else "PASA")
    if a.dibujo:
        from PIL import Image, ImageDraw
        e = 24; W, H = int((L + 8) * e), int((D + 6) * e)
        im = Image.new("RGB", (W, H), "white"); g = ImageDraw.Draw(im); p = lambda r, z: (int((4 - z) * e), int(H / 2 - r * e))
        for i, zz in enumerate(Z):
            if zz > 0.5 or zz < -L: continue
            for s in (1, -1):
                g.line([p(0, zz), p(s * R[i], zz)], fill=(190, 200, 210))
                if pmin[i] is not None:
                    if pmin[i] - R[i] > 0.05: g.line([p(s * R[i], zz), p(s * pmin[i], zz)], fill=(220, 40, 40))
                    if R[i] - pmax[i] > 0.05: g.line([p(s * pmax[i], zz), p(s * R[i], zz)], fill=(240, 150, 0))
        im.save(a.dibujo)
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
