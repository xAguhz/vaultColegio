#!/usr/bin/env python3
"""Sistema proceso -> control de un TP. Una etapa no se controla si la anterior no paso.

  control_tp.py iniciar <carpeta>             crea <carpeta>/control.json para completar
  control_tp.py <carpeta> <etapa 1-9>         corre el control automatico de esa etapa
  control_tp.py <carpeta> <etapa> --vi "..."  lo mismo, y anota que se miro o midio
  control_tp.py <carpeta>                     muestra el estado de todas las etapas

Guarda la huella de los archivos de cada etapa. Si un archivo cambia, esa etapa y las que
siguen dejan de valer. Con un dato supuesto el trabajo es BORRADOR: las etapas 8 y 9 se frenan.
control.json y Control.md tienen datos del TP: son locales, no van al repositorio.
"""
import datetime, hashlib, json, os, re, subprocess, sys, tempfile, zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
ETAPAS = {1: "Datos", 2: "JSON de la pieza", 3: "Plano", 4: "Herramientas", 5: "Programa",
          6: "Material y filos", 7: "WinUnisoft", 8: "Informe", 9: "Entrega"}
USA = {1: [], 2: ["json"], 3: ["json", "plano_pdf", "plano_dwg"], 4: ["json", "nc", "prj"], 5: ["json", "nc"],
       6: ["json", "nc"], 7: ["nc", "prj"], 8: ["nc", "plano_pdf", "informe_pdf"], 9: ["nc", "zip", "informe_pdf"]}
MIRAR = {3: "mira el PDF y el DWG", 4: "compara la pasada con el rango del rompevirutas",
         7: "0 colisiones, 0 errores, tiempo mm:ss", 8: "lee el PDF pagina por pagina",
         9: "si del usuario para este envio"}
DATOS = ["medidas", "forma", "bruto", "material", "ranurado", "compensacion", "curso", "tp", "profesor", "fecha"]


def huella(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]


def correr(*a):
    r = subprocess.run([sys.executable, "-B", *a], capture_output=True, text=True, timeout=110)
    return r.returncode, r.stdout + r.stderr


