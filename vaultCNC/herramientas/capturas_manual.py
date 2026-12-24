#!/usr/bin/env python3
"""Capturas de los manuales para las herramientas elegidas, con la fila usada marcada.

  capturas_manual.py <pieza.json> --marca ken [--nc programa.nc] [--salida carpeta] [--opcion 1]

Para cada operacion saca cuatro capturas: plaquita, pasada y avance, velocidad y portaherramienta.
Control: en la fila marcada tienen que estar los numeros elegidos (pasada, avance, Vc, ancho) y la familia
correcta del porta. Si no se puede comprobar solo, dice REVISAR: hay que mirarla y anotarlo en
Catálogos/datos/ajustes_capturas.json (aparicion, recorte, "mirada": que se vio).
Escribe indice.md con lo que prueba cada captura. Las capturas son locales (copyright del fabricante).
"""
import argparse, html, json, os, re, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import elegir_herramienta as E
from PIL import Image, ImageDraw, ImageFont

PDFS = os.path.join(AQUI, "..", "Manuales_PDF", "ESCUELA", "CNC", "MANUALES Y CATALOGOS")
DPI = 200
_aj = os.path.join(E.DATOS, "ajustes_capturas.json")
AJUSTES = json.load(open(_aj, encoding="utf8")) if os.path.exists(_aj) else {}    # lo que hubo que mirar y corregir a mano
QUE = {"codigo": "la plaquita existe con ese codigo", "ap_f": "la pasada y el avance del programa entran en el rango",
       "vc": "la velocidad de corte es para ese material y calidad", "porta": "el portaherramienta 20x20 lleva esa plaquita", "ap": "la pasada", "f": "el avance"}
norm = lambda t: re.sub(r"[\s·•]+", "", t)


