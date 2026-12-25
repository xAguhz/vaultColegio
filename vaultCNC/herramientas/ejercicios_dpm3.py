#!/usr/bin/env python3
"""Programas de los ejercicios de Diseño y Procesamiento Mecánico III (torno CNC, Fanuc 16i-TA).

Dos cuadernillos:
  CP = "Continuidad pedagógica" (ejercicios 5 a 10: cilindrado y frenteado con G01, T0101 y T0202)
  EJ = "Ejercicios de programación" (ejercicios 1 a 10: G90/G94, G02/G03, ranurado, perforado,
       y en el segundo cuatrimestre ciclos fijos G71/G72/G70/G75/G74/G76)

Cada ejercicio arma su .nc a partir del perfil de la pieza y escribe el proyecto de WinUnisoft.
Los pasos de desbaste se calculan con un sobrematerial "caja" de 1 mm en X (diámetro) y 1 mm en Z:
una pasada se corta donde el perfil + sobrematerial llega a su altura.

Uso: python3 ejercicios_dpm3.py [--wine]     (--wine copia los proyectos a Proyectos/DPM3CP y DPM3EJ)
"""
import json
import math
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proyecto_wus  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "..", "WinUnisoft")
WUS = os.path.expanduser("~/.wine-winunisoft/drive_c/Program Files (x86)/WinUnisoft multicnc/Proyectos")

OX = 0.5    # sobrematerial radial (1 mm en diámetro)
OZ = 1.0    # sobrematerial en Z
AP = 2.0    # profundidad de pasada (radial) → 4 mm en diámetro
ANCHO_T5 = 3.0  # ancho de la cuchilla de ranurar (referencia en la esquina izquierda)
CAMBIO = "G00 X150 Z100"


# ---------------------------------------------------------------- números
def fmt(v):
    s = ("%.3f" % (v + 0.0)).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def f_(v):
    s = fmt(v)
    return s[1:] if s.startswith("0.") else s


def techo(v, paso=0.1):
    return round(math.ceil(v / paso - 1e-6) * paso, 3)


def piso(v, paso=0.1):
    return round(math.floor(v / paso + 1e-6) * paso, 3)


S_MAX = 4000   # velocidad máxima del torno Apolo (WinUnisoft no acepta más)


def rpm(vc, d):
    return int(round(vc * 1000 / (math.pi * d)))


def s_prog(n):
    return min(n, S_MAX)


# ---------------------------------------------------------------- perfil
def contorno(vertices):
    """vertices: [(D, Z)] o [(D, Z, 'R', r)] o [(D, Z, 'C', c)] (radio o chaflán en esa esquina).
    Devuelve elementos [('L', D, Z) | ('A', D, Z, R, 'G02'/'G03')] desde el primer punto, recorriendo
    en el orden dado. Trabaja en radio internamente."""
    pts = [(v[1], v[0] / 2) for v in vertices]   # (z, r)
    out = [("P", vertices[0][0], vertices[0][1])]
    for i in range(1, len(vertices)):
        v = vertices[i]
        if len(v) == 2 or i == len(vertices) - 1:
            out.append(("L", v[0], v[1]))
            continue
        c = pts[i]
        a, b = pts[i - 1], pts[i + 1]
        u = (c[0] - a[0], c[1] - a[1]); lu = math.hypot(*u); u = (u[0] / lu, u[1] / lu)
        w = (b[0] - c[0], b[1] - c[1]); lw = math.hypot(*w); w = (w[0] / lw, w[1] / lw)
        if v[2] == "C":
            t1 = (c[0] - u[0] * v[3], c[1] - u[1] * v[3])
            t2 = (c[0] + w[0] * v[3], c[1] + w[1] * v[3])
            out.append(("L", t1[1] * 2, t1[0]))
            out.append(("L", t2[1] * 2, t2[0]))
        else:
            R = v[3]
            cosang = max(-1.0, min(1.0, u[0] * w[0] + u[1] * w[1]))
            dev = math.acos(cosang)                      # ángulo de desvío
            t = R * math.tan(dev / 2)
            t1 = (c[0] - u[0] * t, c[1] - u[1] * t)
            t2 = (c[0] + w[0] * t, c[1] + w[1] * t)
            cruz = u[0] * w[1] - u[1] * w[0]
            out.append(("L", t1[1] * 2, t1[0]))
            out.append(("A", t2[1] * 2, t2[0], R, "G03" if cruz > 0 else "G02"))
    # quita líneas de largo cero
    limpio = [out[0]]
    for e in out[1:]:
        p = limpio[-1]
        if e[0] == "L" and abs(e[1] - p[1]) < 1e-9 and abs(e[2] - p[2]) < 1e-9:
            continue
        limpio.append(e)
    return limpio


