#!/usr/bin/env python3
"""Escribe un proyecto de WinUnisoft (.prj + .nc + .txt + .wmf) a partir de un programa ya escrito.

Sirve para los ejercicios de programación (no piezas de ajedrez): el .nc se arma aparte
y acá solo se arma el proyecto con el bruto, el cero pieza y las herramientas pedidas.

    from proyecto_wus import escribir
    escribir(carpeta, "Ejercicio 1", texto_nc, diam=100, largo=160, herramientas=[1, 3, 5, 10])
"""
import os
import re
import shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
PLANTILLA = os.path.join(AQUI, "..", "WinUnisoft", "originales", "Alfil TP")

_BASE = ("Quadrant={q} Type={tipo} Part_number= NTGNAME=<USER> {geo} _DesgR=0.00000 _DesgL=0.00000 "
         "_DiametroDesg=0.00000 _LongitudDesg=0.00000 r={r:.5f} _CodForma={cf} P.Pnt=[0.0,0.0] "
         "H_Type=SIMPLEBAR H_Width={hw:.5f} H_Hght={hh:.5f} H_Clr_X={cx:.5f} H_Clr_Z={cz:.5f} "
         "H_Ang={ha:.5f} H_minD=0 Home_Name=<NONE> Rot_mode=CW color=0 ")

# Herramientas exteriores (mismos insertos del catálogo Kennametal que en los TP)
HTAS = {
    "desbaste": dict(desc="DCLN R/L 2020K12KC04", q=1, tipo="DIAMOND", r=0.4, cf=3,
                     geo="Orient.=5.00000 _Orient.=95.00000 IC=12.70000 _IC=12.70000 Alpha=80.00000",
                     hw=20, hh=125, cx=11, cz=6, ha=5),
    "terminacion": dict(desc="DVJN R/L 2020K16KC04", q=1, tipo="DIAMOND", r=0.4, cf=3,
                        geo="Orient.=52.00000 _Orient.=93.00000 IC=9.53000 _IC=9.53000 Alpha=35.00000",
                        hw=20, hh=125, cx=8, cz=2.5, ha=30),
    "ranurado": dict(desc="A4SM R/L 2016K0317 (3)", q=1, tipo="GROOVING", r=0.0, cf=3,
                     geo="Orient.=0.00000 _Orient.=90.00000 IC=3.00000 _IC=3.00000 Alpha=0.20000 Height=17.00000",
                     hw=20, hh=125, cx=16, cz=0, ha=0),
    "roscado": dict(desc="NLL Roscar Exteriores", q=1, tipo="THREAD", r=0.0, cf=3,
                    geo="IC=0.00000 Orient.=0.00000 _Orient.=60.00000 Alpha=60.00000 Height=4.00000",
                    hw=12, hh=70, cx=5, cz=-1, ha=0),
}


def linea_herramienta(n, clave=None, broca=None):
    """Línea Tool= del .prj. broca = diámetro (herramienta axial)."""
    if broca:
        d = "Broca D%g" % broca
        # En el torno, WinUnisoft corre la broca un diámetro en X (queda a radio D del eje).
        # La corrección de desgaste en X (_DesgR = -D) la vuelve al eje: el programa sigue con X0.
        cuerpo = ("Quadrant=3 Type=DRILL Part_number= D=%.2f H=%.2f _D=%.2f _H=%.2f Alpha=118.00 "
                  "_DesgR=%.2f _DesgL=0.00 Shank_D=%.2f Shank_H=40.00 color=0 " % (broca, 80, broca, 80, -broca, broca))
    else:
        h = HTAS[clave]
        d = h["desc"]
        cuerpo = _BASE.format(**{k: v for k, v in h.items() if k != "desc"})
    t = d.replace(" ", "^")
    return "Tool=T%d^%d:^%s _NumHta=%d _Corrector=%d _Descrip=%s %s" % (n, n, t, n, n, t, cuerpo)


def escribir(carpeta, nombre, nc, diam, largo, herramientas, g54z=None):
    """herramientas: dict {número: 'desbaste' | 'terminacion' | 'ranurado' | 'roscado' | ('broca', D)}."""
    os.makedirs(carpeta, exist_ok=True)
    g54z = largo - 1 if g54z is None else g54z
    with open(PLANTILLA + ".prj", encoding="latin-1", newline="") as f:
        prj = f.read().replace("\r\n", "\n")
    tools = [l for l in prj.split("\n") if l.startswith("Tool=T0^")]
    for n in sorted(herramientas):
        v = herramientas[n]
        tools.append(linea_herramienta(n, broca=v[1]) if isinstance(v, tuple) else linea_herramienta(n, v))
    prj = re.sub(r"(?m)^Tool=.*\n", "", prj)
    prj = prj.replace("[TOOLS]\n", "[TOOLS]\n" + "\n".join(tools) + "\n")
    prj = re.sub(r"(?m)^YMax/ZMax=.*$", "YMax/ZMax=%g" % largo, prj)
    prj = re.sub(r"(?m)^ZMax/DExt=.*$", "ZMax/DExt=%g" % diam, prj)
    prj = re.sub(r"(?m)^G54=.*$", "G54=0.00,0.00,%g" % g54z, prj)
    base = os.path.join(carpeta, nombre)
    with open(base + ".prj", "w", encoding="latin-1", newline="") as f:
        f.write(prj.replace("\n", "\r\n"))
    lineas = [l.strip() for l in nc.strip().split("\n") if l.strip()]
    with open(base + ".nc", "w", encoding="ascii", newline="") as f:
        f.write("\r\n".join(lineas) + "\r\n")
    for ext in (".txt", ".wmf"):
        shutil.copyfile(PLANTILLA + ext, base + ext)
    return base
