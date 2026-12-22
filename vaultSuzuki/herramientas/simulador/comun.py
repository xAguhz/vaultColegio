"""Base común del simulador nuevo del Swift (vaultSuzuki/3D/simulador).

Todos los grupos (g_*.py) arman sus piezas con la clase Pieza de este archivo:
materiales PBR compartidos, primitivas con aristas redondeadas, barridos, piezas
fundidas (unión por vóxeles), booleanas, resortes, textos, tornillería y espejado.

Unidades: metros. X hacia adelante (trompa en +X), Y hacia la izquierda del auto,
Z hacia arriba. Origen en el piso, a mitad de la distancia entre ejes.

Se corre siempre desde armar.py (Blender en segundo plano).
"""
import bpy
import bmesh
import json
import math
import os
import numpy as np
from contextlib import contextmanager
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
VAULT = os.path.dirname(os.path.dirname(AQUI))
SALIDA = os.path.join(VAULT, '3D', 'simulador')
OBRA = os.environ.get('SWIFT_OBRA') or os.path.expanduser('~/.cache/swift_simulador')
os.makedirs(OBRA, exist_ok=True)

PIEZAS = json.load(open(os.path.join(AQUI, 'piezas.json'), encoding='utf-8'))
MATERIALES = json.load(open(os.path.join(AQUI, 'materiales.json'), encoding='utf-8'))

# ------------------------------------------------------------------ cotas (iguales a las del modelo anterior)
WB = 2.390                       # distancia entre ejes
XF, XR = WB / 2, -WB / 2         # ejes delantero y trasero
YF, YR = 1.470 / 2, 1.475 / 2    # semitrochas (al centro del neumático)
RR = 0.3015                      # radio de la rueda 185/60R15 = altura de los ejes
ZA = RR
# motor (transversal; distribución a la derecha, y < 0; caja a la izquierda)
CIG_X, CIG_Z = 1.375, 0.400      # eje del cigüeñal
CIL_Y = (-0.335, -0.245, -0.155, -0.065)   # cilindros 1 a 4
CARRERA, DIAMETRO, BIELA = 0.078, 0.078, 0.130   # biela aproximada: el manual no da su largo


def V(*a):
    return Vector(a[0] if len(a) == 1 else a)


# ------------------------------------------------------------------ materiales
def _lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


_MATS = {}


def material(k):
    """Material de Blender para la clave k de materiales.json (el visor usa los mismos valores)."""
    if k in _MATS and _MATS[k].name:
        return _MATS[k]
    if k not in MATERIALES:
        raise KeyError(f'material desconocido: {k} (ver materiales.json)')
    d = MATERIALES[k]
    m = bpy.data.materials.new(k)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*_lin(d['color']), 1)
    b.inputs['Metallic'].default_value = d.get('metal', 0)
    b.inputs['Roughness'].default_value = d.get('rug', 0.5)
    if d.get('barniz'):
        b.inputs['Coat Weight'].default_value = d['barniz']
        b.inputs['Coat Roughness'].default_value = 0.04
    if d.get('alfa', 1) < 1:
        b.inputs['Alpha'].default_value = d['alfa']
    if d.get('luz'):
        b.inputs['Emission Color'].default_value = (*_lin(d['luz']), 1)
        b.inputs['Emission Strength'].default_value = 0.6
    tx = d.get('textura')
    ruta = os.path.join(SALIDA, 'texturas', f'{tx}.png') if tx else None
    if ruta and os.path.exists(ruta):
        img = nt.nodes.new('ShaderNodeTexImage')
        img.image = bpy.data.images.load(ruta, check_existing=True)
        img.image.colorspace_settings.name = 'Non-Color'
        mp = nt.nodes.new('ShaderNodeMapping')
        e = 1 / d.get('escala', 0.05)
        mp.inputs['Scale'].default_value = (e, e, e)
        uv = nt.nodes.new('ShaderNodeTexCoord')
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = d.get('relieve', 0.6)
        nt.links.new(uv.outputs['UV'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], img.inputs['Vector'])
        nt.links.new(img.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    m.use_backface_culling = not d.get('doble', False)
    m.diffuse_color = (*_lin(d['color']), d.get('alfa', 1))
    _MATS[k] = m
    return m


# ------------------------------------------------------------------ matemática de curvas
def base_z(v):
    """Matriz 3x3 que lleva el eje Z local a la dirección v (X local lo más horizontal posible)."""
    z = Vector(v).normalized()
    if abs(z.z) > 0.95:                       # casi vertical: X local sigue siendo el X del auto
        x = Vector((1, 0, 0))
        x = (x - z * x.dot(z)).normalized()
    else:
        x = Vector((0, 0, 1)).cross(z).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def marco(pos, eje=(0, 0, 1), giro=0.0):
    """Matriz 4x4: origen en pos, Z local hacia eje, girada 'giro' grados alrededor de ese eje."""
    return Matrix.Translation(Vector(pos)) @ base_z(eje).to_4x4() @ Matrix.Rotation(math.radians(giro), 4, 'Z')


def marco_xy(pos, x, z):
    """Matriz 4x4 con X local ~ x y Z local = z (x se ortogonaliza)."""
    z = Vector(z).normalized()
    x = Vector(x)
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    return Matrix.Translation(Vector(pos)) @ Matrix((x, y, z)).transposed().to_4x4()


def suavizar(pts, paso=0.01, cerrado=False, n=None):
    """Catmull-Rom centrípeta por los puntos, remuestreada cada 'paso' metros (o en n puntos)."""
    P = [np.array(p, float) for p in pts]
    if len(P) < 3 and not cerrado:
        P = [P[0], (P[0] + P[-1]) / 2, P[-1]]
    if cerrado:
        Q = [P[-1]] + P + [P[0], P[1]]
    else:
        Q = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1:i + 3]
        t0 = 0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-9) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-9) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-9) ** 0.5
        for t in np.linspace(t1, t2, 25)[:-1]:
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(Q[-2])
    return remuestrear(out, paso=paso, n=n)


