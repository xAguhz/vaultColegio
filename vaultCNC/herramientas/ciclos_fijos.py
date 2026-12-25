#!/usr/bin/env python3
"""Programa una pieza con los ciclos fijos de la carpeta: G71 o G72, G70, G75 y G76.

  ciclos_fijos.py <pieza.json> <carpeta_salida> [--desbaste g71|g72] [--nombre "Peon G71"]

Orden: T0101 G71/G72 -> T0303 G70 (mismo P y Q) -> T0505 G75 (valles y gargantas) -> T0303/T0404 (paredes de
los valles) -> T0707 G76 (si la pieza tiene "rosca") -> T0505 G01 (tronzado).
Una bajada suelta de la T0505 va con G94: el G75 sin recorrido en Z no corta en WinUnisoft y no avisa (CF-5).

Parte del programa de generar_winunisoft.py (de ahi salen los valles y el acabado) y no toca los TP entregados.
El perfil P-Q es la envolvente de la pieza: el diametro nunca baja hacia la base. Con un valle adentro, el G71 de
WinUnisoft no desbasta y no avisa (CF-1).

Control: despliega los ciclos en G00/G01/G02/G03 (<nombre> desplegado.nc) y le pasa control_filos.py y
control_programa.py. Las reglas propias de los ciclos y de la rosca estan en revisar_ciclos().

Rosca, en el .json: "rosca": [{"d": 20, "paso": 2.5, "nucleo": 16.48, "z0": 0, "z1": -20, "garganta": 6}]
  z0 = comienzo, z1 = fin del filete (donde empieza la garganta). "angulo": 60 (metrica) o 55 (Whitworth).
"""
import argparse, json, math, os, re, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import generar_winunisoft as G
import proyecto_wus as W

U1, R1 = 3.0, 1.0            # G71 U R / G72 W R: 3 mm por lado, como el G90 de los TP (CNMG-RP: 1,1 a 6,4)
UX, WZ = 1.0, 1.0            # sobrematerial de la carpeta: U1 W1
F1, F3, F5 = ".3", ".2", ".1"
FLECHA = 0.3                 # maximo que la cuerda de un arco se mete en el sobrematerial de 0,5 mm por lado
PICADO = 2000                # G75: P = picado en X, en micras
VC7 = 100                    # MMT16ER VP15TF en acero aleado: 100 (60-140) m/min (Mitsubishi G012)
f = G.fmt


# ------------------------------------------------------------------ geometria
def envolvente(per, z_fin):
    """Tramos del perfil que ve el G71: el diametro no baja nunca. Los valles quedan tapados."""
    out, dm = [], None
    def plano(z):
        a = out[-1].p1 if out else (dm, 0.0)
        if z < a[1] - 1e-6: out.append(G.Prim((dm, a[1]), (dm, z)))
    for p in [q for s in G.prims_del_perfil(per) for q in G.partir_en_apice(s)]:
        if dm is None: dm = p.p0[0]
        if p.dx <= 1e-9 or p.p1[0] <= dm + 1e-6: continue
        t = 0.0
        if p.p0[0] < dm - 1e-6:
            a, b = 0.0, 1.0
            for _ in range(60):
                m = (a + b) / 2
                a, b = (m, b) if p.pt(m)[0] < dm else (a, m)
            t = b
        q = p.pt(t); plano(q[1])
        if t > 0: p = G.Prim((dm, out[-1].p1[1] if out else q[1]), p.p1, p.R, p.g)
        out.append(p); dm = p.p1[0]
    plano(z_fin)
    j = [out[0]]                                  # une los cilindros seguidos
    for p in out[1:]:
        a = j[-1]
        if not p.R and not a.R and abs(p.dx) < 1e-9 and abs(a.dx) < 1e-9: j[-1] = G.Prim(a.p0, p.p1)
        else: j.append(p)
    return j


def flecha(a, b, R):
    """Distancia maxima entre el arco de a a b (X en diametro) y su cuerda."""
    c = math.hypot((b[0] - a[0]) / 2, b[1] - a[1]) / 2
    return R - math.sqrt(max(R * R - c * c, 0.0))