def muestras(cont, paso=0.1):
    """Puntos (r, z) a lo largo del contorno."""
    pts = []
    x0, z0 = cont[0][1], cont[0][2]
    pts.append((x0 / 2, z0))
    for e in cont[1:]:
        x1, z1 = e[1], e[2]
        if e[0] == "L":
            n = max(1, int(math.hypot((x1 - x0) / 2, z1 - z0) / paso))
            for k in range(1, n + 1):
                pts.append(((x0 + (x1 - x0) * k / n) / 2, z0 + (z1 - z0) * k / n))
        else:
            R, g = e[3], e[4]
            p0, p1 = (z0, x0 / 2), (z1, x1 / 2)
            mz, mr = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            dz, dr = p1[0] - p0[0], p1[1] - p0[1]
            q = math.hypot(dz, dr)
            h = math.sqrt(max(0.0, R * R - (q / 2) ** 2))
            nz, nr = -dr / q, dz / q            # normal a la izquierda de la cuerda
            s = 1 if g == "G03" else -1         # G03 = antihorario: centro a la izquierda
            cz, cr = mz + s * nz * h, mr + s * nr * h
            a0 = math.atan2(p0[1] - cr, p0[0] - cz)
            a1 = math.atan2(p1[1] - cr, p1[0] - cz)
            if g == "G03":
                while a1 < a0:
                    a1 += 2 * math.pi
            else:
                while a1 > a0:
                    a1 -= 2 * math.pi
            n = max(4, int(abs(a1 - a0) * R / paso))
            for k in range(1, n + 1):
                a = a0 + (a1 - a0) * k / n
                pts.append((cr + R * math.sin(a), cz + R * math.cos(a)))
        x0, z0 = x1, z1
    return pts


def z_tope(pts, D):
    """Z hasta donde puede llegar una pasada longitudinal a diámetro D (None = sin tope)."""
    rl = D / 2
    zs = [z + OZ for (r, z) in pts if r + OX > rl + 1e-9]
    return techo(max(zs)) if zs else None


def x_tope(pts, zl):
    """Diámetro hasta donde puede bajar una pasada de frenteado en Z = zl."""
    rs = [r for (r, z) in pts if z > zl - OZ + 1e-9]
    return techo(2 * (max(rs) + OX)) if rs else 0.0


def niveles(desde, hasta, paso=2 * AP):
    """Diámetros de pasada de 'desde' a 'hasta' (incluido), cada 'paso'; si el último salto es < 1 mm, se junta."""
    lv, d = [], desde
    while d - paso > hasta + 1e-9:
        d -= paso
        lv.append(round(d, 3))
    if lv and lv[-1] - hasta < 1.0 - 1e-9:
        lv.pop()
    lv.append(hasta)
    return lv


def niveles_z(desde, hasta, paso=AP):
    """Planos Z de frenteado de 'desde' (no incluido) a 'hasta' (incluido)."""
    lv, z = [], desde
    while z - paso > hasta + 1e-9:
        z -= paso
        lv.append(round(z, 3))
    if lv and lv[-1] - hasta < 0.5 - 1e-9:
        lv.pop()
    lv.append(hasta)
    return lv


# ---------------------------------------------------------------- programa
class Prog:
    def __init__(self, cero="G54", seguro=None):
        self.l = ["%", "O0001", cero]
        self.tools = {}
        self.seguro = seguro
        self.f = None

    def F(self, f):
        """' F..' solo si cambia el avance (es modal)."""
        if f is None or self.f == f:
            return ""
        self.f = f
        return " F" + f_(f)

    def ir(self, x, z):
        """Aproximación sin cruzar material: sube a X seguro, se mueve en Z y baja en X."""
        self("G00 X%s" % fmt(self.seguro), "Z%s" % fmt(z), "X%s" % fmt(x))

    def __call__(self, *lineas):
        self.l.extend(lineas)

    def herramienta(self, t, clave, vc=None, s=None, comentario=None):
        self.tools[t] = clave
        self.f = None
        if len(self.l) > 3:
            self(CAMBIO)
        self("T%02d%02d" % (t, t))
        if vc is not None:
            self("G96 S%d M3" % vc)
        else:
            self("G97 S%d M3" % s_prog(s))

    def perfil(self, cont, f=None, desde=1, primera_f=True):
        """Escribe el contorno como G01/G02/G03 (desde el elemento 'desde'); solo los ejes que cambian."""
        g_ant = None
        x, z = cont[desde - 1][1], cont[desde - 1][2]
        for i, e in enumerate(cont[desde:]):
            fx = (" F" + f_(f)) if (f and primera_f and i == 0) else ""
            if e[0] == "L":
                ejes = ("X" + fmt(e[1]) if abs(e[1] - x) > 1e-6 else "") + \
                       (" Z" + fmt(e[2]) if abs(e[2] - z) > 1e-6 else "")
                self((("G01 " if g_ant != "G01" else "") + ejes.strip() + fx).strip())
                g_ant = "G01"
            else:
                self("%s X%s Z%s R%s%s" % (e[4], fmt(e[1]), fmt(e[2]), fmt(e[3]), fx))
                g_ant = e[4]
            x, z = e[1], e[2]

    def fin(self):
        self(CAMBIO, "M30", "%")
        if not any(l.startswith("N") for l in self.l):
            return "\n".join(self.l)
        # con ciclos fijos (P/Q) se numeran todos los bloques, como en los ejemplos de WinUnisoft
        out, mapa, k = [], {}, 0
        for l in self.l:
            if l in ("%",) or l.startswith("O"):
                out.append(l)
                continue
            k += 10
            if l.startswith("N"):
                et, l = l.split(" ", 1)
                mapa[et[1:]] = k
            out.append("N%d %s" % (k, l))
        import re
        return "\n".join(re.sub(r"\b([PQ])(\d+)\b", lambda m: m.group(1) + str(mapa.get(m.group(2), m.group(2)))
                                if re.search(r"G7[0-3] P", m.string) else m.group(0), l) for l in out)