def remuestrear(pts, paso=0.01, n=None):
    P = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = n or max(3, int(math.ceil(d[-1] / paso)) + 1)
    s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, P[:, k]) for k in range(P.shape[1])], 1)


def redondear(poli, r, n=5, cerrado=True):
    """Redondea las esquinas de un polígono 2D con arcos de radio r (número o lista por vértice)."""
    out = []
    N = len(poli)
    for i in range(N):
        p = np.array(poli[i], float)
        ri = r[i] if isinstance(r, (list, tuple)) else r
        if ri <= 0 or (not cerrado and i in (0, N - 1)):
            out.append(tuple(p))
            continue
        a, b = np.array(poli[i - 1], float), np.array(poli[(i + 1) % N], float)
        u, v = a - p, b - p
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-9 or lv < 1e-9:
            continue
        u, v = u / lu, v / lv
        ang = math.acos(max(-1, min(1, float(u @ v))))
        if ang > math.pi - 0.02 or ang < 0.02:
            out.append(tuple(p))
            continue
        d = min(ri / math.tan(ang / 2), lu * 0.49, lv * 0.49)
        rr = d * math.tan(ang / 2)
        c = p + (u + v) / np.linalg.norm(u + v) * (rr / math.sin(ang / 2))
        p0, p1 = p + u * d, p + v * d
        a0 = math.atan2(*(p0 - c)[::-1])
        a1 = math.atan2(*(p1 - c)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(n + 1):
            t = a0 + da * k / n
            out.append((c[0] + rr * math.cos(t), c[1] + rr * math.sin(t)))
    return out


def circulo(r, n=32, c=(0, 0), a0=0.0):
    return [(c[0] + r * math.cos(a0 + 2 * math.pi * i / n), c[1] + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def rect(w, h, r=0.0, n=4, c=(0, 0)):
    p = [(c[0] - w / 2, c[1] - h / 2), (c[0] + w / 2, c[1] - h / 2), (c[0] + w / 2, c[1] + h / 2), (c[0] - w / 2, c[1] + h / 2)]
    return redondear(p, r, n) if r else p


def segs_de(r, fino=1.0):
    """Cantidad de lados de un círculo según su radio (error de cuerda parejo)."""
    return int(max(10, min(96, round(2 * math.pi / math.acos(max(0.0, 1 - 0.00012 / fino / max(r, 0.0006))) / 2) * 2)))


# ------------------------------------------------------------------ pieza
class Pieza:
    """Acumula geometría con materiales. Sin pid es un borrador (para booleanas, fundidos o repetir)."""

    def __init__(self, pid=None, angulo=38):
        self.pid = pid
        if pid is not None and pid not in PIEZAS:
            raise KeyError(f'pid desconocido: {pid} (ver piezas.json)')
        self.angulo = angulo
        self.v, self.f, self.m = [], [], []      # vértices, caras, material por cara
        self.torn = []
        self.mv = []                             # parte móvil de cada cara ('' = fija)
        self._parte = ''
        self._mtx = [Matrix.Identity(4)]

    # ---- transformaciones
    @contextmanager
    def en(self, mtx):
        """with p.en(marco(pos, eje)): lo que se agregue queda transformado por esa matriz."""
        self._mtx.append(self._mtx[-1] @ mtx)
        try:
            yield self
        finally:
            self._mtx.pop()

    @contextmanager
    def parte(self, nombre):
        """with p.parte('piston_1'): marca lo que se agregue como una parte que se mueve por separado.
        El exportador la saca como un nodo propio y el visor la anima (movimientos.json)."""
        antes, self._parte = self._parte, nombre
        try:
            yield self
        finally:
            self._parte = antes

    def agregar(self, verts, caras, mat):
        """Agrega vértices (n×3) y caras (listas de índices) crudos."""
        v = np.asarray(verts, float).reshape(-1, 3)
        M = np.array(self._mtx[-1])
        v = v @ M[:3, :3].T + M[:3, 3]
        base = sum(len(a) for a in self.v)
        flip = np.linalg.det(M[:3, :3]) < 0
        self.v.append(v)
        for c in caras:
            c = [base + int(i) for i in c]
            self.f.append(c[::-1] if flip else c)
        self.m.extend([mat] * len(caras) if isinstance(mat, str) else mat)
        self.mv.extend([self._parte] * len(caras))
        return self

    def sumar(self, otra, mtx=None, mat=None):
        """Suma otro borrador (opcionalmente transformado o con otro material)."""
        if not otra.v:
            return self
        with self.en(mtx if mtx is not None else Matrix.Identity(4)):
            n = len(self.mv)
            self.agregar(np.concatenate(otra.v), otra.f, mat or list(otra.m))
            if not self._parte:
                self.mv[n:] = otra.mv
            M = self._mtx[-1]
            for t in otra.torn:
                t = dict(t)
                t['p'] = tuple(M @ Vector(t['p']))
                t['e'] = tuple((M.to_3x3() @ Vector(t['e'])).normalized())
                self.torn.append(t)
        return self

    def malla(self, me, mat=None, mtx=None):
        """Suma una malla de Blender."""
        v = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get('co', v)
        caras = [list(p.vertices) for p in me.polygons]
        if mat is None:
            noms = [x.name.split('.')[0] if x else 'acero' for x in me.materials] or ['acero']
            mat = [noms[min(p.material_index, len(noms) - 1)] for p in me.polygons]
        with self.en(mtx if mtx is not None else Matrix.Identity(4)):
            self.agregar(v.reshape(-1, 3), caras, mat)
        return self

    # ---- primitivas
    def caja(self, c, dim, mat, r=0.002, rot=None, seg=2):
        """Caja con aristas redondeadas: centro, (dx, dy, dz), radio r. rot = Matrix 3x3."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(dim), verts=bm.verts)
        r = min(r, min(dim) * 0.49)
        if r > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=r, offset_type='OFFSET', segments=seg,
                            profile=0.5, affect='EDGES', clamp_overlap=True)
        me = bpy.data.meshes.new('t')
        bm.to_mesh(me)
        bm.free()
        M = Matrix.Translation(Vector(c)) @ (rot.to_4x4() if rot is not None else Matrix.Identity(4))
        self.malla(me, mat, M)
        bpy.data.meshes.remove(me)
        return self

    def torno(self, prof, mat, base=(0, 0, 0), eje=(0, 0, 1), segs=None, a0=0, a1=360, red=0.0, cerrado=False, giro=0):
        """Revolución: prof = [(radio, altura)] a lo largo de 'eje' desde 'base'. red = radio de redondeo de
        esquinas; cerrado=True une el último punto con el primero (toroide de perfil cerrado).
        El perfil va de abajo hacia arriba por AFUERA para que las normales miren hacia afuera."""
        if red:
            prof = redondear(prof, red, 3, cerrado=cerrado)
        prof = [(max(r, 0.0), h) for r, h in prof]
        rmax = max(r for r, _ in prof)
        segs = segs or segs_de(rmax)
        lleno = abs(a1 - a0) >= 360
        n = segs if lleno else max(3, int(segs * abs(a1 - a0) / 360)) + 1
        ang = [math.radians(a0 + (a1 - a0) * i / (n if lleno else n - 1)) for i in range(n)]
        v, idx = [], []
        for r, h in prof:
            if r < 1e-7:
                idx.append([len(v)] * n)
                v.append((0, 0, h))
            else:
                idx.append(list(range(len(v), len(v) + n)))
                v.extend((r * math.cos(a), r * math.sin(a), h) for a in ang)
        f = []
        pares = list(zip(range(len(prof) - 1), range(1, len(prof)))) + ([(len(prof) - 1, 0)] if cerrado else [])
        for a, b in pares:
            for i in range(n if lleno else n - 1):
                j = (i + 1) % n
                q = [idx[a][i], idx[a][j], idx[b][j], idx[b][i]]
                q = [x for k, x in enumerate(q) if x != q[k - 1]]
                if len(q) >= 3:
                    f.append(q)
        with self.en(marco(base, eje, giro)):
            self.agregar(v, f, mat)
        return self

    def cil(self, p0, p1, r, mat, r1=None, bisel=0.0006, segs=None):
        """Cilindro macizo (o cono si r1) de p0 a p1 con cantos biselados."""
        p0, p1 = Vector(p0), Vector(p1)
        L = (p1 - p0).length
        r1 = r if r1 is None else r1
        b = min(bisel, L * 0.4, r * 0.4, r1 * 0.4 if r1 > 0 else 1)
        prof = [(0, 0), (r - b, 0), (r, b), (r1, L - b), (r1 - b, L), (0, L)] if b > 0 else [(0, 0), (r, 0), (r1, L), (0, L)]
        return self.torno(prof, mat, p0, p1 - p0, segs)

    def cano(self, p0, p1, r, ri, mat, bisel=0.0005, segs=None):
        """Tubo recto hueco (radio exterior r, interior ri)."""
        p0, p1 = Vector(p0), Vector(p1)
        L = (p1 - p0).length
        b = min(bisel, (r - ri) * 0.4, L * 0.4)
        prof = [(ri, b), (ri + b, 0), (r - b, 0), (r, b), (r, L - b), (r - b, L), (ri + b, L), (ri, L - b)]
        return self.torno(prof, mat, p0, p1 - p0, segs, cerrado=True)

    def esfera(self, c, r, mat, segs=None, esc=(1, 1, 1), rot=None):
        s = segs or max(12, segs_de(r) // 2 * 2)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=s, v_segments=max(6, s // 2), radius=1)
        me = bpy.data.meshes.new('t')
        bm.to_mesh(me)
        bm.free()
        M = Matrix.Translation(Vector(c)) @ (rot.to_4x4() if rot is not None else Matrix.Identity(4)) @ \
            Matrix.Diagonal((r * esc[0], r * esc[1], r * esc[2], 1))
        self.malla(me, mat, M)
        bpy.data.meshes.remove(me)
        return self

    def tubo(self, pts, r, mat, segs=None, paso=None, suave=True, cerrado=False, hueco=0.0):
        """Tubo a lo largo de una curva suave por pts. r: número o función r(t), t en 0..1."""
        rf = r if callable(r) else (lambda t: r)
        r0 = rf(0.5)
        paso = paso or max(0.004, r0 * 1.2)
        c = suavizar(pts, paso, cerrado) if suave else np.array([tuple(p) for p in pts], float)
        n = segs or max(6, min(24, segs_de(r0) // 2))
        perf = circulo(1.0, n)
        return self.barrido(perf, c, mat, escala=rf, cerrado=cerrado, hueco=hueco)

    def barrido(self, perfil, pts, mat, escala=None, cerrado=False, tapas=True, arriba=None, giro=0.0, hueco=0.0, perfil_abierto=False):
        """Barre un perfil 2D (cerrado, antihorario) por la polilínea pts (ya remuestreada).
        arriba: vector que fija la orientación del eje Y del perfil; giro(t) opcional en grados."""
        C = np.asarray([tuple(p) for p in pts], float)
        if cerrado and np.linalg.norm(C[0] - C[-1]) < 1e-6:
            C = C[:-1]
        N = len(C)
        T = np.empty_like(C)
        T[1:-1] = C[2:] - C[:-2]
        T[0], T[-1] = (C[1] - C[-1], C[0] - C[-2]) if cerrado else (C[1] - C[0], C[-1] - C[-2])
        T /= np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
        P = np.array(perfil, float)
        k = len(P)
        U = np.empty_like(C)
        if arriba is not None:
            for i in range(N):
                a = np.array(arriba(i / (N - 1)) if callable(arriba) else arriba, float)
                a = a - T[i] * (a @ T[i])
                U[i] = a / max(np.linalg.norm(a), 1e-9)
        else:
            a = np.array((0, 0, 1.0)) if abs(T[0][2]) < 0.9 else np.array((1.0, 0, 0))
            a = a - T[0] * (a @ T[0])
            U[0] = a / np.linalg.norm(a)
            for i in range(1, N):                      # transporte paralelo (sin torsión)
                a = U[i - 1] - T[i] * (U[i - 1] @ T[i])
                U[i] = a / max(np.linalg.norm(a), 1e-9)
            if cerrado:                                # reparte la torsión residual
                a = U[-1] - T[0] * (U[-1] @ T[0])
                a /= np.linalg.norm(a)
                res = math.atan2(np.cross(a, U[0]) @ T[0], a @ U[0])
                for i in range(N):
                    t = res * i / N
                    U[i] = U[i] * math.cos(t) + np.cross(T[i], U[i]) * math.sin(t)
        W = np.cross(U, T)                             # X del perfil
        v = []
        for i in range(N):
            t = i / max(N - 1, 1)
            e = escala(t) if escala else 1.0
            g = math.radians(giro(t) if callable(giro) else giro)
            x, y = P[:, 0] * e, P[:, 1] * e
            x, y = x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g)
            v.append(C[i] + np.outer(x, W[i]) + np.outer(y, U[i]))
        v = np.concatenate(v)
        f = []
        for i in range(N if cerrado else N - 1):
            a, b = i * k, ((i + 1) % N) * k
            for j in range(k - 1 if perfil_abierto else k):
                l = (j + 1) % k
                f.append((a + j, b + j, b + l, a + l))
        f = [c[::-1] for c in f]
        if tapas and not cerrado and not perfil_abierto:
            f.append(tuple(range(k))[::-1][::-1])
            f.append(tuple((N - 1) * k + j for j in range(k))[::-1])
        if hueco and not cerrado:                      # boca: escalón hacia adentro en las puntas
            pass
        self.agregar(v, f, mat)
        return self

    def prisma(self, poli, alto, mat, mtx=None, bisel=0.0008, seg=2, huecos=()):
        """Placa: polígono 2D (con agujeros) extruido 'alto' en Z local, centrado en z=0 y con cantos
        biselados. mtx lo ubica (ver marco y marco_xy)."""
        cu = bpy.data.curves.new('t', 'CURVE')
        cu.dimensions = '2D'
        cu.fill_mode = 'BOTH'
        b = min(bisel, alto * 0.45)
        cu.extrude = alto / 2 - b
        cu.bevel_depth = b
        cu.bevel_resolution = max(0, seg - 1)
        cu.offset = -b
        for q in [poli, *huecos]:
            sp = cu.splines.new('POLY')
            sp.points.add(len(q) - 1)
            sp.points.foreach_set('co', [c for p in q for c in (p[0], p[1], 0, 1)])
            sp.use_cyclic_u = True
        self._curva(cu, mat, mtx)
        return self

    def texto(self, t, alto, mat, mtx, prof=0.0006, centrar=True, deforma=None, bisel=0.0, fuente=None):
        """Texto en relieve sobre el plano XY de mtx. deforma(x, y) -> (x, y, z) para curvarlo."""
        cu = bpy.data.curves.new('t', 'FONT')
        cu.body = t
        cu.size = alto * 1.38
        cu.extrude = prof / 2
        cu.bevel_depth = bisel
        cu.resolution_u = 2
        if fuente:
            cu.font = bpy.data.fonts.load(fuente, check_existing=True)
        if centrar:
            cu.align_x = 'CENTER'
            cu.align_y = 'CENTER'
        self._curva(cu, mat, mtx, deforma)
        return self

    def _curva(self, cu, mat, mtx, deforma=None):
        ob = bpy.data.objects.new('t', cu)
        bpy.context.scene.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        if deforma:
            for q in me.vertices:
                x, y, z = deforma(q.co.x, q.co.y)
                q.co = (x, y, z + q.co.z)
        self.malla(me, mat, mtx)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        (bpy.data.curves).remove(cu)

    def loft(self, secciones, mat, tapas=True, cerrado=True, anillo=False):
        """Une secciones (listas de igual cantidad de puntos 3D). cerrado: cada sección es un lazo;
        anillo: la última sección se une con la primera."""
        S = [np.asarray([tuple(p) for p in s], float) for s in secciones]
        k, N = len(S[0]), len(S)
        f = []
        for i in range(N if anillo else N - 1):
            a, b = i * k, ((i + 1) % N) * k
            for j in range(k if cerrado else k - 1):
                l = (j + 1) % k
                f.append((a + j, a + l, b + l, b + j))
        if tapas and cerrado and not anillo:
            f.append(tuple(range(k))[::-1])
            f.append(tuple((N - 1) * k + j for j in range(k)))
        return self.agregar(np.concatenate(S), f, mat)

    def resorte(self, p0, p1, R, r, vueltas, mat, planas=0.75, n=None, segs=12, conico=None):
        """Resorte helicoidal con espiras de apoyo juntas en las puntas. R puede ser función R(t)."""
        p0, p1 = Vector(p0), Vector(p1)
        L = (p1 - p0).length
        n = n or int(vueltas * 28)
        RF = R if callable(R) else (lambda t: R)
        c = []
        for i in range(n + 1):
            t = i / n
            a = 2 * math.pi * vueltas * t
            q = planas / vueltas
            if t < q:
                h = 2 * r * t * vueltas * 0.95
            elif t > 1 - q:
                h = L - 2 * r * (1 - t) * vueltas * 0.95
            else:
                u = (t - q) / (1 - 2 * q)
                h0, h1 = 2 * r * planas * 0.95, L - 2 * r * planas * 0.95
                h = h0 + (h1 - h0) * u
            c.append((RF(t) * math.cos(a), RF(t) * math.sin(a), h))
        with self.en(marco(p0, p1 - p0)):
            self.barrido(circulo(r, segs), c, mat)
        return self

    def fuelle(self, p0, p1, r0, r1, n, mat, prof=0.18, segs=None, espesor=0.0015):
        """Fuelle de goma con n pliegues redondeados y collarines en las puntas."""
        p0, p1 = Vector(p0), Vector(p1)
        L = (p1 - p0).length
        pr = [(max(r0 * 0.5, 1e-4), 0), (r0, 0), (r0, L * 0.05)]
        for i in range(n * 8 + 1):
            t = i / (n * 8)
            r = r0 + (r1 - r0) * t
            pr.append((r * (1 + prof * 0.5 * (1 - math.cos(2 * math.pi * n * t))), L * (0.07 + 0.86 * t)))
        pr += [(r1, L * 0.95), (r1, L), (max(r1 * 0.5, 1e-4), L)]
        return self.torno(pr, mat, p0, p1 - p0, segs or max(24, segs_de(r0)))

    # ---- operaciones con borradores
    def _objeto(self, nombre='t'):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata(np.concatenate(self.v).tolist(), [], self.f)
        ks = list(dict.fromkeys(self.m))
        for k in ks:
            me.materials.append(material(k))
        ix = {k: i for i, k in enumerate(ks)}
        me.polygons.foreach_set('material_index', [ix[k] for k in self.m])
        if any(self.mv):
            ns = sorted(set(self.mv) | {''})
            at = me.attributes.new('parte', 'INT', 'FACE')
            at.data.foreach_set('value', [ns.index(x) for x in self.mv])
            self._partes = ns
        me.validate()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def _evaluar(self, ob, mat=None):
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        if mat:
            self.malla(me, mat)
        else:
            self.malla(me)
        old = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(old)
        bpy.data.meshes.remove(me)
        return self

    def booleana(self, base, *otros, op='DIFFERENCE', mat=None, bisel=0.0, seg=2, angulo=35):
        """self += base (op) otros. base y otros son borradores Pieza() cerrados. Las paredes de un corte
        toman el material del cortador (o mat). bisel redondea todas las aristas vivas del resultado."""
        a = base._objeto()
        aux = []
        for o in otros:
            b = o._objeto()
            aux.append(b)
            md = a.modifiers.new('b', 'BOOLEAN')
            md.operation = op
            md.object = b
            md.solver = 'EXACT'
            b.hide_viewport = False
        if bisel:
            md = a.modifiers.new('bi', 'BEVEL')
            md.width = bisel
            md.segments = seg
            md.limit_method = 'ANGLE'
            md.angle_limit = math.radians(angulo)
            md.use_clamp_overlap = True
        self._evaluar(a, mat)
        for b in aux:
            old = b.data
            bpy.data.objects.remove(b)
            bpy.data.meshes.remove(old)
        return self

    def fundir(self, base, mat, voxel=0.002, suave=4, caras=None, cortes=None, bisel=0.0, factor=0.5):
        """Pieza de fundición: une todo el borrador 'base' por vóxeles, redondea los encuentros (suave =
        iteraciones), y la reduce a ~'caras' triángulos. cortes: borrador que se resta DESPUÉS del
        redondeo, para que las caras mecanizadas y los agujeros queden filosos."""
        a = base._objeto()
        md = a.modifiers.new('v', 'REMESH')
        md.mode = 'VOXEL'
        md.voxel_size = voxel
        md.use_smooth_shade = True
        if suave:
            md = a.modifiers.new('s', 'SMOOTH')
            md.iterations = suave
            md.factor = factor
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(a.evaluated_get(dg))
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        old = a.data
        bpy.data.objects.remove(a)
        bpy.data.meshes.remove(old)
        me.materials.clear()
        me.materials.append(material(mat))
        a = bpy.data.objects.new('t', me)
        bpy.context.scene.collection.objects.link(a)
        if caras and n > caras:
            md = a.modifiers.new('d', 'DECIMATE')
            md.ratio = caras / n
        b = None
        if cortes is not None and cortes.v:
            b = cortes._objeto()
            md = a.modifiers.new('b', 'BOOLEAN')
            md.object = b
            md.operation = 'DIFFERENCE'
            md.solver = 'EXACT'
        self._evaluar(a)
        if b:
            old = b.data
            bpy.data.objects.remove(b)
            bpy.data.meshes.remove(old)
        return self

    # ---- tornillería
    def tornillo(self, pos, eje, M=8, largo=0.025, tipo='brida', mat='zincado', par=None, llave=None, nombre=None):
        """Bulón o tuerca. pos: asiento bajo la cabeza; eje: hacia AFUERA (por donde sale). M en mm.
        tipo: brida (hexagonal con brida), hex, tuerca, tuerca_brida, tuerca_rueda, allen, phillips, torx,
        prisionero. par en N·m (solo si está en el manual), nombre: qué sujeta. El visor los dibuja
        instanciados y los desenrosca en el desmontaje; no van en la malla."""
        Mx = self._mtx[-1]
        self.torn.append(dict(p=tuple(Mx @ Vector(pos)), e=tuple((Mx.to_3x3() @ Vector(eje)).normalized()),
                              M=M, L=round(largo, 4), t=tipo, mat=mat, par=par, llave=llave, n=nombre,
                              g=self._parte or None))
        return self

    # ---- terminar
    def terminar(self, liso=True):
        """Crea el objeto final de la pieza en la escena, con sus propiedades y su tornillería."""
        ob = self._objeto(self.pid)
        d = PIEZAS[self.pid]
        _acabar_malla(ob, self.angulo)
        me = ob.data
        _registrar(ob, self.pid, d)
        ob['tornillos'] = json.dumps(self.torn)
        if any(self.mv):
            ob['partes'] = json.dumps(self._partes)
        tri = sum(len(p.vertices) - 2 for p in me.polygons)
        lo = [round(min(v.co[i] for v in me.vertices), 3) for i in range(3)]
        hi = [round(max(v.co[i] for v in me.vertices), 3) for i in range(3)]
        print(f'  {self.pid}: {tri} triángulos, {len(self.torn)} tornillos, caja {lo} {hi}')
        fuera = [i for i in range(3) if lo[i] < d['lo'][i] - 0.06 or hi[i] > d['hi'][i] + 0.06]
        if fuera and d['hi'] != [0, 0, 0]:
            print(f'    aviso: se pasa de la caja vieja en {["XYZ"[i] for i in fuera]}: era {d["lo"]} {d["hi"]}')
        return ob


def _registrar(ob, pid, d):
    ob['pid'] = pid
    for k in ('nombre', 'conjunto', 'capa'):
        ob[k] = d[k]
    ob['explode'] = [float(x) for x in d['explode']]


def _acabar_malla(ob, angulo):
    me = ob.data
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(angulo))
    md = ob.modifiers.new('n', 'WEIGHTED_NORMAL')
    md.keep_sharp = True
    md.weight = 50
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear()
    ob.data = me2
    me2.name = ob.name
    bpy.data.meshes.remove(me)
    _uv_cubo(me2)


def _uv_cubo(me):
    """UV por proyección cúbica en metros: las texturas repetidas quedan a escala real."""
    if not me.uv_layers:
        me.uv_layers.new(name='uv')
    nl = len(me.loops)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    vi = np.empty(nl, int)
    me.loops.foreach_get('vertex_index', vi)
    nor = np.empty(len(me.polygons) * 3)
    me.polygons.foreach_get('normal', nor)
    nor = nor.reshape(-1, 3)
    tot = np.empty(len(me.polygons), int)
    me.polygons.foreach_get('loop_total', tot)
    ax = np.repeat(np.argmax(np.abs(nor), 1), tot)
    p = co[vi]
    uv = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]]))
    me.uv_layers[0].data.foreach_set('uv', uv.ravel())


def espejar(ob, pid):
    """Pieza simétrica (izquierda ↔ derecha) que comparte la malla: no agrega peso al archivo."""
    o = bpy.data.objects.new(pid, ob.data)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = Matrix.Diagonal((1, -1, 1, 1)) @ ob.matrix_world
    _registrar(o, pid, PIEZAS[pid])
    t = json.loads(ob['tornillos'])
    for q in t:
        q['p'][1] *= -1
        q['e'][1] *= -1
    o['tornillos'] = json.dumps(t)
    if 'partes' in ob:
        o['partes'] = ob['partes']
    print(f'  {pid}: espejo de {ob["pid"]}')
    return o


def copiar(ob, pid, mtx):
    """Copia que comparte la malla con otra ubicación (por ejemplo, las cuatro ruedas)."""
    o = bpy.data.objects.new(pid, ob.data)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = mtx @ ob.matrix_world
    _registrar(o, pid, PIEZAS[pid])
    t = json.loads(ob['tornillos'])
    for q in t:
        q['p'] = list(mtx @ Vector(q['p']))
        q['e'] = list(mtx.to_3x3() @ Vector(q['e']))
    o['tornillos'] = json.dumps(t)
    if 'partes' in ob:
        o['partes'] = ob['partes']
    print(f'  {pid}: copia de {ob["pid"]}')
    return o


# ------------------------------------------------------------------ biblioteca de tornillos (unidad: M = 1)
def _hexagono(p, af, h, z0, mat, brida=0.0, chaflan=True):
    """Cabeza hexagonal de entrecaras af con chaflán arriba y, si se pide, brida."""
    R = af / math.sqrt(3)
    n = 48
    v, f = [], []

    def rh(a):
        k = (a % (math.pi / 3)) - math.pi / 6
        return af / 2 / math.cos(k)
    niveles = [(z0, 1.0, None), (z0 + h * 0.86, 1.0, None), (z0 + h, None, af / 2 * 0.95)]
    anillos = []
    for z, k, rc in niveles:
        a = []
        for i in range(n):
            t = 2 * math.pi * i / n
            r = rh(t) if rc is None else min(rh(t), rc)
            zz = z
            if rc is None and k == 1.0 and z > z0:          # chaflán: las esquinas bajan
                zz = z0 + h - (rh(t) - af / 2 * 0.95) * 0.62
            a.append(len(v))
            v.append((r * math.cos(t), r * math.sin(t), zz))
        anillos.append(a)
    for a, b in zip(anillos[:-1], anillos[1:]):
        for i in range(n):
            j = (i + 1) % n
            f.append((a[i], a[j], b[j], b[i]))
    f.append(tuple(anillos[-1]))
    p.agregar(v, f, mat)
    if brida:
        p.torno([(af * 0.45, 0), (brida - 0.03, 0), (brida, 0.05), (brida - 0.02, 0.12), (R * 0.96, z0 + 0.08), (af * 0.4, z0 + 0.1)], mat, segs=32)


def biblioteca_tornillos():
    """Un objeto por tipo, para M = 1 mm de rosca (se escala por M/1000 en el visor)."""
    out = {}

    def nueva(k):
        p = Pieza()
        out[k] = p
        return p
    _hexagono(nueva('brida'), 1.62, 0.80, 0.16, 'zincado', brida=1.15)
    p = nueva('hex')
    _hexagono(p, 1.65, 0.66, 0.0, 'zincado')
    p = nueva('tuerca')
    _hexagono(p, 1.65, 0.85, 0.0, 'zincado')
    p.cil((0, 0, 0.8), (0, 0, 1.15), 0.49, 'zincado', bisel=0.08, segs=16)
    p = nueva('tuerca_brida')
    _hexagono(p, 1.62, 0.95, 0.16, 'zincado', brida=1.15)
    p.cil((0, 0, 1.0), (0, 0, 1.45), 0.49, 'zincado', bisel=0.08, segs=16)
    p = nueva('tuerca_rueda')                                  # tuerca ciega de asiento cónico (4 × 100, M12)
    p.torno([(0.55, -0.45), (0.86, 0.0), (0.86, 0.1)], 'zincado', segs=32)
    _hexagono(p, 1.6, 1.25, 0.08, 'zincado')
    p.torno([(0.70, 1.3), (0.62, 1.55), (0.42, 1.76), (0.2, 1.86), (0, 1.88)], 'zincado', segs=32)
    p = nueva('allen')
    a = Pieza().cil((0, 0, 0), (0, 0, 1.0), 0.78, 'zincado', bisel=0.09, segs=28)
    b = Pieza().prisma(circulo(0.48, 6), 1.2, 'zincado', marco((0, 0, 1.05)), bisel=0)
    p.booleana(a, b)
    for nom, puntas in (('phillips', 4), ('torx', 6)):
        p = nueva(nom)
        a = Pieza().torno([(0, 0), (0.86, 0), (0.90, 0.06), (0.86, 0.22), (0.62, 0.45), (0.30, 0.55), (0, 0.57)], 'zincado', segs=28)
        poli = []
        for i in range(puntas * 2):
            r = (0.42, 0.13)[i % 2] if puntas == 4 else (0.44, 0.31)[i % 2]
            for da in ((-0.16, 0.16) if puntas == 4 and i % 2 == 0 else (0,)):
                t = math.pi * i / puntas + da
                poli.append((r * math.cos(t), r * math.sin(t)))
        b = Pieza().prisma(poli, 0.7, 'zincado', marco((0, 0, 0.60)), bisel=0)
        p.booleana(a, b)
    p = nueva('prisionero')
    p.cil((0, 0, 0), (0, 0, 0.9), 0.5, 'zincado', bisel=0.1, segs=16)
    p = nueva('vastago')                                       # caña roscada de largo 1 (hacia -Z), se escala en L
    n = 14
    pr = [(0, -1.0), (0.38, -1.0), (0.46, -0.985)]
    for i in range(n):
        z = -0.98 + 0.72 * i / n
        pr += [(0.42, z), (0.50, z + 0.72 / n / 2)]
    pr += [(0.48, -0.25), (0.48, 0.0), (0, 0.0)]
    p.torno(pr, 'zincado', segs=14)
    return out


_BIB = {}


def tornillos_visibles():
    """Pone en la escena los tornillos de todas las piezas (solo para los renders)."""
    if not _BIB:
        for k, p in biblioteca_tornillos().items():
            ob = p._objeto('torn_' + k)
            _acabar_malla(ob, 35)
            _BIB[k] = ob.data
            bpy.data.objects.remove(ob)
    n = 0
    for ob in [o for o in bpy.data.objects if 'tornillos' in o]:
        for t in json.loads(ob['tornillos']):
            e = t['M'] / 1000
            M = marco(t['p'], t['e'])
            for k, S in ((t['t'], Matrix.Scale(e, 4)), ('vastago', Matrix.Diagonal((e, e, t['L'], 1)))):
                if k == 'vastago' and t['t'].startswith('tuerca'):
                    continue
                me = _BIB[k]
                q = bpy.data.objects.new('torn', me)
                bpy.context.scene.collection.objects.link(q)
                q.matrix_world = M @ S
                q.material_slots[0].link = 'OBJECT'
                q.material_slots[0].material = material(t.get('mat') or 'zincado')
                q['es_tornillo'] = ob['pid']
                n += 1
    return n