def partir_arcos(prims):
    """Arcos en tramos cortos: el G71/G72 de WinUnisoft desbasta por la cuerda y se come el sobrematerial (CF-7)."""
    out = []
    for p in prims:
        n = 1
        while p.R and flecha(p.pt(0), p.pt(1 / n), p.R) > FLECHA * .7: n += 1
        q = [p.p0] + [p.pt(k / n) for k in range(1, n)] + [p.p1]
        out += [p] if n == 1 else [G.Prim(a, b, p.R, p.g) for a, b in zip(q, q[1:])]
    return out


def bloques(prims):
    """Lineas G01/G02/G03 para recorrer los tramos (sin el posicionamiento inicial)."""
    L, x, z = [], *[G.redondo(v) for v in prims[0].p0]
    for p in prims:
        X, Z = G.redondo(p.p1[0]), G.redondo(p.p1[1])
        c = (["X" + f(X)] if abs(X - x) > 1e-9 else []) + (["Z" + f(Z)] if abs(Z - z) > 1e-9 else [])
        if not c: continue
        if p.R and abs(Z - z) > 0.05:            # un arco sin avance en Z se escribe recto (haria bajar el perfil)
            r = max(G.redondo(p.R), math.ceil(math.hypot((X - x) / 2, Z - z) / 2 * 10 - 1e-6) / 10)
            for k in range(40):                  # redondeado, el arco puede pasarse del apice y volver: radio minimo que no lo hace
                m = G.Prim((x, z), (X, Z), r + k / 10, p.g).muestras(0.1)
                if all((b[0] - a[0]) * (X - x) >= -1e-9 and (b[1] - a[1]) * (Z - z) >= -1e-9 for a, b in zip(m, m[1:])): r += k / 10; break
            L.append("%s X%s Z%s R%s" % (p.g, f(X), f(Z), f(r)))
        else: L.append("G01 " + " ".join(c))
        x, z = X, Z
    return L


# ------------------------------------------------------------------ del programa base a los ciclos
def partes(L):
    """[(herramienta, [lineas])] del programa base."""
    P = []
    for l in L:
        if re.match(r"T\d{4}$", l): P.append((int(l[1:3]), [l]))
        elif P and l not in ("M30", "%"): P[-1][1].append(l)
    return P


def num(l): return {k: float(v) for k, v in re.findall(r"([XZRFPQUWS])\s*(-?(?:\d+\.?\d*|\.\d+))", l)}


def g75(L, xseg):
    """Bajadas G94 de la T0505 -> G75. Las de igual profundidad y seguidas van en un solo G75 con Z y Q."""
    out, V, xs = L[:2], [], None                  # V: valles = [arranque X, [(z, x)...]]
    for l in L[2:]:
        w = num(l)
        if l.startswith("G94"): V[-1][1].append((w["Z"], w["X"]))
        elif l.startswith("G00") and "X" in w and w["X"] < xseg - 1e-6:
            if not V or V[-1][1] and nuevo or not V[-1][1] and nuevo: V.append([w["X"], []]); nuevo = False
            V[-1][0] = max(V[-1][0], w["X"])
        elif l.startswith("G00"): nuevo = True
        else: raise ValueError("linea de la T0505 que no es un G94: " + l)
    primero = True
    for xs, b in V:
        if not b: continue
        out += ["G00 X%s" % f(xseg), "G00 Z%s" % f(b[0][0])]
        i = 0
        while i < len(b):
            j = i
            while j + 1 < len(b) and abs(b[j + 1][1] - b[i][1]) < 1e-6 and b[j + 1][0] < b[j][0]: j += 1
            out += ["G00 X%s Z%s" % (f(xs), f(b[i][0]))]
            av = " F" + F5 if primero else ""; primero = False
            if j > i:
                out.append("G75 R0.5")
                q = math.ceil(round((b[i][0] - b[j][0]) / (j - i) * 1000, 3))
                out.append("G75 X%s Z%s P%d Q%d%s" % (f(b[i][1]), f(b[j][0]), PICADO, q, av))
            else:                                     # una sola bajada: el G75 de WinUnisoft no corta (CF-5)
                out += ["G94 X%s Z%s%s" % (f(b[i][1]), f(b[i][0]), av), "G00 X%s Z%s" % (f(xs), f(b[i][0]))]
            i = j + 1
        out.append("G00 X%s" % f(xseg))
    return out + ["G00 Z100"]