def palabras(pdf, n):
    t = subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), "-bbox", pdf, "-"], capture_output=True, text=True).stdout
    m = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', t)
    w = [(float(a), float(b), float(c), float(d), html.unescape(x)) for a, b, c, d, x in
         re.findall(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>', t)]
    return float(m[1]), float(m[2]), w


def buscar(ws, texto):
    """Cajas donde aparece el texto. Junta palabras vecinas del mismo renglon."""
    obj = norm(texto); out = []
    orden = sorted(range(len(ws)), key=lambda i: (round((ws[i][1] + ws[i][3]) / 2 / 3), ws[i][0]))
    for seq in (range(len(ws)), orden):
        seq = list(seq)
        for a in range(len(seq)):
            s = ""; caja = []
            for b in range(a, min(a + 14, len(seq))):
                w = ws[seq[b]]
                if caja and abs((w[1] + w[3]) / 2 - (caja[0][1] + caja[0][3]) / 2) > 5: break
                s += norm(w[4]); caja.append(w)
                if obj in s:
                    while len(caja) > 1 and obj in norm("".join(c[4] for c in caja[1:])): caja = caja[1:]
                    c = (min(x[0] for x in caja), min(x[1] for x in caja), max(x[2] for x in caja), max(x[3] for x in caja))
                    if c not in out: out.append(c)
                    break
                if len(s) > len(obj) + 40: break
        if out: break
    return out


def numeros(ws, ym, dy):
    """Numeros escritos a la altura ym (+-dy), con coma o punto."""
    t = " ".join(w[4] for w in ws if abs((w[1] + w[3]) / 2 - ym) <= dy)
    return {round(float(x.replace(",", ".")), 3) for x in re.findall(r"\d*[.,]?\d+", t)}


def familia(ws, c, codigo, texto):
    """Si la pagina abrevia el codigo (2020K12), el titulo de familia de arriba tiene que ser el del codigo."""
    pre = norm(codigo)
    if not re.search(r"\d", norm(texto)) and re.sub(r"[\dRL/-]", "", pre)[:4] == re.sub(r"[RL/-]", "", norm(texto))[:4]: return True
    if norm(texto).replace("R/L", "R") in (pre, pre.replace("-", "")) or len(norm(texto).replace("R/L", "")) >= len(pre) - 1: return True
    pre = pre[:pre.rfind(norm(texto))] if norm(texto) in pre else pre
    fam_re = r"[CDSTVWR][A-Z]{3}(?![A-Z])" if re.match(r"[CDSTVWR][A-Z]{3}\w{6}(?!K)", norm(codigo)) and not re.match(r"\w{5}\d{4}[A-Z]\d\d", norm(codigo)) else r"[CDMPSW][CDSTVWR][A-Z][A-Z]|R/L\w?F?\d{3}[A-Z]\d\d|[RL]F123"
    cand = [w for w in ws if (w[1] + w[3]) / 2 <= (c[1] + c[3]) / 2 + 3 and re.match(fam_re, w[4])
            and (len(w[4]) <= 13)]
    if not cand: return None
    w = max(cand, key=lambda w: (round(w[1]), -abs(w[0] - c[0])))
    q = norm(w[4]).replace("R/L", ""); pp = re.sub(r"^[RL](?=F?\d)", "", pre)
    return q[:4] == pp[:4] if not re.search(r"\d", pp) else pp[:7] in q or q[:7] in pp


def elegir_fila(ws, cs, espera, codigo, texto, k0):
    """De todas las apariciones, la que tiene los numeros esperados en su fila y la familia correcta."""
    mejor = None
    for i, c in enumerate(cs):
        ym = (c[1] + c[3]) / 2; fam = familia(ws, c, codigo, texto) if codigo else True
        for dy in (2.5, 14):
            n = numeros(ws, ym, dy); hay = sum(round(float(x), 3) in n for x in espera)
            v = (fam is not False, hay, dy == 2.5, i + 1 == k0, -i)
            if mejor is None or v > mejor[0]: mejor = (v, c, i + 1, dy, fam)
    return mejor


def capturar(pdf, ref, titulo, destino, prueba, espera=(), codigo=None, ajuste=None, espera_cod=False):
    """Devuelve (estado, detalle). PASA: fila con los numeros. REVISAR: hay que mirarla. NO PASA: no esta."""
    aj = ajuste or {}; n = ref["pdf"]; W, H, ws = palabras(pdf, n); texto = aj.get("texto", ref["texto"]); cs = buscar(ws, texto)
    if not cs: return "NO PASA", "no encuentro '%s' en la pagina PDF %d" % (texto, n)
    v, c, k, dy, fam = elegir_fila(ws, cs, espera, codigo, texto, aj.get("aparicion") or ref.get("aparicion") or 1)
    if aj.get("aparicion"): c = cs[aj["aparicion"] - 1]; k = aj["aparicion"]
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-r", str(DPI), "-png", pdf, os.path.join(t, "p")], check=True)
        im = Image.open(os.path.join(t, os.listdir(t)[0])).convert("RGB")
    e = im.width / W; ym = (c[1] + c[3]) / 2; ty = max(2.0, (c[3] - c[1]) / 2 - 0.5)
    fila = [w for w in ws if abs((w[1] + w[3]) / 2 - ym) <= 2.5 and (w[3] - w[1]) < 30]
    x0, x1 = min([w[0] for w in fila] + [c[0]]), max([w[2] for w in fila] + [c[2]])
    # catalogos que ponen la familia arriba y la lista de medidas abajo (Korloy): se marca tambien la medida
    med = re.search(r"(\d{4}-?[A-Z]\d\d|\d{6})", codigo or ""); sub = None
    if med and not re.search(r"\d{4}", norm(texto)):
        ab = [w for w in ws if norm(w[4]).replace("-", "") == med[1].replace("-", "") and 0 < w[1] - c[1] < 110 and 0 <= w[0] - c[0] < 130]
        sub = min(ab, key=lambda w: w[0] - c[0], default=None)
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0)); g = ImageDraw.Draw(capa)
    g.rectangle([x0 * e - 8, (ym - ty) * e, x1 * e + 8, (ym + ty) * e], fill=(255, 214, 10, 80))
    im = Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB"); g = ImageDraw.Draw(im)
    g.rectangle([c[0] * e - 8, (ym - ty) * e - 2, c[2] * e + 8, (ym + ty) * e + 2], outline=(200, 20, 30), width=4)
    if sub: g.rectangle([sub[0] * e - 7, sub[1] * e - 2, sub[2] * e + 7, sub[3] * e + 2], outline=(200, 20, 30), width=4)
    for m in aj.get("marcos", []): g.rectangle([v_ * e for v_ in (m[0] * W, m[1] * H, m[2] * W, m[3] * H)], outline=(200, 20, 30), width=5)
    # recorte: con el encabezado de la tabla arriba; aj['recorte'] = [y0, y1] en fraccion de la pagina
    alto = H * 0.5; y0 = max(0, min(ym - alto * 0.62, H - alto)); y1 = y0 + alto
    if "recorte" in aj: y0, y1 = aj["recorte"][0] * H, aj["recorte"][1] * H
    if not (y0 <= c[1] and c[3] <= y1): return "NO PASA", "la fila quedo afuera del recorte"
    rec = im.crop((0, int(y0 * e), im.width, int(y1 * e)))
    # detalle: solo la franja del dato, para la ficha
    yd = [int(max(0, (min([ym - 26] + [m[1] * H - 6 for m in aj.get("marcos", [])[:1]]))) * e), int(min(H, max([ym + 26] + [m[3] * H + 6 for m in aj.get("marcos", [])[:1]])) * e)]
    if sub: yd[1] = int((sub[3] + 8) * e)
    im.crop((0, yd[0], im.width, yd[1])).save(destino[:-4] + "_det.png")
    def letra(nom, t, tam, ancho):
        ruta = "/usr/share/fonts/noto/" + nom
        while True:
            f = ImageFont.truetype(ruta, tam) if os.path.exists(ruta) else ImageFont.load_default(tam)
            if tam <= 14 or f.getlength(t) <= ancho: return f
            tam -= 1
    out = Image.new("RGB", (rec.width, rec.height + 112), "white"); g = ImageDraw.Draw(out)
    g.rectangle([0, 0, out.width, 104], fill=(24, 62, 98))
    g.text((24, 10), titulo, font=letra("NotoSans-Bold.ttf", titulo, 34, out.width - 48), fill="white")
    g.text((24, 60), prueba, font=letra("NotoSans-Regular.ttf", prueba, 26, out.width - 48), fill=(255, 214, 10))
    out.paste(rec, (0, 112)); out.save(destino)
    if sub: return "PASA", "familia y medida %s marcadas juntas" % sub[4]
    if espera_cod and re.search(r"\d\d[\dT]\d", norm(texto)) and fam is not False: return "PASA", "aparicion %d de %d, el codigo esta entero" % (k, len(cs))
    if espera and len(cs) > 1 and not aj.get("aparicion"):
        otras = [i + 1 for i, o in enumerate(cs) if i + 1 != k and all(round(float(x), 3) in numeros(ws, (o[1] + o[3]) / 2, dy) for x in espera) and abs(o[1] - c[1]) > 3 and (not codigo or familia(ws, o, codigo, texto))]
        if otras: return "REVISAR", "aparicion %d de %d; la %s tiene los mismos numeros: mira cual es la del material" % (k, len(cs), otras)
    falta = [x for x in espera if round(float(x), 3) not in numeros(ws, ym, dy)]
    if fam is False: return "NO PASA", "la fila es de otra familia, no de " + codigo
    if aj.get("mirada"): return "PASA", "mirada: " + aj["mirada"]
    if falta or fam is None or (dy > 3 and len(cs) > 1): return "REVISAR", "aparicion %d de %d; en la fila no estan %s" % (k, len(cs), falta or "los datos juntos")
    return "PASA", "aparicion %d de %d, con %s en la fila" % (k, len(cs), ", ".join("%g" % x for x in espera) or "el codigo completo")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json"); ap.add_argument("--marca", default="ken"); ap.add_argument("--nc"); ap.add_argument("--salida"); ap.add_argument("--opcion", type=int, default=1)
    a = ap.parse_args(); d = json.load(open(a.json, encoding="utf8"))
    prog = E.medir_nc(a.nc, a.json) if a.nc else E.PROG
    res = E.elegir(d, a.marca, prog); pdf = os.path.join(PDFS, res["pdf"])
    sal = a.salida or os.path.join(AQUI, "..", "Informes", "capturas_manual", os.path.splitext(os.path.basename(a.json))[0] + "_" + a.marca); os.makedirs(sal, exist_ok=True)
    L = ["# Capturas de %s para %s" % (res["marca"], d.get("nombre", "")), "", "| Operación | Captura | Qué prueba | Página | Control |", "|---|---|---|---|---|"]; mal = 0; hechas = {}
    for op, r in res["ops"].items():
        if len(r["opciones"]) < a.opcion: print("NO HAY", op); mal += 1; continue
        it = r["opciones"][a.opcion - 1]; p, h = it["plaquita"], it["porta"]
        if not it["seguro"]: print("INCOMPLETA %s: %s. Sin capturas: el catalogo no alcanza para elegirla" % (op, p["codigo"])); mal += 1; continue
        q = it["calidad"] or {}
        espera = {"codigo": [p["ancho"]] if p.get("ancho") else [p["radio"]], "ap_f": (p["ap"] or []) + (p["f"] or []),
                  "vc": [q["vc_inicial"]] if q.get("vc_inicial") else (q.get("vc") or []), "porta": [20] if h and " + " not in h["codigo"] else []}
        refs = [(k, v, p["codigo"]) for k, v in p["paginas"].items() if v and k in ("codigo", "ap_f", "vc")]
        if h: refs.append(("porta", h["paginas"]["codigo"], h["codigo"]))
        ap_, f_ = prog[op].get("ap"), it["f"]
        for k, ref, cod in refs:
            dato = {"codigo": "%s, calidad %s" % (cod, (it["calidad"] or {}).get("grado", "(?)")),
                    "ap_f": ("pasada %.1f a %.1f mm por lado (rango %s), " % (ap_[0], ap_[1], "%g-%g" % tuple(p["ap"]) if p["ap"] else "?") if ap_ else "") + "F%g (rango %s)" % (f_, "?" if not p["f"] else "%g-%g menos 20 %% por el porta 20x20" % tuple(p["f"]) if E.sistema(p["codigo"]) == "GY" else "%g-%g" % tuple(p["f"])),
                    "vc": "Vc %s m/min, %s, grupo %s" % (it["vc"][0], it["vc"][1], res["grupo"]), "porta": cod}[k]
            espera[k] = [x for x in espera[k] if x is not None]; cod_f = cod
            if k == "porta" and " + " in cod:                    # porta + lama: se marca la lama, que da la profundidad
                cod_f = None; ref = dict(ref, texto=cod.split(" + ")[1]); espera[k] = [h["prof_max"]]
            sup = "%s|%s|%s|%s" % (a.marca, ref["pdf"], ref["texto"], p.get("tamano", "")) if k == "ap_f" else ""      # el grafico tiene una fila por asiento
            aj = AJUSTES.get(sup) or AJUSTES.get("%s|%s|%s" % (a.marca, ref["pdf"], ref["texto"] + ("|%s|%s" % (q.get("grado", ""), res["grupo"]) if k == "vc" else "")))
            clave = (ref["pdf"], ref["texto"], k, dato)
            if clave in hechas: continue
            nom = "%s_%s_%s_PDF%d.png" % (op, k, re.sub(r"\W+", "", cod)[:22], ref["pdf"]); hechas[clave] = nom
            ok, det = capturar(pdf, ref, "%s: %s (página %s, PDF %d)" % (op.capitalize(), dato, ref.get("etiqueta"), ref["pdf"]), os.path.join(sal, nom), "Prueba que " + QUE[k], espera[k], cod_f if k in ("porta", "codigo") or norm(ref["texto"]) in norm(cod) else None, aj, k == "codigo")
            mal += ok != "PASA"; L.append("| %s | ![[%s]] | %s: %s | %s (PDF %s) | %s: %s |" % (op, nom, QUE[k], dato, ref.get("etiqueta"), ref["pdf"], ok, det))
            print("%-8s %s: %s" % (ok, nom, det))
    open(os.path.join(sal, "indice.md"), "w", encoding="utf8").write("\n".join(L) + "\n")
    print("RESULTADO:", "NO PASA (%d)" % mal if mal else "PASA", sal); return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
