#!/usr/bin/env python3
"""Banco de pruebas del generador: inventa piezas, las programa y las controla.

  entrenar_programa.py <carpeta de trabajo> [--n 200] [--semilla 1]

Cada pieza sale de una semilla, asi que una falla se puede repetir. Para cada una corre
generar_winunisoft.py, control_filos.py y simular_nc.py, y junta los resultados en resultados.json.
No usa datos de alumnos. La carpeta de trabajo va fuera del vault.
"""
import argparse, collections, concurrent.futures as cf, json, os, random, re, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))


def pieza(sem):
    """Una pieza de ajedrez inventada: punta, cuerpo con cuellos, anillos y canales, y base."""
    r = random.Random(sem); q = lambda a, b, p=0.5: round(r.uniform(a, b) / p) * p
    P = [{"x": 0, "z": 0}]; x = z = 0.0
    def lin(nx, dz):
        nonlocal x, z
        x, z = nx, round(z - dz, 2); P.append({"x": x, "z": z})
    def arc(nx, dz, rad, g):
        nonlocal x, z
        cuerda = (((nx - x) / 2) ** 2 + dz ** 2) ** .5
        rad = max(rad, -(-(cuerda / 2 * 1.05) // 0.5) * 0.5)
        x, z = nx, round(z - dz, 2); P.append({"x": x, "z": z, "arco": {"r": rad, "g": g}})
    t = r.choice(["disco", "cupula", "cono", "plano"])
    if t == "disco": lin(q(6, 12, 1), 0); lin(x, q(1.5, 4)); lin(x - q(2, 4, 1), 0); lin(x, q(2, 5))
    elif t == "cupula": h = q(3, 7); arc(2 * h, h, h, "G03")
    elif t == "cono": lin(q(3, 6, 1), 0); lin(q(8, 16, 1), q(3, 9))
    else: lin(q(8, 20, 1), 0); lin(x, q(2, 8))
    for _ in range(r.randint(2, 5)):
        k = r.choice(["anillo", "canal", "concavo", "cono", "cilindro", "convexo"])
        if k == "anillo": lin(min(24, x + q(2, 8, 1)), 0); lin(x, q(1.5, 4)); lin(max(6, x - q(2, 8, 1)), 0); lin(x, q(1, 4))
        elif k == "canal": lin(max(6, x - q(2, 10, 1)), 0); lin(x, q(3.5, 7)); lin(min(24, x + q(2, 10, 1)), 0); lin(x, q(1.5, 4))
        elif k == "concavo":
            dz = q(5, 14); nx = min(24, max(6, x + q(-4, 8, 1))); arc(nx, dz, q(dz * .6, dz * 2), "G02")
        elif k == "convexo":
            dz = q(4, 8); arc(x, dz, q(dz * .55, dz * 1.2), "G03")
        elif k == "cono": lin(min(24, max(6, x + q(-10, 10, 1))), q(3, 12))
        else: lin(x, q(2, 10))
    if x < 24: lin(q(x, 24, 1), 0)
    lin(26, q(0, 5)); lin(26, q(3, 8))
    s = [P[0]]
    for p in P[1:]:
        if (p["x"], p["z"]) != (s[-1]["x"], s[-1]["z"]): s.append(p)
    return {"material": "SAE 4140", "bruto": {"d": 30, "l": 130}, "agarre": 30, "vc": {"1": 150, "3": 200, "4": 200, "5": 120},
            "estrategia": "par", "nombre": "P%05d" % sem, "largo": -s[-1]["z"], "perfil": s, "rotulo": {"titulo": "P%05d" % sem}}


def valida(d):
    """El arco no puede salirse de la barra ni bajar de un nucleo de 4 mm."""
    sys.path.insert(0, AQUI); from control_filos import arco
    if d["largo"] > 80: return False
    for a, b in zip(d["perfil"], d["perfil"][1:]):
        if "arco" in b:
            pts = arco(a["x"], a["z"], b["x"], b["z"], b["arco"]["r"], b["arco"]["g"] == "G02")
            if max(p[0] for p in pts) > 13.5 or min(p[0] for p in pts[5:]) < (2 if a["x"] else 0): return False
            if any(q[1] > p[1] + 1e-6 for p, q in zip(pts, pts[1:])): return False
    return True


def correr(*a):
    try:
        p = subprocess.run([sys.executable, "-B", *a], capture_output=True, text=True, timeout=300)
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return 99, "TIEMPO: mas de 300 s"


def probar(sem, dest):
    d = pieza(sem)
    if not valida(d): return None
    c = os.path.join(dest, d["nombre"]); os.makedirs(c, exist_ok=True); j = os.path.join(c, "p.json")
    json.dump(d, open(j, "w"))
    rc, o = correr(os.path.join(AQUI, "alcance.py"), j); open(os.path.join(c, "alcance.txt"), "w").write(o)
    m = re.search(r"las del curso\)\s+sobrante minimo ([\d.]+)", o)
    res = {"semilla": sem, "fallas": [], "alcanza": rc == 0, "minimo": float(m[1]) if m else None}
    rc, o = correr(os.path.join(AQUI, "generar_winunisoft.py"), j, c)
    open(os.path.join(c, "gen.txt"), "w").write(o)
    nc = [f for f in os.listdir(c) if f.endswith(".nc")]
    if rc or not nc:
        res["fallas"].append("generador: " + (o.strip().splitlines() or ["sin salida"])[-1][:200]); return res
    nc = os.path.join(c, nc[0])
    rc, o = correr(os.path.join(AQUI, "control_filos.py"), j, nc); open(os.path.join(c, "filos.txt"), "w").write(o)
    if rc:
        sec = ""
        for l in o.splitlines():
            if l.startswith(("MORD", "SOBR")): sec = l[:4]
            m = re.search(r"hasta ([\d.]+) mm", l)
            if m and float(m[1]) > (0.21 if sec == "MORD" else 0.45): res["fallas"].append(sec + l)
            if l.startswith("FALLA") or "Error" in l: res["fallas"].append(l)
    rc, o = correr(os.path.join(AQUI, "simular_nc.py"), nc, "--prj", nc[:-2] + "prj", "--dibujo", os.path.join(c, "t.svg"))
    open(os.path.join(c, "sim.txt"), "w").write(o)
    if rc or "0 errores" not in o: res["fallas"].append("simular_nc: " + "; ".join(l for l in o.splitlines() if l.startswith("ERROR"))[:300])
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta"); ap.add_argument("--n", type=int, default=200); ap.add_argument("--semilla", type=int, default=1)
    a = ap.parse_args(); os.makedirs(a.carpeta, exist_ok=True)
    with cf.ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 2)) as ex:
        R = [r for r in ex.map(probar, range(a.semilla, a.semilla + a.n), [a.carpeta] * a.n) if r]
    json.dump(R, open(os.path.join(a.carpeta, "resultados.json"), "w"), indent=1, ensure_ascii=False)
    print("%d piezas no se pueden hacer con las herramientas del curso (alcance.py): se cuentan aparte" % sum(not r["alcanza"] for r in R))
    R = [r for r in R if r["alcanza"]]
    mal = [r for r in R if r["fallas"]]; tipos = collections.Counter(re.split(r"[ :]", f)[0] for r in mal for f in {re.split(r"[ :]", x)[0] for x in r["fallas"]})
    print("%d piezas validas, %d con fallas. Piezas por tipo: %s" % (len(R), len(mal), dict(tipos)))
    for r in mal[:60]: print(r["semilla"], " | ".join(r["fallas"])[:260])


if __name__ == "__main__":
    main()
