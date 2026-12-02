#!/usr/bin/env python3
"""Arma los dos informes (.docx) de los ejercicios de Diseño y Procesamiento Mecánico III.

Uso:
  python3 informe_dpm3.py <carpeta_capturas> <carpeta_salida> --alumno "Nombre" --curso "7°1" [--profesor "..."]

<carpeta_capturas> tiene: cpNN.png / ejNN.png (pantalla de WinUnisoft al terminar), plano_cpNN.png /
plano_ejNN.png (recorte del plano de la consigna), logo.png y tiempos.json ({"cp05": "00:12:34", ...}).
Los programas se leen de WinUnisoft/DPM3 CP y WinUnisoft/DPM3 EJ.
"""
import argparse
import json
import math
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from informe_tp import NS, W_TEXTO, ANCHO_CM, run, para, table, row, cell, tc, Imgs, png_size  # noqa: E402
import ejercicios_dpm3 as E  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
WUS = os.path.join(AQUI, "..", "WinUnisoft")
PI = 3.1416


def n2(v, d=2):
    s = ("%." + str(d) + "f") % v
    return s.replace(".", ",")


def t(texto, **k):
    jc = k.pop("jc", "left")
    after = k.pop("after", 120)
    return para([run(texto, **k)], jc, after=after)


# ------------------------------------------------------------------ estilo visual
COLOR = "0E6655"     # verde petróleo (títulos, encabezados de tabla)
CLARO = "D4EFE9"     # fondo suave
ZEBRA = "F3FAF8"     # filas alternadas
BORDE = "9FB8B2"     # bordes de tabla
CODIGO = "F5F7F7"    # fondo del listado del programa


def _shd(fill):
    return '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % fill


def _p_extra(xml, extra):
    """Agrega propiedades de párrafo (sombreado, bordes) antes de <w:spacing>."""
    return xml.replace("<w:spacing", extra + "<w:spacing", 1)


def _bordes_suaves(xml):
    return xml.replace('w:space="0" w:color="000000"', 'w:space="0" w:color="%s"' % BORDE)


def titulo(texto, pb=True):
    p = para([run("  " + texto, sz=30, b=True, color="FFFFFF")], "left", after=200, pb=pb, keep=True, line=300)
    return _p_extra(p, _shd(COLOR))


def sub(texto):
    p = para([run(texto, sz=24, b=True, color=COLOR)], "left", after=100, keep=True)
    borde = ('<w:pBdr><w:bottom w:val="single" w:sz="8" w:space="2" w:color="%s"/></w:pBdr>' % COLOR)
    return _p_extra(p, borde).replace('w:before="0"', 'w:before="160"', 1)


def vinetas(items):
    return "".join(para([run("▸ ", b=True, color=COLOR), run(i)], "left", after=60, ind=284) for i in items)


def tabla(enc, filas, anchos, sz=20):
    rows = [row([cell(para([run(c, sz=sz, b=True, color="FFFFFF")], "center"), w) for c, w in zip(enc, anchos)], h=420)]
    for k, f in enumerate(filas):
        r = row([cell(para([run(str(c), sz=sz)], "center"), w) for c, w in zip(f, anchos)], h=340)
        if k % 2:
            r = r.replace("</w:tcBorders>", "</w:tcBorders>" + _shd(ZEBRA))
        rows.append(r)
    xml = table(rows, anchos)
    primera = xml.index("<w:tr>"), xml.index("</w:tr>")
    enc_xml = xml[primera[0]:primera[1]].replace("</w:tcBorders>", "</w:tcBorders>" + _shd(COLOR))
    xml = xml[:primera[0]] + enc_xml + xml[primera[1]:]
    xml = xml.replace("<w:trPr>", "<w:trPr><w:tblHeader/>", 1)
    return _bordes_suaves(xml) + para([], after=120)


def leer_nc(ruta):
    with open(ruta, encoding="ascii") as f:
        return [l.rstrip("\r\n") for l in f if l.strip()]


