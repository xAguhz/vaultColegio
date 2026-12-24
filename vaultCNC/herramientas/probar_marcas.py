#!/usr/bin/env python3
"""Prueba piezas con herramientas de distintos catalogos: elige, genera, controla y anota el resultado.

  probar_marcas.py <carpeta_salida> <pieza.json> [...] [--juegos mit-v,san-d,...]

Cada juego dice de que catalogo sale cada herramienta y con que forma (JUEGOS). Si el catalogo no tiene una
opcion que pase todas las reglas de elegir_herramienta.py, la prueba queda como "sin opcion" y dice por que.
Escribe <salida>/<pieza>__<juego>/ (pieza.json, proyecto) y <salida>/resultados.json. No toca los TP.
No reemplaza a WinUnisoft: el portaherramienta se controla ahi.
"""
import argparse, glob, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import elegir_herramienta as E

# juego: desbaste (marca, forma), acabado (marca, forma, radio), ranurado (marca, ancho, radio o None)
JUEGOS = {
    "mit-v": (("mit", "C80"), ("mit", "V35", .4), ("mit", 3.0, .2)),
    "mit-d": (("mit", "W80"), ("mit", "D55", .4), ("mit", 2.5, .2)),
    "san-v": (("san", "C80"), ("san", "V35", .4), ("san", 3.0, .2)),
    "san-d": (("san", "W80"), ("san", "D55", .4), ("san", 3.0, .2)),
    "san-4": (("san", "C80"), ("san", "V35", .4), ("san", 4.0, .4)),
    "ken-v": (("ken", "W80"), ("ken", "V35", .4), ("ken", 3.05, .4)),
    "ken-d": (("ken", "C80"), ("ken", "D55", .4), ("ken", 3.05, .2)),
    "kor+mit": (("kor", "C80"), ("kor", "V35", .4), ("mit", 4.0, .2)),
    "kor+san": (("kor", "W80"), ("kor", "D55", .4), ("san", 3.0, .4)),
}
POS = {"C80": (95, 80), "W80": (95, 80), "V35": (93, 35), "D55": (93, 55)}
MANGO = {"V35": (8.0, 2.5, 30.0), "D55": (7.0, 2.5, 25.0)}      # sep_x, sep_z y angulo: el porta real deja 5 mm (F 25 - B 20)


def opcion(res, op, forma=None, ancho=None, radio=None):
    """Primera opcion segura con esa forma, ancho y radio. Si no hay, el motivo."""
    r = res["ops"].get(op)
    if r is None: return None, "la pieza no necesita " + op
    va = lambda p: (forma is None or p["forma"] == forma) and (ancho is None or (p.get("ancho") and abs(p["ancho"] - ancho) < .03)) and (radio is None or p["radio"] == radio)
    for it in r["opciones"]:
        if va(it["plaquita"]) and it["seguro"] and not it["baja_f"]: return it, ""
    m = []
    for it in r["opciones"] + r["descartes"]:
        if va(it["plaquita"]):
            m += [x[0] + ": " + x[2] for x in it["reglas"] if x[1] is not True] or (["avance: hay que bajarlo a F%g" % it["f"]] if it["baja_f"] else [])
    return None, "%s: %s" % (op, m[0] if m else "no hay plaquita %s en el catalogo" % (forma or "de %g mm con radio %s" % (ancho, radio)))


def armar(ruta, juego, prog=None):
    """Pieza con las herramientas del juego. Devuelve (dict, elegidas) o (None, motivo)."""
    d = json.load(open(ruta, encoding="utf8")); (m1, f1), (m3, f3, r3), (m5, w5, r5) = JUEGOS[juego]; el = {}
    # pasadas y avances del programa que ya tiene la pieza; sin programa, elegir() supone las del curso
    nc = glob.glob(os.path.join(AQUI, "..", "WinUnisoft", os.path.splitext(os.path.basename(ruta))[0].upper().replace("_", " "), "*.nc"))
    nuevo = prog is None
    if nuevo and nc: prog = E.medir_nc(nc[0], ruta)
    d.pop("ranurado", None)                       # el G90 con la T0505 es solo del TP2 entregado (RG-2)
    if nuevo and prog: prog["ranurado"] = E.PROG["ranurado"]
    res = {m: E.elegir(d, m, prog) for m in {m1, m3, m5}}
    d.pop("_R", None)
    for op, m, k in (("desbaste", m1, {"forma": f1, "radio": .8}), ("acabado", m3, {"forma": f3, "radio": r3}),
                     ("ranurado" if "ranurado" in res[m5]["ops"] else "tronzado", m5, {"ancho": w5, "radio": r5})):
        it, no = opcion(res[m], op, **k)
        if not it: return None, no
        p, h = it["plaquita"], it["porta"]
        el[op] = {"marca": m, "porta": h["codigo"], "plaquita": p["codigo"], "grado": it["calidad"]["grado"], "vc": it["vc"][0], "radio": p["radio"],
                  "ancho": p.get("ancho"), "prof": min([x for x in (h.get("prof_max"), p.get("prof_max")) if x], default=None),
                  "ap": p["ap"], "f": p["f"], "pag_porta": h["paginas"]["codigo"].get("etiqueta"), "pag_plaquita": p["paginas"]["codigo"].get("etiqueta")}
    a, b, c = el["desbaste"], el["acabado"], el.get("ranurado") or el["tronzado"]
    d["vc_nota"] = "; ".join("%s: %s %s %g m/min" % (o, e["marca"], e["grado"], e["vc"]) for o, e in el.items())
    d["vc"] = {"1": a["vc"], "3": b["vc"], "4": b["vc"], "5": c["vc"]}; d["radio_t5"] = c["radio"]
    tor = lambda e, f, izq=False: {"nombre": e["porta"].split(" + ")[0] if not izq else izquierda(e["porta"]), "radio": e["radio"], "alfa": POS[f][1], "filo": 180 - sum(POS[f])}
    h3 = dict(zip(("sep_x", "sep_z", "ang_mango"), MANGO[f3]))
    d["herramientas_prj"] = {"1": dict(tor(a, f1), sep_z=5.0), "3": dict(tor(b, f3), **h3), "4": dict(tor(b, f3, True), **h3),
                             "5": {"nombre": c["porta"].split(" + ")[0], "ancho": c["ancho"], "largo": c["prof"]}}
    return d, el


