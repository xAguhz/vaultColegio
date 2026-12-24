#!/usr/bin/env python3
"""Elige portaherramienta, plaquita, rompevirutas y calidad para una pieza, en cada catalogo.

  elegir_herramienta.py <pieza.json> [--marca ken|mit|san|kor|isc] [--nc programa.nc]
                        [--material "SAE 4140"] [--ra 1.6] [--json salida.json] [--descartes] [--detalle]

Proceso: mide la pieza (alcance.py), filtra las plaquitas y los portas de Catálogos/datos/*.json y ordena.
Control: cada opcion pasa una lista de reglas. Si una regla falla, la opcion se descarta y se dice por que.
Lo que el catalogo no trae queda como (?) y se avisa: nunca se completa un codigo.
Los datos de los catalogos son locales (no van al repositorio).
"""
import argparse, glob, json, math, os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import alcance as A

DATOS = os.path.join(AQUI, "..", "Catálogos", "datos")
GRUPO = [("P", r"SAE ?(10|11|41|43|86|51)\d\d|AISI ?(10|41|43)\d\d|42CrMo4|SCM440|acero (al carbono|aleado)|F-?24"),
         ("M", r"inox|AISI ?(30|31|32|41[06]|42)\d?|X5CrNi"), ("K", r"fundici|hierro gris|GG-?\d|nodular"),
         ("N", r"alumin|60[68]\d|7075|2024|laton|latón|bronce|cobre"), ("S", r"titan|inconel|Ti6Al4V"), ("H", r"templad|endurecid|HRC")]
VC_CURSO = {"desbaste": 150, "acabado": 200, "ranurado": 120, "tronzado": 120}
# pasadas y avances del programa del curso (generar_winunisoft.py); --nc los mide en un programa real
PROG = {"desbaste": {"ap": (1.2, 3.0), "f": (0.3, 0.4)}, "acabado": {"ap": (0.3, 2.0), "f": (0.2, 0.2)},
        "ranurado": {"f": (0.1, 0.1)}, "tronzado": {"f": (0.08, 0.08)}}
ANCHO_PREF = [3.05, 3.0, 3.1, 2.5, 2.2, 2.0, 4.0, 4.05]
RESTO_ACABADO = 2.0


def grupo_iso(m):
    for g, r in GRUPO:
        if re.search(r, m, re.I): return g
    return None


SISTEMA = [("A2", r"^A2\d|^A2B|^A3SC"), ("A4", r"^A4"), ("NG", r"^NG|^NS"), ("GY", r"^GY"), ("KGT", r"^KGT|^UGH"),
           ("CoroCut", r"^[NRL]123|^[RL]F123"), ("Q-Cut", r"^N?151"), ("KG", r"^KG"), ("MG", r"^MG|^GH"), ("SP", r"^SP")]


def sistema(cod):
    return next((n for n, r in SISTEMA if re.search(r, cod or "")), None)


def filo_inclinado(cod):
    """Plaquita de tronzar con el filo en angulo (R o L): desvia la cara, no sirve para ranurar."""
    return bool(re.search(r"^A2\d{3}[RL]|[RL]\d\d-|^KGT\d[RL]|^[RL]123|MGMN-L|KGMN-[LR]", cod or ""))


def medir_nc(ruta, pieza=None):
    """Pasadas y avances de cada herramienta, leidos del programa (y del material, con la pieza)."""
    t = None; x90 = None; en90 = False; ap = []; f = {}
    for l in open(ruta, encoding="latin-1").read().splitlines():
        m = re.match(r"\s*T0*(\d)\d\d", l)
        if m: t = int(m[1]); en90 = False; x90 = None
        v = re.search(r"F(\d*\.?\d+)", l)
        if v and t: f.setdefault(t, set()).add(float(v[1]))
        g = re.search(r"G0*(\d+)", l); x = re.search(r"X(-?\d*\.?\d+)", l)
        if g: en90 = g[1] == "90"
        if t == 1 and en90 and x:
            v = float(x[1])
            if x90 is not None and v < x90: ap.append((x90 - v) / 2)
            x90 = v
    P = {k: dict(v) for k, v in PROG.items()}
    if ap: P["desbaste"]["ap"] = (min(ap), max(ap))
    for op, tt in (("desbaste", (1,)), ("acabado", (3, 4))):
        s = set().union(*[f.get(k, set()) for k in tt])
        if s: P[op]["f"] = (min(s), max(s))
    if pieza:
        import subprocess
        o = subprocess.run([sys.executable, "-B", os.path.join(AQUI, "control_filos.py"), pieza, ruta], capture_output=True, text=True).stdout
        m = [float(x) for x in re.findall(r"T0[34] ([\d.]+) mm \(linea", o)]
        if m: P["acabado"]["ap"] = (0.3, max(max(m), 0.3))
    if 5 in f: P["ranurado"]["f"] = (max(f[5]),) * 2; P["tronzado"]["f"] = (min(f[5]),) * 2
    return P