def g90(P, pts, d_desde, d_hasta, f, z_fin, x_ini, primera=True, z_ini=2):
    """Grupo de cilindrados G90 de d_desde a d_hasta."""
    out = []
    for D in niveles(d_desde, d_hasta):
        zt = z_tope(pts, D)
        z = z_fin if zt is None else max(zt, z_fin)
        if z >= 0:
            continue
        out.append((D, z))
    if not out:
        return
    P("G00 X%s Z%s" % (fmt(x_ini), fmt(z_ini)))
    for i, (D, z) in enumerate(out):
        if i == 0:
            P("G90 X%s Z%s%s" % (fmt(D), fmt(z), P.F(f)))
        else:
            P("X%s" % fmt(D) + ("" if z == out[i - 1][1] else " Z%s" % fmt(z)))
    return out


def g94(P, pts, z_desde, z_hasta, f, x_ini, x_min=0.0, z_ini=2):
    """Grupo de frenteados G94 en planos Z de z_desde a z_hasta; X final según el perfil (no menor que x_min)."""
    out = []
    for zl in niveles_z(z_desde, z_hasta):
        X = max(x_tope(pts, zl), x_min)
        if X >= x_ini - 0.5:
            continue
        out.append((X, zl))
    if not out:
        return
    P("G00 X%s Z%s" % (fmt(x_ini), fmt(z_ini)))
    for i, (X, zl) in enumerate(out):
        if i == 0:
            P("G94 X%s Z%s%s" % (fmt(X), fmt(zl), P.F(f)))
        else:
            P(("" if X == out[i - 1][0] else "X%s " % fmt(X)) + "Z%s" % fmt(zl))
    return out


def ranura_g94(P, x_ini, x_fondo, z_izq, z_der, f, primera_f=True):
    """Ranura con G94 y cuchilla de 3 mm (referencia esquina izquierda), de izquierda a derecha.
    Se llega con P.ir: sin diagonales que crucen la pieza."""
    zs, z = [], z_izq
    while z < z_der - ANCHO_T5 - 1e-9:
        zs.append(round(z, 3))
        z += 2.5
    zs.append(round(z_der - ANCHO_T5, 3))
    P.ir(x_ini, zs[0])
    for i, zz in enumerate(zs):      # un G94 por bajada, con la Z del G00 anterior: asi no arrastra de costado (RG-10)
        if i: P("G00 Z%s" % fmt(zz))
        P("G94 X%s Z%s%s" % (fmt(x_fondo), fmt(zz), P.F(f)))


def perforar_g01(P, d, prof, f, picada=6):
    """Perforado con G01 y salidas con G00 (picado). prof = profundidad útil; se suma la punta de 118°."""
    zf = -round(prof + 0.3 * d, 1)
    P("G00 X0 Z2")
    z = 0.0
    while z > zf + 1e-9:
        zn = max(zf, z - picada)
        if z < 0:
            P("G00 Z%s" % fmt(z + 1))
        P("G01 Z%s%s" % (fmt(zn), P.F(f)))
        P("G00 Z2")
        z = zn
    return zf


# ---------------------------------------------------------------- piezas
def pieza_cp(radios):
    """Pieza de la continuidad pedagógica (ejercicios 7 a 10)."""
    if radios:
        return [(0, 0), (40, 0, "R", 5), (40, -40), (84, -40, "R", 6), (84, -101)]
    return [(0, 0), (30, 0), (40, -5), (40, -40), (72, -40), (84, -46), (84, -101)]


