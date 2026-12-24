#!/usr/bin/env python3
"""Ficha visual de las herramientas de una pieza (HTML y PNG): silueta, tarjetas, rangos y capturas.

  ficha_herramientas.py <pieza.json> --marca ken [--nc programa.nc] [--dueno "nombre"] [--salida carpeta]

Usa elegir_herramienta.py (reglas) y capturas_manual.py (paginas del manual). Si una regla o una captura
no pasa, la ficha lo muestra en rojo. Queda local: trae capturas con copyright y, a veces, nombres.
"""
import argparse, base64, glob, html, json, os, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import alcance as A, elegir_herramienta as E

COL = {"desbaste": ("#1f6fb2", "T0101", "Desbaste"), "acabado": ("#2b8043", "T0303 / T0404", "Acabado"),
       "ranurado": ("#b3590a", "T0505", "Ranurado"), "tronzado": ("#bd2f3b", "T0505", "Tronzado")}
CSS = """*{box-sizing:border-box}body{margin:0;font:15px/1.4 'Noto Sans',sans-serif;background:#eef2f6;color:#1c2733;width:1500px}
header{background:linear-gradient(110deg,#123a5c,#1f6fb2);color:#fff;padding:26px 36px;display:flex;justify-content:space-between;align-items:center}
h1{margin:0;font-size:32px}header p{margin:4px 0 0;opacity:.9;font-size:17px}.sello{font-size:21px;font-weight:700;padding:10px 20px;border-radius:30px;background:#2b8043}.mal{background:#bd2f3b!important}
.pieza{background:#fff;margin:22px 36px 0;border-radius:14px;padding:16px 24px;display:flex;gap:30px;align-items:center}.pieza svg{flex:1;height:270px}
.datos{width:380px}.datos div{display:flex;justify-content:space-between;border-bottom:1px solid #e3e9ef;padding:6px 0}.datos b{color:#1f6fb2}
.g{display:grid;grid-template-columns:1fr 1fr;gap:20px;padding:20px 36px 30px}.t{background:#fff;border-radius:14px;overflow:hidden;border-top:7px solid var(--c)}
.t h2{margin:0;padding:13px 22px 0;font-size:21px;color:var(--c);display:flex;justify-content:space-between}.t h2 span{font-size:15px;color:#66707c}
.cod{padding:2px 22px 8px;font-size:19px;font-weight:700}.cod small{display:block;font-weight:400;color:#66707c;font-size:14px}
.r{display:grid;grid-template-columns:86px 1fr 170px;gap:12px;align-items:center;padding:5px 22px}.r em{font-style:normal;color:#66707c}
.b{position:relative;height:16px;background:#e3e9ef;border-radius:8px}.b i{position:absolute;top:0;bottom:0;border-radius:8px;background:color-mix(in srgb,var(--c) 32%,#fff)}.b u{position:absolute;top:-4px;height:24px;background:var(--c);border-radius:4px;min-width:6px}
.ok{padding:8px 22px;display:flex;flex-wrap:wrap;gap:6px}.ok span{font-size:13px;background:#e4f3e8;color:#1f6a35;border-radius:12px;padding:2px 10px}.ok span.no{background:#fbe3e5;color:#a01f2c}
figure{margin:8px 22px 12px;border:1px solid #d5dde5;border-radius:8px;overflow:hidden}figure img{display:block;width:100%}figcaption{background:#f5f7fa;font-size:13px;padding:4px 10px;color:#44505c}
footer{padding:0 36px 24px;color:#66707c;font-size:13px}"""