def incidencia(cod):
    """Letra de incidencia: 2a de la plaquita (VNMG -> N), 4a del porta (DVJNR -> N)."""
    m = re.match(r"\s*([CDSTVWR])([A-Z])[A-Z]{2}\d", cod or ""); return m[2] if m else None


def porta_letra(cod):
    m = re.match(r"\s*[CDMPSW]([CDSTVWR])[A-Z]([A-Z])", cod or ""); return m[2] if m else None


def pieza_datos(d, puntas_ap):
    """Medidas que no dependen de la marca, una sola vez."""
    R = A.requisitos(d); P = A.perfil(d); R["_P"] = P; R["alc"] = {}
    # lo que le queda al acabado despues del desbaste (C80 r0,8) y de una cuchilla de cada ancho
    R["resto"] = {}
    for w in [None] + sorted(set(ANCHO_PREF)):
        Z, mx, mn = P
        s = A.alcanza(mx, mn, *A.filo(0.8, 5.0, 1))
        if w: s = A.np.minimum(s, A.alcanza(mx, mn, *A.cuchilla_recta(w)))
        m3 = A.np.maximum(mx, A.np.maximum(A.np.roll(mx, 1), A.np.roll(mx, -1)))
        e = A.np.where((Z < -0.3) & (Z > -d["largo"] + .3), s - m3, 0.0)
        R["resto"][w] = round(float(e.max()), 2)
    R["necesita_ranurado"] = R["resto"][None] > puntas_ap or (R["canal_recto_min"] or 99) < 6
    return R


def alcance_punta(d, R, forma, radio, w):
    k = (forma, radio, w)
    if k not in R["alc"]: R["alc"][k] = round(float(A.sobrante(d, [(radio, A.FILO[forma])], w, R["_P"])[1].max()), 2)
    return R["alc"][k]


def en(rango, a, b):
    if not rango: return None
    return rango[0] - 1e-9 <= a and b <= rango[1] * 1.05 + 1e-9      # 5 % de tolerancia arriba


def calidad(p, g):
    q = sorted([x for x in p["grados"] if x["grupo"] == g], key=lambda x: x.get("opcion") or 9)
    return q[0] if q else None


def elegir_vc(q, op):
    v = q.get("vc"); i = q.get("vc_inicial"); c = VC_CURSO[op]
    if v: x = min(max(c, v[0]), v[1]); return x, "rango %g-%g m/min" % tuple(v) + (", inicio %g" % i if i else "")
    if i: return min(c, i), "valor de tabla %g m/min" % i
    return None, "el catalogo no da Vc (?)"