def P1():   # ejercicios 1 y 2
    fin = [(0, 0), (22, 0), (33, -24), (33, -38, "R", 4), (63, -38, "C", 3), (63, -55), (41, -55), (41, -69),
           (63, -69), (63, -82), (81, -82, "R", 4), (81, -97, "R", 3), (63, -97, "R", 3), (63, -113, "R", 3),
           (95, -113, "C", 3), (95, -125)]
    env = [(0, 0), (22, 0), (33, -24), (33, -38, "R", 4), (63, -38, "C", 3), (63, -82), (81, -82),
           (81, -113), (95, -113, "C", 3), (95, -125)]
    return fin, env


def P2():   # ejercicios 3 y 4 (radios y biselados 3 mm)
    env = [(0, 0), (32, 0), (32, -35), (56, -59), (70, -59, "C", 3), (70, -98, "R", 3), (97, -98), (97, -112),
           (115, -112, "C", 3), (115, -135)]
    return env


def P3():   # ejercicio 5 (radios y biselados 4 mm)
    env = [(0, 0), (28, 0), (28, -30), (38, -30), (38, -62), (50, -62), (50, -71), (64, -95), (80, -95),
           (80, -118), (98, -118, "C", 4), (98, -130)]
    return env


def P4():   # ejercicio 6
    env = [(0, 0), (28, 0), (28, -30), (38, -30), (38, -62), (50, -62), (50, -71), (64, -95), (80, -95),
           (80, -118), (98, -118), (98, -130)]
    return env


# ---------------------------------------------------------------- CONTINUIDAD
def cp5():
    P = Prog()
    P.herramienta(1, "desbaste", vc=130)
    passes = [(88, -101), (84, -101)] + [(d, -40) for d in niveles(84, 40)]
    P("G00 X96 Z5", "X%s" % fmt(passes[0][0]))
    ant = 92
    for i, (D, z) in enumerate(passes):
        if i:
            P("G00 Z5", "X%s" % fmt(D))
        P(("G01 Z%s F.22" if i == 0 else "G01 Z%s") % fmt(z))
        P("X%s" % fmt(92 if z == -101 else ant))
        ant = D
    return P, dict(bruto=(90, 150))


def cp6():
    P = Prog("G10 P0 Z-149")
    P.herramienta(1, "desbaste", vc=130)
    zs = niveles_z(0, -101)
    for i, z in enumerate(zs):
        X = 40 if z >= -40 else 84
        P("G00 Z%s" % fmt(z) if i else "G00 X96 Z%s" % fmt(z))
        P(("G01 X%s F.22" if i == 0 else "G01 X%s") % fmt(X))
        P("G00 X96")
    return P, dict(bruto=(90, 150), g54z=0)


def _cp_desbaste_cil(P, pts, z_fin=-101):
    """Cilindrados con G01 de Ø90 hacia adentro, con sobrematerial (pasadas calculadas)."""
    P("G00 X96 Z2")
    d_ant = 90
    for D in niveles(90, 85) + [d for d in niveles(85, 1, 4) if d >= 1]:
        zt = z_tope(pts, D)
        z = z_fin if zt is None else max(zt, z_fin)
        if z >= 0.5:
            break
        P("G00 X%s" % fmt(D))
        P("G01 Z%s F.22" % fmt(z) if d_ant == 90 else "G01 Z%s" % fmt(z))
        P("X%s" % fmt(min(d_ant + 2, 92) if z != z_fin else 92))
        P("G00 Z2")
        d_ant = D


def _cp_desbaste_fre(P, pts, z_fin=-101):
    primera = True
    for zl in niveles_z(1, z_fin):
        X = x_tope(pts, zl)
        if X >= 90:
            continue
        P("G00 X96 Z%s" % fmt(zl) if primera else "G00 Z%s" % fmt(zl))
        P("G01 X%s F.22" % fmt(X) if primera else "G01 X%s" % fmt(X))
        P("G00 X96")
        primera = False


def _cp_fin(P, cont, vc, f):
    P.herramienta(2, "terminacion", vc=vc)
    P("G00 X0 Z2")
    P("G01 Z0 F%s" % f_(f))
    P.perfil(cont, desde=1, primera_f=False)
    P("X92", "G00 Z5")


def cp_dos(radios, frente, vc1, f1, vc2, f2):
    cont = contorno(pieza_cp(radios))
    pts = muestras(cont)
    P = Prog("G10 P0 Z-149" if frente else "G54")
    P.herramienta(1, "desbaste", vc=vc1)
    (_cp_desbaste_fre if frente else _cp_desbaste_cil)(P, pts)
    P.l = [l.replace("F.22", "F" + f_(f1)) for l in P.l]
    _cp_fin(P, cont, vc2, f2)
    return P, dict(bruto=(90, 150), g54z=0 if frente else None)