def pasadas(L, xseg):
    """Pasadas de un bloque de acabado: cada una termina saliendo a xseg."""
    P, act = [], []
    for l in L[2:]:
        if l == "G00 Z100": continue
        act.append(l)
        if l.startswith("G01") and num(l).get("X") == xseg: P.append(act); act = []
    if act: P.append(act)
    return P


def rosca(r, bruto):
    """Lineas de la T0707. Cuentas de la carpeta: altura = (exterior - nucleo) / 2, arranque a 2 pasos, Q = 2 x Q minimo."""
    d, p, n = r["d"], r["paso"], r["nucleo"]
    h = int(round((d - n) / 2 * 1000)); s = int(VC7 * 1000 / (math.pi * d) // 10 * 10)
    cant = {1: 5, 1.25: 6, 1.5: 6, 1.75: 8, 2: 8, 2.5: 10, 3: 12}.get(p, 14)      # pasadas de Mitsubishi G036
    q = int(math.ceil(h / (cant + 1) / 10) * 10)
    xs, zs = d + 4, r["z0"] + 2 * p
    ze = r["z1"] - r["garganta"] / 2
    return ["T0707", "G97 S%d M3" % s] + (["G00 X%s Z%s" % (f(bruto + 3), f(zs))] if r["z0"] < 0 else []) + [
            "G00 X%s Z%s" % (f(xs), f(zs)), "G76 P0200%02d Q%d R0.05" % (r.get("angulo", 60), q),
            "G76 X%s Z%s R0 P%d Q%d F%s" % (("%.3f" % n).rstrip("0").rstrip("."), f(ze), h, 2 * q, ("%.3f" % p).rstrip("0").rstrip("."))] + (
            ["G00 X%s" % f(bruto + 3)] if r["z0"] < 0 else []) + ["G00 Z100"]


def con_avance(L):
    """El primer corte de cada T0303/T0404 lleva su F (se pierde al sacar pasadas)."""
    out, falta = [], False
    for l in L:
        if re.match(r"T0[34]", l): falta = True
        elif re.match(r"T|G70", l): falta = False
        if falta and re.match(r"G0[123] ", l):
            if "F" not in l: l += " F" + F3
            falta = False
        out.append(l)
    return out


def armar(d, base, modo):
    """Programa con ciclos, a partir del programa base (lineas) de la pieza."""
    P = partes(base); xseg = d["bruto"]["d"] + 3.0; z_par = min(num(l)["Z"] for l in P[-1][1] if "Z" in num(l) and "Z100" not in l)
    vc = {t: next(num(l)["S"] for l in b if "S" in num(l)) for t, b in P}
    env = envolvente(d["perfil"], z_par)
    if abs(env[0].dz) > 1e-9 and env[0].p0[0] > 0: env.insert(0, G.Prim((0.0, 0.0), env[0].p0))
    elif env[0].p0[0] > 1e-6: env[0] = G.Prim((0.0, 0.0), env[0].p1)
    tray = G.compensar(env, 0.0, G.R_PUNTA[3], 3)
    tray = partir_arcos(tray)
    x0 = G.redondo(tray[0].p0[0]); xm = G.redondo(tray[-1].p1[0])
    L = ["%", "O2222", "G54", "T0101", "G96 S%d M3" % vc[1], "G00 X%s Z5" % f(xseg)]
    if modo == "g71":
        L += ["G71 U%s R%s" % (f(U1), f(R1)), "G71 P10 Q20 U%s W%s F%s" % (f(UX), f(WZ), F1),
              "N10 G00 X%s" % f(x0), "G01 Z0"] + bloques(tray) + ["N20 G01 X%s" % f(xseg)]
    else:
        inv = [p.invertido() for p in reversed(tray)]
        L += ["G72 W%s R%s" % (f(U1), f(R1)), "G72 P10 Q20 U%s W%s F%s" % (f(UX), f(WZ), F1),
              "N10 G00 Z%s" % f(z_par), "G01 X%s" % f(xm)] + bloques(inv) + ["N20 G01 Z5"]
    # N30: WinUnisoft necesita un bloque numerado despues del Q; sin el, "No existe el bloque" (CF-2)
    L += ["N30 G00 Z100", "T0303", "G96 S%d M3" % vc[3], "G99 F%s" % F3, "G00 X%s Z5" % f(xseg), "G70 P10 Q20", "G00 Z100"]
    for t, b in P[1:-1]:
        if t == 5: L += g75(b, xseg)
        else:
            q = pasadas(b, xseg)
            if q: L += [b[0], b[1], "G00 X%s Z5" % f(xseg)] + [l for p in q for l in p] + ["G00 Z100"]
    for r in d.get("rosca", []): L += rosca(r, d["bruto"]["d"])
    b = P[-1][1]
    L += [b[0], b[1], "G00 X%s Z%s" % (f(xseg), f(z_par)), "G01 X-1 F.08", "G01 X%s" % f(xseg), "G00 Z100", "M30", "%"]
    return L


# ------------------------------------------------------------------ despliegue y control
def desplegar(L):
    """Los mismos cortes sin ciclos, para los controles que no conocen G70 a G76. La T0707 no se despliega."""
    out, i, x, z, cic, fav = [], 0, 100.0, 100.0, None, None
    et = {int(re.match(r"N(\d+)", l)[1]): k for k, l in enumerate(L) if re.match(r"N\d+", l)}
    t = None
    while i < len(L):
        l = L[i]; w = num(re.sub(r"^N\d+\s*", "", l)); g = re.search(r"G(7[0-6])", l); g = g and int(g[1])
        m = re.match(r"T(\d\d)", l); t = int(m[1]) if m else t
        if t == 7: i += 1; continue
        if g in (71, 72) and "P" not in w: cic = (g, w.get("U") or w["W"], w["R"]); i += 1; continue
        if g in (71, 72):
            C = perfil(L[et[int(w["P"])]:et[int(w["Q"])] + 1], x, z, True); out += desbaste(cic, C, x, z, w); i = et[int(w["Q"])] + 1; continue
        if g == 70:
            C = [re.sub(r"^N\d+\s*", "", q) for q in L[et[int(w["P"])]:et[int(w["Q"])] + 1]]
            k = next(k for k, q in enumerate(C) if not q.startswith("G00")); C[k] += " F" + fav
            out += C + volver(C, x, z); i += 1; continue
        if g == 75 and "X" not in w: i += 1; continue
        if g == 75:
            zs = [z]
            while "Z" in w and zs[-1] > w["Z"] + 1e-6: zs.append(max(zs[-1] - w["Q"] / 1000, w["Z"]))
            for zz in zs:
                if zz != z: out.append("G00 Z%.3f" % zz)
                out += ["G01 X%s F%s" % (f(w["X"]), ("%g" % w["F"]).lstrip("0") if "F" in w else F5), "G00 X%s" % f(x)]
            if len(zs) > 1: out.append("G00 Z%.3f" % z)
            i += 1; continue
        if l.startswith("G99"): fav = l.split("F")[1]; i += 1; continue
        out.append(re.sub(r"^N\d+\s*", "", l)); x, z = w.get("X", x), w.get("Z", z); i += 1
    return out


def perfil(B, x, z, cuerdas=False):
    """Puntos (x, z) del contorno P-Q, con los arcos en segmentos. cuerdas: como los desbasta WinUnisoft (CF-7)."""
    C = []
    for k, l in enumerate(B):
        w = num(re.sub(r"^N\d+\s*", "", l)); X, Z = w.get("X", x), w.get("Z", z); g = re.search(r"G0([0123])", l)[1]
        if g in "23" and not cuerdas: C += G.Prim((x, z), (X, Z), w["R"], "G0" + g).muestras(0.1)[1:]
        else: C.append((X, Z))
        x, z = X, Z
    return C


def desbaste(cic, C, x, z, w):
    g, p, r = cic; u, s, av = w["U"], w["W"], " F%s" % ("%g" % w["F"]).lstrip("0"); out = []; k = 1
    S = [(a + u, b + s) for a, b in C]
    if g == 71:
        while x - 2 * p * k > S[0][0]:
            d = x - 2 * p * k; zf = S[-1][1]
            for a, b in zip(S, S[1:]):
                if b[0] >= d:
                    zf = a[1] + (b[1] - a[1]) * ((d - a[0]) / (b[0] - a[0]) if b[0] > a[0] and a[0] < d else 0); break
            if zf < z: out += ["G00 X%.3f" % d, "G01 Z%.3f%s" % (zf, av), "G00 X%.3f Z%.3f" % (min(d + 2 * r, x), zf + r), "G00 Z%s" % f(z)]
            k += 1
    else:
        while z - p * k > S[0][1]:
            h = z - p * k; xf = S[-1][0]
            for a, b in zip(S, S[1:]):
                if b[1] >= h:
                    xf = a[0] + (b[0] - a[0]) * ((h - a[1]) / (b[1] - a[1]) if b[1] > a[1] and a[1] < h else 0); break
            if xf < x: out += ["G00 Z%.3f" % h, "G01 X%.3f%s" % (xf, av), "G00 X%.3f Z%.3f" % (min(xf + 2 * r, x), h + r), "G00 X%s" % f(x)]
            k += 1
    out += ["G00 X%s" % f(x), "G00 Z%s" % f(z), ("G00 X%.3f" % S[0][0]) if g == 71 else ("G00 Z%.3f" % S[0][1])]
    out += ["G01 X%.3f Z%.3f%s" % (a, b, av if k == 0 else "") for k, (a, b) in enumerate(S[1:])]
    return out + volver(["G01 X%.3f Z%.3f" % S[-1]], x, z)


def volver(C, x, z):
    w = {}
    for l in C: w.update({k: v for k, v in num(l).items() if k in "XZ"})
    return ["G00 X%s" % f(x), "G00 Z%s" % f(z)] if w.get("Z", 0) < 0 else ["G00 Z%s" % f(z), "G00 X%s" % f(x)]


def revisar_ciclos(L, d, altura7=None):
    """Reglas que WinUnisoft no avisa. Devuelve las fallas."""
    F = []; et = {}; pos = (None, None); ini = {}; t = None
    for n, l in enumerate(L):
        m = re.match(r"N(\d+)", l)
        if m:
            if m[1] in et: F.append("N%s esta repetido: P y Q son unicos (CF-2)" % m[1])
            et[m[1]] = n
    x = z = 100.0
    for n, l in enumerate(L):
        w = num(re.sub(r"^N\d+\s*", "", l)); m = re.match(r"T(\d\d)", l); t = int(m[1]) if m else t
        if re.match(r"G7[12] P", l):
            p, q = "%d" % w["P"], "%d" % w["Q"]
            if p not in et or q not in et: F.append("linea %d: falta N%s o N%s (CF-2)" % (n + 1, p, q)); continue
            C = perfil(L[et[p]:et[q] + 1], x, z); ini[(p, q)] = (x, z)
            for a, b in zip(C, C[1:]):
                if l.startswith("G71") and (b[0] < a[0] - 1e-6 or b[1] > a[1] + 1e-6): F.append("linea %d: el perfil baja de diametro en X%.1f Z%.1f: el G71 no desbasta (CF-1)" % (n + 1, *b)); break
                if l.startswith("G72") and (b[0] > a[0] + 1e-6 or b[1] < a[1] - 1e-6): F.append("linea %d: el perfil sube de diametro en X%.1f Z%.1f (CF-1)" % (n + 1, *b)); break
            px, pz = x, z
            for q2 in L[et[p]:et[q] + 1]:
                v = num(re.sub(r"^N\d+\s*", "", q2)); b = (v.get("X", px), v.get("Z", pz))
                if re.search(r"G0[23]", q2) and flecha((px, pz), b, v["R"]) > FLECHA:
                    F.append("linea %d: el arco a X%s Z%s es largo: el desbaste corta por la cuerda y se mete %.2f mm (CF-7)" % (n + 1, f(b[0]), f(b[1]), flecha((px, pz), b, v["R"])))
                px, pz = b
            if not any(int(e) > int(q) and k > et[q] for e, k in et.items()): F.append("linea %d: falta un bloque numerado despues de N%s (CF-2)" % (n + 1, q))
            if t != 1: F.append("linea %d: el desbaste va con la T0101" % (n + 1))
        if l.startswith("G70"):
            k = ("%d" % w["P"], "%d" % w["Q"])
            if ini.get(k) != (x, z): F.append("linea %d: el G70 arranca en X%s Z%s y el desbaste en %s (CF-3)" % (n + 1, f(x), f(z), ini.get(k)))
            if not L[n - 2].startswith("G99 F"): F.append("linea %d: falta el avance del G70 (G99 F) (CF-3)" % (n + 1))
        if l.startswith("G75 X"):
            anc = float(G.ANCHO_T5)
            if "Z" not in w or abs(w["Z"] - z) < 1e-6: F.append("linea %d: G75 sin recorrido en Z: WinUnisoft no corta y no avisa (CF-5)" % (n + 1))
            if "Z" in w and not 300 <= w.get("Q", 0) <= anc * 1000 - 100: F.append("linea %d: Q%g: es el corrimiento en Z en micras y va entre 300 y el ancho de la cuchilla (CF-4)" % (n + 1, w.get("Q", 0)))
            if not 500 <= w.get("P", 0) <= 3000: F.append("linea %d: P%g: es el picado en X, en micras (CF-4)" % (n + 1, w.get("P", 0)))
        if l.startswith("G76 X"):
            r = next((r for r in d.get("rosca", []) if abs(r["nucleo"] - w["X"]) < .002), None)
            if not r: F.append("linea %d: la rosca no esta en la pieza" % (n + 1)); continue
            h = (r["d"] - r["nucleo"]) / 2; s = next(num(q)["S"] for q in reversed(L[:n]) if "S" in num(q)); a = num(L[n - 1])
            if "G97" not in next(q for q in reversed(L[:n]) if "S" in num(q)): F.append("linea %d: la rosca va con G97 (RO-1)" % (n + 1))
            if abs(w["P"] - h * 1000) > 1: F.append("linea %d: P%g y la altura del filete es %.0f (RO-2)" % (n + 1, w["P"], h * 1000))
            if z < r["z0"] + 2 * r["paso"] - 1e-6: F.append("linea %d: arranca en Z%s y van 2 pasos de entrada (RO-3)" % (n + 1, f(z)))
            if not r["z1"] - r["garganta"] < w["Z"] < r["z1"]: F.append("linea %d: Z%s no termina dentro de la garganta (RO-4)" % (n + 1, f(w["Z"])))
            if r["garganta"] < 2 * r["paso"] - 1e-6: F.append("linea %d: garganta de %g para paso %g: van 2 pasos o mas (RO-4)" % (n + 1, r["garganta"], r["paso"]))
            if w["Q"] > 500: F.append("linea %d: primera pasada de %.2f mm: el maximo es 0,5 (RO-5)" % (n + 1, w["Q"] / 1000))
            if altura7 is not None and altura7 <= h: F.append("linea %d: la cuchilla tiene %g mm y el filete %.2f (RO-6)" % (n + 1, altura7, h))
            if not 60 <= math.pi * r["d"] * s / 1000 <= 140: F.append("linea %d: Vc %.0f fuera de 60-140 (RO-1)" % (n + 1, math.pi * r["d"] * s / 1000))
        if t != 7 or not l.startswith("G7"):
            if not re.match(r"G7[0-6]", l): x, z = w.get("X", x), w.get("Z", z)
    return F


def correr(*c):
    r = subprocess.run([sys.executable, "-B", os.path.join(AQUI, c[0])] + list(c[1:]), capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def controlar(ruta_json, base, L):
    """control_filos y control_programa sobre el programa desplegado. (pasa, peor sobrante, salida)"""
    with open(base + " desplegado.nc", "w", newline="") as a: a.write("\r\n".join(desplegar(L)) + "\r\n")
    c, o = correr("control_filos.py", ruta_json, base + " desplegado.nc")
    peor = max([float(v) for v in re.findall(r"hasta ([\d.]+)", o)] or [0.0])
    return c == 0, peor, o


def hacer(ruta_json, salida, modo="g71", nombre=None):
    d = G.leer_pieza(ruta_json); d.pop("ranurado", None); d["estrategia"] = "par"; os.makedirs(salida, exist_ok=True)
    nombre = nombre or "%s %s" % (d["nombre"].capitalize(), modo.upper()); base = os.path.join(salida, nombre)
    tmp = os.path.join(salida, "_base " + modo); os.makedirs(tmp, exist_ok=True); j = os.path.join(tmp, "pieza.json")
    json.dump(d, open(j, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    c, o = correr("generar_winunisoft.py", j, tmp)
    nc = os.path.join(tmp, d["nombre"].strip().capitalize() + " TP.nc")
    if not os.path.isfile(nc): return {"nombre": nombre, "estado": "error", "fallas": [o[-300:]]}
    B = [l for l in open(nc).read().splitlines() if l]
    G.PASO_NC = 0.1; G.R_PUNTA[3] = 0.4
    L = armar(d, B, modo)
    for ext in (".prj", ".txt", ".wmf"): shutil.copyfile(nc[:-3] + ext, base + ext)
    shutil.copyfile(base + ".prj", base + " desplegado.prj")
    # el acabado del programa base repite lo que ya hizo el G70: se saca cada pasada que no hace falta
    ok, peor, o = controlar(j, base, L); sacadas = 0
    if ok:
        i0 = L.index("G70 P10 Q20") + 2; k = i0
        while k < len(L):
            if re.match(r"T0[34]", L[k]):
                fin = L.index("G00 Z100", k); cuerpo = L[k + 3:fin]; ps = pasadas(["", ""] + cuerpo, d["bruto"]["d"] + 3.0); q = 0
                while q < len(ps):
                    pr = ps[:q] + ps[q + 1:]
                    N = L[:k] + (L[k:k + 3] + [l for p in pr for l in p] + ["G00 Z100"] if pr else []) + L[fin + 1:]
                    c2, p2, o2 = controlar(j, base, N)
                    if c2 and p2 <= peor + 0.02:
                        ps, L, o, sacadas = pr, N, o2, sacadas + 1; fin = L.index("G00 Z100", k) if pr else k - 1
                    else: q += 1
                k = fin + 1
            else: k += 1
    L = con_avance(L); ok, peor, o = controlar(j, base, L)
    alt = None
    if d.get("rosca"):
        h = max((r["d"] - r["nucleo"]) / 2 for r in d["rosca"]); alt = math.ceil((h + .4) * 2) / 2
        a = d["rosca"][0].get("angulo", 60)
        W.HTAS["_r"] = dict(W.HTAS["roscado"], desc="MMTER2020K16-C", hw=20, hh=125, cx=max(5, alt), cz=0,
                            geo="IC=0.00000 Orient.=0.00000 _Orient.=60.00000 Alpha=%.5f Height=%.5f" % (a, alt))
        t = open(base + ".prj", encoding="latin-1", newline="").read(); t = re.sub(r"Tool=T7\^[^\r\n]*\r\n", "", t)
        t = re.sub(r"((?:Tool=T5\^)[^\r\n]*\r\n)", lambda m: m[1] + W.linea_herramienta(7, "_r") + "\r\n", t)
        open(base + ".prj", "w", encoding="latin-1", newline="").write(t)
    with open(base + ".nc", "w", newline="") as a: a.write("\r\n".join(L) + "\r\n")
    cp, op = correr("control_programa.py", base + " desplegado.nc")
    F = revisar_ciclos(L, d, alt) + [l for l in op.splitlines() if l.startswith("FALLA") and cp] + ([] if ok else [l.strip() for l in o.splitlines() if "hasta" in l or "FALLA" in l])
    return {"nombre": nombre, "nc": base + ".nc", "estado": "NO PASA" if F else "PASA", "fallas": F, "lineas": len(L), "base": len(B),
            "peor": peor, "sacadas": sacadas}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pieza"); ap.add_argument("salida"); ap.add_argument("--desbaste", choices=("g71", "g72"), default="g71"); ap.add_argument("--nombre")
    a = ap.parse_args(); r = hacer(a.pieza, a.salida, a.desbaste, a.nombre)
    print("%s: %s (%s lineas; con G90, %s). Peor sobrante %.2f mm" % (r["nombre"], r["estado"], r.get("lineas"), r.get("base"), r.get("peor", 0)))
    for x in r["fallas"]: print("  FALLA", x)
    return 0 if r["estado"] == "PASA" else 1


if __name__ == "__main__":
    sys.exit(main())