def evaluar(d, R, p, op, g, prog, w5, ra):
    """Lista de (regla, ok, detalle). ok None = el catalogo no trae el dato."""
    r = []; q = calidad(p, g)
    r.append(("material", bool(q) if p["grados"] else None, "grupo %s: %s" % (g, q["grado"] if q else "sin calidad en esta plaquita")))
    f0, f1 = prog[op]["f"]
    if op in ("desbaste", "acabado"):
        a0, a1 = prog[op]["ap"]
        ok = en(p["ap"], a0, a1)
        r.append(("pasada", ok, "programa %.2g-%.2g mm por lado, rompevirutas %s: %s" % (a0, a1, p.get("rompevirutas"), "%g-%g" % tuple(p["ap"]) if p["ap"] else "(?)")))
        r.append(("radio", p["radio"] is not None and (op == "desbaste" or R["radio_concavo_min"] is None or p["radio"] < R["radio_concavo_min"]),
                  "R%s contra concavo minimo %s" % (p["radio"], R["radio_concavo_min"])))
    rf = p["f"]; nota = ""
    if rf and sistema(p["codigo"]) == "GY": rf = [round(x * 0.8, 3) for x in rf]; nota = " (ya con 20 % menos: porta 20x20, nota al pie de F040)"
    ok = en(rf, f0, f1); fm = f1
    if op == "acabado" and p["radio"]:
        if ra: fm = min(f1, math.floor(math.sqrt(0.027 * p["radio"] * ra) * 100 + 1e-6) / 100)
        ok = en(p["f"], fm, fm)
        r.append(("avance", ok, "F%g da Ra %.1f con R%g%s; rango %s" % (fm, fm * fm / 0.027 / p["radio"], p["radio"], " (bajado para llegar a Ra %g)" % ra if ra and fm < f1 else "", p["f"])))
    elif op in ("ranurado", "tronzado") and rf and f1 > rf[1] * 1.05:      # sirve, pero con menos avance
        fm = math.floor(rf[1] * 100 + 1e-6) / 100; r.append(("avance", fm >= rf[0], "BAJAR a F%g: el programa usa F%g y el rango es %g-%g%s" % (fm, f1, rf[0], rf[1], nota)))
    else: r.append(("avance", ok, "F%g-%g, rango %s%s" % (f0, f1, rf, nota)))
    if op == "acabado" and p["forma"] in A.FILO and p["radio"]:
        s = alcance_punta(d, R, p["forma"], p["radio"], None); s5 = alcance_punta(d, R, p["forma"], p["radio"], w5) if w5 else s
        r.append(("alcance", s <= A.TOL or (s5 <= A.TOL and p["radio"] <= 0.4), "sobrante minimo posible %.2f mm sola%s (tolerancia %.2f)" % (s, ", %.2f con la cuchilla" % s5 if w5 else "", A.TOL)))
    if op in ("ranurado", "tronzado"):
        w = p.get("ancho")
        if not w: r.append(("ancho", None, "el catalogo no da el ancho (?)"))
        elif op == "ranurado":
            k = min(R["resto"], key=lambda x: abs((x or 99) - w))
            r.append(("ancho", w <= 4.1 and R["resto"][k] <= RESTO_ACABADO + .5, "%.2f mm: le deja %.2f mm al acabado" % (w, R["resto"][k])))
            cr = R["canal_recto_min"]
            r.append(("canal recto", cr is None or w <= cr + 1e-6, "canal de paredes rectas mas angosto: %s" % (cr or "no hay")))
            s = alcance_punta(d, R, "V35", 0.4, w)
            r.append(("alcance", s <= A.TOL, "con V35 r0,4: sobrante minimo %.2f mm" % s))
    return r, q, fm


def evaluar_porta(d, R, h, p, op, prof):
    r = [("mango", h.get("mango") == [20, 20], "mango %s" % (h.get("mango"),)), ("mano", h.get("mano") in ("R", "N", None), "mano %s" % h.get("mano"))]
    a, b = incidencia(p["codigo"]), porta_letra(h["codigo"])
    if op in ("desbaste", "acabado"):
        r.append(("asiento", h["forma"] == p["forma"] and h["tamano"] == p["tamano"], "%s %s contra %s %s" % (h["forma"], h["tamano"], p["forma"], p["tamano"])))
        r.append(("incidencia", a == b, "plaquita %s, porta %s" % (a, b)))
        e = re.match(r"\w[CDSTVWR]([A-Z])", h["codigo"]); e = e[1] if e else "?"
        r.append(("posicion", e == "L" if op == "desbaste" else e in "JL", "estilo %s (%s)" % (e, {"J": "93 grados", "L": "95 grados", "V": "neutro 72,5"}.get(e, "otro"))))
    else:
        a, b = sistema(p["codigo"]), sistema(h["codigo"])
        r.append(("sistema", None if None in (a, b) else a == b, "plaquita %s, porta %s" % (a, b)))
        r.append(("asiento", None if None in (h["tamano"], p["tamano"]) else h["tamano"] == p["tamano"], "asiento %s contra %s" % (h["tamano"], p["tamano"])))
        pm = min([x for x in (h.get("prof_max"), p.get("prof_max")) if x], default=None)
        r.append(("profundidad", None if pm is None else pm >= prof, "necesita %.2f mm, llega a %s" % (prof, pm if pm else "(?)")))
    s = h.get("stock") or ""
    if s: r.append(("stock", not re.search("solo|sin marca", s), s))
    return r


def seguras(reglas): return all(x[1] is True for x in reglas)
def posibles(reglas): return all(x[1] is not False for x in reglas)