# ---------------------------------------------------------------- EJERCICIOS 1 a 6
def ej12(orden, t1, t3, t5, t10):
    fin, env = P1()
    cf, ce = contorno(fin), contorno(env)
    pts = muestras(ce)
    P = Prog(seguro=106)
    P.herramienta(1, "desbaste", vc=t1[0])
    f = t1[1]
    for g in orden:
        if g == "G90a":
            g90(P, pts, 100, 96, f, -125, 102)
        elif g == "G90b":
            g90(P, pts, 96, 82, f, -125, 102)
        elif g == "G90c":
            g90(P, pts, 82, 64, f, -125, 102)
        elif g == "G90d":    # escalones del cono
            g90(P, pts, 34, 23, f, -125, 36)
        elif g == "G94a":
            g94(P, pts, 1, -37, f, 102 if orden[0] == "G94a" else 66, x_min=34)
        elif g == "G94b":
            g94(P, pts, 1, -23, f, 36)
    # cono con G01-G00
    P("G00 X23 Z2", "G01 Z1", "X34 Z-23", "G00 X36", "Z2")
    # terminación T03
    P.herramienta(3, "terminacion", vc=t3[0])
    P("G00 X0 Z2", "G01 Z0 F%s" % f_(t3[1]))
    # hasta Z-94 sobre el Ø81 (lo que sigue es de la cuchilla de ranurar)
    t3 = contorno([(0, 0), (22, 0), (33, -24), (33, -38, "R", 4), (63, -38, "C", 3), (63, -82),
                   (81, -82, "R", 4), (81, -94)])
    P.perfil(t3, desde=1, primera_f=False)
    P("X84", "G00 X102")
    # ranurado T05
    P.herramienta(5, "ranurado", vc=t5[0])
    P.ir(98, -113)                                  # el R3 concavo de Z-113 queda para el perfil
    P("G94 X69 Z-113" + P.F(t5[1]))
    ranura_g94(P, 98, 63, -110, -100, t5[1])
    ranura_g94(P, 66, 41, -69, -55, t5[1])
    P.ir(84, -97)
    P("G01 X81", "G03 X75 Z-100 R3", "G01 X69", "G02 X63 Z-103 R3",
      "G01 Z-110", "G02 X69 Z-113 R3", "G01 X89", "X95 Z-116", "Z-125", "G00 X102")
    # perforado T10
    n = rpm(t10[0], 11)
    P.herramienta(10, ("broca", 11), s=n)
    perforar_g01(P, 11, 18, t10[1])
    return P, dict(bruto=(100, 160), rpm={"T10": n}, broca=11)


def ej34(orden, t1, t3, t5, t10):
    env = P2()
    ce = contorno(env)
    pts = muestras(ce)
    P = Prog(seguro=126)
    P.herramienta(1, "desbaste", vc=t1[0])
    f = t1[1]
    for g in orden:
        if g == "G90a":
            g90(P, pts, 120, 116, f, -135, 122)
        elif g == "G90b":
            g90(P, pts, 116, 98, f, -135, 122)
        elif g == "G90c":
            g90(P, pts, 98, 71, f, -135, 122)
        elif g == "G94a":
            g94(P, pts, 1, -34, f, 122 if orden[0] == "G94a" else 73, x_min=33)
        elif g == "G94b":
            g94(P, pts, -34, -58, f, 122 if orden[0] == "G94a" else 73, x_min=33)
    P("G00 X33 Z2", "G01 Z-34", "X57 Z-58", "G00 X73", "Z2")
    P.herramienta(3, "terminacion", vc=t3[0])
    P("G00 X0 Z2", "G01 Z0 F%s" % f_(t3[1]), "X26", "G03 X32 Z-3 R3", "G01 Z-35", "X56 Z-59", "X64",
      "X70 Z-62", "Z-95", "G02 X76 Z-98 R3", "G01 X91", "G03 X97 Z-101 R3", "G01 Z-112",
      "X109", "X115 Z-115", "Z-135", "X122")
    P.herramienta(5, "ranurado", vc=t5[0])
    ranura_g94(P, 34, 22, -27, -8, t5[1])
    ranura_g94(P, 72, 56, -85, -73, t5[1])
    P.ir(72, -91)
    P("G01 X70", "G02 X64 Z-88 R3", "G01 X62", "G03 X56 Z-85 R3", "G01 Z-76",
      "G03 X62 Z-73 R3", "G01 X64", "G02 X70 Z-70 R3", "G00 X122")
    n = rpm(t10[0], 15)
    P.herramienta(10, ("broca", 15), s=n)
    perforar_g01(P, 15, 23, t10[1])
    return P, dict(bruto=(120, 180), rpm={"T10": n}, broca=15)