def silueta(d):
    Z, mx, mn = A.perfil(d); L = d["largo"]; e = 780 / (L + 8); y = lambda r: 135 - r * e
    q = [(z, r) for z, r in zip(Z, mx) if -L <= z <= 0][::3]
    if e * 15 > 125: e = 125 / 15; y = lambda r: 135 - r * e
    x = lambda z: 40 + (L + z) * e          # base a la izquierda, punta a la derecha
    a = " ".join("%.1f,%.1f" % (x(z), y(r)) for z, r in q); b = " ".join("%.1f,%.1f" % (x(z), y(-r)) for z, r in reversed(q))
    ar = d["bruto"]["d"] / 2
    return ('<svg viewBox="0 0 %d 270"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#e6ecf2" stroke="#b9c5d1" stroke-dasharray="6 4"/>'
            '<polygon points="%s %s" fill="#9fb6cb" stroke="#123a5c" stroke-width="2"/><line x1="14" x2="%.1f" y1="135" y2="135" stroke="#bd2f3b" stroke-dasharray="22 5 4 5"/></svg>'
            % (L * e + 80, x(-L), y(ar), L * e, 2 * ar * e, a, b, L * e + 66))


def barra(nom, rango, v0, v1, uni):
    if not rango: return '<div class=r><em>%s</em><div></div><b>%g %s</b></div>' % (nom, v1, uni)
    m = max(rango[1], v1) * 1.12; p = lambda v: 100 * v / m
    return ('<div class=r><em>%s</em><div class=b><i style="left:%.1f%%;width:%.1f%%"></i><u style="left:%.1f%%;width:%.1f%%"></u></div><span><b>%s %s</b> de %g–%g</span></div>'
            % (nom, p(rango[0]), p(rango[1] - rango[0]), p(v0), p(v1 - v0), "%g" % v1 if v0 == v1 else "%g–%g" % (v0, v1), uni, *rango))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json"); ap.add_argument("--marca", default="ken"); ap.add_argument("--nc"); ap.add_argument("--dueno", default=""); ap.add_argument("--salida")
    a = ap.parse_args(); d = json.load(open(a.json, encoding="utf8")); nom = os.path.splitext(os.path.basename(a.json))[0]
    sal = os.path.abspath(a.salida or os.path.join(AQUI, "..", "Informes", "fichas")); cap = os.path.join(sal, "capturas_%s_%s" % (nom, a.marca)); os.makedirs(cap, exist_ok=True)
    for v in glob.glob(os.path.join(cap, "*_PDF*.png")): os.remove(v)      # capturas de una corrida anterior
    c = subprocess.run([sys.executable, "-B", os.path.join(AQUI, "capturas_manual.py"), a.json, "--marca", a.marca, "--salida", cap] + (["--nc", a.nc] if a.nc else []), capture_output=True, text=True)
    prog = E.medir_nc(a.nc, a.json) if a.nc else E.PROG; res = E.elegir(d, a.marca, prog); R = d["_R"]
    if res.get("error"): print(res["error"]); return 1
    bien = c.returncode == 0; T = []; h = html.escape
    for op, r in res["ops"].items():
        col, t, tit = COL[op]
        if not r["opciones"] or not r["opciones"][0]["seguro"]:
            bien = False; T.append('<div class=t style="--c:#bd2f3b"><h2>%s</h2><div class=cod>Sin opción completa en este catálogo<small>Falta un dato o ninguna plaquita pasa las reglas. Usá otra marca.</small></div></div>' % tit); continue
        it = r["opciones"][0]; p, H = it["plaquita"], it["porta"]; q = it["calidad"]; B = ""
        if op in ("desbaste", "acabado"): B += barra("Pasada", p["ap"], *[round(x, 2) for x in prog[op]["ap"]], "mm")
        rf = p["f"] and [round(x * (.8 if E.sistema(p["codigo"]) == "GY" else 1), 3) for x in p["f"]]
        B += barra("Avance", rf, it["f"] if op != "desbaste" else prog[op]["f"][0], it["f"], "mm/v") + barra("Vc", q.get("vc"), it["vc"][0], it["vc"][0], "m/min")
        ok = "".join("<span class=%s>%s %s</span>" % ("" if x[1] else "no", "✓" if x[1] else "✗", h(x[0])) for x in it["reglas"])
        G = {}                                      # la misma franja del manual se muestra una sola vez
        for k, pag, txt in (("codigo", p["paginas"].get("codigo"), "Plaquita"), ("ap_f", p["paginas"].get("ap_f"), "Pasada y avance"), ("vc", p["paginas"].get("vc"), "Velocidad"), ("porta", H["paginas"]["codigo"], "Porta")):
            f = sorted(glob.glob(os.path.join(cap, "%s_%s_*_det.png" % (op, k))))
            if f and pag: G.setdefault(open(f[-1], "rb").read(), [pag, []])[1].append(txt)
        F = "".join('<figure><img src="data:image/png;base64,%s"><figcaption>%s: página %s (PDF %s)</figcaption></figure>' % (base64.b64encode(i).decode(), ", ".join(t).capitalize(), g.get("etiqueta"), g["pdf"]) for i, (g, t) in G.items())
        if op == "tronzado" and "ranurado" in res["ops"] and res["ops"]["ranurado"]["opciones"][0]["plaquita"] is p: F += "<p style='padding:0 22px;color:#66707c'>Es la misma herramienta del ranurado: las demás capturas están ahí.</p>"
        T.append('<div class=t style="--c:%s"><h2>%s · %s<span>calidad %s</span></h2><div class=cod>%s<small>en porta %s</small></div>%s<div class=ok>%s</div>%s</div>' % (col, t, tit, h(q["grado"]), h(p["codigo"]), h(H["codigo"]), B, ok, F))
    D = [("Material", "%s (grupo %s)" % (res["material"], res["grupo"])), ("Barra", "Ø%g" % d["bruto"]["d"]), ("Largo", "%g mm" % d["largo"]), ("Ø máximo", "%g" % R["d_max"]), ("Cuello más fino", "Ø%g" % R["d_min_cuello"] if R["d_min_cuello"] else "no hay"),
         ("Cóncavo más chico", "R%g" % R["radio_concavo_min"] if R["radio_concavo_min"] else "no hay"), ("Canal recto más angosto", "%g mm" % R["canal_recto_min"] if R["canal_recto_min"] else "no hay")]
    H_ = ('<!doctype html><meta charset=utf8><style>%s</style><header><div><h1>%s%s</h1><p>Herramientas de %s</p></div><div class="sello %s">%s</div></header><div class=pieza>%s<div class=datos>%s</div></div><div class=g>%s</div>'
          '<footer>Barra clara: rango del catálogo. Marca oscura: lo que usa el programa. Uso local: las capturas son del fabricante.</footer>'
          % (CSS, h(d.get("nombre", nom)), " · " + h(a.dueno) if a.dueno else "", h(res["marca"]), "" if bien else "mal", "Control: PASA" if bien else "Control: NO PASA", silueta(d), "".join("<div>%s<b>%s</b></div>" % (h(k), h(v)) for k, v in D), "".join(T)))
    f = os.path.join(sal, "ficha_%s_%s" % (nom, a.marca)); open(f + ".html", "w", encoding="utf8").write(H_)
    with tempfile.TemporaryDirectory() as t:      # navegador oculto, con perfil propio
        subprocess.run(["firefox", "--headless", "--no-remote", "--profile", t, "--window-size=1500,4200", "--screenshot", f + ".png", "file://" + f + ".html"],
                       capture_output=True, timeout=60, env=dict(os.environ, HOME=t))
    from PIL import Image, ImageChops
    im = Image.open(f + ".png").convert("RGB"); b = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((5, im.height - 3)))).getbbox(); im.crop((0, 0, 1500, min(im.height, b[3] + 20))).save(f + ".png")
    print("RESULTADO:", "PASA" if bien else "NO PASA", f + ".png"); return 0 if bien else 1


if __name__ == "__main__":
    sys.exit(main())