def elegir(d, marca, prog=None, material=None, ra=None):
    """Devuelve {operacion: {'opciones': [...], 'descartes': [...]}} para una marca."""
    prog = prog or PROG; mat = material or d.get("material", ""); g = grupo_iso(mat)
    R = d.setdefault("_R", None) or pieza_datos(d, RESTO_ACABADO); d["_R"] = R
    c = json.load(open(os.path.join(DATOS, marca + ".json"), encoding="utf8"))
    out = {"marca": c["marca"], "pdf": c["pdf"], "material": mat, "grupo": g, "ops": {}}
    if not g: out["error"] = "No se el grupo ISO de '%s': preguntalo" % mat; return out
    ops = ["desbaste", "acabado"] + (["ranurado"] if R["necesita_ranurado"] else []) + ["tronzado"]
    w5 = None
    for op in [o for o in ("ranurado", "desbaste", "acabado", "tronzado") if o in ops]:
        prof = max(R["prof_ranura"], R["prof_tronzado"])      # la misma T0505 ranura y tronza
        cand, desc = [], []
        for p in c["plaquitas"]:
            o = p["operaciones"]
            if not (op in o or (op == "desbaste" and "medio" in o) or (op == "acabado" and "medio" in o) or (op == "tronzado" and p["forma"] == "G")): continue
            if op == "desbaste" and p["forma"] not in ("C80", "W80"): continue
            if op == "acabado" and p["forma"] not in ("V35", "D55"): continue
            if p["forma"] == "G" and filo_inclinado(p["codigo"]): continue
            r, q, f = evaluar(d, R, p, op, g, prog, w5, ra)
            hs = []
            for h in c["portas"]:
                if h["codigo"] in (None, "sin_confirmar") or (h["forma"] == "G") != (p["forma"] == "G"): continue
                rh = evaluar_porta(d, R, h, p, op, prof); hs.append((h, rh))
            bien = [x for x in hs if seguras(x[1])] or [x for x in hs if posibles(x[1])]
            rp = bien[0][1] if bien else [("porta", False if c["portas"] else None, "ningun porta 20x20 del catalogo sirve" if c["portas"] else "el catalogo no trae portas (?)")]
            if not bien and hs:
                m = max(hs, key=lambda x: sum(1 for y in x[1] if y[1] is not False)); rp = [("porta", False, m[0]["codigo"] + ": " + "; ".join(y[2] for y in m[1] if y[1] is False))]
            todo = r + rp
            it = {"plaquita": p, "porta": bien[0][0] if bien else None, "otros_portas": [x[0]["codigo"] for x in bien[1:4]], "calidad": q, "f": f, "baja_f": op in ("ranurado", "tronzado") and f < prog[op]["f"][1] - 1e-9,
                  "vc": elegir_vc(q, op) if q else (None, ""), "reglas": todo, "seguro": seguras(todo)}
            (cand if posibles(todo) else desc).append(it)
        cand.sort(key=lambda it: orden(it, op, R, d))
        if op == "tronzado" and out["ops"].get("ranurado", {}).get("opciones"):      # la misma T0505 ranura y tronza
            c5 = out["ops"]["ranurado"]["opciones"][0]["plaquita"]["codigo"]; cand.sort(key=lambda it: not (it["plaquita"]["codigo"] == c5 and it["seguro"]))
        out["ops"][op] = {"opciones": cand, "descartes": desc}
        if op == "ranurado" and cand: w5 = min([x for x in R["resto"] if x], key=lambda x: abs(x - (cand[0]["plaquita"].get("ancho") or 3)))
    out["ops"] = {o: out["ops"][o] for o in ops}
    return out


def margen(rango, v):
    """Distancia al borde del rango, de 0 (en el borde) a 0,5 (en el medio)."""
    return round(min(v - rango[0], rango[1] - v) / ((rango[1] - rango[0]) or 1), 2) if rango else 0