def ej56(ej, t1, t3, t5, t10):
    env = P3() if ej == 5 else P4()
    pts = muestras(contorno(env))
    P = Prog(seguro=111)
    P.herramienta(1, "desbaste", vc=t1[0])
    f = t1[1]

    def g90s():
        g90(P, pts, 105, 99, f, -130, 107)
        g90(P, pts, 99, 81, f, -130, 107)
        g90(P, pts, 81, 53, f, -130, 107)

    def g94s(xi):
        g94(P, pts, 1, -29, f, xi, x_min=29)
        g94(P, pts, -29, -61, f, xi, x_min=39)
        g94(P, pts, -61, -70, f, xi, x_min=51)
    if ej == 5:
        g90s(); g94s(55)
    else:
        g94s(107); g90s()
    P("G00 X51 Z2", "G01 Z-70", "X65 Z-94", "G00 X107", "Z2")
    P.herramienta(3, "terminacion", vc=t3[0])
    if ej == 5:
        P("G00 X0 Z2", "G01 Z0 F%s" % f_(t3[1]), "X20", "X28 Z-4", "Z-30", "X30", "G03 X38 Z-34 R4",
          "G01 Z-62", "X42", "G03 X50 Z-66 R4", "G01 Z-71", "X64 Z-95", "X72", "G03 X80 Z-99 R4",
          "G01 Z-117", "X84", "G00 X107")
    else:
        P("G00 X0 Z2", "G01 Z0 F%s" % f_(t3[1]), "X20", "G03 X28 Z-4 R4", "G01 Z-30", "X30", "X38 Z-34",
          "Z-62", "X42", "G03 X50 Z-66 R4", "G01 Z-71", "X64 Z-95", "X72", "X80 Z-99", "Z-118", "X90",
          "G03 X98 Z-122 R4", "G01 Z-130", "X107")
    P.herramienta(5, "ranurado", vc=t5[0])
    if ej == 5:
        ranura_g94(P, 40, 18, -49, -44, t5[1])
        ranura_g94(P, 96, 64, -118, -103, t5[1])
        P.ir(96, -118)       # el ultimo G94 ya no vuelve a Z-118
        P("G01 X90", "X98 Z-122", "Z-130", "G00 X107")
        P.ir(40, -57)
        P("G01 X38", "G02 X30 Z-53 R4", "G01 X26", "G03 X18 Z-49 R4", "G01 Z-47",
          "G03 X26 Z-43 R4", "G01 X30", "G02 X38 Z-39 R4", "G00 X107")
        d = 16
    else:
        ranura_g94(P, 40, 27, -53, -40, t5[1])
        ranura_g94(P, 40, 26, -53, -40, t5[1])
        P.ir(40, -57)
        P("G01 X38", "G02 X30 Z-53 R4", "G01 X26", "Z-43", "X30", "G02 X38 Z-39 R4",
          "G00 X107")
        d = 8
    n = rpm(t10[0], d)
    P.herramienta(10, ("broca", d), s=n)
    perforar_g01(P, d, 28, t10[1])
    return P, dict(bruto=(105, 170), rpm={"T10": n}, broca=d)


# ---------------------------------------------------------------- EJERCICIOS 7 a 10 (ciclos fijos)
def convexo(x0, z0, x1, z1, R):
    """Cuarto de circulo convexo en dos tramos: G71 y G72 desbastan por la cuerda, y la de un R4 entero se mete
    1,17 mm (CF-7). Partido se mete 0,30. Vale para el recorrido hacia la base (G03) y hacia el frente (G02)."""
    c, s = R * math.cos(math.pi / 4), 1 if z1 < z0 else -1
    zc, rc = min(z0, z1), min(x0, x1) / 2
    g = "G03" if s > 0 else "G02"
    return ["%s X%s Z%s R%s" % (g, fmt(2 * (rc + c)), fmt(zc + c), fmt(R)), "X%s Z%s R%s" % (fmt(x1), fmt(z1), fmt(R))]


def pasada_g76(altura, pasadas=14):
    """Q minimo y primera pasada del G76, en micras: Q = altura / (pasadas + 1) y la primera es el doble (RO-5)."""
    q = int(math.ceil(altura / (pasadas + 1) / 10) * 10)
    return q, 2 * q


def g74(P, d, prof, f):
    zf = -round(prof + 0.3 * d, 1)
    P("G00 X0 Z2", "G74 R1", "G74 Z%s Q5000 F%s" % (fmt(zf), f_(f)), "G00 Z5")
    return zf


