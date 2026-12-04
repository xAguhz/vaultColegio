#!/usr/bin/env python3
"""Agrega el marco y el rótulo de la plantilla SVG a un DXF exportado por FreeCAD (TechDraw).

Uso: python3 rotulo_dxf.py <plano.dxf>   (lee <plano.dxf>.json con la plantilla y los textos)

FreeCAD exporta solo las vistas y las cotas: la plantilla SVG (marco, rótulo EEST3) no sale.
Este script lee los rect, line y text de la plantilla y los escribe como LINE y TEXT en la capa
"Rotulo". El DXF está en mm de hoja con el origen abajo a la izquierda: y_dxf = 297 - y_svg.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET

ALTO_HOJA = 297.0
CAPA = "Rotulo"
SVG = "{http://www.w3.org/2000/svg}"
FC = "{https://www.freecad.org/wiki/index.php?title=Svg_Namespace}"


def _num(v, d=0.0):
    try:
        return float(re.sub(r"[a-z%]+$", "", v))
    except (TypeError, ValueError):
        return d


def leer_plantilla(ruta, textos):
    raiz = ET.parse(ruta).getroot()
    lineas, letras = [], []

    def ancho(el, padre_w):
        return _num(el.get("stroke-width"), padre_w)

    def recorrer(el, w, fs, anchor):
        w = ancho(el, w)
        tag = el.tag.replace(SVG, "")
        if tag == "rect":
            x, y = _num(el.get("x")), _num(el.get("y"))
            a, h = _num(el.get("width")), _num(el.get("height"))
            for p, q in (((x, y), (x + a, y)), ((x + a, y), (x + a, y + h)),
                         ((x + a, y + h), (x, y + h)), ((x, y + h), (x, y))):
                lineas.append((p, q, w))
        elif tag == "line":
            lineas.append(((_num(el.get("x1")), _num(el.get("y1"))),
                           (_num(el.get("x2")), _num(el.get("y2"))), w))
        elif tag == "text":
            st = dict(kv.split(":", 1) for kv in (el.get("style") or "").split(";") if ":" in kv)
            tam = _num(st.get("font-size"), fs)
            anc = st.get("text-anchor", anchor)
            clave = next((v for k, v in el.attrib.items() if k.endswith("editable")), None)
            if clave is not None:
                txt = textos.get(clave, "")
            else:
                txt = "".join(el.itertext())
            txt = txt.strip()
            if txt:
                letras.append((_num(el.get("x")), _num(el.get("y")), tam, anc, txt))
            return
        for h in el:
            recorrer(h, w, fs, anchor)

    recorrer(raiz, 0.25, 3.5, "start")
    return lineas, letras


def entidades(lineas, letras, handle0):
    h = handle0
    out = []

    def g(c, v):
        out.append("%3d" % c if c < 1000 else str(c))
        out.append(str(v))

    for (x1, y1), (x2, y2), w in lineas:
        g(0, "LINE"); g(5, "%X" % h); h += 1
        g(100, "AcDbEntity"); g(8, CAPA); g(370, int(round(w * 100)))
        g(100, "AcDbLine")
        g(10, "%.3f" % x1); g(20, "%.3f" % (ALTO_HOJA - y1)); g(30, "0.0")
        g(11, "%.3f" % x2); g(21, "%.3f" % (ALTO_HOJA - y2)); g(31, "0.0")
    for x, y, tam, anc, txt in letras:
        alto = tam * 0.72          # font-size del SVG -> altura de mayúscula del DXF
        just = {"start": 0, "middle": 1, "end": 2}.get(anc, 0)
        g(0, "TEXT"); g(5, "%X" % h); h += 1
        g(100, "AcDbEntity"); g(8, CAPA)
        g(100, "AcDbText")
        g(10, "%.3f" % x); g(20, "%.3f" % (ALTO_HOJA - y)); g(30, "0.0")
        g(40, "%.3f" % alto); g(1, txt)
        if just:
            g(72, just)
            g(11, "%.3f" % x); g(21, "%.3f" % (ALTO_HOJA - y)); g(31, "0.0")
        g(100, "AcDbText")
    return out, h


def main(ruta):
    with open(ruta + ".json", encoding="utf-8") as f:
        datos = json.load(f)
    lineas, letras = leer_plantilla(datos["plantilla"], datos["textos"])
    with open(ruta, encoding="utf-8", errors="replace") as f:
        L = f.read().splitlines()
    handles = [int(L[k + 1].strip(), 16) for k in range(len(L) - 1)
               if L[k].strip() == "5" and re.fullmatch(r"[0-9A-Fa-f]+", L[k + 1].strip())]
    h0 = max(handles + [0]) + 1
    i = next(k for k in range(len(L)) if L[k].strip() == "ENTITIES" and L[k - 1].strip() == "2")
    fin = next(k for k in range(i, len(L)) if L[k].strip() == "ENDSEC" and L[k - 1].strip() == "0") - 1
    nuevas, h = entidades(lineas, letras, h0)
    L[fin:fin] = nuevas
    k = next((k for k in range(len(L)) if L[k].strip() == "$HANDSEED"), None)
    if k is not None:
        L[k + 2] = "%X" % max(h, int(L[k + 2].strip(), 16) + 1)
    # FreeCAD escribe UTF-8, pero un DXF R14 se lee con la página de códigos del encabezado:
    # sin esto ODA lee "Ø" como "Ã˜". Se guarda en cp1252 (tiene Ø, °, ñ y acentos) y se declara.
    k = next((k for k in range(len(L)) if L[k].strip() == "$DWGCODEPAGE"), None)
    if k is not None:
        L[k + 2] = "ANSI_1252"
    with open(ruta, "w", encoding="cp1252", errors="replace", newline="\r\n") as f:
        f.write("\n".join(L) + "\n")
    print("Rótulo agregado: %d líneas, %d textos" % (len(lineas), len(letras)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