def orden(it, op, R, d):
    p = it["plaquita"]; pref = 0
    if op == "desbaste": pref = (p["forma"] != "C80", "desbaste" not in p["operaciones"], p["radio"] != 0.8)
    elif op == "acabado":
        # la forma mas robusta que llega igual de bien; la negativa primero (mas rigida, dos caras)
        s = {f: alcance_punta(d, R, f, p["radio"], None) for f in ("V35", "D55")}
        mejor = "D55" if s["D55"] <= s["V35"] + 0.05 else "V35"
        pref = (p["forma"] != mejor, "acabado" not in p["operaciones"], incidencia(p["codigo"]) != "N", p["radio"] != 0.4)
    else:
        w = p.get("ancho") or 99; i = min(range(len(ANCHO_PREF)), key=lambda k: abs(ANCHO_PREF[k] - w))
        pref = (it["baja_f"], i, p["radio"] or 0)      # primero las que aguantan el avance del programa
    return (not it["seguro"], pref, (it["calidad"] or {}).get("opcion") or 9, -margen(p["f"], PROG[op]["f"][0]))


def texto(res, descartes=False, n=2, detalle=False):
    L = ["## %s, grupo %s (%s)" % (res["marca"], res["grupo"], res["material"])]
    if res.get("error"): return "\n".join(L + ["ERROR: " + res["error"]])
    for op, r in res["ops"].items():
        L.append("### " + op)
        if not r["opciones"]:
            L.append("  NO HAY OPCION en este catalogo.")
            motivos = {}
            for it in r["descartes"]:
                for x in it["reglas"]:
                    if x[1] is False: motivos.setdefault(x[0], []).append(it["plaquita"]["codigo"])
            for k, v in motivos.items(): L.append("    por %s: %d plaquitas" % (k, len(v)))
        elif not r["opciones"][0]["seguro"]:
            L.append("  NO HAY OPCION COMPLETA: al catalogo le faltan datos. No la pongas en el informe; usa otra marca o consegui la pagina que falta.")
        for k, it in enumerate(r["opciones"][:n]):
            p, h = it["plaquita"], it["porta"]
            L.append("  %s%s  %s + %s, %s, Vc %s (%s), F%g" % ("%da " % (k + 1) if it["seguro"] else "INCOMPLETA ", "", h["codigo"] if h else "porta (?)", p["codigo"],
                     (it["calidad"] or {"grado": "calidad (?)"})["grado"], it["vc"][0] or "(?)", it["vc"][1] or "sin calidad", it["f"]) + (" (BAJAR el avance del programa)" if it["baja_f"] else ""))
            for x in it["reglas"] if detalle else [y for y in it["reglas"] if y[1] is not True]: L.append("      [%s] %s: %s" % ("ok" if x[1] else "?" if x[1] is None else "NO", x[0], x[2]))
            pg = p["paginas"]; L.append("      paginas: " + "; ".join("%s %s (PDF %s)" % (a, b.get("etiqueta"), b.get("pdf")) for a, b in pg.items() if b) +
                                         ("; porta %s (PDF %s)" % (h["paginas"]["codigo"].get("etiqueta"), h["paginas"]["codigo"].get("pdf")) if h else ""))
        if descartes:
            for it in r["descartes"]: L.append("  descartada %s: %s" % (it["plaquita"]["codigo"], "; ".join("%s (%s)" % (x[0], x[2]) for x in it["reglas"] if x[1] is False)))
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json"); ap.add_argument("--marca"); ap.add_argument("--nc"); ap.add_argument("--material")
    ap.add_argument("--ra", type=float, help="rugosidad pedida en el plano (um)"); ap.add_argument("--json", dest="salida"); ap.add_argument("--descartes", action="store_true"); ap.add_argument("--detalle", action="store_true")
    a = ap.parse_args(); d = json.load(open(a.json, encoding="utf8")); prog = medir_nc(a.nc, a.json) if a.nc else None
    todo = {}
    for m in [a.marca] if a.marca else ["ken", "mit", "san", "kor", "isc"]:
        todo[m] = elegir(d, m, prog, a.material, a.ra)
        if m in (a.marca, "ken") and "error" not in todo[m]:
            R = d["_R"]; print("Pieza %s: largo %g, Ø max %g, concavo minimo %s, cuello minimo %s, ranura %.1f mm de hondo, tronzado %.1f mm" % (d.get("nombre", ""), R["largo"], R["d_max"], R["radio_concavo_min"], R["d_min_cuello"], R["prof_ranura"], R["prof_tronzado"]))
            print("Material que queda para el acabado sin ranurar: %.2f mm -> %s ranurado\n" % (R["resto"][None], "necesita" if R["necesita_ranurado"] else "no necesita"))
        print(texto(todo[m], a.descartes, 2, a.detalle) + "\n")
    if a.salida: json.dump(todo, open(a.salida, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    return 1 if any(r.get("error") for r in todo.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