def ej7():
    P = Prog(seguro=116)
    P.herramienta(1, "desbaste", vc=175)
    P("G00 X112 Z2", "G72 W2 R1", "G72 P100 Q200 U1 W1 F.23",
      "N100 G00 Z-120", "G01 X106", "Z-114", "X100 Z-111", "X60", "Z-77", "X44 Z-62", "Z-53",
      *convexo(44, -53, 38, -50, 3), "G01 X32", "Z-3", "X26 Z0", "N200 X0")
    P.herramienta(3, "terminacion", vc=220)
    P("G00 X112 Z2 F.15", "G70 P100 Q200", "G00 X115")
    P.herramienta(5, "ranurado", vc=120)
    P.ir(34, -36)
    P("G75 R0.5", "G75 X16 Z-47 P2000 Q2500 F.13")
    P.ir(62, -91)
    P("G75 R0.5", "G75 X30 Z-105 P2000 Q2500")
    P.ir(40, -50)
    P("G01 X22", "G03 X16 Z-47 R3", "G01 Z-36", "G03 X22 Z-33 R3", "G01 X26",
      "X32 Z-30", "G00 X62")
    P.ir(62, -111)
    P("G01 X60", "G02 X54 Z-108 R3", "G01 X36", "G03 X30 Z-105 R3", "G01 Z-91",
      "G03 X36 Z-88 R3", "G01 X54", "G02 X60 Z-85 R3", "G00 X115")
    n = rpm(160, 12)
    P.herramienta(10, ("broca", 12), s=n)
    g74(P, 12, 28, 0.17)
    return P, dict(bruto=(110, 175), rpm={"T10": n}, broca=12)


def ej8():
    P = Prog(seguro=121)
    P.herramienta(1, "desbaste", vc=180)
    P("G00 X117 Z2", "G71 U2 R1", "G71 P100 Q200 U1 W1 F.2",
      "N100 G00 X0", "G01 Z0", "X22", "X30 Z-4", "Z-15", "X52 Z-28", "Z-65", "X56", *convexo(56, -65, 64, -69, 4),
      "G01 Z-109", "X76", *convexo(76, -109, 84, -113, 4), "G01 Z-121", "G02 X92 Z-125 R4", "G01 X104",
      *convexo(104, -125, 112, -129, 4), "G01 Z-138", "N200 X117")
    P.herramienta(3, "terminacion", vc=200)
    P("G00 X117 Z2 F.16", "G70 P100 Q200", "G00 X120")
    P.herramienta(5, "ranurado", vc=110)
    P.ir(54, -50)
    P("G75 R0.5", "G75 X40 Z-61 P2000 Q2500 F.12")
    P.ir(66, -97)
    P("G75 R0.5", "G75 X44 Z-105 P2000 Q2500")
    P.ir(58, -65)
    P("G01 X48", "G03 X40 Z-61 R4", "G01 Z-50", "G03 X48 Z-46 R4", "G01 X52 Z-44",
      "G00 X66")
    P.ir(66, -109)
    P("G01 X52", "G03 X44 Z-105 R4", "G01 Z-97", "G03 X52 Z-93 R4", "G01 X56",
      "G02 X64 Z-89 R4", "G00 X120")
    n = rpm(140, 16)
    P.herramienta(10, ("broca", 16), s=n)
    g74(P, 16, 43, 0.17)
    return P, dict(bruto=(115, 180), rpm={"T10": n}, broca=16)


def ej9():
    P = Prog(seguro=66)
    P.herramienta(1, "desbaste", vc=170)
    P("G00 X62 Z2", "G71 U2 R1", "G71 P100 Q200 U1 W1 F.22",
      "N100 G00 X0", "G01 Z0", "X28.9", "X34.9 Z-3", "Z-54", "X46", "X50 Z-56", "Z-71", "X56 Z-74",
      "Z-114", "N200 X62")
    P.herramienta(3, "terminacion", vc=230)
    P("G00 X62 Z2 F.17", "G70 P100 Q200", "G00 X64")
    P.herramienta(5, "ranurado", vc=130)
    P.ir(37, -43)
    P("G75 R0.5", "G75 X29 Z-50 P2000 Q2500 F.1")
    P.ir(58, -87)
    P("G75 R0.5", "G75 X36 Z-104 P2000 Q2500")
    P.ir(37, -38)
    P("G01 X34.9", "X29 Z-43", "Z-50", "G02 X37 Z-54 R4", "G01 X48", "G00 X62")
    P.ir(62, -115)
    P("G01 X56", "X52 Z-117", "G00 X64")
    broca = 13.5
    n = rpm(140, broca)
    P.herramienta(10, ("broca", broca), s=n)
    g74(P, broca, 35, 0.17)
    n7 = rpm(170, 34.925)
    P.herramienta(7, "roscado55", s=n7)
    q, q1 = pasada_g76(2710)
    P("G00 X40 Z9", "G76 P010055 Q%d R0.05" % q, "G76 X29.5 Z-45 R0 P2710 Q%d F4.233" % q1, "G00 X64")
    return P, dict(bruto=(60, 160), rpm={"T10": n, "T07": n7}, broca=broca)