def izquierda(cod):
    """DVJNR2020K16 -> DVJNL2020K16 (misma medida, mano izquierda)."""
    return re.sub(r"^([CDMPSW][CDSTVWR][A-Z][A-Z])R", r"\1L", cod)


def correr(*c):
    r = subprocess.run([sys.executable, "-B", os.path.join(AQUI, c[0])] + list(c[1:]), capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def probar(t):
    """Elige, genera, controla y mide. Si una plaquita no cumple con lo medido, elige otra vez con esas pasadas."""
    r = una(t)
    if r["estado"] == "NO PASA" and r.get("cambiar"):
        r2 = una(t, r["medido"])
        if r2["estado"] == "PASA": return dict(r2, segunda=r["motivo"])
        r["motivo"] += " | 2.a vuelta: " + r2["motivo"]
    return r


def una(t, prog=None):
    ruta, juego, sal = t; b = os.path.splitext(os.path.basename(ruta))[0]; r = {"pieza": b, "juego": juego}
    d, el = armar(ruta, juego, prog)
    if d is None: return dict(r, estado="sin opcion", motivo=el)
    c = os.path.join(sal, b + "__" + juego); os.makedirs(c, exist_ok=True); j = os.path.join(c, "pieza.json")
    json.dump(d, open(j, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    cod, o = correr("generar_winunisoft.py", j, os.path.join(c, "prj")); r["herramientas"] = el
    nc = glob.glob(os.path.join(c, "prj", "*.nc")); f = []
    if not nc or "Traceback" in o: return dict(r, estado="error", motivo=o.strip().splitlines()[-1] if o.strip() else "sin salida")
    if cod or "0 errores" not in o: f.append("generador: " + next((l.strip() for l in o.splitlines() if "ERROR" in l or "Resultado" in l), "?"))
    cf, o = correr("control_filos.py", j, nc[0]); r["filos"] = o.strip().splitlines()
    if cf: f.append("control_filos: " + "; ".join(l.strip() for l in r["filos"][1:-1] if "hasta" in l or "HC-9" in l or "linea" in l)[:300])
    cp, o = correr("control_programa.py", nc[0])
    if cp: f.append("control_programa: " + next((l for l in o.splitlines() if l.startswith("FALLA")), o.strip()[-120:]))
    # todas las reglas del catalogo otra vez, con las pasadas y los avances que quedaron en el programa
    pr = E.medir_nc(nc[0], j); d2 = json.load(open(j, encoding="utf8")); r["medido"] = pr
    for op, e in el.items():
        q = E.elegir(d2, e["marca"], pr)["ops"].get(op)
        if q is None: continue
        it = next((x for x in q["opciones"] + q["descartes"] if x["plaquita"]["codigo"] == e["plaquita"]), None)
        no = [x[2] for x in it["reglas"] if x[1] is False] if it else ["la plaquita no aparece"]
        if it and it.get("baja_f"): no.append("el avance no puede pasar de F%g" % it["f"])
        if no: r["cambiar"] = True; f.append("%s con %s: %s" % (op, e["plaquita"], "; ".join(no)))
    L = open(nc[0]).read().splitlines(); r["lineas"] = len(L); r["bajadas"] = sum("G94" in l for l in L)
    return dict(r, estado="NO PASA" if f else "PASA", motivo=" | ".join(f), nc=nc[0])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("salida"); ap.add_argument("piezas", nargs="+"); ap.add_argument("--juegos", default=",".join(JUEGOS)); ap.add_argument("--hilos", type=int, default=6)
    a = ap.parse_args(); T = [(p, j, a.salida) for p in a.piezas for j in a.juegos.split(",")]; os.makedirs(a.salida, exist_ok=True); R = []
    with ThreadPoolExecutor(a.hilos) as ex:
        for r in ex.map(probar, T):
            R.append(r); print("%-10s %-8s %-10s %s" % (r["pieza"], r["juego"], r["estado"], (r["motivo"] or ("2.a vuelta; antes: " + r["segunda"] if r.get("segunda") else ""))[:230]), flush=True)
    json.dump(R, open(os.path.join(a.salida, "resultados.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    n = {}
    for r in R: n[r["estado"]] = n.get(r["estado"], 0) + 1
    print("TOTAL", len(R), n); return 0


if __name__ == "__main__":
    sys.exit(main())
