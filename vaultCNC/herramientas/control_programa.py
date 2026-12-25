#!/usr/bin/env python3
"""Control de las lineas del programa: lo que no cambia la forma de la pieza y por eso no lo ve control_filos.

Uso: control_programa.py <programa.nc> [--f-ranurado 0.15]

--f-ranurado: avance maximo de la T05 bajando en X, cuando la consigna del profesor pide mas de F0.12.

Revisa: avance y velocidad de cada herramienta, corrector igual a la herramienta, retiro a Z100 antes de
cambiar y de terminar, G96 y M3 en cada herramienta, avance escrito antes de cortar, cabeza y final.
Sale con codigo 1 si hay una falla.
"""
import re, sys

# (avance minimo, maximo), (Vc minima, maxima): rangos de la plaquita del curso
LIM = {1: ((.2, .6), (75, 250)), 3: ((.1, .3), (125, 300)), 4: ((.1, .3), (125, 300)), 5: ((.05, .25), (75, 200)),
       2: ((.1, .3), (75, 300)), 9: ((.1, .3), (75, 300)), 6: ((.05, .12), (75, 200))}
SIN_LIM = (7, 8, 10)       # roscas y broca: van a rpm fijas (G97) y no tienen rango de plaquita aca
F5_RADIAL = .12          # T05 bajando en X (A70)


def revisar(L):
    L = [re.sub(r"^N\d+\s*", "", l) for l in L]      # bloques numerados de los ciclos fijos
    f = []; t = modo = av = vc = None; giro = False; x = z = 100.0
    sin = [l for l in L if l and l != "%"]
    if not sin or not re.match(r"O\d+", sin[0]): f.append("falta el numero de programa (O....)")
    if not any(re.search(r"\bG5[4-9]\b", l) for l in sin[:6]): f.append("falta el cero pieza (G54) en la cabeza")
    if not sin or sin[-1] != "M30": f.append("el programa no termina en M30")
    def fuera(n, que):
        if t and z < 50: f.append("linea %d: %s con la herramienta en Z%g: falta el G00 Z100 (PR-3)" % (n, que, z))
    for n, l in enumerate(L, 1):
        w = {k: float(v) for k, v in re.findall(r"([XZFS])\s*(-?(?:\d+\.?\d*|\.\d+))", l)}
        m = re.match(r"\s*T(\d\d)(\d\d)", l)
        if m:
            fuera(n, "cambio de herramienta"); t = int(m[1]); av = vc = None; giro = False
            if m[1] != m[2]: f.append("linea %d: %s usa el corrector %s, no el suyo (PR-2)" % (n, m[0], m[2]))
            if t not in LIM and t not in SIN_LIM: f.append("linea %d: la T%02d no tiene limites en este control" % (n, t))
        if "M30" in l: fuera(n, "fin del programa")
        for g in re.findall(r"G0*(\d+)", l):
            if int(g) in (0, 1, 2, 3, 90, 94): modo = int(g)
        lim = LIM.get(t)
        if "S" in w and "G96" in l:
            vc = w["S"]; giro = "M3" in l or "M03" in l or "M4" in l
            if lim and not lim[1][0] <= vc <= lim[1][1]: f.append("linea %d: Vc %g fuera de %g-%g en la T%02d (PR-1)" % (n, vc, *lim[1], t))
        elif re.search(r"\bM0?[34]\b", l):
            giro = True
            if t in SIN_LIM and "G97" in l and "S" in w: vc = 0
        if "F" in w:
            av = w["F"]
            if lim and not lim[0][0] - 1e-9 <= av <= lim[0][1] + 1e-9: f.append("linea %d: F%g fuera de %g-%g en la T%02d (PR-1)" % (n, av, *lim[0], t))
        if re.search(r"\bG7[0-6]\b", l) and (vc is None or not giro):
            f.append("linea %d: ciclo fijo sin G96 o G97 S.. M3 (PR-4)" % n); vc = 0; giro = True
        corta = modo in (1, 2, 3, 90, 94) and ("X" in w or "Z" in w)
        if corta:
            if av is None: f.append("linea %d: corta sin avance (F) desde el cambio de herramienta (PR-4)" % n); av = 0
            if vc is None or not giro: f.append("linea %d: corta sin G96 S.. M3 (PR-4)" % n); vc = 0; giro = True
            radial = modo == 94 or modo == 1 and "X" in w and "Z" not in w and w["X"] < x
            if t == 5 and radial and av and av > F5_RADIAL + 1e-9: f.append("linea %d: la T05 baja en X con F%g y el maximo es %g (PR-1)" % (n, av, F5_RADIAL))
        if modo == 94 and t == 5 and abs(w.get("Z", z) - z) > 1e-6: f.append("linea %d: el G94 va a Z%g y el G00 de antes quedo en Z%g (RG-17)" % (n, w["Z"], z))
        if modo not in (90, 94): x, z = w.get("X", x), w.get("Z", z)
    return f


def main():
    global F5_RADIAL
    if "--f-ranurado" in sys.argv[:-1]:
        i = sys.argv.index("--f-ranurado"); F5_RADIAL = float(sys.argv[i + 1]); del sys.argv[i:i + 2]
    if len(sys.argv) != 2: print(__doc__); return 2
    f = revisar([l.strip() for l in open(sys.argv[1], encoding="latin-1").read().splitlines()])
    for l in f: print("FALLA", l)
    print("RESULTADO:", "NO PASA" if f else "PASA"); return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main())