def ej10():
    P = Prog(seguro=111)
    P.herramienta(1, "desbaste", vc=190)
    P("G00 X107 Z2", "G71 U2 R1", "G71 P100 Q200 U1 W1 F.25", "N100 G00 X0", "G01 Z0", "X24",
      *convexo(24, 0, 30, -3, 3), "G01 Z-20", "X40 Z-30", "Z-38", "X54", "X60 Z-41", "Z-88.889", "X76 Z-96",
      "G02 X84 Z-100 R4", "G01 Z-106", "X92", *convexo(92, -106, 100, -110, 4), "G01 Z-125", "N200 X107")
    P.herramienta(3, "terminacion", vc=240)
    P("G00 X107 Z2 F.15", "G70 P100 Q200", "G00 X110")
    P.herramienta(5, "ranurado", vc=110)
    P.ir(62, -68)
    P("G75 R0.5", "G75 X40 Z-80 P2000 Q2500 F.1")
    P.ir(62, -65)
    P("G01 X60", "X54 Z-68", "X40", "Z-80", "X60 Z-88.889", "G00 X110")
    broca = 10.5
    n = rpm(160, broca)
    P.herramienta(10, ("broca", broca), s=n)
    g74(P, broca, 30, 0.14)
    n7 = rpm(150, 60)
    P.herramienta(7, "roscado", s=n7)
    q, q1 = pasada_g76(2454)
    P.ir(66, -30)
    P("G76 P010060 Q%d R0.05" % q, "G76 X55.09 Z-72 R0 P2454 Q%d F4" % q1, "G00 X110")
    return P, dict(bruto=(105, 180), rpm={"T10": n, "T07": n7}, broca=broca)


EJERCICIOS = {
    "CP": {
        5: lambda: cp5(),
        6: lambda: cp6(),
        7: lambda: cp_dos(False, False, 130, 0.22, 190, 0.16),
        8: lambda: cp_dos(False, True, 130, 0.22, 190, 0.16),
        9: lambda: cp_dos(True, False, 145, 0.18, 200, 0.12),
        10: lambda: cp_dos(True, True, 140, 0.2, 210, 0.14),
    },
    "EJ": {
        1: lambda: ej12(["G90a", "G90b", "G90c", "G94a", "G90d"], (180, .22), (220, .15), (120, .12), (150, .16)),
        2: lambda: ej12(["G94a", "G94b", "G90a", "G90b", "G90c"], (190, .2), (210, .16), (110, .14), (160, .14)),
        3: lambda: ej34(["G90a", "G90b", "G90c", "G94a", "G94b"], (190, .22), (210, .16), (110, .12), (170, .15)),
        4: lambda: ej34(["G94a", "G94b", "G90a", "G90b", "G90c"], (170, .2), (200, .18), (120, .12), (170, .14)),
        5: lambda: ej56(5, (190, .23), (230, .15), (110, .1), (160, .17)),
        6: lambda: ej56(6, (165, .24), (240, .16), (125, .15), (180, .15)),
        7: ej7, 8: ej8, 9: ej9, 10: ej10,
    },
}

proyecto_wus.HTAS["roscado55"] = dict(proyecto_wus.HTAS["roscado"],
                                      geo=proyecto_wus.HTAS["roscado"]["geo"].replace("Alpha=60", "Alpha=55"),
                                      desc="NLL Roscar Exteriores 55")


def generar(wine=False):
    meta = {}
    for grupo, ejs in EJERCICIOS.items():
        carpeta = os.path.join(SALIDA, "DPM3 " + grupo)
        for n, fn in ejs.items():
            P, info = fn()
            nc = P.fin()
            nombre = "Ejercicio %02d" % n
            herr = {}
            for t, clave in P.tools.items():
                herr[t] = clave
            d, l = info["bruto"]
            proyecto_wus.escribir(carpeta, nombre, nc, d, l, herr, g54z=info.get("g54z"))
            if wine:
                dst = os.path.join(WUS, "DPM3" + grupo)
                os.makedirs(dst, exist_ok=True)
                for ext in (".prj", ".nc", ".txt", ".wmf"):
                    shutil.copyfile(os.path.join(carpeta, nombre + ext), os.path.join(dst, nombre + ext))
            meta["%s%d" % (grupo, n)] = dict(info, nombre=nombre, lineas=len(nc.split("\n")))
    with open(os.path.join(SALIDA, "DPM3 EJ", "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    return meta


if __name__ == "__main__":
    m = generar("--wine" in sys.argv)
    for k, v in m.items():
        print(k, v)
