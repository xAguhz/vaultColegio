#!/usr/bin/env python3
"""Que puede alcanzar cada plaquita en una pieza, antes de programar.

  alcance.py <pieza.json> [--dibujo salida.png]

Apoya la forma real de la plaquita (radio, filo secundario o ancho) en todo el perfil sin morderlo
y mide lo que queda. Es el sobrante minimo posible: ningun programa lo puede bajar con esa plaquita.
Dice tambien los requisitos de la pieza: radio concavo minimo, cuello, canal, paredes, profundidad.
No controla el portaherramienta ni las colisiones.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from control_filos import arco, cuchilla, PASO

# forma: angulo del filo secundario respecto del eje Z, en su portaherramienta habitual
FILO = {"C80": 5.0, "W80": 5.0, "V35": 52.0, "D55": 32.0}
TOL = 0.45          # sobrante aceptado por lado (T3-8)
ANCHOS = (4.0, 3.05, 3.0, 2.5, 2.0, 1.5)


def perfil(d):
    """(z, radio maximo, radio minimo) por celda, con lugar libre adelante y atras."""
    L = float(d["largo"]); zt, zb = 25.0, -L - 25.0
    n = int(round((zt - zb) / PASO)) + 1
    Z = zt - np.arange(n) * PASO
    mx = np.where(Z > 0, 0.0, d["perfil"][-1]["x"] / 2.0); mn = mx.copy(); visto = np.zeros(n, bool)
    for p, q in zip(d["perfil"], d["perfil"][1:]):
        if "arco" in q: pts = arco(p["x"], p["z"], q["x"], q["z"], q["arco"]["r"], q["arco"]["g"] == "G02", int(q["arco"]["r"] * 7 / PASO))
        else:
            m = max(2, int(abs(q["z"] - p["z"]) / PASO * 2))
            pts = [((p["x"] + (q["x"] - p["x"]) * k / m) / 2, p["z"] + (q["z"] - p["z"]) * k / m) for k in range(m + 1)]
        for r, z in pts:
            i = int(round((zt - z) / PASO))
            if not visto[i]: mx[i] = mn[i] = r; visto[i] = True
            else: mx[i] = max(mx[i], r); mn[i] = min(mn[i], r)
    return Z, mx, mn


def alcanza(mx, mn, desp, h):
    """Superficie que deja la plaquita. desp: celdas desde la punta (+ hacia la base); h: altura."""
    n = len(mx); ref = np.minimum(mx, np.minimum(np.roll(mx, 1), np.roll(mx, -1)))   # una celda de juego en las paredes
    ref = np.maximum(ref, mn)
    K = max(abs(o) for o in desp); r = np.zeros(n)
    e = np.pad(ref, K, mode="edge")
    for o, a in zip(desp, h): np.maximum(r, e[K + o:K + o + n] - a, out=r)
    s = np.full(n, 99.0); e = np.pad(r, K, mode="edge")
    for o, a in zip(desp, h): np.minimum(s, e[K - o:K - o + n] + a, out=s)
    return s


def filo(rn, ang, lado):
    h = [a for a in cuchilla(rn, ang, lado)][::1]
    return [-lado * k for k in range(len(h))], h


def cuchilla_recta(ancho):
    m = int(round(ancho / PASO)); return list(range(-m // 2, m - m // 2)), [0.0] * m


def sobrante(d, puntas, ancho=None, P=None):
    """Sobrante minimo por celda con el conjunto: puntas = [(radio, angulo)], cada una derecha e izquierda."""
    Z, mx, mn = P or perfil(d)
    s = np.full(len(Z), 99.0)
    for rn, ang in puntas:
        for lado in (1, -1): s = np.minimum(s, alcanza(mx, mn, *filo(rn, ang, lado)))
    if ancho: s = np.minimum(s, alcanza(mx, mn, *cuchilla_recta(ancho)))
    m3 = np.maximum(mx, np.maximum(np.roll(mx, 1), np.roll(mx, -1)))
    e = np.where((Z < -0.02) & (Z > -float(d["largo"]) + 0.03), s - m3, 0.0)
    return Z, np.maximum(e, 0.0)


def zonas(Z, e, tol=TOL):
    out, i = [], 0
    while i < len(Z):
        if e[i] > tol:
            j = i
            while j + 1 < len(Z) and e[j + 1] > tol: j += 1
            out.append((round(float(Z[i]), 2), round(float(Z[j]), 2), round(float(e[i:j + 1].max()), 2))); i = j
        i += 1
    return out


def canal_recto(P, hondo=0.75):
    """Ancho del canal mas angosto con dos paredes a 90 grados y mas de 0,75 mm de hondo por lado."""
    m = None
    for i in range(len(P) - 1):
        if P[i]["z"] == P[i + 1]["z"] and P[i + 1]["x"] < P[i]["x"]:                 # pared que baja
            for j in range(i + 2, len(P)):
                if P[j]["x"] >= P[i]["x"] and P[j]["z"] != P[j - 1]["z"]: break
                if P[j]["z"] == P[j - 1]["z"] and P[j]["x"] > P[j - 1]["x"]:           # pared que sube
                    if min(P[i]["x"], P[j]["x"]) - max(p["x"] for p in P[i + 1:j]) >= 2 * hondo:
                        w = round(P[i]["z"] - P[j]["z"], 2); m = w if m is None else min(m, w)
                    break
    return m


def requisitos(d):
    P = d["perfil"]; R = {"largo": d["largo"], "bruto": d["bruto"]["d"], "material": d.get("material", ""),
                          "d_max": max(p["x"] for p in P)}
    conc, baja, sube = [], 0.0, 0.0
    for a, b in zip(P, P[1:]):
        if "arco" in b:
            pts = arco(a["x"], a["z"], b["x"], b["z"], b["arco"]["r"], b["arco"]["g"] == "G02")
            m = pts[len(pts) // 2]
            f = (m[1] - a["z"]) / ((b["z"] - a["z"]) or -1e-9)
            if m[0] < a["x"] / 2 + f * (b["x"] - a["x"]) / 2 and b["z"] != a["z"]: conc.append(b["arco"]["r"])
        else: pts = [(a["x"] / 2, a["z"]), (b["x"] / 2, b["z"])]
        for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
            if math.hypot(r1 - r0, z1 - z0) < 1e-6 or (z0 == 0 and z1 == 0): continue
            g = math.degrees(math.atan2(abs(r1 - r0), abs(z1 - z0)))
            if r1 < r0 - 1e-9: baja = max(baja, g)
            elif r1 > r0 + 1e-9: sube = max(sube, g)
    R["radio_concavo_min"] = min(conc) if conc else None
    R["pared_que_baja"], R["pared_que_sube"] = round(baja, 1), round(sube, 1)
    # canales: tramos entre dos partes mas altas; el ancho es la distancia libre a 0,3 mm del fondo
    Z, mx, mn = perfil(d); n = len(Z)
    izq = np.maximum.accumulate(mx); der = np.maximum.accumulate(mx[::-1])[::-1]
    prof = np.minimum(izq, der) - mx
    can, i = [], 0
    dentro = (prof > 0.3) & (Z < 0) & (Z > -float(d["largo"]))
    while i < n:
        if dentro[i]:
            j = i
            while j + 1 < n and dentro[j + 1]: j += 1
            f = mx[i:j + 1].min(); piso = np.where(mx[i:j + 1] < f + 0.3)[0]
            can.append({"z": round(float(Z[i + piso[0]]), 1), "fondo_d": round(float(2 * f), 1),
                        "ancho_fondo": round(float((piso[-1] - piso[0] + 1) * PASO), 1), "prof": round(float(prof[i:j + 1].max()), 1)}); i = j
        i += 1
    R["valles"] = can; R["canal_recto_min"] = canal_recto(P)
    R["d_min_cuello"] = min((c["fondo_d"] for c in can), default=None)
    R["prof_ranura"] = round(max((R["bruto"] - c["fondo_d"]) / 2 for c in can), 2) if can else 0
    R["prof_tronzado"] = R["bruto"] / 2 + 1.5      # hasta X-1 (0,5) y 1 mm de luz del porta (HC-17)
    return R


def ancho_maximo(d, puntas, tol=TOL, anchos=ANCHOS):
    """La cuchilla mas ancha que, junto con las puntas de perfil, llega a todo. None: ni la mas angosta."""
    P = perfil(d); base = sobrante(d, puntas, None, P)[1].max()
    if base <= tol: return "cualquiera"
    for a in anchos:
        if sobrante(d, puntas, a, P)[1].max() <= tol: return a
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json"); ap.add_argument("--dibujo")
    a = ap.parse_args(); d = json.load(open(a.json, encoding="utf8")); R = requisitos(d)
    print("Pieza %s" % d.get("nombre", ""))
    for k, v in R.items():
        if k != "valles": print("  %-18s %s" % (k, v))
    for c in R["valles"]: print("  valle en Z%(z)g: fondo O%(fondo_d)g, ancho del fondo %(ancho_fondo)g, profundidad %(prof)g" % c)
    P = perfil(d); mal = 0
    for tit, pu, w in (("V35 r0,4 derecha e izquierda", [(.4, 52)], None), ("D55 r0,4 derecha e izquierda", [(.4, 32)], None),
                       ("V35 r0,8 derecha e izquierda", [(.8, 52)], None), ("V35 r0,4 + cuchilla 3,05 (las del curso)", [(.4, 52)], 3.05)):
        Z, e = sobrante(d, pu, w, P); z = zonas(Z, e)
        print("  %-42s sobrante minimo %.2f mm%s" % (tit, e.max(), "" if not z else "  NO LLEGA en " + ", ".join("Z%g a Z%g" % t[:2] for t in z)))
        mal = bool(z)
    w = ancho_maximo(d, [(.4, 52)])
    print("  cuchilla de ranurar mas ancha que sirve:", w if w else "NINGUNA de %s" % (ANCHOS,))
    if (R["canal_recto_min"] or 99) < 3.05:
        print("  OJO: hay un canal recto de %g mm y la cuchilla del curso mide 3,05: pedi una mas angosta (RG-16)" % R["canal_recto_min"]); mal = True
    print("RESULTADO:", "NO PASA: las herramientas del curso no hacen esta pieza" if mal else "PASA")
    if a.dibujo:
        from PIL import Image, ImageDraw
        Z, mx, mn = P; e = sobrante(d, [(.4, 52)], 3.05, P)[1]; s = 20; W = int((d["largo"] + 6) * s); H = int(34 * s)
        im = Image.new("RGB", (W, H), "white"); g = ImageDraw.Draw(im)
        for i, z in enumerate(Z):
            if -d["largo"] < z < 0:
                x = (3 - z) * s
                for k in (1, -1):
                    g.line([(x, H / 2), (x, H / 2 - k * mx[i] * s)], fill=(190, 200, 210))
                    if e[i] > .05: g.line([(x, H / 2 - k * mx[i] * s), (x, H / 2 - k * (mx[i] + e[i]) * s)], fill=(220, 40, 40) if e[i] > TOL else (240, 170, 60))
        im.save(a.dibujo)
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