class Tp:
    def __init__(s, carpeta):
        s.c = os.path.abspath(carpeta); s.f = os.path.join(s.c, "control.json")
        s.d = json.load(open(s.f, encoding="utf8")); s.d.setdefault("etapas", {})

    def ruta(s, k):
        p = s.d["archivos"].get(k, "")
        return os.path.join(s.c, p) if p else ""

    def nc(s):
        return [l.strip() for l in open(s.ruta("nc"), encoding="latin-1").read().splitlines()]

    def supuestos(s):
        return [k for k in DATOS if s.d["datos"].get(k, {}).get("fuente") == "supuesto"]

    def vale(s, n):
        e = s.d["etapas"].get(str(n))
        if not e or e["estado"] not in ("PASA", "BORRADOR"):
            return False
        if n == 1:
            return e["huellas"] == s.huella_datos()
        return all(os.path.isfile(s.ruta(k)) and huella(s.ruta(k)) == h for k, h in e["huellas"].items())

    def huella_datos(s):
        return {"datos": hashlib.sha256(json.dumps(s.d["datos"], sort_keys=True).encode()).hexdigest()[:16]}

    # ---- cada control devuelve (fallas, notas)
    def e1(s):
        f = []
        for k in DATOS:
            d = s.d["datos"].get(k, {})
            if not str(d.get("valor", "")).strip():
                f.append("falta el dato: " + k)
            elif d.get("fuente") not in ("alumno", "usuario", "profesor", "consigna", "supuesto"):
                f.append("falta decir de donde sale: " + k)
        return f, ["dato supuesto: " + k for k in s.supuestos()]

    def e2(s):
        d = json.load(open(s.ruta("json"), encoding="utf8")); P = d["perfil"]; f = []
        if P[0]["z"] != 0: f.append("el perfil no empieza en Z0")
        if abs(P[-1]["z"] + d["largo"]) > 1e-6: f.append("el perfil no termina en el largo")
        if max(p["x"] for p in P) >= d["bruto"]["d"]: f.append("un diametro no entra en la barra")
        for i, p in enumerate(P):
            for k in "xz":
                if abs(p[k] * 20 - round(p[k] * 20)) > 1e-6: f.append("punto %d: %s=%s sin redondear" % (i + 1, k, p[k]))
            if i:
                a = P[i - 1]; L = (((p["x"] - a["x"]) / 2) ** 2 + (p["z"] - a["z"]) ** 2) ** .5
                if p["z"] > a["z"]: f.append("punto %d: Z vuelve hacia la punta" % (i + 1))
                if "arco" in p and L > 2 * p["arco"]["r"] + 0.01: f.append("punto %d: arco imposible" % (i + 1))
                if "arco" in p and p["arco"] == a.get("arco"): f.append("punto %d: dos arcos iguales seguidos (PL-6)" % (i + 1))
        c, o = correr(os.path.join(AQUI, "alcance.py"), s.ruta("json"))
        if c: f.append("las herramientas del curso no hacen esta pieza (HC-12, RG-16): " + "; ".join(l.strip() for l in o.splitlines() if "OJO" in l or "del curso)" in l))
        return f, []

    def e3(s):
        f = []; tj = os.path.getmtime(s.ruta("json"))
        for k in ("plano_pdf", "plano_dwg"):
            if os.path.getmtime(s.ruta(k)) < tj: f.append(k + " es mas viejo que el JSON (EN-2, EN-3)")
        t = subprocess.run(["pdftotext", "-layout", s.ruta("plano_pdf"), "-"], capture_output=True, text=True).stdout
        d = json.load(open(s.ruta("json"), encoding="utf8"))
        num = set(re.findall(r"\d+(?:,\d+)?", t))
        for v in sorted({d["largo"], max(p["x"] for p in d["perfil"])}):
            if ("%g" % v).replace(".", ",") not in num: f.append("no encuentro la cota %g en el PDF" % v)
        return f, []

    def e4(s):
        t = open(s.ruta("prj"), encoding="latin-1").read(); usa = {int(x) for x in re.findall(r"^T0(\d)", "\n".join(s.nc()), re.M)}
        import elegir_herramienta as E
        # el radio de la T0505 es el de la plaquita elegida (HC-10); sin eleccion, la U04 de los trabajos nuevos
        nn = lambda x: re.sub(r"[^A-Z0-9]", "", x.upper())
        h = s.d.get("herramientas") or {}; marca = h.get("marca", ""); r = {1: 0.8, 3: 0.4, 4: 0.4, 5: 0.4}; f = []
        if marca in ("ken", "mit", "san", "kor", "isc"):
            v = nn(h.get("ranurado") or h.get("tronzado") or "")
            p5 = [p for p in json.load(open(os.path.join(E.DATOS, marca + ".json"), encoding="utf8"))["plaquitas"] if p["forma"] == "G" and p["radio"] and nn(p["codigo"]) in v]
            if p5: r[5] = max(p5, key=lambda p: len(p["codigo"]))["radio"]
        for n in sorted(usa):
            m = re.search(r"^Tool=T%d\^.*?\sr=([\d.]+)" % n, t, re.M)
            if n not in r: f.append("T%02d no tiene plaquita conocida en este control" % n)
            elif not m or abs(float(m[1]) - r[n]) > 1e-6: f.append("T%02d: el radio del .prj no es %g (RP-1)" % (n, r[n]))
        m = re.search(r"^Tool=T5\^.*", t, re.M)
        otra = (json.load(open(s.ruta("json"), encoding="utf8")).get("herramientas_prj") or {}).get("5")   # otra marca (HC-14)
        ic, porta = (otra.get("ancho", 3.05), otra["nombre"].replace(" ", "^")) if otra else (3.05, "2020K0317")
        if 5 in usa and not (m and " IC=%.5f " % ic in m[0] and porta in m[0]): f.append("T05: ancho %g o porta %s (HC-4, HC-5, HC-14)" % (ic, porta))
        # la eleccion tiene que estar entre las opciones que pasan todas las reglas del catalogo
        nota_f = []
        if marca not in ("ken", "mit", "san", "kor", "isc"): f.append("falta 'herramientas': marca, desbaste, acabado, ranurado y tronzado (HC-11). Usa elegir_herramienta.py")
        else:
            res = E.elegir(json.load(open(s.ruta("json"), encoding="utf8")), marca, E.medir_nc(s.ruta("nc"), s.ruta("json")), s.d["datos"]["material"]["valor"])
            if res.get("error"): f.append(res["error"])
            for op, r in res["ops"].items():
                v = nn(h.get(op, "")); it = next((x for x in r["opciones"] if x["seguro"] and v and nn(x["plaquita"]["codigo"]) in v), None)
                if not v: f.append("%s: falta elegir porta + plaquita" % op)
                elif not it:
                    m = next((x for x in r["descartes"] + r["opciones"] if nn(x["plaquita"]["codigo"]) in v), None)
                    f.append("%s: %s no pasa las reglas (%s)" % (op, h[op], "; ".join(x[0] + ": " + x[2] for x in m["reglas"] if x[1] is not True) if m else "no esta en el catalogo"))
                elif not any(nn(c) in v for c in [it["porta"]["codigo"]] + it["otros_portas"]): f.append("%s: el porta de '%s' no es de los que llevan esa plaquita (%s)" % (op, h[op], ", ".join([it["porta"]["codigo"]] + it["otros_portas"])))
                elif it["baja_f"] and h.get("acepta_avance"): nota_f.append("avance aceptado en %s: %s" % (op, h["acepta_avance"]))
                elif it["baja_f"]: f.append("%s: con esa plaquita hay que bajar el avance a F%g (HC-10)" % (op, it["f"]))
        i = os.path.join(s.ruta("capturas") or s.c, "indice.md")
        t = open(i, encoding="utf8").read() if os.path.isfile(i) else ""
        if not t: f.append("faltan las capturas del manual (CI-16): capturas_manual.py")
        elif "| REVISAR" in t or "| NO PASA" in t: f.append("hay capturas en REVISAR o NO PASA (CI-17)")
        return f, ["herramientas: " + ", ".join("T%02d" % n for n in sorted(usa))] + nota_f

    def e5(s):
        L = s.nc(); f, notas = [], []
        c, o = correr(os.path.join(AQUI, "simular_nc.py"), s.ruta("nc"), "--prj", s.ruta("prj"), "--dibujo", os.path.join(tempfile.mkdtemp(), "t.svg"))
        if c or "0 errores" not in o: f.append("simular_nc: " + "; ".join(l for l in o.splitlines() if re.match("ERROR|Resultado|Traceback", l)))
        c, o = correr(os.path.join(AQUI, "control_programa.py"), s.ruta("nc")); f += [l[6:] for l in o.splitlines() if l.startswith("FALLA")]
        modo = ult = fv = None; ant = ""
        for n, l in enumerate(L, 1):
            m = re.search(r"\bG0*(\d+)", l)
            if re.match(r"T\d", l): fv = None
            if "G71" in l: f.append("linea %d: G71 (DB-1)" % n)
            v = re.search(r"F([\d.]+)", l)
            if v:
                if v[1] == fv: f.append("linea %d: F repetido (AV-1)" % n)
                fv = v[1]
            if m and int(m[1]) in (0, 1, 2, 3, 90, 94):
                modo = int(m[1])
                if modo in (90, 94) and not re.match(r"G00 X\S+ Z|G00 [XZ]", ant) and s.d["datos"]["ranurado"]["valor"] != "G90":
                    f.append("linea %d: falta el G00 antes del ciclo (RG-3)" % n)
            elif modo == 94 and re.match(r"(X\S+ ?)?Z", l): f.append("linea %d: el G94 sigue en otra Z sin un G94 nuevo (RG-10)" % n)
            if l: ant = l
        if "X-1.6" not in " ".join(L): f.append("el refrentado no arranca en X-1.6 (DB-8)")
        # el programa tiene que salir del generador; un arreglo a mano se justifica
        with tempfile.TemporaryDirectory() as t:
            c, o = correr(os.path.join(AQUI, "generar_winunisoft.py"), s.ruta("json"), t)
            g = [os.path.join(r, x) for r, _, fs in os.walk(t) for x in fs if x.endswith(".nc")]
            igual = bool(g) and [l.strip() for l in open(g[0], encoding="latin-1").read().splitlines()] == L
        if not igual:
            if s.d.get("arreglo_a_mano"): notas.append("arreglo a mano declarado: " + s.d["arreglo_a_mano"])
            else: f.append("el .nc no es el que da el generador: arregla el generador o el JSON, o declara 'arreglo_a_mano'")
        comp = re.search(r"^COMPENSAR_PUNTA = (\w+)", open(os.path.join(AQUI, "generar_winunisoft.py"), encoding="utf8").read(), re.M)[1] == "True"
        if (s.d["datos"]["compensacion"]["valor"].lower() == "si") != comp:
            f.append("el dato dice compensacion '%s' y el generador tiene COMPENSAR_PUNTA = %s" % (s.d["datos"]["compensacion"]["valor"], comp))
        return f, notas

    def e6(s):
        c, o = correr(os.path.join(AQUI, "control_filos.py"), s.ruta("json"), s.ruta("nc"))
        ls = [l.strip() for l in o.strip().splitlines()[1:-1]]
        return (["control_filos NO PASA"] + ls if c else []), ls

    def e7(s):
        v = s.vi or s.d["etapas"].get("7", {}).get("vi", "")
        f = []
        if s.vi and (not re.search(r"\b0 colision", v) or not re.search(r"\b0 error", v)): f.append("la evidencia tiene que decir 0 colisiones y 0 errores")
        m = re.search(r"(\d+):(\d\d)", v)
        if s.vi and (not m or m[0] in ("0:00", "00:00")): f.append("falta el tiempo, o es 0:00 (SW-4)")
        return f, []

    def e8(s):
        t = subprocess.run(["pdftotext", "-layout", s.ruta("informe_pdf"), "-"], capture_output=True, text=True).stdout
        u = subprocess.run(["pdftotext", s.ruta("informe_pdf"), "-"], capture_output=True, text=True).stdout
        n = lambda x: re.sub(r"\s+", " ", x); f = []
        T = n(t) + " " + n(u)
        falta = [l for l in s.nc() if l and n(l) not in T]
        if falta: f.append("%d lineas del programa no estan en el informe, la primera: %s" % (len(falta), falta[0]))
        m = re.search(r"\d+:\d\d", s.d["etapas"]["7"].get("vi", ""))
        if m and m[0] not in T: f.append("el informe no tiene el tiempo " + m[0])
        for w in ("original", "anterior", "grupo M", "borrador", "supuest"):
            if re.search(r"\b" + w, T, re.I): f.append("el informe dice '%s'" % w)
        return f, []

    def e9(s):
        with zipfile.ZipFile(s.ruta("zip")) as z:
            q = [n for n in z.namelist() if n.lower().endswith(".nc")]
            ok = len(q) == 1 and z.read(q[0]) == open(s.ruta("nc"), "rb").read()
        return ([] if ok else ["el .nc del zip no es igual al de la carpeta"]), []

    def controlar(s, n, vi):
        s.vi = vi
        for k in range(1, n):
            if not s.vale(k):
                print("FRENO: la etapa %d (%s) no paso, o cambio un archivo despues. Volve a esa etapa." % (k, ETAPAS[k])); return 1
        sup = s.supuestos()
        if n >= 8 and sup:
            print("FRENO: es un BORRADOR (dato supuesto: %s). Pedi el dato antes del informe y la entrega." % ", ".join(sup)); return 1
        falta = [k for k in USA[n] if not os.path.isfile(s.ruta(k))]
        try:
            f, notas = (["falta el archivo: " + k for k in falta], []) if falta else getattr(s, "e%d" % n)()
        except Exception as e:
            f, notas = ["el control no se pudo hacer: %s: %s" % (type(e).__name__, e)], []
        if vi is not None and n in MIRAR and len(vi.strip()) < 15: f = f + ["la evidencia tiene que decir que se miro o midio, no solo 'ok'"]
        est = "NO PASA" if f else ("FALTA MIRAR" if n in MIRAR and not vi else ("BORRADOR" if sup else "PASA"))
        s.d["etapas"][str(n)] = {"estado": est, "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "fallas": f, "notas": notas,
                                 "vi": vi or "", "huellas": s.huella_datos() if n == 1 else {k: huella(s.ruta(k)) for k in USA[n] if k not in falta}}
        for k in range(n + 1, 10): s.d["etapas"].pop(str(k), None)
        json.dump(s.d, open(s.f, "w", encoding="utf8"), ensure_ascii=False, indent=1)
        print("Etapa %d, %s: %s" % (n, ETAPAS[n], est))
        for x in f: print("  FALLA:", x)
        for x in notas: print("  nota:", x)
        if est == "FALTA MIRAR": print("  Falta: %s. Repetilo con --vi \"lo que viste\"." % MIRAR[n])
        s.tabla(); return 0 if est in ("PASA", "BORRADOR") else 1

    def tabla(s):
        r = ["# Control del TP", "", "| Etapa | Estado | Fecha | Evidencia |", "|---|---|---|---|"]
        for n, t in ETAPAS.items():
            e = s.d["etapas"].get(str(n))
            est = "sin controlar" if not e else (e["estado"] if s.vale(n) or e["estado"] not in ("PASA", "BORRADOR") else "VENCIDO (cambio un archivo)")
            ev = "; ".join(([e["vi"]] if e["vi"] else []) + e["fallas"] + e["notas"]) if e else ""
            r.append("| %d %s | %s | %s | %s |" % (n, t, est, e["fecha"] if e else "", ev.replace("|", "/")))
        open(os.path.join(s.c, "Control.md"), "w", encoding="utf8").write("\n".join(r) + "\n")
        return "\n".join(r)


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 2
    if a[0] == "iniciar":
        p = os.path.join(a[1], "control.json")
        if os.path.exists(p): print("Ya existe:", p); return 1
        json.dump({"datos": {k: {"valor": "", "fuente": ""} for k in DATOS},
                   "archivos": {k: "" for k in ("json", "nc", "prj", "plano_pdf", "plano_dwg", "informe_pdf", "zip", "capturas")},
                   "herramientas": {"marca": "", "desbaste": "", "acabado": "", "ranurado": "", "tronzado": "", "acepta_avance": ""},
                   "arreglo_a_mano": ""}, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=1)
        print("Creado %s. Completa datos y archivos. fuente: alumno, usuario, profesor, consigna o supuesto." % p); return 0
    vi = a[a.index("--vi") + 1] if "--vi" in a else None
    tp = Tp(a[0])
    if len(a) == 1: print(tp.tabla()); return 0
    return tp.controlar(int(a[1]), vi)


if __name__ == "__main__":
    sys.exit(main())