def programa(lineas, columnas=3, por_col=40):
    """Listado del programa en columnas (Consolas 8,5 pt). Cada fila de la tabla tiene hasta
    'por_col' líneas por columna y no se parte entre páginas: se lee columna por columna, fila por fila."""
    anchos = [W_TEXTO // columnas] * columnas
    filas = []
    bloque = columnas * por_col
    for b in range(0, len(lineas), bloque):
        trozo_fila = lineas[b:b + bloque]
        n = math.ceil(len(trozo_fila) / columnas)
        celdas = []
        for c in range(columnas):
            trozo = trozo_fila[c * n:(c + 1) * n]
            ps = "".join(para([run(l, font="Consolas", sz=17, color="1B2631")], "left", after=0) for l in trozo) or para([])
            celdas.append(cell(ps, anchos[c], valign="top"))
        filas.append(row(celdas).replace("</w:tcBorders>", "</w:tcBorders>" + _shd(CODIGO)))
    return _bordes_suaves(table(filas, anchos)) + para([], after=120)


def imagen(im, ruta, ancho=ANCHO_CM, alto=None):
    return para([im.inline(ruta, ancho, alto)], "center", after=120)


# ------------------------------------------------------------------ datos de cada ejercicio
CP_TXT = {
    5: dict(t="Cilindrados consecutivos con G01", herr=[("T0101", "Desbaste exterior", 130, 0.22, "2 mm")],
            consigna="Cilindrados consecutivos con G01 y T0101. Bruto Ø90 x 150. Vc = 130 m/min, F = 0,22 mm/rev, ap = 2 mm.",
            estr=["Primero se baja el Ø90 a Ø84 en todo el largo (Z-101): pasadas a X88 y X84.",
                  "Después se hace el escalón de Ø40 hasta Z-40, bajando 4 mm de diámetro por pasada (ap = 2 mm): X80, X76 … X40.",
                  "Cada pasada entra con G01 en Z, sube con G01 en X hasta la pasada anterior y vuelve con G00 a Z5.",
                  "El cero pieza está en la cara del frente (G54 a 149 mm: el bruto de 150 sobresale 1 mm)."]),
    6: dict(t="Frenteados consecutivos con G01", herr=[("T0101", "Desbaste exterior", 130, 0.22, "2 mm")],
            consigna="Frenteados consecutivos con G01 y T0101. Bruto Ø90 x 150. Vc = 130 m/min, F = 0,22 mm/rev, ap = 2 mm.",
            estr=["El cero se fija con G10 P0 Z-149, como en el ejemplo de la consigna.",
                  "Cada pasada baja 2 mm en Z (Z-2, Z-4 …) y frentea con G01 en X: hasta X40 mientras Z ≥ -40 y hasta X84 de Z-42 a Z-101.",
                  "Al terminar cada frenteado la herramienta sale en X con G00 (X96) y recién después se mueve en Z: "
                  "si sube en Z pegada al diámetro recién cortado, el inserto roza la pieza (WinUnisoft lo marca como colisión)."]),
    7: dict(t="Cilindrados con sobrematerial y terminación", herr=[("T0101", "Desbaste exterior", 130, 0.22, "2 mm"),
                                                                    ("T0202", "Terminación exterior", 190, 0.16, "—")],
            consigna="Cilindrados con G01 y T0101 dejando 1 mm en X y Z para la terminación con T0202. Bruto Ø90 x 150.",
            estr=["Sobrematerial: 1 mm en el diámetro y 1 mm en Z. Por eso el desbaste llega a Ø85 (y no Ø84), a Ø41 (y no Ø40) y frena 1 mm antes de cada cara (Z-39).",
                  "En los chaflanes el desbaste hace escalones: cada pasada frena donde el chaflán + 1 mm toca esa altura (Z-43, Z-41, Z-2).",
                  "T0202 hace el perfil completo de una sola pasada: frente, chaflán 5x45°, Ø40, cara, chaflán 6x45°, Ø84."]),
    8: dict(t="Frenteados con sobrematerial y terminación", herr=[("T0101", "Desbaste exterior", 130, 0.22, "2 mm"),
                                                                   ("T0202", "Terminación exterior", 190, 0.16, "—")],
            consigna="Frenteados con G01 y T0101 dejando 1 mm en X y Z para la terminación con T0202. Bruto Ø90 x 150.",
            estr=["Cada frenteado baja 2 mm en Z y corta en X hasta el perfil + 1 mm de diámetro: sobre el chaflán del frente y el del Ø72 las pasadas quedan escalonadas.",
                  "La salida de cada pasada es en X (G00 X96), como en el ejercicio 6.",
                  "T0202 termina el perfil igual que en el ejercicio 7."]),
    9: dict(t="Cilindrados con radios (G02/G03)", herr=[("T0101", "Desbaste exterior", 145, 0.18, "2 mm"),
                                                          ("T0202", "Terminación exterior", 200, 0.12, "—")],
            consigna="Cilindrados con G01 y T0101, 1 mm de sobrematerial, terminación con T0202 y G02/G03 en los radios R5 y R6. Bruto Ø90 x 150.",
            estr=["Desbaste igual que en el ejercicio 7, pero los escalones siguen los radios R5 y R6.",
                  "Los dos radios son convexos y se recorren de derecha a izquierda subiendo: el giro es antihorario, por eso van con G03.",
                  "R5: de X30 Z0 a X40 Z-5. R6: de X72 Z-40 a X84 Z-46."]),
    10: dict(t="Frenteados con radios (G02/G03)", herr=[("T0101", "Desbaste exterior", 140, 0.2, "2 mm"),
                                                         ("T0202", "Terminación exterior", 210, 0.14, "—")],
             consigna="Frenteados con G01 y T0101, 1 mm de sobrematerial, terminación con T0202 y G02/G03 en los radios R5 y R6. Bruto Ø90 x 150.",
             estr=["Desbaste por frenteados como en el ejercicio 8; los escalones siguen los radios.",
                   "Terminación igual que en el ejercicio 9 (G03 en R5 y R6)."]),
}

EJ_TXT = {
    1: dict(seq=["G90-G90-G90-G94-G90 y G01-G00 para el cono, 1 mm de sobrematerial en X y Z. T01: Vc 180, F 0,22",
                 "G01-G00-G02-G03. T03: Vc 220, F 0,15", "G94-G94-G01-G02-G03-G00. T05: Vc 120, F 0,12",
                 "G01-G00. T10: Vc 150, pasar a RPM, F 0,16"], bruto="Ø100 x 160"),
    2: dict(seq=["G94-G94-G90-G90-G90 y G01-G00 para el cono, 1 mm de sobrematerial. T01: Vc 190, F 0,2",
                 "G01-G00-G02-G03. T03: Vc 210, F 0,16", "G94-G94-G01-G02-G03-G00. T05: Vc 110, F 0,14",
                 "G01-G00. T10: Vc 160, pasar a RPM, F 0,14"], bruto="Ø100 x 160"),
    3: dict(seq=["G90-G90-G90-G94-G94 y G01-G00 para el cono, 1 mm de sobrematerial. T01: Vc 190, F 0,22",
                 "G01-G00-G02-G03. T03: Vc 210, F 0,16", "G94-G94-G01-G02-G03-G00. T05: Vc 110, F 0,12",
                 "G01-G00. T10: Vc 170, pasar a RPM, F 0,15"], bruto="Ø120 x 180"),
    4: dict(seq=["G94-G94-G90-G90-G90 y G01-G00 para el cono, 1 mm de sobrematerial. T01: Vc 170, F 0,2",
                 "G01-G00-G02-G03. T03: Vc 200, F 0,18", "G94-G94-G01-G02-G03-G00. T05: Vc 120, F 0,12",
                 "G01-G00. T10: Vc 170, pasar a RPM, F 0,14"], bruto="Ø120 x 180"),
    5: dict(seq=["G90-G90-G90-G94-G94-G94 y G01-G00 para el cono, 1 mm de sobrematerial. T01: Vc 190, F 0,23",
                 "G01-G00-G02-G03. T03: Vc 230, F 0,15", "G94-G94-G01-G02-G03-G00. T05: Vc 110, F 0,1",
                 "G01-G00. T10: Vc 160, pasar a RPM, F 0,17"], bruto="Ø105 x 170"),
    6: dict(seq=["G94-G94-G94-G90-G90-G90 y G01-G00 para el cono, 1 mm de sobrematerial. T01: Vc 165, F 0,24",
                 "G01-G00-G02-G03. T03: Vc 240, F 0,16", "G94-G94-G01-G02-G03-G00. T05: Vc 125, F 0,15",
                 "G01-G00. T10: Vc 180, pasar a RPM, F 0,15"], bruto="Ø105 x 170"),
    7: dict(seq=["G72. T01 (desbaste ext.): Vc 175, F 0,23", "G70. T03 (terminación ext.): Vc 220, F 0,15",
                 "G75-G01-G00-G02-G03. T05: Vc 120, F 0,13", "G74. T10 (perforado): Vc 160, pasar a RPM, F 0,17"],
            bruto="Ø110 x 175"),
    8: dict(seq=["G71. T01 (desbaste ext.): Vc 180, F 0,2", "G70. T03 (terminación ext.): Vc 200, F 0,16",
                 "G75-G01-G00-G02-G03. T05: Vc 110, F 0,12", "G74. T10 (perforado): Vc 140, pasar a RPM, F 0,17"],
            bruto="Ø115 x 180"),
    9: dict(seq=["G71. T01 (desbaste ext.): Vc 170, F 0,22", "G70. T03 (terminación ext.): Vc 230, F 0,17",
                 "G75-G01-G00-G02-G03. T05 (ranurado ext.): Vc 130, F 0,1",
                 "G74. T10 (perforado): Vc 140, pasar a RPM, F 0,17; calcular la broca para el macho de roscar",
                 "G76. T07 (roscado ext.): Vc 170, pasar a RPM"], bruto="Ø60 x 160"),
    10: dict(seq=["G71. T01 (desbaste ext.): Vc 190, F 0,25", "G70. T03 (terminación ext.): Vc 240, F 0,15",
                  "G75-G01-G00-G02-G03. T05 (ranurado ext.): Vc 110, F 0,1",
                  "G74. T10 (perforado): Vc 160, pasar a RPM, F 0,14; calcular la broca para el macho de roscar",
                  "G76. T07 (roscado ext.): Vc 150, pasar a RPM"], bruto="Ø105 x 180"),
}

EJ_ESTR = {
    1: ["Desbaste T01 (sobrematerial 1 mm en el diámetro y 1 mm en Z): G90 a Ø96 en todo el largo; G90 a Ø82 hasta Z-112; "
        "G90 a Ø64 hasta Z-81; G94 de Z-1 a Z-37 hasta Ø34; G90 en dos escalones sobre el cono (X30, X26) y una pasada "
        "con G01 paralela al cono, de X23 Z1 a X34 Z-23.",
        "Terminación T03 (G01-G00-G02-G03): frente, cono Ø22→Ø33, R4 cóncavo con G02, chaflán 3x45°, Ø63 de Z-41 a Z-82 "
        "(pasa por encima de la garganta de Ø41) y R4 convexo con G03 en el collar de Ø81.",
        "Ranurado T05 (cuchilla de 3 mm, punto de referencia en la esquina izquierda): G94 en la garganta de Ø63 "
        "(Z-113 a Z-100) y G94 en la de Ø41 (Z-69 a Z-55). Después el perfil: R3 convexo del collar con G03, "
        "R3 del fondo con G02 (esas dos con la esquina derecha, Z = cota - 3), cara de Z-113, chaflán 3x45° y Ø95.",
        "Perforado T10 (broca Ø11): picado con G01 de 6 mm y salida con G00."],
    2: ["Misma pieza que el ejercicio 1, con el desbaste en el orden G94-G94-G90-G90-G90.",
        "G94 de Z-1 a Z-37 desde el bruto (Ø100) hasta Ø34; G94 en escalones sobre el cono; G90 a Ø96, a Ø82 y a Ø64; "
        "y la pasada con G01 paralela al cono.",
        "Terminación, ranurado y perforado como en el ejercicio 1, con las velocidades y avances de esta consigna."],
    3: ["Desbaste T01: G90 a Ø116 en todo el largo; G90 a Ø98 hasta Z-111; G90 a Ø71 hasta Z-94; G94 de Z-1 a Z-34 "
        "hasta Ø33; G94 en escalones sobre el cono (Z-36 a Z-58) y una pasada con G01 paralela al cono, de X33 Z-34 a X57 Z-58.",
        "Terminación T03: frente con R3 (G03), Ø32 (pasa sobre el cuello), cono Ø32→Ø56, R3 del collar (G03), Ø70 "
        "(pasa sobre la garganta), R3 cóncavo con G02 al pie del Ø97, R3 convexo con G03, Ø97, chaflán y Ø115.",
        "Ranurado T05: G94 en el cuello de Ø22 (Z-27 a Z-8) y G94 en la garganta de Ø56 (Z-85 a Z-73). Perfil de la "
        "garganta: el lado izquierdo con la esquina izquierda (G02 convexo, G03 cóncavo) y el derecho con la esquina "
        "derecha (G03 cóncavo, G02 convexo).",
        "Perforado T10 (broca Ø15): picado con G01 y salida con G00."],
    4: ["Misma pieza que el ejercicio 3, con el desbaste en el orden G94-G94-G90-G90-G90 (los dos G94 desde el bruto).",
        "Terminación, ranurado y perforado como en el ejercicio 3, con las velocidades y avances de esta consigna."],
    5: ["Desbaste T01: G90 a Ø99 en todo el largo; G90 a Ø81 hasta Z-117; G90 de Ø77 a Ø53 con escalones sobre el cono; "
        "G94 de Z-1 a Z-29 hasta Ø29; G94 de Z-31 a Z-61 hasta Ø39; G94 de Z-63 a Z-70 hasta Ø51; pasada con G01 "
        "paralela al cono (X51 Z-70 a X65 Z-94).",
        "Terminación T03: chaflán 4x45° del frente, Ø28, R4 convexos con G03 en los collares de Ø38, Ø50 y Ø80, cono "
        "Ø50→Ø64.",
        "Ranurado T05: G94 en la garganta de Ø18 y G94 en la de Ø64 (Z-118 a Z-103). Después el chaflán 4x45° y el Ø98, y el "
        "perfil de la garganta de Ø18 con los cuatro R4 (G02 convexos, G03 cóncavos).",
        "Perforado T10 (broca Ø16): picado con G01 y salida con G00."],
    6: ["Desbaste T01: G94 de Z-1 a Z-29 hasta Ø29, de Z-31 a Z-61 hasta Ø39 y de Z-63 a Z-70 hasta Ø51 (los tres desde el "
        "bruto); G90 a Ø99, a Ø81 y de Ø77 a Ø53 con escalones sobre el cono; pasada con G01 paralela al cono.",
        "Terminación T03: R4 del frente (G03), Ø28, chaflanes 4x45° del collar de Ø38 y del Ø80, R4 convexos con G03.",
        "Ranurado T05: un G94 de desbaste del cuello hasta Ø27 y un G94 de terminación hasta Ø26; después los R4 convexos "
        "de los dos collares con G02.",
        "Perforado T10 (broca Ø8): picado con G01 y salida con G00."],
    7: ["T01 desbasta con G72 (desbaste por frenteado): W2 de profundidad por pasada, sobrematerial U1 (diámetro) y W1. "
        "El contorno va de la base (Z-120) hacia el frente y cubre las dos gargantas: esas quedan para T05.",
        "T03 termina el mismo contorno con G70, con los mismos P y Q del G72 (P70 Q190).",
        "T05 abre las gargantas con G75 (Ø16 y Ø30, picado P2000 = 2 mm en X, desplazamiento Q2500 = 2,5 mm en Z) "
        "y termina los radios R3 y el chaflán del cabezal con G01-G02-G03.",
        "T10 perfora con G74 (picado Q5000 = 5 mm)."],
    8: ["T01 desbasta con G71: U2 de profundidad por pasada y R1 de retiro; sobrematerial U1 y W1. "
        "El contorno incluye los radios R4 exteriores y cubre las gargantas de Ø40 y Ø44.",
        "T03 termina el contorno con G70.",
        "T05: G75 en las dos gargantas y perfil de los R4 con G03 (cóncavos) y G02 (convexo del Ø64); "
        "el chaflán de 2 mm del Ø52 sale con G01.",
        "T10 perfora con G74."],
    9: ["T01 desbasta con G71 hasta el diámetro exterior de la rosca (Ø34,9) y cubre los dos cuellos.",
        "T03 termina con G70.",
        "T05: G75 en el cuello de Ø29 y en el de Ø36; después la salida de rosca (cono de Ø34,9 a Ø29), el R4 con G02 "
        "y el chaflán 2x45° del extremo.",
        "T10 hace el agujero para el macho W 5/8\" con G74; T07 hace la rosca W 1 3/8\" con G76 hasta Z-33: termina 2 mm "
        "antes de la salida para que el flanco de la cuchilla no toque el cono."],
    10: ["T01 desbasta con G71 (el contorno pasa a Ø60 por encima del cuello de Ø40 y sigue el cono hasta Ø84).",
         "T03 termina con G70.",
         "T05: G75 en el cuello de Ø40; después el chaflán de salida de la rosca, el fondo y el cono con G01.",
         "T10 hace el agujero para el macho M12x1,5 con G74; T07 hace la rosca M60x4 con G76 hasta Z-60, antes del chaflán de salida."],
}


# ------------------------------------------------------------------ cálculos
def calculos_ej(n, meta):
    out = []
    d = meta["broca"]
    N = E.rpm(_vc_t10(n), d)
    out.append("Velocidad de la broca (T10): N = Vc x 1000 / (π x D) = %s x 1000 / (3,1416 x %s) = %s rpm."
               % (_vc_t10(n), n2(d, 1).replace(",0", ""), N))
    if N > E.S_MAX:
        out.append("El torno del simulador (Apolo) llega a %d rpm como máximo y WinUnisoft rechaza un S mayor: "
                   "se programa S%d (la Vc real queda en %s m/min)." % (E.S_MAX, E.S_MAX, n2(PI * d * E.S_MAX / 1000, 0)))
    zf = round(meta.get("prof", 0) + 0.3 * d, 1)
    if n == 9:
        out += ["Broca para el macho W 5/8\" x 11 hilos: paso = 25,4 / 11 = 2,309 mm; Ø de la broca ≈ Ø nominal - paso = "
                "15,875 - 2,309 = 13,57 mm → broca de 13,5 mm (la de tabla para W 5/8\").",
                "Rosca exterior W 1 3/8\" x 6 hilos: Ø exterior = 1,375 x 25,4 = 34,925 mm; paso = 25,4 / 6 = 4,233 mm; "
                "altura del filete Whitworth = 0,6403 x paso = 2,71 mm; Ø de fondo = 34,925 - 2 x 2,71 = 29,5 mm.",
                "N (T07) = 170 x 1000 / (3,1416 x 34,925) = %d rpm. En G76 va el ángulo de 55° (Whitworth): P010055." % E.rpm(170, 34.925)]
    if n == 10:
        out += ["Broca para el macho M12 x 1,5: Ø de la broca = Ø nominal - paso = 12 - 1,5 = 10,5 mm.",
                "Rosca exterior M60 x 4: altura del filete = 0,6134 x paso = 2,454 mm; Ø de fondo = 60 - 2 x 2,454 = 55,09 mm.",
                "N (T07) = 150 x 1000 / (3,1416 x 60) = %d rpm." % E.rpm(150, 60)]
    return out


def _vc_t10(n):
    return {1: 150, 2: 160, 3: 170, 4: 170, 5: 160, 6: 180, 7: 160, 8: 140, 9: 140, 10: 160}[n]


PROF = {1: 18, 2: 18, 3: 23, 4: 23, 5: 28, 6: 28, 7: 28, 8: 43, 9: 30, 10: 30}


# ------------------------------------------------------------------ documento
def portada(im, cap, sub_t, alumno, curso, profesor, anio):
    c = [para([], after=300)]
    banda = [para([run("CONTINUIDAD PEDAGÓGICA" if sub_t == "CP" else "EJERCICIOS DE PROGRAMACIÓN",
                       sz=48, b=True, color="FFFFFF")], "center", after=80),
             para([run("Diseño y Procesamiento Mecánico III", sz=32, color=CLARO)], "center", after=0),
             para([run("Torno CNC · Fanuc 16i-TA · WinUnisoft", sz=22, i=True, color=CLARO)], "center", after=0)]
    celda = cell("".join(banda), W_TEXTO).replace("</w:tcBorders>", "</w:tcBorders>" + _shd(COLOR))
    c.append(_bordes_suaves(table([row([celda], h=2600)], [W_TEXTO]).replace('w:color="%s"' % BORDE, 'w:color="%s"' % COLOR)))
    c.append(para([], after=500))
    logo = os.path.join(cap, "logo.png")
    if os.path.exists(logo):
        c.append(imagen(im, logo, 6))
    c.append(para([], after=500))
    datos = [(et, v) for et, v in (("Alumno", alumno), ("Curso", curso), ("Año", anio), ("Profesor", profesor)) if v]
    filas = []
    for k, (et, v) in enumerate(datos):
        ce = cell(para([run(et, sz=26, b=True, color="FFFFFF")], "left"), 2600).replace("</w:tcBorders>", "</w:tcBorders>" + _shd(COLOR))
        cv = cell(para([run(v, sz=26)], "left"), 4400)
        if k % 2:
            cv = cv.replace("</w:tcBorders>", "</w:tcBorders>" + _shd(ZEBRA))
        filas.append(row([ce, cv], h=520))
    c.append(_bordes_suaves(table(filas, [2600, 4400])))
    return c


def doc_cp(im, cap, meta, tiempos):
    c = []
    # Ejercicios 1 y 2
    for n, z_izq in ((1, True), (2, False)):
        c.append(titulo("Ejercicio n°%d" % n))
        c.append(t("Plano de trabajo. Colocar en la tabla de coordenadas absolutas e incrementales los valores que correspondan."))
        pl = os.path.join(cap, "plano_cp%02d.png" % n)
        if os.path.exists(pl):
            c.append(imagen(im, pl, 13))
        if n == 1:
            c.append(t("El cero pieza W está en la cara derecha, sobre el eje: las Z de la pieza son negativas. "
                       "X se da en diámetro. El incremental de cada punto es la diferencia con el punto anterior (U en diámetro, W en Z)."))
            pts = [("P", 0, 0), ("A", 20, 0), ("B", 40, -10), ("C", 40, -35), ("D", 60, -50), ("E", 60, -90), ("F", 0, -90)]
        else:
            c.append(t("Ahora el cero pieza W está en la cara izquierda: las Z de la pieza son positivas. "
                       "El recorrido es el mismo (P → A → B …), así que los incrementales son iguales a los del ejercicio 1."))
            pts = [("P", 0, 90), ("A", 20, 90), ("B", 40, 80), ("C", 40, 55), ("D", 60, 40), ("E", 60, 0), ("F", 0, 0)]
        c.append(sub("Absoluta"))
        c.append(tabla(["Posición", "X", "Z"], [(p, x, z) for p, x, z in pts], [2268, 2268, 2268]))
        c.append(sub("Incremental"))
        inc, ant = [], None
        for p, x, z in pts:
            inc.append((p, 0, 0) if ant is None else (p, x - ant[0], z - ant[1]))
            ant = (x, z)
        c.append(tabla(["Posición", "U", "W"], [(p, ("%+d" % u) if u else "0", ("%+d" % w) if w else "0") for p, u, w in inc],
                       [2268, 2268, 2268]))
        c.append(t("P es el punto de partida (sobre el cero pieza), por eso su incremental es 0."))
    # Ejercicio 3
    c.append(titulo("Ejercicio n°3"))
    c.append(t("Calcular las distintas velocidades de corte con Vc = π x Dc x N / 1000 (π = 3,1416)."))
    e3 = [(45, 345), (37, 1230), (23, 2450), (12, 4500), (87, 543), (99, 780), (123, 210), (34, 3890), (65, 2300),
          (79, 1700), (90, 1400), (31, 3421), (11, 5000), (234, 600), (64, 2569), (59, 3400), (93, 1250), (28, 3444),
          (15, 4233)]
    c.append(t("Ejemplo de la primera fila: Vc = 3,1416 x 45 x 345 / 1000 = 48,77 m/min."))
    c.append(tabla(["Dc = Diámetro en mm", "N = revoluciones/min", "Vc = velocidad de corte (m/min)"],
                   [(d, nn, n2(PI * d * nn / 1000)) for d, nn in e3], [3000, 3000, 3026]))
    # Ejercicio 4
    c.append(titulo("Ejercicio n°4"))
    c.append(t("Calcular las distintas velocidades del husillo con N = Vc x 1000 / (π x Dc). Se redondea a rpm enteras."))
    e4 = [(45, 160), (37, 120), (23, 243), (12, 450), (87, 134), (99, 90), (123, 215), (34, 167), (65, 230), (79, 170),
          (90, 140), (31, 150), (11, 140), (234, 60), (64, 219), (59, 3400), (93, 1250), (28, 3444), (15, 4233)]
    c.append(t("Ejemplo de la primera fila: N = 160 x 1000 / (3,1416 x 45) = 1132 rpm."))
    c.append(tabla(["Dc = Diámetro en mm", "Vc = velocidad de corte (m/min)", "N = revoluciones/min"],
                   [(d, v, "%d" % round(v * 1000 / (PI * d))) for d, v in e4], [3000, 3000, 3026]))
    c.append(t("Las cuatro últimas filas tienen Vc de 1250 a 4233 m/min: son los valores de N del ejercicio 3 "
               "repetidos. El cálculo da más de 18.000 rpm, que ningún torno del taller alcanza; se dejan calculadas igual.",
               i=True))
    # Ejercicios 5 a 10
    for n in range(5, 11):
        d = CP_TXT[n]
        c.append(titulo("Ejercicio n°%d: %s" % (n, d["t"])))
        c.append(t(d["consigna"]))
        pl = os.path.join(cap, "plano_cp%02d.png" % n)
        if os.path.exists(pl):
            c.append(imagen(im, pl, 11, 8))
        c.append(sub("Herramientas y datos de corte"))
        c.append(tabla(["Herramienta", "Operación", "Vc (m/min)", "F (mm/rev)", "ap"],
                       [(h, o, v, n2(f).rstrip("0").rstrip(","), a) for h, o, v, f, a in d["herr"]],
                       [1500, 2700, 1600, 1600, 1626]))
        c.append(sub("Cómo está programado"))
        c.append(vinetas(d["estr"]))
        c.append(sub("Programa (archivo Ejercicio %02d.nc)" % n))
        c.append(programa(leer_nc(os.path.join(WUS, "DPM3 CP", "Ejercicio %02d.nc" % n))))
        c.append(_simulacion(im, cap, "cp%02d" % n, tiempos))
    return c


def _simulacion(im, cap, nombre, tiempos):
    c = [sub("Simulación en WinUnisoft")]
    ruta = os.path.join(cap, nombre + ".png")
    if os.path.exists(ruta):
        c.append(imagen(im, ruta))
    tt = tiempos.get(nombre)
    tiempo = (" Tiempo de mecanizado: %s." % tt) if tt else ""
    if nombre in NOTA_SIM:
        c.append(t("Simulado en WinUnisoft (Fanuc 16i-TA)." + tiempo))
        c.append(t(NOTA_SIM[nombre], i=True))
    else:
        c.append(t("Simulado en WinUnisoft (Fanuc 16i-TA): sin colisiones ni errores." + tiempo))
    return "".join(c)


NOTA_SIM = {
    "ej09": ("Desbaste, terminación, ranurado y perforado: sin colisiones. En el roscado con G76 (paso 4,233 mm) WinUnisoft "
             "marca contacto de la herramienta dentro del ciclo. Se probó con otras rpm, otro largo de rosca, otro ángulo y "
             "otra cuchilla, y siempre aparece con pasos de 4 mm o más; con pasos de 3 mm o menos el mismo ciclo no da colisión. "
             "La rosca sale completa en la simulación."),
    "ej10": ("Desbaste, terminación, ranurado y perforado: sin colisiones. En el roscado M60x4 con G76 WinUnisoft marca "
             "contacto dentro del ciclo, igual que en el ejercicio 9 (pasa con pasos de 4 mm o más). La rosca sale completa "
             "en la simulación."),
}


def doc_ej(im, cap, meta, tiempos):
    c = []
    for n in range(1, 11):
        m = meta["EJ%d" % n]
        m["prof"] = PROF[n]
        d = EJ_TXT[n]
        c.append(titulo(("Primer cuatrimestre - " if n == 1 else ("Segundo cuatrimestre - " if n == 7 else "")) + "Ejercicio n°%d" % n))
        c.append(t("Secuencia pedida (bruto %s):" % d["bruto"], b=True, after=60))
        c.append(vinetas(d["seq"]))
        pl = os.path.join(cap, "plano_ej%02d.png" % n)
        if os.path.exists(pl):
            c.append(imagen(im, pl, 12, 10))
        c.append(sub("Cálculos"))
        c.append(vinetas(calculos_ej(n, m)))
        c.append(sub("Cómo está programado"))
        c.append(vinetas(EJ_ESTR[n]))
        c.append(sub("Programa (archivo Ejercicio %02d.nc)" % n))
        c.append(programa(leer_nc(os.path.join(WUS, "DPM3 EJ", "Ejercicio %02d.nc" % n))))
        c.append(_simulacion(im, cap, "ej%02d" % n, tiempos))
    return c


def empaquetar(salida, cuerpo, im, cab_texto, alumno):
    sect = ('<w:sectPr><w:headerReference w:type="default" r:id="rIdH1"/><w:headerReference w:type="first" r:id="rIdH2"/>'
            '<w:footerReference w:type="default" r:id="rIdF1"/><w:footerReference w:type="first" r:id="rIdF2"/>'
            '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1304" w:right="1440" w:bottom="1304" w:left="1440" '
            'w:header="567" w:footer="567" w:gutter="0"/><w:titlePg/></w:sectPr>')
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>'
           + "".join(cuerpo) + sect + "</w:body></w:document>")
    cab = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:hdr {NS}>'
           + _p_extra(para([run(cab_texto, sz=18, b=True, color=COLOR)], "right"), '<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="2" w:color="%s"/></w:pBdr>' % COLOR) + "</w:hdr>")
    vacio_h = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:hdr {NS}>{para([])}</w:hdr>'
    campo = ('<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
             '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
             '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r>'
             '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:t>1</w:t></w:r>'
             '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:fldChar w:fldCharType="end"/></w:r>')
    tab = "<w:r><w:tab/></w:r>"
    pie = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {NS}><w:p><w:pPr>'
           f'<w:pBdr><w:top w:val="single" w:sz="6" w:space="4" w:color="{COLOR}"/></w:pBdr><w:tabs>'
           f'<w:tab w:val="center" w:pos="{W_TEXTO // 2}"/><w:tab w:val="right" w:pos="{W_TEXTO}"/></w:tabs></w:pPr>'
           + campo + tab + run(alumno, sz=20, color=COLOR) + tab + run("EEST3", sz=20, b=True, color=COLOR) + "</w:p></w:ftr>")
    vacio_f = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {NS}>{para([])}</w:ftr>'
    styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>'
              '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/><w:sz w:val="22"/><w:lang w:val="es-AR"/>'
              '</w:rPr></w:rPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style></w:styles>')
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
          + "".join(f'<Override PartName="/word/header{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
                    f'<Override PartName="/word/footer{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>' for i in (1, 2))
          + "</Types>")
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/></Relationships>')
    drels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             f'<Relationship Id="rIdS" Type="{R}/styles" Target="styles.xml"/>'
             f'<Relationship Id="rIdH1" Type="{R}/header" Target="header1.xml"/><Relationship Id="rIdH2" Type="{R}/header" Target="header2.xml"/>'
             f'<Relationship Id="rIdF1" Type="{R}/footer" Target="footer1.xml"/><Relationship Id="rIdF2" Type="{R}/footer" Target="footer2.xml"/>'
             + "".join(f'<Relationship Id="{rid}" Type="{R}/image" Target="media/img{k}.png"/>' for k, (rid, _) in enumerate(im.lista, 1))
             + "</Relationships>")
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/header1.xml", cab)
        z.writestr("word/header2.xml", vacio_h)
        z.writestr("word/footer1.xml", pie)
        z.writestr("word/footer2.xml", vacio_f)
        z.writestr("word/_rels/document.xml.rels", drels)
        for k, (rid, p) in enumerate(im.lista, 1):
            z.write(p, f"word/media/img{k}.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("capturas")
    ap.add_argument("salida")
    ap.add_argument("--alumno", default="")
    ap.add_argument("--curso", default="")
    ap.add_argument("--profesor", default="")
    ap.add_argument("--anio", default="2026")
    a = ap.parse_args()
    with open(os.path.join(WUS, "DPM3 EJ", "meta.json")) as f:
        meta = json.load(f)
    tiempos = {}
    tj = os.path.join(a.capturas, "tiempos.json")
    if os.path.exists(tj):
        tiempos = json.load(open(tj))
    os.makedirs(a.salida, exist_ok=True)
    for clave, fn, nombre, cab in (("CP", doc_cp, "Continuidad pedagógica", "Continuidad pedagógica - DPM III"),
                                   ("EJ", doc_ej, "Ejercicios de programación", "Ejercicios de programación - DPM III")):
        im = Imgs()
        cuerpo = portada(im, a.capturas, clave, a.alumno, a.curso, a.profesor, a.anio)
        cuerpo[1:1] = []
        cuerpo += fn(im, a.capturas, meta, tiempos)
        sal = os.path.join(a.salida, "%s - %s.docx" % (nombre, a.alumno) if a.alumno else nombre + ".docx")
        empaquetar(sal, cuerpo, im, cab, a.alumno)
        print("Generado:", sal, len(im.lista), "imágenes")


if __name__ == "__main__":
    main()
