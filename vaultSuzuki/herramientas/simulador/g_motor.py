"""Motor M15A por fuera (bloque, culata, tapas, admisión, escape), accesorios y refrigeración.

Fuentes: manual de taller 1A, 1D, 1E, 1F, 1G, 1I, 1J, 1K y 7B (despieces y vistas de ubicación). La cara del bloque
del lado de la cadena, la cintura de la tapa de distribución y el lugar de la bomba de agua salen de la figura del
montaje de la cadena, a escala por la altura cigüeñal-plano de junta. Las medidas que el manual no da son aproximadas.

Las piezas de fundición y de plástico inyectado se modelan como volúmenes (clase Masa: campo de distancias con
uniones redondeadas) y después se les mecanizan las caras y los agujeros con booleanas exactas.

SOLO=pid1,pid2 en el entorno arma solo esas piezas."""
import json
import math
import os
import bpy
import numpy as np
import openvdb
from mathutils import Matrix, Vector
from comun import (Pieza, V, CIG_X, CIG_Z, CIL_Y, marco, marco_xy, circulo, redondear, rect, suavizar, remuestrear,
                   material, segs_de)

PI = math.pi
# ------------------------------------------------------------------ cotas del motor (las comparte g_tren)
XC, ZC = CIG_X, CIG_Z
YA, YB = -0.391, 0.005              # caras delantera (cadena) y trasera (volante) del bloque
Z_JUNTA = 0.6065                    # plano de junta del bloque
Z_CUL = 0.6077                      # cara inferior de la culata
Z_LEVAS = 0.735                     # eje de los árboles de levas
Z_RIEL = 0.7425                     # apoyo de la tapa de válvulas
XA, XE = 1.327, 1.423               # levas de admisión (atrás) y de escape (adelante)
DXV, ZV = 0.019, 0.614              # centro de la cabeza de cada válvula respecto del cilindro
DYV = 0.0175                        # semidistancia entre válvulas gemelas
Y_BANC = [-0.380 + 0.09 * k for k in range(5)]
Z_CARTER = 0.340                    # apoyo del cárter
B_AGUA = (1.274, 0.535)             # eje de la bomba de agua (x, z)
GEN = (1.1625, 0.4635)                # eje del generador
COMP = (1.555, 0.338)               # eje del compresor
LOCO = (1.500, 0.452)               # polea loca tensora del compresor
ARR = (1.222, 0.447)                # eje del motor de arranque
X_ADM, Z_ADM = 1.262, 0.668         # cara y centro de los conductos de admisión
X_ESC, Z_ESC = 1.482, 0.652         # cara y centro de los conductos de escape
# contorno (x, z) de la tapa de distribución, con la cintura que deja lugar a la bomba de agua
TD = [(1.254, 0.7425), (1.254, 0.700), (1.283, 0.655), (1.300, 0.612), (1.338, 0.580), (1.344, 0.528), (1.334, 0.492), (1.290, 0.455), (1.262, 0.420),
      (1.262, 0.341), (1.490, 0.341), (1.490, 0.400), (1.470, 0.470), (1.468, 0.540), (1.476, 0.610), (1.495, 0.660), (1.498, 0.7425)]
TD_PERNOS = [(1.256, 0.722), (1.279, 0.669), (1.295, 0.623), (1.340, 0.598), (1.352, 0.541), (1.2915, 0.4600), (1.262, 0.424), (1.257, 0.372),
             (1.492, 0.362), (1.489, 0.412), (1.467, 0.482), (1.466, 0.545), (1.474, 0.618), (1.494, 0.674), (1.499, 0.722)]


def pol(r, a):
    a = math.radians(a)
    return r * math.cos(a), r * math.sin(a)


# ------------------------------------------------------------------ volúmenes con uniones redondeadas
def _dist_poli(px, py, poli):
    """Distancia con signo de los puntos a un polígono cerrado."""
    P = np.array(poli, np.float32)
    d = np.full(np.broadcast(px, py).shape, 1e9, np.float32)
    s = np.ones(d.shape, np.float32)
    n = len(P)
    for i in range(n):
        a, b = P[i], P[i - 1]
        ex, ey = b[0] - a[0], b[1] - a[1]
        L = ex * ex + ey * ey
        if L < 1e-14:
            continue
        wx, wy = px - a[0], py - a[1]
        t = np.clip((wx * ex + wy * ey) / L, 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1, c2, c3 = py >= a[1], py < b[1], ex * wy > ey * wx
        s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return s * np.sqrt(d)


def _extruir(d2, dz, r):
    """Extrusión de una distancia 2D con medio alto dz (distancia al plano medio) y cantos de radio r."""
    a, b = d2 + r, dz + r
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r


class Masa:
    """Cuerpo macizo en una grilla de distancias. op '+' une y '-' vacía; k es el radio del encuentro."""

    def __init__(self, lo, hi, paso=0.002):
        self.h = paso
        self.lo = np.array(lo, float) - paso * 2
        n = [int(math.ceil((hi[i] + paso * 2 - self.lo[i]) / paso)) + 1 for i in range(3)]
        self.d = np.full(n, 1.0, np.float32)
        self.ax = [(self.lo[i] + paso * np.arange(n[i])).astype(np.float32) for i in range(3)]

    def op(self, f, lo, hi, op='+', k=0.004):
        m = k + 4 * self.h
        s = []
        for i in range(3):
            a = int(np.searchsorted(self.ax[i], lo[i] - m))
            b = int(np.searchsorted(self.ax[i], hi[i] + m))
            if b <= a:
                return self
            s.append(slice(a, b))
        X, Y, Z = (self.ax[0][s[0]][:, None, None], self.ax[1][s[1]][None, :, None], self.ax[2][s[2]][None, None, :])
        e = f(X, Y, Z).astype(np.float32)
        d = self.d[tuple(s)]
        if op == '+':
            r = np.minimum(d, e)
            if k:
                r = r - np.maximum(k - np.abs(d - e), 0) ** 2 / (4 * k)
        else:
            e = -e
            r = np.maximum(d, e)
            if k:
                r = r + np.maximum(k - np.abs(d - e), 0) ** 2 / (4 * k)
        self.d[tuple(s)] = r
        return self

    def caja(self, c, dim, r=0.003, op='+', k=0.004, rot=None):
        c = np.array(tuple(c), np.float32)
        q = np.array(dim, np.float32) / 2
        r = min(r, float(q.min()) * 0.98)
        if rot is None:
            def f(X, Y, Z):
                a, b, e = np.abs(X - c[0]) - q[0] + r, np.abs(Y - c[1]) - q[1] + r, np.abs(Z - c[2]) - q[2] + r
                return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2 + np.maximum(e, 0) ** 2) + np.minimum(np.maximum(np.maximum(a, b), e), 0) - r
            return self.op(f, c - q, c + q, op, k)
        R = np.array(rot, np.float32)[:3, :3]
        ext = np.abs(R) @ q

        def f(X, Y, Z):
            x, y, z = X - c[0], Y - c[1], Z - c[2]
            a, b, e = (np.abs(x * R[0, i] + y * R[1, i] + z * R[2, i]) - q[i] + r for i in range(3))
            return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2 + np.maximum(e, 0) ** 2) + np.minimum(np.maximum(np.maximum(a, b), e), 0) - r
        return self.op(f, c - ext, c + ext, op, k)

    def cil(self, p0, p1, r, r1=None, red=0.0015, op='+', k=0.004):
        p0, p1 = np.array(tuple(p0), np.float32), np.array(tuple(p1), np.float32)
        r1 = r if r1 is None else r1
        L = float(np.linalg.norm(p1 - p0))
        u = (p1 - p0) / L
        co = L / math.hypot(L, r1 - r)
        red = min(red, L * 0.49, max(r, r1) * 0.9)
        m = max(r, r1) * np.sqrt(np.maximum(1 - u ** 2, 0))

        def f(X, Y, Z):
            x, y, z = X - p0[0], Y - p0[1], Z - p0[2]
            t = x * u[0] + y * u[1] + z * u[2]
            rho = np.sqrt(np.maximum((x - t * u[0]) ** 2 + (y - t * u[1]) ** 2 + (z - t * u[2]) ** 2, 0))
            return _extruir((rho - r - (r1 - r) * np.clip(t / L, 0, 1)) * co, np.abs(t - L / 2) - L / 2, red)
        return self.op(f, np.minimum(p0, p1) - m, np.maximum(p0, p1) + m, op, k)

    def prisma(self, poli, a, b, eje='z', red=0.002, op='+', k=0.004):
        """Polígono extruido de a hasta b. eje z: (x, y); eje y: (x, z); eje x: (y, z)."""
        P = np.array(poli, float)
        i = {'z': (0, 1, 2), 'y': (0, 2, 1), 'x': (1, 2, 0)}[eje]
        lo, hi = np.zeros(3), np.zeros(3)
        lo[i[0]], lo[i[1]], lo[i[2]] = *P.min(0), a
        hi[i[0]], hi[i[1]], hi[i[2]] = *P.max(0), b

        def f(X, Y, Z):
            G = (X, Y, Z)
            return _extruir(_dist_poli(G[i[0]], G[i[1]], poli), np.abs(G[i[2]] - (a + b) / 2) - (b - a) / 2, red)
        return self.op(f, lo, hi, op, k)

    def placa(self, poli, alto, mtx, red=0.002, op='+', k=0.004):
        """Polígono extruido 'alto' centrado en el plano XY local de mtx (cualquier inclinación)."""
        P = np.array(poli, float)
        M = np.array(mtx)
        e = [M[:3, :3] @ np.array((x, y, z)) + M[:3, 3] for x, y in P for z in (-alto / 2, alto / 2)]
        R, c = M[:3, :3].astype(np.float32), M[:3, 3].astype(np.float32)

        def f(X, Y, Z):
            x, y, z = X - c[0], Y - c[1], Z - c[2]
            u, v, w = (x * R[0, i] + y * R[1, i] + z * R[2, i] for i in range(3))
            return _extruir(_dist_poli(u, v, poli), np.abs(w) - alto / 2, red)
        return self.op(f, np.min(e, 0), np.max(e, 0), op, k)

    def torno(self, prof, base, eje, op='+', k=0.004, red=0.0):
        """Revolución de un perfil cerrado [(radio, altura)]."""
        base, u = np.array(tuple(base), np.float32), np.array(tuple(Vector(eje).normalized()), np.float32)
        P = np.array(prof, float)
        rm, h0, h1 = P[:, 0].max(), P[:, 1].min(), P[:, 1].max()
        m = rm * np.sqrt(np.maximum(1 - u ** 2, 0))
        a, b = base + u * h0, base + u * h1

        def f(X, Y, Z):
            x, y, z = X - base[0], Y - base[1], Z - base[2]
            t = x * u[0] + y * u[1] + z * u[2]
            rho = np.sqrt(np.maximum((x - t * u[0]) ** 2 + (y - t * u[1]) ** 2 + (z - t * u[2]) ** 2, 0))
            return _dist_poli(rho, t, prof) - red
        return self.op(f, np.minimum(a, b) - m, np.maximum(a, b) + m, op, k)

    def tubo(self, pts, r, ancho=0.0, dir_ancho=(0, 1, 0), op='+', k=0.004, paso=0.008, suave=True):
        """Tubo macizo por una curva. r y ancho: números o funciones de t (0..1); ancho estira la sección
        esa cantidad hacia cada lado según dir_ancho (conductos ovalados)."""
        c = (suavizar(pts, paso) if suave else np.array([tuple(p) for p in pts], float)).astype(np.float32)
        N = len(c)
        rf = r if callable(r) else (lambda t: r)
        wf = ancho if callable(ancho) else (lambda t: ancho)
        R = [rf(i / (N - 1)) for i in range(N)]
        W = [wf(i / (N - 1)) for i in range(N)]
        n = np.array(dir_ancho, np.float32)
        n /= np.linalg.norm(n)
        for i in range(N - 1):
            a, b = c[i], c[i + 1]
            e = b - a
            L = float(e @ e)
            if L < 1e-12:
                continue
            m = max(R[i], R[i + 1]) + max(W[i], W[i + 1]) * np.abs(n)

            def f(X, Y, Z, a=a, e=e, L=L, r0=R[i], r1=R[i + 1], w0=W[i], w1=W[i + 1]):
                x, y, z = X - a[0], Y - a[1], Z - a[2]
                t = np.clip((x * e[0] + y * e[1] + z * e[2]) / L, 0, 1)
                x, y, z = x - t * e[0], y - t * e[1], z - t * e[2]
                w = w0 + (w1 - w0) * t
                if w0 or w1:
                    q = x * n[0] + y * n[1] + z * n[2]
                    q = np.clip(q, -w, w)
                    x, y, z = x - q * n[0], y - q * n[1], z - q * n[2]
                return np.sqrt(x * x + y * y + z * z) - (r0 + (r1 - r0) * t)
            self.op(f, np.minimum(a, b) - m, np.maximum(a, b) + m, op, k if i in (0, N - 2) else min(k, 0.0005 if op == '-' else k))
        return self

    def elipsoide(self, c, radios, op='+', k=0.004):
        c, q = np.array(tuple(c), np.float32), np.array(radios, np.float32)

        def f(X, Y, Z):
            x, y, z = (X - c[0]) / q[0], (Y - c[1]) / q[1], (Z - c[2]) / q[2]
            a = np.sqrt(x * x + y * y + z * z)
            g = np.sqrt((x / q[0]) ** 2 + (y / q[1]) ** 2 + (z / q[2]) ** 2)
            return a * (a - 1) / np.maximum(g, 1e-6)
        return self.op(f, c - q, c + q, op, k)

    def vaciar(self, t):
        """Deja solo una cáscara de espesor t (hacia adentro)."""
        self.d = np.maximum(self.d, -(self.d + t))
        return self

    def copia(self):
        o = object.__new__(Masa)
        o.h, o.lo, o.ax, o.d = self.h, self.lo, self.ax, self.d.copy()
        return o

    def combinar(self, o, op='+', k=0.004, off=0.0):
        """Une ('+'), resta ('-') o interseca ('*') otra Masa de la misma grilla, engordada 'off'."""
        e = o.d - off
        if op == '+':
            self.d = np.minimum(self.d, e) - (np.maximum(k - np.abs(self.d - e), 0) ** 2 / (4 * k) if k else 0)
        else:
            e = -e if op == '-' else e
            self.d = np.maximum(self.d, e) + (np.maximum(k - np.abs(self.d - e), 0) ** 2 / (4 * k) if k else 0)
        return self

    def objeto(self, mat, caras):
        """Superficie del volumen reducida a ~caras triángulos (objeto de Blender)."""
        d = self.d
        for i in range(3):                                   # el borde de la grilla siempre queda afuera
            for j in (0, -1):
                s = [slice(None)] * 3
                s[i] = j
                d[tuple(s)] = np.maximum(d[tuple(s)], self.h * 0.5)
        g = openvdb.FloatGrid(self.h * 4)
        g.copyFromArray(np.clip(d, -self.h * 4, self.h * 4))
        v, q = g.convertToQuads(isovalue=0.0)
        v = np.asarray(v, float) * self.h + self.lo
        me = bpy.data.meshes.new('m')
        me.from_pydata(v, [], np.asarray(q))
        me.materials.append(material(mat))
        ob = bpy.data.objects.new('m', me)
        bpy.context.scene.collection.objects.link(ob)
        n = len(q) * 2
        if caras and n > caras:
            md = ob.modifiers.new('d', 'DECIMATE')
            md.ratio = caras / n
        return ob


def _lotes(c):
    """Separa un borrador en tandas de cuerpos que no se tocan (la booleana exacta no admite que un cortador
    se cruce consigo mismo)."""
    ini, base = [], 0
    for a in c.v:
        ini.append(base)
        base += len(a)
    caras = [[] for _ in c.v]
    for f, m in zip(c.f, c.m):
        i = int(np.searchsorted(ini, f[0], 'right')) - 1
        caras[i].append(([q - ini[i] for q in f], m))
    tandas = []
    for a, fs in zip(c.v, caras):
        lo, hi = a.min(0) - 1e-4, a.max(0) + 1e-4
        for t in tandas:
            if not any((lo < h).all() and (hi > l).all() for l, h in t[1]):
                break
        else:
            t = (Pieza(), [])
            tandas.append(t)
        t[0].agregar(a, [f for f, _ in fs], [m for _, m in fs])
        t[1].append((lo, hi))
    return [t[0] for t in tandas]


def colar(p, masa, mat, caras, *cortes):
    """p += volumen fundido, con las booleanas 'cortes' (borradores Pieza que se restan de a uno): las
    paredes mecanizadas toman el material del cortador."""
    a = masa.objeto(mat, int(caras * 1.1))
    aux = []
    for c in [q for c in cortes for q in _lotes(c)]:
        b = c._objeto()
        aux.append(b)
        md = a.modifiers.new('b', 'BOOLEAN')
        md.object, md.operation, md.solver, md.material_mode = b, 'DIFFERENCE', 'EXACT', 'TRANSFER'
    dg = bpy.context.evaluated_depsgraph_get()
    n = sum(len(q.vertices) - 2 for q in a.evaluated_get(dg).data.polygons)
    if n > caras * 1.02:                                     # los cortes agregan astillas: se reduce otra vez
        md = a.modifiers.new('d2', 'DECIMATE')
        md.ratio = caras / n
        md.use_collapse_triangulate = True
    n0 = len(p.f)
    p._evaluar(a)
    if sum(len(c) - 2 for c in p.f[n0:]) < caras * 0.8:
        print('    AVISO: la booleana perdió parte de la colada', p.pid, caras)
    if os.environ.get('CUENTA'):
        print('    colada:', caras, '->', sum(len(c) - 2 for c in p.f[n0:]))
    for b in aux:
        old = b.data
        bpy.data.objects.remove(b)
        bpy.data.meshes.remove(old)
    return p


def agujero(c, p, eje, r, prof, mat='aluminio', segs=None):
    """Agrega al borrador c un cilindro cortador que entra 'prof' desde p en sentido contrario a eje."""
    p, e = V(p), V(eje).normalized()
    c.cil(p + e * 0.003, p - e * prof, r, mat, bisel=0, segs=segs or max(12, segs_de(r) // 2 * 2))
    return c


# ------------------------------------------------------------------ bloque de cilindros
def bloque(p):
    """Bloque de aluminio con camisas de hierro, cámara de agua abierta arriba, cinco apoyos de bancada con sus
    sombreretes, brida de la caja, alojamiento de la bomba de agua, cárter y filtro de aceite."""
    m = Masa((1.165, -0.394, 0.318), (1.545, 0.040, 0.612), 0.0019)
    CR = [(XC - 0.056, 0.52), (XC + 0.056, 0.52), (XC + 0.0845, 0.462), (XC + 0.0890, 0.336), (XC - 0.0890, 0.336), (XC - 0.0845, 0.462)]
    m.prisma(CR, YA, YB, 'y', red=0.006)
    for y in CIL_Y:
        m.cil((XC, y, 0.45), (XC, y, 0.622), 0.0565, k=0.010)
    m.caja((XC, -0.193, 0.598), (0.124, 0.396, 0.030), 0.004, k=0.003)
    for s in (1, -1):
        for y in Y_BANC:
            m.cil((XC + s * 0.047, y, 0.44), (XC + s * 0.047, y, 0.622), 0.0125, k=0.008)
            # nervios verticales de los apoyos, por afuera
            m.caja((XC + s * 0.0855, y, 0.402), (0.012, 0.0075, 0.125), 0.002, k=0.005)
            m.cil((XC + s * 0.062, y, 0.470), (XC + s * 0.086, y, 0.440), 0.0065, k=0.008)
        m.caja((XC + s * 0.0855, -0.193, 0.418), (0.010, 0.392, 0.0065), 0.002, k=0.005)
        m.caja((XC + s * 0.0610, -0.193, 0.520), (0.010, 0.392, 0.0060), 0.002, k=0.005)
        for i in range(4):                                       # nervios en X entre apoyos
            y0 = Y_BANC[i]
            a, b = V(XC + s * 0.088, y0 + 0.010, 0.350), V(XC + s * 0.086, y0 + 0.080, 0.412)
            m.cil(a, b, 0.0032, k=0.005)
    # apoyo del cárter con las orejas de los pernos
    m.caja((XC, -0.193, 0.348), (0.202, 0.396, 0.020), 0.003, k=0.005)
    # pared de la cadena: marco con la forma de la tapa de distribución
    B = [q for q in TD if q[1] < 0.60]
    B = [(1.318, 0.622)] + B + [(1.476, 0.622)]
    m.prisma(B, YA - 0.004, -0.374, 'y', red=0.001, k=0.005)
    for x, z in TD_PERNOS:
        if z < 0.60:
            m.cil((x, YA - 0.004, z), (x, -0.366, z), 0.0082, k=0.006)
    # alojamiento de la bomba de agua: voluta y orejas
    bx, bz = B_AGUA
    m.cil((bx, YA - 0.004, bz), (bx, -0.350, bz), 0.0575, red=0.004, k=0.010)
    m.prisma(redondear([(1.206, 0.590), (1.206, 0.545), (1.262, 0.545), (1.330, 0.600), (1.262, 0.600)], 0.008), YA - 0.004, -0.372, 'y', k=0.008)
    PB = [(bx + 0.0585 * math.cos(math.radians(a)), bz + 0.0585 * math.sin(math.radians(a))) for a in (18, 75, 140, 200, 262, 318)]
    for x, z in PB:
        m.cil((x, YA - 0.004, z), (x, -0.366, z), 0.0080, k=0.006)
    m.cil((bx - 0.008, -0.355, bz + 0.010), (bx - 0.008, -0.338, bz + 0.010), 0.0285, red=0.002, k=0.006)      # paso al termostato
    m.cil((bx + 0.004, -0.356, bz), (XC - 0.02, -0.330, bz + 0.004), 0.034, k=0.012)
    # brida de la caja: pared trasera, cono y aro
    f = Masa((1.165, -0.394, 0.318), (1.545, 0.040, 0.612), 0.0019)
    f.torno([(0.060, -0.045), (0.100, -0.045), (0.162, 0.014), (0.1660, 0.018), (0.1660, 0.040), (0.1485, 0.040), (0.1485, 0.022), (0.092, -0.028), (0.060, -0.028)],
            (XC, 0, ZC), (0, 1, 0))
    for a in range(0, 181, 20):
        x, z = pol(0.1610, a)
        f.cil((XC + x, 0.004, ZC + z), (XC + x, 0.040, ZC + z), 0.0105 if a % 40 == 0 else 0.0035, k=0.004)
        x1, z1 = pol(0.086, a)
        f.cil((XC + x1, -0.050, ZC + z1), (XC + x, 0.016, ZC + z), 0.0042, k=0.004)
    f.d = np.maximum(f.d, 0.338 - f.ax[2][None, None, :])
    m.combinar(f, k=0.006)
    m.cil((ARR[0], 0.0062, ARR[1]), (ARR[0], 0.040, ARR[1]), 0.0400, red=0.001, k=0.004)                       # asiento del motor de arranque
    for dx, dz in ARR_OREJAS:
        m.cil((ARR[0] + dx, 0.0062, ARR[1] + dz), (ARR[0] + dx, 0.040, ARR[1] + dz), 0.0120, red=0.001, k=0.005)
    m.cil((ARR[0], -0.030, ARR[1]), (ARR[0], 0.0064, ARR[1]), 0.0430, red=0.001, op='-', k=0.002)
    for dx, dz in ARR_OREJAS:
        m.cil((ARR[0] + dx, -0.030, ARR[1] + dz), (ARR[0] + dx, 0.0064, ARR[1] + dz), 0.0140, red=0.001, op='-', k=0.002)
    m.cil((ARR[0], -0.030, ARR[1]), (ARR[0], 0.060, ARR[1]), 0.0325, red=0.001, op='-', k=0.001)
    m.prisma([(XC - 0.095, 0.337), (XC + 0.095, 0.337), (XC + 0.090, 0.46), (XC + 0.060, 0.52), (XC - 0.060, 0.52), (XC - 0.090, 0.46)], -0.012, YB, 'y', k=0.003)
    # bridas y apoyos exteriores: filtro de aceite, detonación, presión, compresor, arranque
    m.cil((XC + 0.070, -0.262, 0.440), (1.478, -0.262, 0.440), 0.0370, red=0.002, k=0.008)
    for a in (55, 175, 295):
        y, z = pol(0.034, a)
        m.cil((1.450, -0.262 + y, 0.440 + z), (1.478, -0.262 + y, 0.440 + z), 0.0095, k=0.005)
    m.cil((XC - 0.050, -0.155, 0.492), (1.2935, -0.155, 0.492), 0.0150, k=0.006)
    m.cil((XC + 0.050, -0.055, 0.492), (1.4570, -0.055, 0.492), 0.0130, k=0.006)
    m.cil((XC - 0.070, -0.357, 0.400), (1.2800, -0.357, 0.400), 0.0145, k=0.005)
    for y, z in ((-0.320, 0.386), (-0.380, 0.386), (-0.315, 0.552), (-0.200, 0.545), (-0.200, 0.372), (-0.110, 0.470), (-0.030, 0.545)):
        m.cil((XC + 0.045, y, z), (1.470, y, z), 0.0095, 0.0085, k=0.006)
    for y, z in ((-0.300, 0.440), (-0.336, 0.440), (-0.100, 0.440), (-0.030, 0.480)):
        m.cil((XC - 0.050, y, z), (1.284, y, z), 0.0090, 0.0080, k=0.006)
    for y in (-0.245, -0.155):
        for s in (1, -1):
            m.cil((XC + s * 0.040, y, 0.540), (XC + s * 0.0590, y, 0.540), 0.0185, red=0.001, k=0.004)
    m.caja((XC + 0.0600, -0.085, 0.560), (0.018, 0.070, 0.026), 0.002, k=0.004)                               # tarja del número de motor
    # ---- vaciados de fundición
    for i, y in enumerate(CIL_Y):                                # cárter superior entre apoyos
        m.cil((XC, y - 0.0345, ZC), (XC, y + 0.0345, ZC), 0.0790, red=0.006, op='-', k=0.004)
        m.caja((XC, y, 0.350), (0.1580, 0.069, 0.110), 0.006, op='-', k=0.004)
        m.cil((XC, y, 0.42), (XC, y, 0.50), 0.0415, op='-', k=0.003)
    j = Masa((1.165, -0.394, 0.318), (1.545, 0.040, 0.612), 0.0019)                                           # cámara de agua, abierta arriba
    for y in CIL_Y:
        j.cil((XC, y, 0.512), (XC, y, 0.640), 0.0530, red=0.003, k=0.004)
    for y in CIL_Y:
        j.cil((XC, y, 0.45), (XC, y, 0.650), 0.0458, op='-', k=0.002)
    for i in range(3):                                           # cilindros unidos (siameses)
        j.caja((XC, (CIL_Y[i] + CIL_Y[i + 1]) / 2, 0.55), (0.030, 0.030, 0.22), 0.002, op='-', k=0.002)
    for s in (1, -1):
        for y in Y_BANC:
            j.cil((XC + s * 0.047, y, 0.45), (XC + s * 0.047, y, 0.65), 0.0100, op='-', k=0.003)
    m.combinar(j, '-', k=0.002)
    m.prisma(redondear([(1.330, 0.590), (1.362, 0.570), (1.362, 0.500), (1.350, 0.470), (1.300, 0.440), (1.282, 0.415), (1.282, 0.366), (1.306, 0.352), (1.306, 0.420), (1.330, 0.448),
                        (1.420, 0.448), (1.444, 0.420), (1.444, 0.352), (1.468, 0.360), (1.468, 0.405), (1.450, 0.470), (1.450, 0.590)], 0.008), YA - 0.01, YA + 0.0045, 'y', red=0.001, op='-', k=0.002)
    for x, z, r in ((1.306, 0.462, 0.012), (1.336, 0.462, 0.008)):   # apoyo del tensor, en relieve
        m.cil((x, YA - 0.004, z), (x, -0.380, z), r, k=0.003)
    m.cil((bx, YA - 0.01, bz), (bx, -0.3640, bz), 0.0490, red=0.003, op='-', k=0.003)
    m.tubo([(bx, -0.366, bz), (bx + 0.03, -0.366, bz + 0.012), (XC - 0.045, -0.345, 0.548)], 0.012, op='-', k=0.003)
    # ---- mecanizado
    c1, c2, c3, c4 = Pieza(), Pieza(), Pieza(), Pieza()
    c1.caja((XC, -0.19, Z_JUNTA + 0.02), (0.6, 0.7, 0.04), 'aluminio', 0)
    c2.caja((XC, YA - 0.02, 0.46), (0.6, 0.04, 0.5), 'aluminio', 0)
    c3.caja((XC, 0.036 + 0.02, 0.46), (0.6, 0.04, 0.5), 'aluminio', 0)
    c4.caja((XC, -0.18, Z_CARTER - 0.02), (0.6, 0.7, 0.04), 'aluminio', 0)
    b1, b2, b3, h = Pieza(), Pieza(), Pieza(), Pieza()
    for y in CIL_Y:
        b1.cil((XC, y, 0.44), (XC, y, 0.64), 0.0415, 'aluminio', bisel=0, segs=72)
    b2.caja((XC, -0.193, 0.36), (0.112, 0.374, 0.080), 'aluminio', 0)                                          # asiento de los sombreretes
    b3.cil((XC, -0.42, ZC), (XC, 0.05, ZC), 0.0290, 'aluminio', bisel=0, segs=56)
    ret = Pieza()
    for s in (1, -1):
        for y in Y_BANC:
            agujero(h, (XC + s * 0.047, y, Z_JUNTA), (0, 0, 1), 0.0052, 0.075, 'aluminio', 14)
    for x, z in TD_PERNOS:
        if z < 0.60:
            agujero(h, (x, YA, z), (0, -1, 0), 0.0032, 0.018, segs=12)
    for x, z in PB:
        agujero(h, (x, YA, z), (0, -1, 0), 0.0033, 0.018, segs=12)
    for a in range(0, 181, 40):
        x, z = pol(0.1610, a)
        agujero(h, (XC + x, 0.036, ZC + z), (0, 1, 0), 0.0053, 0.040, segs=14)
    agujero(h, (1.478, -0.262, 0.440), (1, 0, 0), 0.0125, 0.012, segs=24)
    agujero(h, (1.2935, -0.155, 0.492), (-1, 0, 0), 0.0042, 0.018, segs=14)
    agujero(h, (1.4570, -0.055, 0.492), (1, 0, 0), 0.0050, 0.016, segs=14)
    agujero(h, (1.2800, -0.357, 0.400), (-1, 0, 0), 0.0070, 0.040, segs=20)
    for y, z in ((-0.320, 0.386), (-0.380, 0.386), (-0.315, 0.552), (-0.200, 0.545), (-0.200, 0.372), (-0.110, 0.470), (-0.030, 0.545)):
        agujero(h, (1.470, y, z), (1, 0, 0), 0.0041, 0.018, segs=12)
    for y, z in ((-0.300, 0.440), (-0.336, 0.440), (-0.100, 0.440), (-0.030, 0.480)):
        agujero(h, (1.284, y, z), (-1, 0, 0), 0.0041, 0.018, segs=12)
    for x, y, z in ((1.306, YA, 0.462), (1.336, YA, 0.462)):
        agujero(h, (x, y, z), (0, -1, 0), 0.0032, 0.012, segs=12)
    # rebaje del aro del cigüeñal trasero y galería de aceite
    t = Pieza().caja((XC + 0.0705, -0.085, 0.560), (0.004, 0.062, 0.018), 'aluminio', 0)
    colar(p, m, 'aluminio_fundido', 18500, c1, c2, c3, c4, b1, b2, b3, h, t)
    p.texto('M15A', 0.0100, 'aluminio', marco_xy((XC + 0.0691, -0.100, 0.560), (0, 1, 0), (1, 0, 0)), 0.0008)
    p.texto('08', 0.0060, 'aluminio', marco_xy((XC + 0.0691, -0.068, 0.560), (0, 1, 0), (1, 0, 0)), 0.0008)
    # camisas de hierro con el bruñido
    for y in CIL_Y:
        p.torno([(0.0390, 0.4720), (0.0416, 0.4720), (0.0416, Z_JUNTA), (0.0396, Z_JUNTA), (0.0390, Z_JUNTA - 0.0006)], 'acero_pulido', (XC, y, 0), segs=72, cerrado=True)
    sombreretes(p)
    reten_trasero(p)
    # tapones de desagüe (tapas embutidas) a los dos lados
    for y in (-0.245, -0.155):
        for s in (1, -1):
            p.torno([(0, 0.0008), (0.0120, 0.0008), (0.0138, 0.0030), (0.0155, 0.0030), (0.0160, 0.0020), (0.0160, -0.0050), (0, -0.0050)][::-1], 'zincado',
                    (XC + s * 0.0585, y, 0.540), (s, 0, 0), segs=28)
    carter(p)
    filtro_aceite(p)
    varilla(p)


def sombreretes(p):
    for k, y in enumerate(Y_BANC):
        a = Pieza().prisma(redondear([(-0.0550, 0.0), (-0.0550, -0.020), (-0.0330, -0.026), (-0.0270, -0.044), (0.0270, -0.044), (0.0330, -0.026), (0.0550, -0.020), (0.0550, 0.0)],
                                     [0, 0.003, 0.006, 0.006, 0.006, 0.006, 0.003, 0], 4), 0.0185 if k else 0.0190, 'hierro_fundido',
                           marco_xy((XC, y, ZC), (1, 0, 0), (0, -1, 0)), bisel=0.0010)
        c = Pieza().cil((XC, y - 0.03, ZC), (XC, y + 0.03, ZC), 0.0290, 'acero', bisel=0, segs=56)
        p.booleana(a, c)
        for s in (1, -1):
            p.tornillo((XC + s * 0.0365, y, ZC - 0.0270), (0, 0, -1), 10, 0.060, 'brida', 'acero_negro', nombre='Perno n° 1 del sombrerete de bancada')
            p.tornillo((XC + s * 0.0490, y, ZC - 0.0205), (0, 0, -1), 8, 0.040, 'brida', 'acero_negro', par=25, nombre='Perno n° 2 del sombrerete de bancada')
        for s, nom in ((1, 'sup'), (-1, 'inf')):                  # semicojinetes (junto al alojamiento, no tapan el muñón)
            p.torno([(0.0262, -0.0090), (0.0289, -0.0090), (0.0289, 0.0090), (0.0262, 0.0090)], 'acero', (XC, y, ZC), (0, 1, 0), segs=48, a0=1 if s > 0 else 181, a1=179 if s > 0 else 359, cerrado=True)
    # flecha y número de cada sombrerete
    for k, y in enumerate(Y_BANC):
        p.texto(str(k + 1), 0.0075, 'hierro_fundido', marco_xy((XC + 0.008, y, ZC - 0.0441), (0, 1, 0), (0, 0, -1)), 0.0008)


def reten_trasero(p):
    """Alojamiento del sello de aceite trasero, con su retén y sus seis pernos."""
    q = redondear([(-0.088, -0.0595), (0.088, -0.0595), (0.072, -0.030), (0.070, 0.030), (0.050, 0.064), (0.0, 0.074), (-0.050, 0.064), (-0.070, 0.030), (-0.072, -0.030)], 0.012, 5)
    m = Masa((XC - 0.095, 0.004, ZC - 0.062), (XC + 0.095, 0.018, ZC + 0.080), 0.0012)
    m.prisma([(XC + x, ZC + z) for x, z in q], 0.004, 0.0100, 'y', red=0.001)
    PR = [(0.0655, 0.036), (0.030, 0.0685), (-0.030, 0.0685), (-0.0655, 0.036), (-0.068, -0.022), (0.068, -0.022)]
    for x, z in PR:
        m.cil((XC + x, 0.004, ZC + z), (XC + x, 0.0130, ZC + z), 0.0082, red=0.001, k=0.004)
    m.cil((XC, 0.004, ZC), (XC, 0.0160, ZC), 0.0530, red=0.001, k=0.004)
    for a in range(0, 360, 30):
        x, z = pol(0.060, a)
        m.caja((XC + x, 0.0105, ZC + z), (0.020, 0.006, 0.0022), 0.0005, k=0.002, rot=Matrix.Rotation(math.radians(-a), 3, 'Y'))
    m.d = np.maximum(m.d, (ZC - 0.0590) - m.ax[2][None, None, :])
    c = Pieza().cil((XC, -0.02, ZC), (XC, 0.05, ZC), 0.0445, 'aluminio', bisel=0, segs=64)
    d = Pieza().caja((XC, -0.005, ZC), (0.3, 0.0202, 0.3), 'aluminio', 0)
    colar(p, m, 'aluminio_fundido', 3200, c, d)
    p.torno([(0.0385, 0.0085), (0.0444, 0.0075), (0.0444, 0.0150), (0.0420, 0.0156), (0.0405, 0.0140), (0.0385, 0.0125)], 'goma', (XC, 0, ZC), (0, 1, 0), segs=64, cerrado=True)
    for x, z in PR:
        p.tornillo((XC + x, 0.0130, ZC + z), (0, 1, 0), 6, 0.016, 'brida', par=11, nombre='Perno del alojamiento del retén trasero')


def carter(p):
    """Cárter: pestaña con pernos, parte baja del lado de la cadena, nervios, tapón de drenaje."""
    z0 = Z_CARTER
    plan = redondear([(XC - 0.101, 0.004), (XC - 0.101, -0.300), (XC - 0.113, -0.340), (XC - 0.113, -0.427), (XC + 0.115, -0.427), (XC + 0.115, -0.340), (XC + 0.101, -0.300),
                      (XC + 0.101, -0.060), (XC + 0.120, -0.030), (XC + 0.120, 0.004)], 0.012, 5)
    m = Masa((XC - 0.125, -0.440, 0.188), (XC + 0.135, 0.040, 0.345), 0.0019)
    zy = redondear([(-0.421, z0 + 0.01), (-0.421, 0.305), (-0.402, 0.280), (-0.392, 0.210), (-0.375, 0.193), (-0.215, 0.193), (-0.196, 0.203), (-0.160, 0.268), (-0.120, 0.288), (-0.001, 0.292), (-0.001, z0 + 0.01)],
                   [0, 0.01, 0.02, 0.02, 0.012, 0.012, 0.02, 0.03, 0.03, 0.012, 0], 6)
    u = Masa((XC - 0.125, -0.440, 0.188), (XC + 0.135, 0.040, 0.345), 0.0019)
    u.prisma(zy, XC - 0.094, XC + 0.094, 'x', red=0.012)
    pl = redondear([(XC - 0.092, 0.0), (XC - 0.092, -0.422), (XC + 0.092, -0.422), (XC + 0.092, 0.0)], 0.018, 5)
    q = Masa((XC - 0.125, -0.440, 0.188), (XC + 0.135, 0.040, 0.345), 0.0019)
    q.prisma(pl, 0.150, 0.40, 'z', red=0.001)
    u.combinar(q, '*', k=0.010)
    u.prisma([(1.24, -0.47), (1.24, -0.258), (1.295, -0.279), (1.395, -0.320), (1.480, -0.352), (1.500, -0.47)], 0.15, 0.264, 'z', red=0.004, op='-', k=0.012)     # paso del bastidor
    hueco = u.copia()
    m.combinar(u)
    for y in (-0.268, -0.242, -0.218):                             # nervios de fondo
        m.caja((XC + 0.010, y, 0.1935), (0.120, 0.005, 0.006), 0.002, k=0.006)
    for x in (-0.05, 0.0, 0.05):
        m.caja((XC + x, -0.070, 0.2885), (0.005, 0.120, 0.012), 0.002, k=0.006)
    m.prisma(plan, z0 - 0.0085, z0 + 0.004, 'z', red=0.001, k=0.005)
    P = [(XC + s * 0.0935, y) for y in (-0.390, -0.325, -0.255, -0.185, -0.115, -0.040) for s in (1, -1)] + [(XC + x, -0.4215) for x in (-0.055, 0.0, 0.055)] + [(XC + x, -0.0045) for x in (-0.045, 0.045)]
    for x, y in P:
        m.cil((x, y, z0 - 0.0100), (x, y, z0), 0.0085, red=0.001, k=0.004)
    m.combinar(hueco, '-', k=0.002, off=-0.0040)
    m.cil((XC + 0.070, -0.300, 0.222), (XC + 0.103, -0.300, 0.2145), 0.0165, red=0.002, k=0.008)
    for x in (0.088, 0.114):
        m.cil((XC + x, 0.004, 0.312), (XC + x, 0.036, 0.312), 0.0095, k=0.008)
    m.caja((XC + 0.101, 0.014, 0.314), (0.034, 0.044, 0.010), 0.002, k=0.006)
    cara = Pieza().caja((XC, -0.2, z0 + 0.0196), (0.5, 0.7, 0.04), 'aluminio', 0)
    h = Pieza()
    for x, y in P:
        h.cil((x, y, 0.30), (x, y, 0.36), 0.0034, 'aluminio', bisel=0, segs=12)
    e = V(0.033, 0, -0.0075).normalized()
    q0 = V(XC + 0.102, -0.300, 0.2147)
    agujero(h, q0, e, 0.0068, 0.05, segs=20)
    colar(p, m, 'aluminio_fundido', 6000, cara, h)
    # cordón de sellador que asoma en la unión
    p.prisma(rect(0.2006, 0.3930, 0.003, 2, (XC, -0.1935)), 0.0008, 'sellador', marco((0, 0, z0 - 0.0001)), bisel=0.0001, seg=1, huecos=[rect(0.1860, 0.3800, 0.003, 2, (XC, -0.1935))])
    for x, y in P:
        p.tornillo((x, y, z0 - 0.0100), (0, 0, -1), 6, 0.018, 'brida', par=11, nombre='Perno del cárter de aceite')
    for x in (0.088, 0.114):
        p.tornillo((XC + x, 0.0035, 0.312), (0, -1, 0), 10, 0.040, 'brida', par=55, nombre='Perno del cárter a la caja')
    p.cano(q0 + e * 0.0001, q0 + e * 0.0018, 0.0115, 0.0070, 'cobre')
    p.tornillo(q0 + e * 0.0018, e, 14, 0.018, 'hex', par=35, nombre='Tapón de drenaje del aceite')
    # tabique antioleaje y colador a la vista al abrir: chapa con aberturas
    p.prisma(redondear([(XC - 0.080, -0.385), (XC + 0.080, -0.385), (XC + 0.080, -0.205), (XC - 0.080, -0.205)], 0.012, 4), 0.0014, 'acero_estampado', marco((0, 0, 0.290)), bisel=0.0004,
             huecos=[circulo(0.044, 40, (XC, -0.300))] + [rect(0.022, 0.050, 0.006, 4, (XC + s * 0.062, y)) for s in (1, -1) for y in (-0.345, -0.250)])


F_ACEITE = (1.526, -0.262)


def filtro_aceite(p):
    """Adaptador de fundición (codo) y filtro sellado colgado boca arriba, delante del bloque."""
    x, y = F_ACEITE
    m = Masa((1.474, y - 0.055, 0.375), (1.570, y + 0.055, 0.490), 0.0014)
    m.cil((1.4785, y, 0.440), (1.489, y, 0.440), 0.0360, red=0.002)
    m.tubo([(1.480, y, 0.440), (1.503, y, 0.440), (x, y, 0.424), (x, y, 0.402)], lambda t: 0.028 + 0.002 * t, k=0.006)
    m.cil((x, y, 0.392), (x, y, 0.406), 0.0345, 0.0325, red=0.002)
    for a in (55, 175, 295):
        dy, dz = pol(0.034, a)
        m.cil((1.4785, y + dy, 0.440 + dz), (1.4905, y + dy, 0.440 + dz), 0.0095, k=0.005)
        m.cil((1.486, y + dy * 0.9, 0.440 + dz * 0.9), (1.506, y + dy * 0.4, 0.440 + dz * 0.4), 0.0035, k=0.005)
    for a in (0, 90, 270):
        dx, dy = pol(0.031, a)
        m.cil((x + dx, y + dy, 0.404), (x + dx * 0.6, y + dy * 0.6, 0.440), 0.0028, k=0.004)
    m.cil((x + 0.012, y, 0.440), (x + 0.036, y, 0.446), 0.0110, k=0.006)                    # toma tapada
    c = Pieza()
    c.caja((1.4685, y, 0.44), (0.02, 0.2, 0.2), 'aluminio', 0)
    d = Pieza().caja((x, y, 0.382), (0.2, 0.2, 0.0208), 'aluminio', 0)
    h = Pieza()
    for a in (55, 175, 295):
        dy, dz = pol(0.034, a)
        h.cil((1.46, y + dy, 0.440 + dz), (1.50, y + dy, 0.440 + dz), 0.0043, 'aluminio', bisel=0, segs=14)
    h.cil((x, y, 0.37), (x, y, 0.415), 0.012, 'aluminio', bisel=0, segs=20)
    colar(p, m, 'aluminio_fundido', 4000, c, d, h)
    for a in (55, 175, 295):
        dy, dz = pol(0.034, a)
        p.tornillo((1.4905, y + dy, 0.440 + dz), (1, 0, 0), 8, 0.030, 'brida', par=25, nombre='Perno del adaptador del filtro de aceite')
    p.tornillo((x + 0.0360, y, 0.446), (1, 0, 0.25), 14, 0.012, 'hex', nombre='Tapón del adaptador del filtro')
    # filtro: junta, reborde engrafado, cuerpo pintado y fondo facetado para la llave
    p.torno([(0.024, 0.3895), (0.0315, 0.3895), (0.0315, 0.3926), (0.024, 0.3926)], 'goma', (x, y, 0), segs=48, cerrado=True)
    pr = [(0, 0.3140), (0.0200, 0.3140), (0.0260, 0.3158), (0.0318, 0.3215), (0.0327, 0.3260), (0.0327, 0.3780), (0.0345, 0.3800), (0.0350, 0.3830), (0.0345, 0.3865), (0.0325, 0.3880), (0.0290, 0.3885), (0.010, 0.3885), (0, 0.3885)]
    p.torno(pr, 'aceite', (x, y, 0), segs=56)
    for i in range(14):                                          # estrías de agarre del fondo
        a = 360 * i / 14
        dx, dy = pol(0.0312, a)
        p.caja((x + dx, y + dy, 0.3275), (0.0036, 0.0060, 0.0150), 'aceite', 0.0014, Matrix.Rotation(math.radians(a), 3, 'Z'), seg=1)

    def curva(r, a0):
        def f(u, v):
            a = a0 + u / r
            return x + r * math.cos(a), y + r * math.sin(a), 0.352 + v
        return f
    p.torno([(0.0328, 0.3420), (0.03295, 0.3420), (0.03295, 0.3665), (0.0328, 0.3665)], 'etiqueta_blanca', (x, y, 0), segs=28, a0=-55, a1=70, cerrado=True)
    _texto_cilindro(p, 'FILTRO DE ACEITE', 0.0048, 'plastico_azul', (x, y, 0.3585), 0.0331, 8)
    _texto_cilindro(p, 'M20 x 1.5', 0.0044, 'plastico_negro', (x, y, 0.3490), 0.0331, 8)


def _texto_cilindro(p, t, alto, mat, c, r, ang):
    """Texto sobre un cilindro de eje vertical centrado en c, mirando hacia el ángulo ang."""
    a0 = math.radians(ang)

    def f(u, v):
        a = a0 + u / r
        return c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + v
    q = Pieza().texto(t, alto, mat, Matrix.Identity(4), 0.0001, deforma=f)
    p.sumar(q)


def varilla(p):
    """Guía y varilla del nivel de aceite, por el lado de la admisión."""
    y = -0.200
    r = [(1.292, y, 0.462), (1.262, y, 0.486), (1.2220, y, 0.530), (1.2080, y, 0.600), (1.2070, y, 0.690), (1.2070, y, 0.790)]
    p.cil((1.300, y, 0.4555), (1.284, y, 0.4690), 0.0095, 'aluminio_fundido')
    p.tubo(r, 0.0052, 'zincado', segs=12, paso=0.008)
    p.torno([(0, 0), (0.0062, 0), (0.0072, 0.003), (0.0072, 0.013), (0.0050, 0.016), (0, 0.016)], 'plastico_amarillo', (1.2070, y, 0.787), segs=20)
    p.tubo([(1.2070, y - 0.0085, 0.812), (1.2070, y - 0.0125, 0.822), (1.2070, y, 0.835), (1.2070, y + 0.0125, 0.822), (1.2070, y + 0.0085, 0.812), (1.2070, y, 0.803)], 0.0026, 'plastico_amarillo', segs=8, paso=0.004, cerrado=True)


# ------------------------------------------------------------------ culata
U_ADM = V(XC - DXV - XA, 0, ZV - Z_LEVAS).normalized()          # dirección leva -> cabeza de válvula
U_ESC = V(XC + DXV - XE, 0, ZV - Z_LEVAS).normalized()
INY_PUNTA, INY_EJE = V(1.2905, 0, 0.6830), V(-0.55, 0, 0.835)   # punta y eje de cada inyector (y = cilindro)
S_VAL = math.hypot(XC - DXV - XA, ZV - Z_LEVAS)
Z_BUJIA = 0.6385                                                 # asiento de la bujía
SAL_AGUA = V(1.425, 0.004, 0.664)                                # tapa de salida de agua (punta izquierda)


def _conductos(m, gordo=0.0, op='+'):
    """Conductos de admisión (ovalados, dobles) y de escape de los cuatro cilindros."""
    for y in CIL_Y:
        for s in (1, -1):
            c = V(XA, y + s * DYV, Z_LEVAS)
            m.tubo([c + U_ADM * (S_VAL + 0.003), c + U_ADM * (S_VAL - 0.017), (1.3280, y + s * 0.0150, 0.6500), (1.3000, y + s * 0.0110, 0.6630), (X_ADM - 0.012, y + s * 0.0100, Z_ADM)],
                   lambda t: 0.0122 + 0.0016 * t + gordo, op=op, k=0.002, paso=0.007)
            c = V(XE, y + s * DYV, Z_LEVAS)
            m.tubo([c + U_ESC * (S_VAL + 0.003), c + U_ESC * (S_VAL - 0.017), (1.4220, y + s * 0.0130, 0.6400), (1.4480, y + s * 0.0050, 0.6490), (X_ESC + 0.012, y, Z_ESC)],
                   lambda t: 0.0104 + 0.0056 * t + gordo, op=op, k=0.002, paso=0.007)


def _camaras(m, op, gordo=0.0):
    for y in CIL_Y:
        def f(X, Y, Z, y=y):
            rho = np.sqrt((X - XC) ** 2 + (Y - y) ** 2) - 0.0385
            techo = (Z - (Z_CUL + 0.0112 - 0.24 * np.abs(X - XC))) * 0.972
            return np.maximum(np.maximum(rho, techo), Z_CUL - 0.02 - Z) - gordo
        m.op(f, (XC - 0.045, y - 0.045, Z_CUL - 0.012), (XC + 0.045, y + 0.045, Z_CUL + 0.02), op, 0.001)


def culata(p):
    """Culata de aluminio de 16 válvulas: cámaras en techo, conductos, guías, camisas de botadores, pozos de bujía,
    camisa de agua, apoyos y sombreretes de los árboles de levas."""
    B = ((1.244, -0.395, 0.604), (1.506, 0.034, 0.766), 0.0018)
    m = Masa(*B)
    m.prisma([(XC - 0.066, 0.600), (XC + 0.066, 0.600), (XC + 0.072, 0.640), (XC + 0.0885, 0.690), (XC + 0.0885, 0.7425), (XC - 0.0885, 0.7425), (XC - 0.0885, 0.690), (XC - 0.072, 0.640)],
             -0.390, -0.002, 'y', red=0.004)
    m.caja((XC, -0.196, 0.7380), (0.186, 0.390, 0.012), 0.002, k=0.005)                                   # riel de la tapa
    m.prisma([(1.300, 0.600), (1.283, 0.655), (1.254, 0.700), (1.254, 0.7425), (1.498, 0.7425), (1.495, 0.660), (1.476, 0.600)], YA - 0.004, -0.377, 'y', red=0.001, k=0.006)
    m.caja((XC + 0.001, -0.367, 0.7280), (0.2440, 0.0480, 0.0320), 0.004, k=0.010)
    for x, z in TD_PERNOS:
        if z > 0.61:
            m.cil((x, YA - 0.004, z), (x, -0.368, z), 0.0080, k=0.006)
    # brida de admisión, refuerzos de los conductos y bocas de los inyectores
    m.prisma(redondear([(-0.383, 0.644), (-0.017, 0.644), (-0.017, 0.700), (-0.383, 0.700)], 0.010), 1.2615, 1.272, 'x', red=0.001, k=0.006)
    m.prisma(redondear([(-0.381, 0.625), (-0.030, 0.625), (0.000, 0.632), (0.000, 0.688), (-0.381, 0.688)], 0.010), 1.473, 1.4825, 'x', red=0.001, k=0.006)
    for y in CIL_Y:
        m.tubo([(1.330, y, 0.656), (1.2620, y, Z_ADM)], 0.0190, 0.0125, k=0.010)
        m.tubo([(1.425, y, 0.645), (1.4820, y, Z_ESC)], lambda t: 0.020 + 0.003 * t, k=0.010)
        q = V(0, y, 0) + INY_PUNTA
        e = INY_EJE.normalized()
        m.cil(q + e * 0.006, q + e * 0.0330, 0.0125, red=0.001, k=0.006)
    for y in Y_BANC:
        yy = max(-0.374, min(-0.020, y))
        for x0, x1, zz in ((1.262, 1.300, (0.6530, 0.6920)), (1.445, 1.4820, (0.6340, 0.6790))):
            for z in zz:
                m.cil((x0, yy, z), (x1, yy, z), 0.0085, k=0.006)
        m.caja((XC - 0.084, yy, 0.712), (0.012, 0.008, 0.050), 0.002, k=0.006)
        m.caja((XC + 0.084, yy, 0.712), (0.012, 0.008, 0.050), 0.002, k=0.006)
    for (x, y) in TV_PERNOS:                                      # columnas de los pernos de la tapa de válvulas
        if y > -0.39:
            m.cil((x, y, 0.705), (x, y, 0.7440), 0.0085, k=0.005)
    # punta izquierda: salida de agua, EGR y sensor de levas
    m.prisma(redondear([(SAL_AGUA.x - 0.029, 0.640), (SAL_AGUA.x + 0.029, 0.640), (SAL_AGUA.x + 0.029, 0.690), (SAL_AGUA.x - 0.029, 0.690)], 0.010), -0.020, SAL_AGUA.y + 0.001, 'y', red=0.001, k=0.005)
    m.prisma(redondear([(1.282, 0.640), (1.326, 0.640), (1.326, 0.682), (1.282, 0.682)], 0.009), -0.020, 0.0105, 'y', red=0.001, k=0.005)
    m.cil((XA, -0.010, 0.710), (XA, 0.0090, 0.710), 0.0145, k=0.004)
    m.cil((XE, -0.010, Z_LEVAS - 0.004), (XE, 0.0030, Z_LEVAS - 0.004), 0.018, k=0.004)
    # ---- bandeja superior (con las columnas que quedan)
    cav = Masa(*B)
    cav.caja((XC, -0.1905, 0.740), (0.1610, 0.3580, 0.1000), 0.006)
    for y in CIL_Y:
        cav.cil((XC, y, 0.60), (XC, y, 0.80), 0.0170, op='-', k=0.004)
        for x in (XA, XE):
            cav.caja((x, y, 0.700), (0.0440, 0.0135, 0.070), 0.001, op='-', k=0.002)
        for s in (1, -1):
            for x, u in ((XA, U_ADM), (XE, U_ESC)):
                c = V(x, y + s * DYV, Z_LEVAS)
                cav.cil(c + u * 0.028, c + u * 0.062, 0.0178, red=0.001, op='-', k=0.002)
    for y in Y_BANC[1:4]:
        cav.caja((XC, y, 0.700), (0.012, 0.010, 0.050), 0.002, op='-', k=0.004)
    m.combinar(cav, '-', k=0.002)
    m.op(lambda X, Y, Z: np.maximum(np.maximum(np.abs(X - XC) - 0.130, Y + 0.3690), Z_LEVAS - Z) + 0 * X, (1.24, -0.40, Z_LEVAS), (1.51, -0.3690, 0.77), '-', 0)
    # ---- conductos, cámaras y camisa de agua
    con = Masa(*B)
    _conductos(con)
    cam = Masa(*B)
    _camaras(cam, '+')
    j = Masa(*B)
    j.caja((XC, -0.1935, 0.6470), (0.1180, 0.3560, 0.0400), 0.006)
    j.combinar(con, '-', k=0.003, off=0.0045)
    j.combinar(cam, '-', k=0.003, off=0.0075)
    for y in CIL_Y:
        j.cil((XC, y, 0.60), (XC, y, 0.80), 0.0165, op='-', k=0.003)
        for s in (1, -1):
            for x, u in ((XA, U_ADM), (XE, U_ESC)):
                c = V(x, y + s * DYV, Z_LEVAS)
                j.cil(c + u * 0.050, c + u * 0.110, 0.0175, red=0.001, op='-', k=0.003)
    for y in Y_BANC:
        for s in (1, -1):
            j.cil((XC + s * 0.047, y, 0.60), (XC + s * 0.047, y, 0.80), 0.0100, op='-', k=0.003)
    m.combinar(j, '-', k=0.001)
    m.combinar(con, '-', k=0.001)
    m.combinar(cam, '-', k=0.0005)
    # ---- mecanizado
    cara = Pieza().caja((XC, -0.18, Z_CUL - 0.02), (0.5, 0.6, 0.04), 'aluminio', 0)
    cadena = Pieza().caja((XC, YA - 0.02, 0.68), (0.5, 0.04, 0.3), 'aluminio', 0)
    riel = Pieza().caja((XC, -0.18, Z_RIEL + 0.02), (0.5, 0.6, 0.04), 'aluminio', 0)
    adm = Pieza().caja((X_ADM - 0.01, -0.15, 0.668), (0.020, 0.5, 0.062), 'aluminio', 0)
    esc = Pieza().caja((X_ESC + 0.01, -0.13, 0.655), (0.020, 0.49, 0.066), 'aluminio', 0)
    mun = Pieza()
    for x in (XA, XE):
        mun.cil((x, -0.42, Z_LEVAS), (x, -0.006 if x == XE else 0.0, Z_LEVAS), 0.0122, 'aluminio', bisel=0, segs=36)
    bot, asi, h = Pieza(), Pieza(), Pieza()
    for y in CIL_Y:
        h.cil((XC, y, 0.60), (XC, y, 0.66), 0.0069, 'acero', bisel=0, segs=20)
        h.cil((XC, y, Z_BUJIA), (XC, y, 0.80), 0.0110, 'aluminio', bisel=0, segs=28)
        q = V(0, y, 0) + INY_PUNTA
        e = INY_EJE.normalized()
        h.cil(q - e * 0.006, q + e * 0.040, 0.0070, 'aluminio', bisel=0, segs=20)
        for s in (1, -1):
            for x, u in ((XA, U_ADM), (XE, U_ESC)):
                c = V(x, y + s * DYV, Z_LEVAS)
                bot.torno([(0, 0.010), (0.0152, 0.010), (0.0152, 0.0480), (0.0138, 0.0490), (0.0138, 0.0640), (0.0068, 0.0640), (0.0068, 0.0980), (0, 0.0980)], 'aluminio', c, u, segs=22)
                r = 0.0140 if x == XA else 0.0120
                asi.torno([(0, S_VAL - 0.0060), (r + 0.0009, S_VAL - 0.0060), (r + 0.0009, S_VAL + 0.0040), (0, S_VAL + 0.0040)], 'aluminio', c, u, segs=22)
    for k, y in enumerate(Y_BANC):
        yy = max(-0.374, min(-0.020, y))
        for s in (1, -1):
            h.cil((XC + s * 0.047, y, 0.60), (XC + s * 0.047, y, 0.69), 0.0056, 'aluminio', bisel=0, segs=16)
            h.cil((XC + s * 0.047, y, 0.6870), (XC + s * 0.047, y, 0.7020), 0.0120, 'aluminio', bisel=0, segs=24)
        for z in (0.6530, 0.6920):
            agujero(h, (X_ADM, yy, z), (-1, 0, 0), 0.0036, 0.022, segs=12)
        for z in (0.6340, 0.6790):
            agujero(h, (X_ESC, yy, z), (1, 0, 0), 0.0040, 0.022, segs=12)
    for x, z in TD_PERNOS:
        if z > 0.61:
            agujero(h, (x, YA, z), (0, -1, 0), 0.0032, 0.016, segs=12)
    for y in CIL_Y:                                              # pasos de agua del plano de junta
        for a in (38, 90, 142, 218, 270, 322):
            if a in (90, 270) and not ((y < -0.33 and a == 270) or (y > -0.07 and a == 90)):
                continue
            dx, dy = pol(0.0492, a)
            h.prisma(rect(0.013, 0.0052, 0.0025, 3), 0.050, 'aluminio', marco((XC + dx, y + dy, Z_CUL + 0.004), (0, 0, 1), a + 90), bisel=0)
    agujero(h, (XA, 0.0090, 0.710), (0, 1, 0), 0.0080, 0.024, segs=20)
    agujero(h, (1.304, 0.0105, 0.661), (0, 1, 0), 0.0105, 0.030, segs=24)
    for x, z in ((1.289, 0.675), (1.319, 0.647)):
        agujero(h, (x, 0.0105, z), (0, 1, 0), 0.0034, 0.016, segs=12)
    h.cil((SAL_AGUA.x, -0.030, SAL_AGUA.z), (SAL_AGUA.x, 0.03, SAL_AGUA.z), 0.0150, 'aluminio', bisel=0, segs=28)
    colar(p, m, 'aluminio_fundido', 22300, cara, cadena, riel, adm, esc, mun, bot, asi, h)
    # guías y asientos de válvula
    for y in CIL_Y:
        for s in (1, -1):
            for x, u, r in ((XA, U_ADM, 0.0140), (XE, U_ESC, 0.0120)):
                c = V(x, y + s * DYV, Z_LEVAS)
                p.torno([(0.0029, 0.0580), (0.0050, 0.0580), (0.0056, 0.0590), (0.0067, 0.0640), (0.0067, 0.0960), (0.0029, 0.0980)], 'hierro_fundido', c, u, segs=14, cerrado=True)
                p.torno([(r - 0.0024, S_VAL - 0.0058), (r + 0.0008, S_VAL - 0.0058), (r + 0.0008, S_VAL + 0.0004), (r - 0.0004, S_VAL + 0.0002)], 'acero', c, u, segs=22, cerrado=True)
    sombreretes_levas(p)
    # junta de la culata
    con_ = redondear([(XC + a, y) for a, y in ((-0.066, -0.0005), (-0.066, -0.388), (0.066, -0.388), (0.066, -0.0005))], 0.006, 3)
    p.prisma(con_, 0.0010, 'junta', marco((0, 0, (Z_JUNTA + Z_CUL) / 2)), bisel=0.0002, seg=1,
             huecos=[circulo(0.0400, 48, (XC, y)) for y in CIL_Y] + [circulo(0.0060, 12, (XC + s * 0.047, y)) for y in Y_BANC for s in (1, -1)])
    for y in Y_BANC:
        for s in (1, -1):
            p.tornillo((XC + s * 0.047, y, 0.6870), (0, 0, 1), 10, 0.105, 'brida', 'acero_negro', nombre='Perno de la culata M10 (se reemplaza)')
    for y in Y_BANC[1:4]:                                        # espárragos del múltiple de escape
        for z in (0.6340, 0.6790):
            p.cil((X_ESC - 0.004, y, z), (X_ESC + 0.0230, y, z), 0.0038, 'zincado', segs=10)
    salida_agua(p)


# pernos de la tapa de válvulas: tres atrás, tres adelante y uno del lado de la cadena
TV_PERNOS = [(XC - 0.0980, -0.014), (XC - 0.0980, -0.200), (1.2770, -0.2900), (XC + 0.0980, -0.014), (XC + 0.0980, -0.155), (1.4880, -0.3470), (XC + 0.002, -0.4335)]


def sombreretes_levas(p):
    """Sombreretes individuales y el delantero doble (con la columna de aceite del VVT)."""
    z = Z_LEVAS + 0.0002
    per = redondear([(-0.0225, 0), (-0.0225, 0.0075), (-0.0140, 0.0085), (-0.0115, 0.0180), (0.0115, 0.0180), (0.0140, 0.0085), (0.0225, 0.0075), (0.0225, 0)], [0, 0.002, 0.003, 0.005, 0.005, 0.003, 0.002, 0], 2)
    for x, nom in ((XA, 'I'), (XE, 'E')):
        for i, y in enumerate(CIL_Y):
            a = Pieza().prisma(per, 0.0135, 'aluminio_fundido', marco_xy((x, y, z), (1, 0, 0), (0, -1, 0)), bisel=0)
            c = Pieza().cil((x, y - 0.02, Z_LEVAS), (x, y + 0.02, Z_LEVAS), 0.0122, 'aluminio', bisel=0, segs=24)
            p.booleana(a, c, bisel=0.0006, seg=1)
            p.texto(f'{nom}{i + 1}', 0.0055, 'aluminio', marco_xy((x, y, z + 0.0181), (0, 1, 0), (0, 0, 1)), 0.0005)
            for s in (1, -1):
                p.tornillo((x + s * 0.0182, y, z + 0.0078), (0, 0, 1), 6, 0.030, 'brida', par=11, nombre='Perno del alojamiento del árbol de levas')
    m = Masa((1.296, -0.392, 0.732), (1.454, -0.368, 0.776), 0.0012)
    for x in (XA, XE):
        m.prisma([(x + a, z + b) for a, b in per], -0.3905, -0.3695, 'y', red=0.001)
    m.caja((XC, -0.380, 0.7385), (0.070, 0.0210, 0.0075), 0.002, k=0.004)
    m.caja((XC, -0.380, 0.7420), (0.060, 0.0050, 0.014), 0.002, k=0.003)
    m.cil((XA, -0.380, 0.745), (XA, -0.380, 0.768), 0.0125, red=0.001, k=0.004)
    c = Pieza()
    for x in (XA, XE):
        c.cil((x, -0.42, Z_LEVAS), (x, -0.36, Z_LEVAS), 0.0122, 'aluminio', bisel=0, segs=36)
    d = Pieza().caja((XC, -0.38, z - 0.02), (0.3, 0.1, 0.04), 'aluminio', 0)
    h = Pieza()
    for dx in (0.005, -0.005):
        h.cil((XA + dx, -0.380, 0.75), (XA + dx, -0.380, 0.78), 0.0030, 'aluminio', bisel=0, segs=12)
    colar(p, m, 'aluminio_fundido', 2600, d, c, h)
    for x in (XA - 0.0182, XA + 0.0182, XE - 0.0182, XE + 0.0182):
        p.tornillo((x, -0.380, z + 0.0078), (0, 0, 1), 6, 0.030, 'brida', par=11, nombre='Perno del alojamiento del árbol de levas')


def salida_agua(p):
    """Tapa de salida del agua en la punta izquierda, con la boca de la manguera superior y el asiento del ECT."""
    c = SAL_AGUA
    F = [(c.x - 0.022, c.z + 0.019), (c.x + 0.022, c.z - 0.019)]
    p.prisma(redondear([(c.x - 0.029, c.z + 0.008), (c.x - 0.029, c.z + 0.027), (c.x - 0.012, c.z + 0.027), (c.x + 0.029, c.z - 0.008), (c.x + 0.029, c.z - 0.027), (c.x + 0.012, c.z - 0.027)], 0.007), 0.0010, 'junta',
             marco_xy((0, c.y + 0.0016, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0001, seg=1, huecos=[circulo(0.0150, 24, (c.x, c.z))])
    y0 = c.y + 0.0022
    m = Masa((c.x - 0.052, y0 - 0.006, c.z - 0.034), (c.x + 0.075, y0 + 0.062, c.z + 0.050), 0.0013)
    m.prisma(redondear([(c.x - 0.030, c.z + 0.010), (c.x - 0.030, c.z + 0.028), (c.x - 0.012, c.z + 0.028), (c.x + 0.030, c.z - 0.010), (c.x + 0.030, c.z - 0.028), (c.x + 0.012, c.z - 0.028)], 0.007), y0 - 0.004, y0 + 0.007, 'y', red=0.001)
    m.cil((c.x, y0 - 0.004, c.z), (c.x, y0 + 0.030, c.z), 0.0185, red=0.006, k=0.005)
    fin = V(*BOCA_SUP)
    m.tubo([(c.x + 0.004, y0 + 0.020, c.z + 0.002), (c.x + 0.030, y0 + 0.027, c.z + 0.010), fin - V(0.016, 0, 0), fin], lambda t: 0.0175 - 0.002 * t, k=0.005)
    for i in range(1, 2):
        m.cil(fin - V(0.006, 0, 0), fin - V(0.001, 0, 0), 0.0170, red=0.0015, k=0.002)
    m.cil((c.x - 0.004, y0 + 0.016, c.z), (c.x - 0.010, y0 + 0.018, c.z + 0.036), 0.0100, red=0.001, k=0.005)               # asiento del sensor ECT
    m.cil((c.x - 0.010, y0 + 0.020, c.z - 0.004), (c.x - 0.040, y0 + 0.030, c.z - 0.010), 0.0083, k=0.004)                 # ida a la calefacción
    m.cil((c.x + 0.012, y0 + 0.018, c.z + 0.007), (c.x + 0.012, y0 + 0.046, c.z + 0.008), 0.0046, k=0.004)                 # agua del cuerpo de aceleración
    for x, z in F:
        m.cil((x, y0 - 0.004, z), (x, y0 + 0.0085, z), 0.0085, red=0.001, k=0.003)
    h1 = Pieza().caja((c.x, y0 - 0.01, c.z), (0.2, 0.0200, 0.2), 'aluminio', 0)
    h2 = Pieza().cil((c.x, y0 - 0.02, c.z), (c.x, y0 + 0.020, c.z), 0.0145, 'aluminio', bisel=0, segs=24)
    h3 = Pieza().tubo([(c.x + 0.004, y0 + 0.020, c.z + 0.002), (c.x + 0.030, y0 + 0.027, c.z + 0.010), fin - V(0.016, 0, 0), fin + V(0.01, 0, 0)], 0.0128, 'aluminio', segs=16, paso=0.009)
    h4 = Pieza()
    e = V(-0.006, 0.002, 0.036).normalized()
    agujero(h4, V(c.x - 0.010, y0 + 0.018, c.z + 0.036), e, 0.0058, 0.022, segs=16)
    e2 = V(-0.030, 0.010, -0.006).normalized()
    agujero(h4, V(c.x - 0.040, y0 + 0.030, c.z - 0.010), e2, 0.0055, 0.024, segs=12)
    h5 = Pieza().caja((BOCA_SUP[0] + 0.02, BOCA_SUP[1], BOCA_SUP[2]), (0.04, 0.05, 0.05), 'aluminio', 0)
    colar(p, m, 'aluminio_fundido', 3600, h1, h2, h5, h3, h4)
    for x, z in F:
        p.tornillo((x, y0 + 0.0085, z), (0, 1, 0), 6, 0.022, 'brida', nombre='Perno de la tapa de salida del agua')


BOCA_SUP = (1.4900, 0.0330, 0.6840)                              # punta de la boca de la manguera superior (sale hacia +X)


# ------------------------------------------------------------------ tapa de distribución
OCV_P, OCV_E = V(1.4600, -0.4440, 0.6900), V(-1, 0, 0)          # solenoide del VVT: entra en el cuerpo desde atrás
SOP_DER = [(1.396, 0.590), (1.446, 0.590), (1.421, 0.548)]      # apoyos del soporte derecho en la tapa (x, z)
Y_SOP = -0.4390
TAPON = (1.375, 0.652)


def distribucion(p):
    """Tapa de distribución: cáscara fina de aluminio con cuadrícula de nervios por dentro, cuerpo de la bomba de
    aceite, retén del cigüeñal, asiento del solenoide del VVT y tapón de servicio."""
    B = ((1.240, -0.450, 0.337), (1.512, -0.372, 0.7445), 0.0015)
    m = Masa(*B)
    m.prisma(TD, -0.4285, -0.350, 'y', red=0.007)
    hueco = m.copia()
    r = Masa(*B)                                                  # pestaña perimetral

    def ala(X, Y, Z):
        return _extruir(_dist_poli(X, Z, TD) - 0.0030, np.abs(Y + 0.392) - 0.0055, 0.0012)
    m.op(ala, (1.250, -0.3975, 0.34), (1.502, -0.386, 0.7425), k=0.003)
    for i, (x, z) in enumerate(TD_PERNOS):
        m.cil((x, -0.4070 if i % 2 else -0.4030, z), (x, -0.380, z), 0.0085, red=0.001, k=0.005)
    m.combinar(hueco, '-', k=0.002, off=-0.0042)
    # nervios interiores en cuadrícula inclinada
    n = Masa(*B)
    for i in range(-3, 7):
        n.caja((1.375 + i * 0.030, -0.4245, 0.56), (0.0024, 0.0050, 0.40), 0.0005, k=0.001, rot=Matrix.Rotation(math.radians(24), 3, 'Y'))
        n.caja((1.375, -0.4245, 0.44 + i * 0.046), (0.30, 0.0050, 0.0024), 0.0005, k=0.001, rot=Matrix.Rotation(math.radians(8), 3, 'Y'))
    dentro = hueco.copia()
    n.combinar(dentro, '*', k=0, off=-0.003)
    n.cil((XC, -0.44, ZC), (XC, -0.38, ZC), 0.0640, op='-', k=0)                                      # lugar de la bomba de aceite
    m.caja((XC, -0.4040, 0.340), (0.206, 0.0405, 0.024), 0.004, op='-', k=0.001)                      # abierta abajo, hacia el cárter
    m.caja((1.3760, -0.4040, 0.7420), (0.2330, 0.0405, 0.0200), 0.004, op='-', k=0.001)               # y arriba, hacia la tapa de válvulas
    m.combinar(n, k=0.002)
    # cuerpo de la bomba de aceite y cuello del retén
    m.cil((XC, -0.4390, ZC), (XC, -0.4150, ZC), 0.0510, red=0.004, k=0.006)
    m.cil((XC, -0.4425, ZC), (XC, -0.4200, ZC), 0.0310, red=0.0015, k=0.004)
    m.tubo([(XC + 0.030, -0.4270, ZC - 0.020), (XC + 0.066, -0.4240, ZC + 0.004), (XC + 0.088, -0.4180, ZC + 0.050)], 0.0100, k=0.008)     # galería de salida
    m.cil((XC - 0.080, -0.4260, ZC - 0.032), (XC - 0.030, -0.4260, ZC - 0.032), 0.0125, red=0.001, k=0.006)                               # válvula de alivio
    for a in (35, 75, 160, 200):
        x0, z0 = pol(0.048, a)
        x1, z1 = pol(0.115 if a != 75 else 0.13, a)
        m.cil((XC + x0, -0.4300, ZC + z0), (XC + x1, -0.4275, ZC + z1), 0.0030, k=0.005)
    # tapón de servicio, solenoide y apoyos del soporte del motor
    m.cil((TAPON[0], -0.4360, TAPON[1]), (TAPON[0], -0.410, TAPON[1]), 0.0235, red=0.0015, k=0.005)
    for s in (1, -1):
        m.cil((TAPON[0] + s * 0.006, -0.4360, TAPON[1] + s * 0.0270), (TAPON[0] + s * 0.006, -0.410, TAPON[1] + s * 0.0270), 0.0080, k=0.004)
    m.cil((1.4100, -0.4335, 0.6985), (1.4840, -0.4335, 0.6985), 0.0135, red=0.002, k=0.006)
    m.caja((1.450, -0.4270, 0.6985), (0.066, 0.012, 0.026), 0.003, k=0.004)
    m.cil((1.4180, -0.4380, 0.6800), (1.4180, -0.4215, 0.6800), 0.0075, k=0.004)
    for x, z in SOP_DER:
        m.cil((x, Y_SOP, z), (x, -0.4215, z), 0.0125, 0.0140, red=0.001, k=0.005)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        x0, z0, x1, z1 = *SOP_DER[a], *SOP_DER[b]
        m.cil((x0, -0.4300, z0), (x1, -0.4300, z1), 0.0045, k=0.005)
    m.cil((XC + 0.002, -0.4335, 0.7180), (XC + 0.002, -0.4335, 0.7440), 0.0085, k=0.005)                                                    # columna del perno de la tapa de válvulas
    # escala de puesta a punto
    m.op(lambda X, Y, Z: np.maximum(np.maximum(np.abs(np.hypot(X - XC, Z - ZC) - 0.0800) - 0.0050, np.abs(Y + 0.4350) - 0.0110), np.abs(np.arctan2(Z - ZC, X - XC) - 1.90) * 0.08 - 0.0200),
         (1.32, -0.447, 0.45), (1.40, -0.420, 0.49), k=0.003)
    junta_ = Pieza().caja((XC, YA + 0.02, 0.54), (0.5, 0.04, 0.6), 'aluminio', 0)
    arriba = Pieza().caja((XC, -0.41, Z_RIEL + 0.02), (0.5, 0.2, 0.04), 'aluminio', 0)
    abajo = Pieza().caja((XC, -0.41, 0.341 - 0.02), (0.5, 0.2, 0.04), 'aluminio', 0)
    bom, h = Pieza(), Pieza()
    bom.cil((XC, -0.380, ZC), (XC, -0.4337, ZC), 0.0445, 'aluminio', bisel=0, segs=56)
    h.cil((XC, -0.46, ZC), (XC, -0.40, ZC), 0.0185, 'aluminio', bisel=0, segs=40)
    h.cil((XC, -0.46, ZC), (XC, -0.4350, ZC), 0.0250, 'aluminio', bisel=0, segs=48)
    h.cil((TAPON[0], -0.46, TAPON[1]), (TAPON[0], -0.40, TAPON[1]), 0.0180, 'aluminio', bisel=0, segs=36)
    h.cil((1.40, -0.4335, 0.6985), (1.4780, -0.4335, 0.6985), 0.0090, 'aluminio', bisel=0, segs=24)
    for x, z in TD_PERNOS:
        h.cil((x, -0.45, z), (x, -0.37, z), 0.0034, 'aluminio', bisel=0, segs=12)
    for x, z in SOP_DER:
        agujero(h, (x, Y_SOP, z), (0, -1, 0), 0.0050, 0.013, segs=16)
    for k in range(5):
        a = math.radians(98 + 5 * k)
        h.caja((XC + 0.0800 * math.cos(a), -0.4465, ZC + 0.0800 * math.sin(a)), (0.0085, 0.0012, 0.0009), 'plastico_blanco', 0, Matrix.Rotation(-a, 3, 'Y'))
    colar(p, m, 'aluminio_fundido', 12500, junta_, arriba, abajo, bom, h)
    # retén del cigüeñal
    p.torno([(0.0180, 0.4390), (0.0190, 0.4355), (0.0250, 0.4355), (0.0250, 0.4420), (0.0225, 0.4426), (0.0205, 0.4410), (0.0195, 0.4425), (0.0180, 0.4420)], 'goma', (XC, 0, ZC), (0, -1, 0), segs=48, cerrado=True)
    # placa de la bomba de aceite (adentro)
    p.prisma(redondear([(-0.050, -0.030), (-0.030, -0.052), (0.030, -0.052), (0.052, -0.020), (0.052, 0.030), (0.026, 0.050), (-0.026, 0.050), (-0.050, 0.030)], 0.010, 4), 0.0022, 'acero',
             marco_xy((XC, -0.4122, ZC), (1, 0, 0), (0, 1, 0)), bisel=0.0004, seg=1, huecos=[circulo(0.0200, 32)])
    for a in range(20, 380, 60):
        x, z = pol(0.0480, a)
        p.tornillo((XC + x * 0.93, -0.4110, ZC + z * 0.93), (0, 1, 0), 5, 0.010, 'phillips', par=11, nombre='Perno de la placa de la bomba de aceite')
    # tapón de servicio de dos orejas
    F = redondear([(-0.0165, -0.0350), (0.0045, -0.0350), (0.0180, -0.0120), (0.0225, 0.0), (0.0165, 0.0350), (-0.0045, 0.0350), (-0.0180, 0.0120), (-0.0225, 0.0)], 0.008, 4)
    M = marco_xy((TAPON[0], -0.4386, TAPON[1]), (1, 0, 0), (0, -1, 0))
    p.prisma(F, 0.0050, 'aluminio_fundido', M, bisel=0.0010)
    with p.en(M):
        p.torno([(0, -0.016), (0.0165, -0.016), (0.0175, -0.015), (0.0175, 0.0), (0.0172, 0.0040), (0.0140, 0.0055), (0.0130, 0.0040), (0, 0.0040)], 'aluminio_fundido', segs=36)
        p.torno([(0.0165, -0.0110), (0.0181, -0.0110), (0.0181, -0.0088), (0.0165, -0.0088)], 'goma', segs=36, cerrado=True)
    for s in (1, -1):
        p.tornillo((TAPON[0] + s * 0.006, -0.4411, TAPON[1] + s * 0.0270), (0, -1, 0), 8, 0.020, 'brida', par=25, nombre='Perno de la tapa')
    # conducto de aceite n° 1 con sus racores de banjo
    a, b = V(1.4700, -0.4470, 0.6985), V(1.4760, -0.4180, 0.5280)
    for q, e in ((a, V(0, -1, 0)), (b, V(0, -1, 0))):
        p.cano(q + e * 0.0012, q + e * 0.0105, 0.0095, 0.0050, 'zincado')
        p.cano(q, q + e * 0.0011, 0.0090, 0.0050, 'cobre')
        p.cano(q + e * 0.0106, q + e * 0.0117, 0.0090, 0.0050, 'cobre')
        p.tornillo(q + e * 0.0118, e, 10, 0.020, 'hex', par=30, nombre='Perno del conducto de aceite n° 1')
    p.cil((b.x, b.y + 0.022, b.z), (b.x, b.y, b.z), 0.0100, 'aluminio_fundido')
    a2, b2 = a + V(0.0, -0.006, -0.0085), b + V(0.0, -0.006, 0.0085)
    p.tubo([a2, a2 + V(0.002, 0, -0.018), V(1.4880, -0.4480, 0.632), V(1.4880, -0.4390, 0.580), b2 + V(0.002, 0, 0.018), b2], 0.0038, 'zincado', segs=10, paso=0.007)
    for i, (x, z) in enumerate(TD_PERNOS):
        p.tornillo((x, -0.4070 if i % 2 else -0.4030, z), (0, -1, 0), 8, 0.030, 'brida' if i != 12 else 'tuerca_brida', par=25, nombre='Perno de la tapa de la cadena de distribución' if i != 12 else 'Tuerca de la tapa de la cadena')


# ------------------------------------------------------------------ tapa de válvulas
def tapa_valvulas(p):
    """Tapa de válvulas de aluminio con los cuatro pozos de bujía, tapa de llenado, válvula PCV y junta de goma."""
    P = redondear([(1.2545, -0.4270), (1.4975, -0.4270), (1.4975, -0.3680), (1.4660, -0.3440), (1.4660, 0.0010), (1.2840, 0.0010), (1.2840, -0.3440), (1.2545, -0.3680)], [0.012, 0.012, 0.012, 0.02, 0.012, 0.012, 0.02, 0.012], 5)
    B = ((1.240, -0.442, 0.740), (1.512, 0.014, 0.826), 0.0017)
    m = Masa(*B)
    m.prisma(P, 0.700, 0.8020, 'z', red=0.013)
    m.caja((XC, -0.170, 0.8120), (0.0480, 0.420, 0.034), 0.006, op='-', k=0.010)                             # valle de las bobinas
    hueco = m.copia()
    for s in (1, -1):                                             # nervios longitudinales de los lomos
        for d in (0.040, 0.050, 0.060, 0.070):
            m.caja((XC + s * d, -0.170, 0.8025), (0.0030, 0.300, 0.0050), 0.0012, k=0.002)
    m.op(lambda X, Y, Z: _extruir(_dist_poli(X, Y, P) - 0.0050, np.abs(Z - 0.7475) - 0.0040, 0.0012), (1.249, -0.432, 0.7435), (1.503, 0.006, 0.7515), k=0.003)
    for x, y in TV_PERNOS:
        m.cil((x, y, 0.7435), (x, y, 0.7565), 0.0092, red=0.0012, k=0.005)
    ylle = (1.4560, -0.3850)
    m.cil((*ylle, 0.780), (*ylle, 0.8100), 0.0235, red=0.0015, k=0.006)
    # columnas de fijación de las bobinas y de la tapa superior
    for x, y in BOB_PERNOS:
        m.cil((x, y, 0.785), (x, y, 0.8050), 0.0068, red=0.001, k=0.004)
    m.cil((1.2980, -0.0500, 0.790), (1.2980, -0.0500, 0.8080), 0.0135, red=0.001, k=0.005)                    # asiento de la PCV
    m.tubo([(1.290, -0.3300, 0.7860), (1.262, -0.3300, 0.7860)], 0.0080, k=0.005, suave=False)               # respiradero
    m.combinar(hueco, '-', k=0.002, off=-0.0036)
    for x in (XA, XE):                                            # lugar de las puntas de los árboles
        m.cil((x, -0.008, Z_LEVAS), (x, 0.0058, Z_LEVAS), 0.0285, red=0.002, k=0.004)
        m.cil((x, -0.030, Z_LEVAS), (x, 0.0015, Z_LEVAS), 0.0236, red=0.002, op='-', k=0.003)
    for y in CIL_Y:                                               # pozos de bujía
        m.cil((XC, y, 0.7560), (XC, y, 0.8020), 0.0170, red=0.0015, k=0.003)
    for y in CIL_Y[:3]:                                           # tabiques antisalpique
        m.caja((XC, y + 0.045, 0.7850), (0.140, 0.0025, 0.014), 0.0005, k=0.002)
    cara = Pieza().caja((XC, -0.2, Z_RIEL + 0.0012 - 0.02), (0.5, 0.6, 0.04), 'aluminio', 0)
    h = Pieza()
    for y in CIL_Y:
        h.cil((XC, y, 0.74), (XC, y, 0.83), 0.0128, 'aluminio', bisel=0, segs=32)
    h.cil((*ylle, 0.76), (*ylle, 0.83), 0.0170, 'aluminio', bisel=0, segs=32)
    h.cil((1.2980, -0.0500, 0.77), (1.2980, -0.0500, 0.83), 0.0090, 'aluminio', bisel=0, segs=20)
    h.cil((1.25, -0.3300, 0.7860), (1.30, -0.3300, 0.7860), 0.0055, 'aluminio', bisel=0, segs=16)
    for x, y in TV_PERNOS:
        h.cil((x, y, 0.73), (x, y, 0.77), 0.0036, 'aluminio', bisel=0, segs=12)
    for x, y in BOB_PERNOS:
        h.cil((x, y, 0.793), (x, y, 0.82), 0.0027, 'aluminio', bisel=0, segs=10)
    colar(p, m, 'aluminio_fundido', 11000, cara, h)
    p.texto('SOLO ACEITE DE MOTOR', 0.0045, 'aluminio', marco_xy((1.4120, -0.4080, 0.8024), (1, 0, 0), (0, 0, 1)), 0.0008)
    # junta perimetral y retenes de los pozos
    p.prisma(_agrandar(P, 0.0038), 0.0016, 'goma', marco((0, 0, Z_RIEL + 0.0005)), bisel=0.0003, seg=1, huecos=[_agrandar(P, -0.0015)])
    for y in CIL_Y:
        p.torno([(0.0120, 0.7520), (0.0168, 0.7520), (0.0168, 0.7562), (0.0140, 0.7575), (0.0120, 0.7560)], 'goma', (XC, y, 0), segs=28, cerrado=True)
    for x, y in TV_PERNOS:
        p.torno([(0.0040, 0.7566), (0.0085, 0.7566), (0.0085, 0.7590), (0.0040, 0.7590)], 'goma', (x, y, 0), segs=20, cerrado=True)
        p.tornillo((x, y, 0.7592), (0, 0, 1), 6, 0.022, 'brida', par=8, nombre='Perno de la tapa de la culata')
    # tapa de llenado de aceite
    with p.en(marco((*ylle, 0.8105), (0, 0, 1), 25)):
        p.torno([(0.012, -0.012), (0.0165, -0.012), (0.0165, 0.0), (0.0245, 0.0), (0.0255, 0.0012), (0.0255, 0.0085), (0.0240, 0.0105), (0.0205, 0.0110), (0.0195, 0.0095), (0, 0.0095)], 'plastico_liso', segs=48)
        p.torno([(0.0170, -0.0018), (0.0235, -0.0018), (0.0235, 0.0), (0.0170, 0.0)], 'goma', segs=36, cerrado=True)
        p.caja((0, 0, 0.0155), (0.0440, 0.0085, 0.0145), 'plastico_liso', 0.0030)
        for i in range(18):
            with p.en(Matrix.Rotation(2 * PI * i / 18, 4, 'Z')):
                p.caja((0.0255, 0, 0.0050), (0.0016, 0.0030, 0.0070), 'plastico_liso', 0.0006, seg=1)
        for s in (1, -1):
            p.texto('ACEITE' if s > 0 else '5W-30', 0.0042, 'impreso_blanco', marco((0, s * 0.0120, 0.0096), (0, 0, 1), 0), 0.0003)
    # válvula PCV y su manguera corta, y pico del respiradero
    q = V(1.2980, -0.0500, 0.8080)
    p.torno([(0, 0), (0.0130, 0), (0.0135, 0.0015), (0.0120, 0.0040), (0.0088, 0.0050), (0.0085, 0.0170), (0, 0.0180)], 'goma', q, segs=28)
    p.cil(q + V(0, 0, 0.014), q + V(0, 0, 0.026), 0.0070, 'plastico_liso', segs=6)
    p.tubo([q + V(0, 0, 0.020), q + V(-0.004, 0.0, 0.0285), q + V(-0.012, 0, 0.0310), q + V(-0.026, 0, 0.0310)], 0.0052, 'plastico_liso', segs=14, paso=0.004)
    p.cano((1.2650, -0.3300, 0.7860), (1.2460, -0.3300, 0.7860), 0.0066, 0.0050, 'zincado')
    p.torno([(0.0050, 0.0), (0.0074, 0.001), (0.0066, 0.003), (0.0050, 0.003)], 'zincado', (1.2480, -0.3300, 0.7860), (-1, 0, 0), segs=20, cerrado=True)
    # grampas del mazo sobre el lomo de admisión
    for y in (-0.300, -0.200, -0.110):
        p.caja((1.3020, y, 0.8052), (0.012, 0.016, 0.0020), 'zincado', 0.0006)


BOB_PERNOS = [(1.4020, -0.3080), (1.4020, -0.0920), (1.3480, -0.2700), (1.3480, -0.1300)]


def _agrandar(poli, d):
    """Corre un polígono hacia afuera (d > 0) por las bisectrices."""
    n = len(poli)
    ar = sum(poli[i][0] * poli[(i + 1) % n][1] - poli[(i + 1) % n][0] * poli[i][1] for i in range(n))
    s = 1 if ar > 0 else -1
    out = []
    for i in range(n):
        a, b, c = V(*poli[i - 1]), V(*poli[i]), V(*poli[(i + 1) % n])
        if (b - a).length < 1e-7 or (c - b).length < 1e-7:
            continue
        e1, e2 = (b - a).normalized(), (c - b).normalized()
        n1, n2 = V(e1.y, -e1.x) * s, V(e2.y, -e2.x) * s
        q = (n1 + n2)
        q = q / max(q.dot(n1), 0.3)
        out.append((b.x + q.x * d, b.y + q.y * d))
    return out


# ------------------------------------------------------------------ poleas y correas
Y_CA, Y_CB = -0.4555, -0.4735                                    # planos de la correa del generador y de la del compresor
PASO_V = 0.00356                                                 # paso de los nervios de la correa (perfil PK)
R_CIG, R_BOMBA, R_GEN, R_COMP, R_LOCO = 0.0700, 0.0510, 0.0280, 0.0560, 0.0270


def garganta(r, yc, n=4):
    """Tramo de perfil (radio, altura) con n canales en V centrados en yc."""
    y0 = yc - PASO_V * n / 2
    q = [(r + 0.0016, y0 - 0.0012), (r + 0.0016, y0 - 0.0004)]
    for i in range(n):
        q += [(r, y0 + PASO_V * i + 0.0003), (r - 0.0026, y0 + PASO_V * (i + 0.5) - 0.0003), (r - 0.0026, y0 + PASO_V * (i + 0.5) + 0.0003), (r, y0 + PASO_V * (i + 1) - 0.0003)]
    return q + [(r + 0.0016, y0 + PASO_V * n + 0.0004), (r + 0.0016, y0 + PASO_V * n + 0.0012)]


def correa(p, poleas, y, n=4):
    """Correa de n nervios que abraza por afuera las poleas (x, z, radio), dadas en orden antihorario en (x, z)."""
    N = len(poleas)
    tang = []
    for i in range(N):
        x0, z0, r0 = poleas[i]
        x1, z1, r1 = poleas[(i + 1) % N]
        d = math.hypot(x1 - x0, z1 - z0)
        a = math.atan2(z1 - z0, x1 - x0)
        tang.append(a - math.acos((r0 - r1) / d))                # ángulo de la normal del tramo recto
    c, u = [], []
    for i in range(N):
        x, z, r = poleas[i]
        a0, a1 = tang[i - 1], tang[i]
        while a1 < a0:
            a1 += 2 * PI
        k = max(2, int((a1 - a0) / math.radians(9)) + 1)
        for j in range(k + 1):
            a = a0 + (a1 - a0) * j / k
            c.append((x + r * math.cos(a), z + r * math.sin(a)))
            u.append((math.cos(a), math.sin(a)))
    y0 = y - PASO_V * n / 2
    s = [(y0, 0.0020), (y0, -0.0002)]
    for i in range(n):
        s += [(y0 + PASO_V * (i + 0.5) - 0.0005, -0.0022), (y0 + PASO_V * (i + 0.5) + 0.0005, -0.0022), (y0 + PASO_V * (i + 1), -0.0002)]
    s += [(y0 + PASO_V * n, 0.0020)]
    p.loft([[(a + v[0] * h, yy, b + v[1] * h) for yy, h in s] for (a, b), v in zip(c, u)], 'correa', anillo=True)


def correas(p):
    """Polea del cigüeñal con amortiguador de torsión, polea de la bomba, tensor y las dos correas."""
    # correas
    with p.parte('correa_1'):
        correa(p, [(XC, ZC, R_CIG), (*B_AGUA, R_BOMBA), (*GEN, R_GEN)], Y_CA)
    with p.parte('correa_2'):
        correa(p, [(XC, ZC, R_CIG), (*COMP, R_COMP), (*LOCO, R_LOCO)], Y_CB)
    # polea del cigüeñal: aro ranurado, anillo de goma y cubo con ventanas
    with p.parte('polea_ciguenal'):
        with p.en(marco_xy((XC, 0, ZC), (1, 0, 0), (0, 1, 0))):
            g = garganta(R_CIG, Y_CB) + garganta(R_CIG, Y_CA)
            p.torno([(0.0570, -0.4830)] + [(R_CIG - 0.0006, -0.4835)] + g + [(R_CIG, -0.4466), (0.0570, -0.4466)], 'acero_negro', segs=52, cerrado=True)
            p.torno([(0.0530, -0.4822), (0.0570, -0.4822), (0.0570, -0.4474), (0.0530, -0.4474)], 'goma', segs=56, cerrado=True)
            a = Pieza().torno([(0.0144, -0.4870), (0.0225, -0.4870), (0.0235, -0.4860), (0.0240, -0.4740), (0.0440, -0.4710), (0.0465, -0.4830), (0.0530, -0.4830), (0.0530, -0.4466), (0.0455, -0.4466),
                               (0.0430, -0.4640), (0.0250, -0.4650), (0.0245, -0.4440), (0.0180, -0.4400), (0.0180, -0.4330), (0.0144, -0.4330)], 'hierro_fundido', segs=56, cerrado=True)
            c = Pieza()
            for k in range(5):
                x, y = pol(0.0342, 72 * k + 18)
                c.cil((x, y, -0.50), (x, y, -0.45), 0.0066, 'hierro_fundido', bisel=0, segs=18)
            p.booleana(a, c)
            for k in range(2):                                       # roscas del extractor
                p.torno([(0.0030, 0), (0.0046, 0), (0.0046, 0.0008), (0.0030, 0.0008)], 'acero', (*pol(0.0290, 90 + 180 * k), -0.4745), segs=12, cerrado=True)
            p.torno([(0.0066, -0.4900), (0.0165, -0.4900), (0.0165, -0.4871), (0.0066, -0.4871)], 'zincado', segs=28, cerrado=True)
            # marca de encendido: entalla con pintura
            p.caja((*pol(R_CIG + 0.0008, 104), -0.4466), (0.0030, 0.0022, 0.0030), 'plastico_blanco', 0.0004, Matrix.Rotation(math.radians(104), 3, 'Z'), seg=1)
            p.caja((*pol(R_CIG + 0.0008, 96), -0.4466), (0.0030, 0.0022, 0.0030), 'plastico_amarillo', 0.0004, Matrix.Rotation(math.radians(96), 3, 'Z'), seg=1)
    p.tornillo((XC, -0.4901, ZC), (0, -1, 0), 14, 0.045, 'brida', 'acero_negro', par=150, nombre='Perno de la polea del cigüeñal')
    # polea estampada de la bomba de agua
    bx, bz = B_AGUA
    with p.parte('polea_agua'):
        with p.en(marco_xy((bx, 0, bz), (1, 0, 0), (0, 1, 0))):
            g = garganta(R_BOMBA, Y_CA)
            pr = [(0.0090, -0.4482), (0.0220, -0.4482), (0.0270, -0.4500), (0.0340, -0.4600), (0.0400, -0.4632), (R_BOMBA - 0.0020, -0.4642)] + g + [(R_BOMBA + 0.0004, -0.4470), (R_BOMBA - 0.0050, -0.4482), (R_BOMBA - 0.0050, -0.4612),
                 (0.0410, -0.4606), (0.0360, -0.4580), (0.0285, -0.4478), (0.0225, -0.4458), (0.0090, -0.4458)]
            a = Pieza().torno(pr, 'acero_negro', segs=60, cerrado=True)
            p.sumar(a)
            for k in range(4):
                p.tornillo((*pol(0.0160, 45 + 90 * k), -0.4483), (0, 0, -1), 6, 0.012, 'brida', nombre='Perno de la polea de la bomba de agua')
    # tensor del compresor: polea loca con rodamiento sobre un carro y tornillo de ajuste
    lx, lz = LOCO
    with p.en(marco_xy((lx, 0, lz), (1, 0, 0), (0, 1, 0))):
        with p.parte('polea_tensor'):
            g = garganta(R_LOCO, Y_CB)
            p.torno([(0.0175, -0.4822)] + g + [(0.0175, -0.4648)], 'acero_negro', segs=40, cerrado=True)
            p.cano((0, 0, -0.4805), (0, 0, -0.4665), 0.0176, 0.0148, 'acero_pulido', segs=32)
        p.cano((0, 0, -0.4805), (0, 0, -0.4665), 0.0098, 0.0060, 'acero_pulido', segs=24)
        for z in (-0.4796, -0.4674):
            p.cano((0, 0, z - 0.0006), (0, 0, z + 0.0006), 0.0149, 0.0097, 'goma', bisel=0.0001, segs=32)
        p.cil((0, 0, -0.4665), (0, 0, -0.4430), 0.0090, 'zincado', segs=20)
    p.tornillo((lx, -0.4810, lz), (0, -1, 0), 10, 0.040, 'tuerca_brida', nombre='Tuerca de la polea tensora')
    # soporte de chapa en dos pestañas, con el carro y el tornillo largo
    q = redondear([(1.4620, 0.4020), (1.4960, 0.3960), (1.5200, 0.4150), (1.5200, 0.5000), (1.4800, 0.5000), (1.4560, 0.4870)], 0.008, 4)
    p.prisma(q, 0.0040, 'acero_negro', marco_xy((0, -0.4410, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0008,
             huecos=[redondear([(lx - 0.0060, 0.4300), (lx + 0.0060, 0.4300), (lx + 0.0060, 0.4800), (lx - 0.0060, 0.4800)], 0.0058, 5)])
    p.caja((lx, -0.4530, 0.4985), (0.0300, 0.0260, 0.0040), 'acero_negro', 0.0010)
    p.caja((lx, -0.4500, lz), (0.0150, 0.0130, 0.0170), 'zincado', 0.0015)
    p.cil((lx, -0.4500, 0.4240), (lx, -0.4500, 0.4965), 0.0038, 'zincado', segs=10)
    p.tornillo((lx, -0.4500, 0.5005), (0, 0, 1), 8, 0.012, 'brida', nombre='Perno de ajuste de la correa del compresor')
    for x, z in ((1.4890, 0.4120), (1.4670, 0.4820)):            # separadores hasta los pernos de la tapa de distribución
        p.cil((x, -0.4310 if z < 0.45 else -0.4330, z), (x, -0.4392, z), 0.0085, 'zincado', segs=18)
        p.cil((x, -0.4170, z), (x, -0.4335, z), 0.0052, 'zincado', segs=6)
        p.tornillo((x, -0.4431, z), (0, -1, 0), 8, 0.014, 'brida', nombre='Perno del soporte del tensor')


# ------------------------------------------------------------------ generador
def conector_hembra(p, c, eje, x, w, h, L, mat='plastico_negro', vias=2):
    """Zócalo de conector: caja hueca con traba y terminales. eje: hacia dónde se enchufa; x: lado ancho."""
    M = marco_xy(c, x, eje)
    with p.en(M):
        ext, inn = rect(w, h, 0.0022, 3), rect(w - 0.0030, h - 0.0030, 0.0014, 3)
        p.loft([[(a, b, z) for a, b in q] for q, z in ((ext, 0), (ext, L - 0.0004), (rect(w - 0.0008, h - 0.0008, 0.002, 3), L), (inn, L), (inn, 0.0040))], mat)
        p.caja((0, h / 2 + 0.0009, L * 0.55), (w * 0.34, 0.0022, L * 0.32), mat, 0.0006, seg=1)
        for i in range(vias):
            t = (i - (vias - 1) / 2) * (w - 0.004) / vias
            p.caja((t, 0, L * 0.45), (0.0022, 0.0008, L * 0.62), 'cobre', 0.0002, seg=1)


def alternador(p):
    """Generador: tapas de aluminio con ventanas, estator laminado, bobinado de cobre, rotor de garras con
    ventiladores, tapa trasera plástica, borne B y conector del regulador; brazo de ajuste y pivote."""
    gx, gz = GEN
    M = marco_xy((gx, 0, gz), (1, 0, 0), (0, 1, 0))               # x adelante, z local = y del auto
    F = marco_xy((gx, 0, gz), (1, 0, 0), (0, 1, 0))
    Y0, Y1, Y2, Y3 = -0.4380, -0.3960, -0.3740, -0.3340          # tapa delantera, estator, tapa trasera

    def carcasa(ya, yb, cara, n):
        """Tapa en forma de copa entre ya y yb; cara = lado del rodamiento."""
        m = Masa((gx - 0.080, min(ya, yb) - 0.010, gz - 0.088), (gx + 0.080, max(ya, yb) + 0.010, gz + 0.088), 0.0014)
        a, b = (ya, yb)
        s = 1 if b > a else -1
        m.torno([(0, 0), (0.0440, 0), (0.0570, 0.0070), (0.0610, 0.0150), (0.0610, abs(b - a)), (0, abs(b - a))], (gx, a, gz), (0, s, 0), red=0.0005)
        m.torno([(0, 0.0045), (0.0420, 0.0045), (0.0530, 0.0105), (0.0572, 0.0170), (0.0572, 0.10), (0, 0.10)], (gx, a, gz), (0, s, 0), op='-', k=0.001)
        P = 2 * PI / n

        def ventana(r0, r1, h0, h1, frac):
            def f(X, Y, Z):
                x, z, h = X - gx, Z - gz, (Y - a) * s
                rho = np.hypot(x, z)
                t = np.abs(np.mod(np.arctan2(z, x), P) - P / 2) * rho
                q = np.maximum(np.maximum(np.abs(rho - (r0 + r1) / 2) - (r1 - r0) / 2, np.abs(h - (h0 + h1) / 2) - (h1 - h0) / 2), t - (P * rho) * frac / 2)
                return q
            lo = (gx - 0.07, min(a, a + s * h1) - 0.002, gz - 0.07)
            hi = (gx + 0.07, max(a, a + s * h1) + 0.002, gz + 0.07)
            m.op(f, lo, hi, '-', 0.001)
        ventana(0.0225, 0.0420, -0.01, 0.012, 0.60)              # aberturas de la cara
        ventana(0.0500, 0.0700, 0.0130, abs(b - a) - 0.0085, 0.55)     # ranuras del contorno
        m.cil((gx, a - s * 0.004, gz), (gx, a + s * 0.014, gz), 0.0215, red=0.002, k=0.003)
        for k in range(4):                                        # columnas de los tornillos pasantes
            x, z = pol(0.0600, 45 + 90 * k)
            m.cil((gx + x, a + s * 0.010, gz + z), (gx + x, b, gz + z), 0.0070, red=0.001, k=0.004)
        return m
    m = carcasa(Y0, Y1, -1, 20)
    # orejas de pivote (abajo) y de ajuste (arriba)
    m.cil((G_PIV[0], -0.4420, G_PIV[1]), (G_PIV[0], -0.4040, G_PIV[1]), 0.0125, k=0.008)
    m.cil((gx + (G_PIV[0] - gx) * 0.7, -0.420, gz + (G_PIV[1] - gz) * 0.7), (G_PIV[0], -0.420, G_PIV[1]), 0.0110, k=0.006)
    m.cil((G_AJU[0], -0.4240, G_AJU[1]), (G_AJU[0], -0.4040, G_AJU[1]), 0.0115, k=0.008)
    m.cil((gx + (G_AJU[0] - gx) * 0.7, -0.413, gz + (G_AJU[1] - gz) * 0.7), (G_AJU[0], -0.413, G_AJU[1]), 0.0095, k=0.006)
    c = Pieza()
    c.cil((gx, -0.46, gz), (gx, -0.41, gz), 0.0095, 'aluminio', bisel=0, segs=24)
    c.cil((G_PIV[0], -0.46, G_PIV[1]), (G_PIV[0], -0.39, G_PIV[1]), 0.0052, 'aluminio', bisel=0, segs=14)
    c.cil((G_AJU[0], -0.46, G_AJU[1]), (G_AJU[0], -0.39, G_AJU[1]), 0.0045, 'aluminio', bisel=0, segs=14)
    colar(p, m, 'aluminio_fundido', 5400, c)
    m = carcasa(Y3, Y2, 1, 20)
    c = Pieza().cil((gx, -0.36, gz), (gx, -0.31, gz), 0.0080, 'aluminio', bisel=0, segs=20)
    colar(p, m, 'aluminio_fundido', 4100, c)
    with p.en(F):
        for i in range(6):                                        # paquete de chapas del estator
            z = Y1 + (Y2 - Y1) * (i + 0.5) / 6
            p.torno([(0.0500, z - 0.0017), (0.0606, z - 0.0017), (0.0612, z), (0.0606, z + 0.0017), (0.0500, z + 0.0017)], 'acero_estampado', segs=44, cerrado=True)
        for z0, s in ((Y1, -1), (Y2, 1)):                         # cabezas del bobinado
            for j in range(2):
                n = 72
                pts = [((0.0490 + 0.0030 * j) * math.cos(2 * PI * i / n), (0.0490 + 0.0030 * j) * math.sin(2 * PI * i / n), z0 + s * (0.0060 + 0.0050 * math.sin(PI * i + j * 0) * (1 if i % 2 else -1) * 0 + (0.0070 if i % 2 else 0.0010))) for i in range(n)]
                p.barrido(circulo(0.0020, 5), pts, 'cobre', cerrado=True)
        with p.parte('rotor'):
            # rotor: dos garras de seis polos, bobina de campo, ventiladores y eje
            for s, z0 in ((-1, Y1 + 0.0030), (1, Y2 - 0.0030)):
                p.torno([(0.0090, -0.003), (0.0400, -0.003), (0.0440, 0.0), (0.0400, 0.003), (0.0090, 0.003)], 'acero_negro', (0, 0, z0), segs=36, cerrado=True)
                for k in range(6):
                    with p.en(Matrix.Rotation(2 * PI * (k + (0.5 if s > 0 else 0)) / 6, 4, 'Z')):
                        v = [(0.0475, -0.0130, z0), (0.0475, 0.0130, z0), (0.0482, 0.0045, z0 - s * 0.0200), (0.0482, -0.0045, z0 - s * 0.0200),
                             (0.0400, -0.0130, z0), (0.0400, 0.0130, z0), (0.0440, 0.0045, z0 - s * 0.0200), (0.0440, -0.0045, z0 - s * 0.0200)]
                        p.agregar(v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (2, 6, 7, 3), (0, 4, 5, 1)], 'acero_negro')
                z = z0 + s * 0.0050
                p.torno([(0.0100, z - 0.0005), (0.0330, z - 0.0005), (0.0330, z + 0.0005), (0.0100, z + 0.0005)], 'zincado', segs=30, cerrado=True)
                for k in range(11):                                  # paletas del ventilador
                    a = 360 * k / 11 + (k % 3) * 4
                    x, y = pol(0.0360, a)
                    p.caja((x, y, z + s * 0.0050), (0.0150, 0.0009, 0.0100), 'zincado', 0.0002, Matrix.Rotation(math.radians(a + 38), 3, 'Z'), seg=1)
            p.torno([(0.012, Y1 + 0.004), (0.0380, Y1 + 0.004), (0.0380, Y2 - 0.004), (0.012, Y2 - 0.004)], 'cobre', segs=30, cerrado=True)
            p.cil((0, 0, -0.4640), (0, 0, -0.3180), 0.0080, 'acero_pulido', segs=20)
            p.cano((0, 0, -0.4410), (0, 0, -0.4290), 0.0190, 0.0080, 'acero_pulido', segs=32)
        # polea con sus canales y la tuerca
        with p.parte('polea_alternador'):
            g = garganta(R_GEN, Y_CA)
            p.torno([(0.0078, -0.4640), (0.0190, -0.4640), (0.0205, -0.4650), (R_GEN - 0.001, -0.4650)] + g + [(R_GEN - 0.001, -0.4470), (0.0140, -0.4470), (0.0130, -0.4425), (0.0078, -0.4425)], 'acero_negro', segs=48, cerrado=True)
        p.tornillo((0, 0, -0.4641), (0, 0, -1), 15, 0.012, 'tuerca', par=111, nombre='Tuerca de la polea del generador')
        for k in range(4):
            p.tornillo((*pol(0.0600, 45 + 90 * k), Y3 - 0.0098 + 0.0), (0, 0, 1), 5, 0.080, 'hex', nombre='Tornillo pasante del generador')
    # tapa trasera plástica con rejilla
    m = Masa((gx - 0.066, -0.336, gz - 0.066), (gx + 0.066, -0.286, gz + 0.066), 0.0014)
    m.torno([(0, 0), (0.0540, 0), (0.0540, 0.0200), (0.0480, 0.0290), (0.0300, 0.0320), (0, 0.0320)], (gx, -0.3300, gz), (0, 1, 0), red=0.0010)
    m.caja((gx + 0.020, -0.3080, gz + 0.038), (0.044, 0.030, 0.032), 0.005, k=0.005)
    m.vaciar(0.0022)
    m.caja((gx, -0.3340, gz), (0.14, 0.010, 0.14), 0.0005, op='-', k=0)

    def rejas(X, Y, Z):
        x, z = X - gx, Z - gz
        rho = np.hypot(x, z)
        P = 2 * PI / 28
        t = np.abs(np.mod(np.arctan2(z, x), P) - P / 2) * rho
        return np.maximum(np.maximum(np.abs(rho - 0.0330) - 0.0105, t - 0.0017), np.maximum(-0.315 - Y, z - 0.012))
    m.op(rejas, (gx - 0.05, -0.316, gz - 0.05), (gx + 0.05, -0.285, gz + 0.02), '-', 0.0005)
    colar(p, m, 'plastico_negro', 4100)
    p.torno([(0, 0), (0.0110, 0), (0.0110, 0.0040), (0.0070, 0.0060), (0, 0.0060)], 'plastico_negro', (gx, -0.2985, gz), (0, 1, 0), segs=24)
    for a in (200, 320, 85):
        x, z = pol(0.0440, a)
        p.tornillo((gx + x, -0.3015 + (0.002 if a == 85 else 0), gz + z), (0, 1, 0), 5, 0.012, 'brida', par=4.5, nombre='Tuerca de la cubierta trasera')
    # borne B+ y zócalo del regulador
    q = V(gx + 0.034, -0.2920, gz + 0.040)
    p.torno([(0.0030, -0.006), (0.0085, -0.006), (0.0085, 0.0), (0.0065, 0.0020), (0.0030, 0.0020)], 'plastico_marron', q, (0, 1, 0), segs=20, cerrado=True)
    p.cil(q, q + V(0, 0.0170, 0), 0.0030, 'cobre', segs=12)
    p.tornillo(q + V(0, 0.0045, 0), (0, 1, 0), 6, 0.010, 'tuerca_brida', par=6, nombre='Tuerca del terminal B del generador')
    conector_hembra(p, (gx + 0.006, -0.2950, gz + 0.040), (0, 1, 0.0), (1, 0, 0), 0.0190, 0.0130, 0.0170, vias=3)
    # brazo de ajuste ranurado y soporte del pivote al bloque
    ax, az = G_AJU
    bx, bz = 1.2790, 0.6690
    d = V(bx - ax, bz - az)
    L, a = d.length, math.degrees(math.atan2(d.y, d.x))
    B = marco_xy((ax, -0.4275, az), (d.x, 0, d.y), (0, -1, 0))
    p.prisma(redondear([(-0.012, -0.011), (L + 0.011, -0.011), (L + 0.011, 0.011), (-0.012, 0.011)], 0.0108, 6), 0.0040, 'zincado', B, bisel=0.0008, huecos=[redondear([(-0.0045, -0.0045), (0.060, -0.0045), (0.060, 0.0045), (-0.0045, 0.0045)], 0.0044, 4)])
    p.cano((bx, -0.4252, bz), (bx, -0.4110, bz), 0.0085, 0.0045, 'zincado', segs=18)
    p.tornillo((ax, -0.4297, az), (0, -1, 0), 8, 0.028, 'brida', par=23, nombre='Perno de ajuste del generador')
    p.tornillo((bx, -0.4297, bz), (0, -1, 0), 8, 0.030, 'brida', nombre='Perno del brazo de ajuste')
    px_, pz_ = G_PIV
    m = Masa((px_ - 0.022, -0.402, 0.385), (1.300, -0.285, 0.470), 0.0016)
    m.cil((px_, -0.4030, pz_), (px_, -0.3600, pz_), 0.0125, red=0.0015)
    m.tubo([(px_, -0.3810, pz_), (1.250, -0.345, 0.432), (1.2860, -0.3150, 0.4400)], 0.0110, 0.006, (0, 0, 1), k=0.006)
    m.caja((1.2840, -0.3200, 0.4400), (0.0120, 0.050, 0.034), 0.003, k=0.006)
    c = Pieza().caja((1.3040, -0.32, 0.44), (0.0400 - 0.0002, 0.2, 0.2), 'aluminio', 0)
    c2 = Pieza().cil((px_, -0.42, pz_), (px_, -0.35, pz_), 0.0052, 'aluminio', bisel=0, segs=14)
    colar(p, m, 'aluminio_fundido', 2200, c, c2)
    p.tornillo((px_, -0.4422, pz_), (0, -1, 0), 10, 0.095, 'brida', par=50, nombre='Perno pivote del generador')
    for y in (-0.3000, -0.3360):
        p.tornillo((1.2775, y, 0.4400), (-1, 0, 0), 8, 0.030, 'brida', nombre='Perno del soporte del generador')


G_PIV = (GEN[0] + 0.030, GEN[1] - 0.0665)
G_AJU = (GEN[0] - 0.004, GEN[1] + 0.0715)


# ------------------------------------------------------------------ compresor del A/C
def compresor_ac(p):
    """Compresor con embrague magnético, cuatro orejas de fijación, bocas de succión y descarga."""
    x0, z0 = COMP
    ya, yb = -0.4460, -0.3060
    m = Masa((1.470, -0.462, z0 - 0.080), (1.625, -0.250, z0 + 0.090), 0.0017)
    m.cil((x0, ya, z0), (x0, yb, z0), 0.0560, red=0.008)
    m.cil((x0, -0.4600, z0), (x0, ya + 0.010, z0), 0.0280, red=0.002, k=0.006)
    for y in (-0.4180, -0.3560):                                  # uniones entre tapas y cuerpo
        m.torno([(0.030, -0.0042), (0.0600, -0.0042), (0.0600, 0.0042), (0.030, 0.0042)], (x0, y, z0), (0, 1, 0), red=0.0008, k=0.003)
        for k in range(6):
            x, z = pol(0.0575, 60 * k + 30)
            m.cil((x0 + x, y - 0.014, z0 + z), (x0 + x, y + 0.012, z0 + z), 0.0068, red=0.001, k=0.004)
    for y in (-0.3990, -0.3870, -0.3750):
        m.torno([(0.030, -0.0012), (0.0590, -0.0012), (0.0590, 0.0012), (0.030, 0.0012)], (x0, y, z0), (0, 1, 0), red=0.0006, k=0.002)
    for y, z in OREJAS_AC:
        m.cil((1.4800, y, z), (1.6000, y, z), 0.0098, red=0.0015, k=0.008)
        m.caja((x0 - 0.012, y, (z + z0) / 2), (0.080, 0.0080, abs(z - z0)), 0.002, k=0.006)
    m.caja((1.5830, -0.3140, 0.3980), (0.0320, 0.1130, 0.0230), 0.005, k=0.008)                          # bloque de bocas
    m.prisma([(-0.330, 0.330), (-0.300, 0.330), (-0.262, 0.392), (-0.330, 0.392)], 1.5790, 1.5870, 'x', red=0.002, k=0.005)
    for x, y in BOCAS_AC:
        m.cil((x, y, 0.4000), (x, y, 0.4130), 0.0135, red=0.0015, k=0.004)
    m.cil((x0 + 0.020, -0.3080, z0 - 0.018), (x0 + 0.020, -0.2990, z0 - 0.018), 0.0110, k=0.004)              # válvula de alivio
    c, d = Pieza(), Pieza()
    for y, z in OREJAS_AC:
        c.cil((1.46, y, z), (1.62, y, z), 0.0045, 'aluminio', bisel=0, segs=14)
    for x, y in BOCAS_AC:
        d.cil((x, y, 0.3990), (x, y, 0.43), 0.0075, 'aluminio', bisel=0, segs=20)
    colar(p, m, 'aluminio_fundido', 6200, c, d)
    for y in (-0.4180, -0.3560):
        for k in range(6):
            x, z = pol(0.0575, 60 * k + 30)
            p.tornillo((x0 + x, y + 0.0120, z0 + z), (0, 1, 0), 6, 0.024, 'allen', nombre='Tornillo de la carcasa del compresor')
    for y, z in OREJAS_AC:
        p.tornillo((1.6000, y, z), (1, 0, 0), 8, 0.120, 'brida', nombre='Perno de montaje del compresor')
    p.tornillo((x0 + 0.020, -0.2990, z0 - 0.018), (0, 1, 0), 10, 0.010, 'hex', nombre='Válvula de descarga del compresor')
    # bobina fija, polea ranurada con pistas de fricción y plato del embrague
    with p.en(marco_xy((x0, 0, z0), (1, 0, 0), (0, 1, 0))):
        p.torno([(0.0290, -0.4600), (0.0445, -0.4600), (0.0445, -0.4470), (0.0290, -0.4470)], 'cobre', segs=40, cerrado=True, red=0.001)
        with p.parte('polea_ac'):
            g = garganta(R_COMP, Y_CB)
            p.torno([(0.0270, -0.4835), (0.0470, -0.4835), (0.0478, -0.4838), (R_COMP - 0.001, -0.4838)] + g + [(R_COMP - 0.001, -0.4640), (0.0480, -0.4640), (0.0480, -0.4770), (0.0290, -0.4770), (0.0290, -0.4620), (0.0270, -0.4620)], 'acero_negro', segs=56, cerrado=True)
            for r in (0.0330, 0.0410):
                p.torno([(r, -0.4838), (r + 0.0045, -0.4838), (r + 0.0045, -0.4830), (r, -0.4830)], 'acero_pulido', segs=48, cerrado=True)
        p.cano((0, 0, -0.4825), (0, 0, -0.4640), 0.0271, 0.0225, 'acero_pulido', segs=36)
        z = -0.4870
        a = Pieza().prisma(circulo(0.0470, 56), 0.0036, 'acero_estampado', marco((0, 0, z)), bisel=0.0006, huecos=[circulo(0.0200, 32)])
        c = Pieza()
        for k in range(3):
            c.prisma([pol(r, a_ + 120 * k) for r, a_ in ((0.0290, 15), (0.0290, 45), (0.0290, 75), (0.0345, 75), (0.0345, 45), (0.0345, 15))], 0.02, 'acero_estampado', marco((0, 0, z)), bisel=0)
        p.booleana(a, c)
        # estrella de tres brazos con ballestas y remaches
        est = []
        for k in range(3):
            est += [pol(0.0430, 120 * k - 11), pol(0.0430, 120 * k + 11), pol(0.0200, 120 * k + 60)]
        p.prisma(redondear(est, 0.005, 4), 0.0022, 'zincado', marco((0, 0, z - 0.0032)), bisel=0.0005)
        p.torno([(0, z - 0.0100), (0.0085, z - 0.0100), (0.0150, z - 0.0070), (0.0160, z - 0.0043), (0, z - 0.0043)][::-1], 'zincado', segs=28)
        for k in range(3):
            for r, a_ in ((0.0370, 0), (0.0215, 30), (0.0215, -30)):
                x, y = pol(r, 120 * k + a_)
                p.torno([(0, z - 0.0062), (0.0022, z - 0.0060), (0.0034, z - 0.0048), (0.0034, z - 0.0042), (0, z - 0.0042)][::-1], 'acero_pulido', (x, y, 0), segs=12)
        p.tornillo((0, 0, z - 0.0100), (0, 0, -1), 6, 0.020, 'brida', par=15, nombre='Perno de la placa del inducido')
    # cable de la bobina con su conector
    q = V(x0 - 0.030, -0.4480, z0 + 0.040)
    p.tubo([q, q + V(-0.012, 0.010, 0.022), q + V(-0.008, 0.035, 0.036), q + V(0.002, 0.050, 0.040)], 0.0028, 'corrugado', segs=8, paso=0.006)
    conector_hembra(p, q + V(0.002, 0.050, 0.040), (0.25, 1, 0.1), (1, 0, 0), 0.0120, 0.0100, 0.0170, 'plastico_gris', 1)
    # placa de montaje fundida contra el bloque
    m = Masa((1.464, -0.398, 0.276), (1.492, -0.296, 0.400), 0.0016)
    m.prisma(redondear([(-0.392, 0.281), (-0.300, 0.281), (-0.300, 0.396), (-0.392, 0.396)], 0.011), 1.4705, 1.4798, 'x', red=0.0015)
    m.prisma(redondear([(-0.372, 0.302), (-0.320, 0.302), (-0.320, 0.366), (-0.372, 0.366)], 0.010), 1.46, 1.50, 'x', red=0.001, op='-', k=0.002)
    c = Pieza()
    for y, z in OREJAS_AC:
        c.cil((1.46, y, z), (1.50, y, z), 0.0045, 'aluminio', bisel=0, segs=14)
    cc = Pieza().caja((1.4600, -0.35, 0.33), (0.0214, 0.2, 0.2), 'aluminio', 0)
    colar(p, m, 'aluminio_fundido', 1500, cc, c)
    # tapas de las bocas y rótulo
    p.prisma(rect(0.040, 0.020, 0.001), 0.0004, 'etiqueta_blanca', marco_xy((x0 + 0.0600, -0.3870, z0 + 0.0), (0, 1, 0), (1, 0, 0)), bisel=0.0001, seg=1)
    p.texto('R134a', 0.0065, 'plastico_negro', marco_xy((x0 + 0.0603, -0.3870, z0 + 0.0035), (0, 1, 0), (1, 0, 0)), 0.0002)
    p.texto('ACEITE PAG', 0.0036, 'plastico_negro', marco_xy((x0 + 0.0603, -0.3870, z0 - 0.0050), (0, 1, 0), (1, 0, 0)), 0.0002)


OREJAS_AC = [(-0.3800, COMP[1] + 0.0480), (-0.3200, COMP[1] + 0.0480), (-0.3800, COMP[1] - 0.0460), (-0.3200, COMP[1] - 0.0460)]
BOCAS_AC = [(1.5850, -0.3300), (1.5850, -0.2700)]      # succión y descarga (x, y)


# ------------------------------------------------------------------ motor de arranque
def arranque(p):
    """Motor de arranque con reductora: carcasa delantera fundida, cuerpo de acero, solenoide, bornes y piñón."""
    x0, z0 = ARR
    sx, sz = x0 - 0.0240, z0 + 0.0550                             # solenoide
    yb = 0.0060                                                   # cara de apoyo en la brida de la caja
    m = Masa((x0 - 0.075, -0.048, z0 - 0.070), (x0 + 0.060, 0.036, z0 + 0.095), 0.0015)
    m.cil((x0, -0.0420, z0), (x0, yb, z0), 0.0375, red=0.004)
    m.cil((x0, yb - 0.004, z0), (x0, 0.0330, z0), 0.0300, 0.0250, red=0.003, k=0.004)
    m.cil((sx, -0.0420, sz), (sx, -0.0080, sz), 0.0275, red=0.006, k=0.010)
    for dx, dz in ARR_OREJAS:
        m.cil((x0 + dx, yb - 0.0120, z0 + dz), (x0 + dx, yb, z0 + dz), 0.0125, red=0.001, k=0.008)
        m.caja((x0 + dx * 0.65, yb - 0.0060, z0 + dz * 0.65), (abs(dx) * 0.8 + 0.016, 0.012, abs(dz) * 0.8 + 0.016), 0.003, k=0.006)
    for a in (0, 90, 180, 270):
        x, z = pol(0.036, a + 45)
        m.cil((x0 + x, -0.040, z0 + z), (x0 + x * 0.75, 0.004, z0 + z * 0.75), 0.0028, k=0.004)
    c = Pieza()
    v = Pieza().caja((x0 + 0.020, 0.0200, z0 - 0.010), (0.045, 0.0220, 0.040), 'aluminio', 0.002, seg=1)       # ventana del piñón
    h = Pieza().cil((x0, 0.0085, z0), (x0, 0.030, z0), 0.0215, 'aluminio', bisel=0, segs=32)
    o = Pieza()
    for dx, dz in ARR_OREJAS:
        o.cil((x0 + dx, -0.03, z0 + dz), (x0 + dx, 0.02, z0 + dz), 0.0052, 'aluminio', bisel=0, segs=14)
    colar(p, m, 'aluminio_fundido', 5600, v, h, o)
    # piñón con dientes y rueda libre
    n, dien = 9, []
    for i in range(n):
        for r, da in ((0.0105, -13), (0.0148, -6), (0.0148, 6), (0.0105, 13)):
            dien.append(pol(r, 360 * i / n + da))
    p.prisma(dien, 0.0130, 'acero', marco_xy((x0, 0.0195, z0), (1, 0, 0), (0, -1, 0)), bisel=0.0005, seg=1)
    p.torno([(0, 0.0080), (0.0190, 0.0080), (0.0200, 0.0090), (0.0200, 0.0120), (0.0125, 0.0128), (0, 0.0128)], 'acero_negro', (x0, 0, z0), (0, 1, 0), segs=32)
    p.cil((x0, 0.0060, z0), (x0, 0.0300, z0), 0.0060, 'acero_pulido', segs=16)
    # cuerpo (yugo) con polo soldado, tapa trasera y tornillos pasantes
    p.torno([(0, -0.1240), (0.0350, -0.1240), (0.0362, -0.1228), (0.0362, -0.0432), (0.0350, -0.0422), (0, -0.0422)], 'acero_negro', (x0, 0, z0), (0, 1, 0), segs=52)
    p.torno([(0.0360, -0.0450), (0.0380, -0.0440), (0.0380, -0.0418), (0.0360, -0.0412)], 'acero_negro', (x0, 0, z0), (0, 1, 0), segs=48, cerrado=True)
    m = Masa((x0 - 0.045, -0.152, z0 - 0.045), (x0 + 0.045, -0.118, z0 + 0.045), 0.0014)
    m.torno([(0, 0), (0.0260, 0), (0.0345, 0.0055), (0.0372, 0.0120), (0.0372, 0.0215), (0, 0.0215)], (x0, -0.1450, z0), (0, 1, 0), red=0.0008)
    m.cil((x0, -0.1500, z0), (x0, -0.1400, z0), 0.0125, red=0.002, k=0.003)
    for s in (1, -1):
        x, z = pol(0.0290 * s, 35)
        m.cil((x0 + x, -0.1475, z0 + z), (x0 + x, -0.1300, z0 + z), 0.0065, red=0.001, k=0.003)
    for a in range(0, 360, 45):
        x, z = pol(0.022, a)
        m.caja((x0 + x, -0.1455, z0 + z), (0.014, 0.004, 0.0022), 0.0006, k=0.002, rot=Matrix.Rotation(math.radians(-a), 3, 'Y'))
    colar(p, m, 'aluminio_fundido', 2200)
    for s in (1, -1):
        x, z = pol(0.0290 * s, 35)
        p.tornillo((x0 + x, -0.1475, z0 + z), (0, -1, 0), 5, 0.110, 'hex', nombre='Tornillo pasante del motor de arranque')
        x, z = pol(0.0225 * s, 125)
        p.tornillo((x0 + x, -0.1400, z0 + z), (0, -1, 0), 4, 0.012, 'phillips', nombre='Tornillo del portaescobillas')
    # solenoide: vaso de chapa, tapa de baquelita, bornes y trencilla
    p.torno([(0, -0.0920), (0.0245, -0.0920), (0.0258, -0.0908), (0.0258, -0.0430), (0, -0.0430)], 'zincado', (sx, 0, sz), (0, 1, 0), segs=44)
    p.torno([(0, -0.1130), (0.0170, -0.1130), (0.0225, -0.1060), (0.0235, -0.0960), (0.0255, -0.0945), (0.0255, -0.0915), (0, -0.0915)], 'plastico_marron', (sx, 0, sz), (0, 1, 0), segs=36)
    b1, b2 = V(sx - 0.004, -0.1100, sz + 0.0115), V(sx + 0.002, -0.1100, sz - 0.0125)
    for q, nom, par in ((b1, 'Tuerca del cable de batería del motor de arranque', 9.8), (b2, 'Tuerca del cable de campo', None)):
        p.cil(q, q + V(0, -0.0180, 0), 0.0036, 'cobre', segs=12)
        p.torno([(0.0036, 0.0), (0.0080, 0.0), (0.0080, 0.0015), (0.0036, 0.0015)], 'zincado', q + V(0, -0.0032, 0), (0, -1, 0), segs=18, cerrado=True)
        p.tornillo(q + V(0, -0.0060, 0), (0, -1, 0), 8 if par else 6, 0.010, 'tuerca_brida', par=par, nombre=nom)
    p.prisma(redondear([(-0.0075, -0.0075), (0.0075, -0.0075), (0.0060, 0.014), (-0.0060, 0.014)], 0.005), 0.0014, 'cobre', marco_xy(b2 + V(0, -0.0048, 0), (1, 0, 0), (0, 1, 0)), bisel=0.0003, seg=1, huecos=[circulo(0.0036, 12)])
    p.tubo([b2 + V(0.0, -0.0048, -0.012), b2 + V(0.004, -0.0065, -0.022), V(x0 - 0.006, -0.1290, z0 + 0.0395), V(x0 - 0.004, -0.1220, z0 + 0.0345)], 0.0036, 'cobre', segs=8, paso=0.005)
    p.torno([(0, 0), (0.0062, 0), (0.0068, 0.003), (0.0050, 0.007), (0, 0.007)], 'goma', (x0 - 0.004, -0.1220, z0 + 0.0330), (0, 0, 1), segs=16)
    conector_hembra(p, (sx - 0.0165, -0.1040, sz - 0.004), (-0.45, -1, 0), (0, 0, 1), 0.0110, 0.0090, 0.0130, vias=1)
    for s in (1, -1):
        p.tornillo((sx + s * 0.0190, -0.0945, sz + s * 0.006 + 0.002), (0, -1, 0), 4, 0.030, 'phillips', nombre='Tornillo del interruptor magnético')
    for dx, dz in ARR_OREJAS:
        p.tornillo((x0 + dx, yb - 0.0120, z0 + dz), (0, -1, 0), 10, 0.040, 'brida', nombre='Perno del motor de arranque')


ARR_OREJAS = [(-0.0480, -0.0130), (0.0390, 0.0400)]


# ------------------------------------------------------------------ mangueras y abrazaderas
def abrazadera(p, c, eje, r, tipo='resorte', arriba=(0, 0, 1), ancho=0.0085):
    """Abrazadera de resorte (cinta con dos orejas cruzadas) o de tornillo sinfín, alrededor de una manguera."""
    e = V(eje).normalized()
    a = V(arriba) - e * V(arriba).dot(e)
    if a.length < 0.1:
        a = V(1, 0, 0) - e * e.x
    with p.en(marco_xy(c, a, e)):
        h, t = ancho / 2, 0.0009
        if tipo == 'resorte':
            p.torno([(r, -h), (r + t, -h), (r + t, h), (r, h)], 'zincado_amarillo', segs=max(20, segs_de(r) // 2), a0=16, a1=344)
            for s in (1, -1):
                x, y = pol(r, s * 16)
                p.caja((x + 0.0052, y, 0), (0.0115, t * 1.3, ancho * 0.62), 'zincado_amarillo', 0.0003, Matrix.Rotation(math.radians(-s * 8), 3, 'Z'), seg=1)
                p.caja((x + 0.0108, y + s * 0.0018, 0), (t * 1.3, 0.0040, ancho * 0.62), 'zincado_amarillo', 0.0003, seg=1)
        else:
            p.torno([(r, -h), (r + t, -h), (r + t, h), (r, h)], 'zincado', segs=max(24, segs_de(r) // 2), cerrado=True)
            p.caja((r + 0.0042, 0, 0), (0.0075, 0.0140, ancho * 1.25), 'zincado', 0.0012, seg=1)
            p.cil((r + 0.0046, -0.0100, 0), (r + 0.0046, 0.0085, 0), 0.0030, 'zincado', segs=10)
            p.cil((r + 0.0046, -0.0135, 0), (r + 0.0046, -0.0098, 0), 0.0042, 'zincado', segs=6)
            for i in range(9):                                   # estrías donde muerde el sinfín
                a_ = math.radians(16 + 5 * i)
                p.caja((*[(r + t) * f for f in (math.cos(a_), math.sin(a_))], 0), (0.0005, 0.0009, ancho * 0.6), 'zincado', 0, Matrix.Rotation(a_, 3, 'Z'), seg=1)


def manguera(p, pts, r, pared=0.0035, mat='goma_manguera', paso=0.010, segs=22, metidas=(0.024, 0.024), tipo='resorte', arriba=((0, 0, 1), (0, 0, 1)), suave=True):
    """Manguera moldeada, con las bocas huecas y engrosadas, y sus dos abrazaderas a 'metida' de cada punta."""
    c = suavizar(pts, paso)
    p.barrido(circulo(r, segs), c, mat, tapas=False)
    for (a, b), m, up in zip(((c[0], c[1]), (c[-1], c[-2])), metidas, arriba):
        a, e = V(a), (V(b) - V(a)).normalized()
        p.torno([(r - pared, -0.0002), (r - 0.0002, -0.0002), (r - 0.0002, 0.014), (r - pared, 0.014)], mat, a, e, segs=segs, cerrado=True)
        p.torno([(0, 0.0125), (r - pared + 0.0004, 0.0125), (r - pared + 0.0004, 0.0135), (0, 0.0135)], 'plastico_liso', a, e, segs=segs)
        if m:
            q = min(range(len(c)), key=lambda i: abs((V(c[i]) - a).length - m) + (0 if (V(c[i]) - a).length < 0.05 else 1))
            q = min(max(q, 1), len(c) - 2)
            abrazadera(p, c[q], V(c[q + 1]) - V(c[q - 1]), r + 0.0002, tipo, up)
    return c


# ------------------------------------------------------------------ admisión
MAR = V(1.112, 0.125, 0)                                         # eje (vertical) de la mariposa
Z_MAR = (0.675, 0.738)                                           # brida inferior y boca del cuerpo de aceleración
RIEL_C = V(1.2366, 0, 0.7650)                                    # eje del riel de combustible
Y_PLENO = [-0.284, -0.236, -0.155, -0.068]                       # entrada de cada conducto en el colector


def admision(p):
    """Múltiple de admisión plástico (cuatro conductos en voluta sobre un pleno), cuerpo de aceleración de
    aluminio con mariposa, tambor del cable y resorte, riel de combustible y caño de la EGR."""
    m = Masa((1.012, -0.392, 0.566), (1.266, 0.172, 0.752), 0.0021)
    rutas = []
    for y, yp in zip(CIL_Y, Y_PLENO):
        a = lambda t: y + (yp - y) * t
        rutas.append([(1.268, y, Z_ADM), (1.238, y, 0.6685), (1.204, a(0.15), 0.6780), (1.166, a(0.5), 0.7060), (1.122, a(0.85), 0.7215), (1.076, yp, 0.7080),
                      (1.049, yp, 0.6680), (1.053, yp, 0.6250), (1.083, yp, 0.6080), (1.112, yp, 0.6120)])
    ancho = lambda t: 0.0115 * max(0, 1 - t * 2.5)
    for r in rutas:
        m.tubo(r, lambda t: 0.0170 + 0.0040 * min(1, t * 2.5), ancho, k=0.004, paso=0.012)
    m.tubo([(1.114, -0.292, 0.6300), (1.114, 0.020, 0.6300)], 0.0385, k=0.007, paso=0.05, suave=False)                                  # pleno
    codo = [(1.114, 0.000, 0.6300), (1.113, 0.070, 0.6320), (1.112, 0.114, 0.6420), (MAR.x, MAR.y, 0.6620), (MAR.x, MAR.y, 0.690)]
    m.tubo(codo, lambda t: 0.0385 - 0.0085 * t, k=0.006, paso=0.010)
    m.prisma(redondear([(-0.386, 0.6420), (-0.014, 0.6420), (-0.014, 0.7010), (-0.386, 0.7010)], 0.010), 1.2520, 1.2620, 'x', red=0.0012, k=0.005)      # brida
    qb = redondear([(MAR.x + s * 0.0390, MAR.y + t * 0.0390) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.012)
    m.prisma(qb, Z_MAR[0] - 0.0110, Z_MAR[0], 'z', red=0.0010, k=0.004)
    # nervios: aros sobre los conductos, espinazo y refuerzos del pleno
    for r in rutas:
        c = suavizar(r, 0.004)
        for f in (0.22, 0.36, 0.50, 0.64):
            i = int(f * len(c))
            e = V(c[i + 1]) - V(c[i - 1])
            m.torno([(0.0150, -0.0011), (0.0232, -0.0011), (0.0232, 0.0011), (0.0150, 0.0011)], c[i], e, k=0.0015)
    for x, z in ((1.1420, 0.7120), (1.0660, 0.6980)):
        m.caja((x, -0.176, z - 0.006), (0.0030, 0.240, 0.0240), 0.001, k=0.003)
    for y in (-0.196, -0.112, -0.028):
        m.torno([(0.030, -0.0012), (0.0420, -0.0012), (0.0420, 0.0012), (0.030, 0.0012)], (1.114, y, 0.630), (0, 1, 0), k=0.0015)
    m.prisma([(1.150, 0.6100), (1.158, 0.6100), (1.158, 0.6500), (1.150, 0.6500)], -0.300, 0.010, 'y', red=0.001, k=0.002)              # labio de la soldadura de las dos mitades
    # resaltes de los pernos, del MAP, de la purga y de las tomas de vacío
    PB = [(max(-0.374, min(-0.020, y)), z) for y in Y_BANC for z in (0.653, 0.692)]
    for y, z in PB:
        m.cil((1.2430, y, z), (1.2560, y, z), 0.0088, red=0.001, k=0.003)
    m.cil(P_MAP - V(0.012, 0, 0), P_MAP + V(0.006, 0, 0), 0.0095, k=0.004)
    m.caja(P_MAP + V(-0.004, 0, -0.016), (0.018, 0.012, 0.014), 0.002, k=0.004)
    m.cil((1.112, 0.050, 0.655), (1.112, 0.050, 0.6780), 0.0080, k=0.004)                                                                 # toma del servofreno
    m.cil((1.1420, 0.052, 0.6400), (1.1560, 0.052, 0.6440), 0.0150, k=0.005)                                                              # entrada de la EGR
    interior = m.copia()
    interior.d[:] = 1.0
    for r in rutas:
        interior.tubo(r, lambda t: 0.0138 + 0.0040 * min(1, t * 2.5), ancho, k=0.001, paso=0.012)
    interior.tubo([(1.114, -0.292, 0.6300), (1.114, 0.020, 0.6300)], 0.0350, k=0.005, paso=0.05, suave=False)
    interior.tubo(codo[:-1] + [(MAR.x, MAR.y, 0.70)], lambda t: 0.0350 - 0.0100 * t, k=0.003, paso=0.010)
    m.combinar(interior, '-', k=0.0005)
    c0 = Pieza().caja((1.2620 + 0.02, -0.2, 0.67), (0.04, 0.5, 0.2), 'plastico_liso', 0)
    c1 = Pieza()
    for y, z in PB:
        c1.cil((1.23, y, z), (1.27, y, z), 0.0044, 'plastico_liso', bisel=0, segs=12)
    c1.cil(P_MAP - V(0.03, 0, 0), P_MAP + V(0.02, 0, 0), 0.0050, 'plastico_liso', bisel=0, segs=14)
    colar(p, m, 'plastico_negro', 13300, c0, c1)
    # junta de la brida y pernos
    p.prisma(rect(0.366, 0.052, 0.009, 3, (-0.200, 0.6715)), 0.0010, 'junta', marco_xy((1.2622, 0, 0), (0, 1, 0), (1, 0, 0)), bisel=0, seg=1,
             huecos=[rect(0.052, 0.030, 0.0148, 5, (y, Z_ADM)) for y in CIL_Y])
    for i, (y, z) in enumerate(PB):
        if i in (3, 5):
            p.tornillo((1.2430, y, z), (-1, 0, 0), 8, 0.030, 'tuerca_brida', par=25, nombre='Tuerca del múltiple de admisión')
        else:
            p.tornillo((1.2430, y, z), (-1, 0, 0), 8, 0.034, 'brida', par=25, nombre='Perno del múltiple de admisión')
    # espiga del vacío del servofreno
    p.torno([(0.0030, 0), (0.0045, 0), (0.0045, 0.010), (0.0054, 0.012), (0.0045, 0.017), (0.0045, 0.019), (0.0054, 0.021), (0.0043, 0.027), (0.0030, 0.027)], 'zincado', (1.112, 0.050, 0.6770), (0, 0, 1), segs=16, cerrado=True)
    # soporte del múltiple al bloque
    p.barrido(rect(0.022, 0.0026, 0.0008, 1), [V(1.150, -0.082, 0.6040), V(1.176, -0.082, 0.585), V(1.2780, -0.082, 0.5080), V(1.2905, -0.082, 0.4880), V(1.2905, -0.082, 0.4600)], 'zincado', arriba=(-0.5, 0, 0.85))
    p.caja((1.1420, -0.082, 0.6040), (0.0260, 0.022, 0.0026), 'zincado', 0.0008, Matrix.Rotation(math.radians(18), 3, 'Y'), seg=1)
    p.tornillo((1.1410, -0.082, 0.6018), (-0.31, 0, -0.95), 8, 0.016, 'brida', par=25, nombre='Perno del refuerzo del múltiple de admisión')
    p.tornillo((1.2890, -0.082, 0.4720), (-1, 0, 0), 8, 0.018, 'brida', par=25, nombre='Perno del refuerzo del múltiple de admisión')
    cuerpo_aceleracion(p)
    riel_combustible(p)
    # caño de la EGR, corrugado, entre la válvula (en la punta de la culata) y el pleno
    a, b = P_EGR, V(1.1570, 0.052, 0.6443)
    for q, e in ((a, V(-1, 0, 0)), (b, V(1, 0, 0.28).normalized())):
        p.prisma(redondear([(-0.026, -0.006), (-0.012, -0.015), (0.012, -0.015), (0.026, -0.006), (0.026, 0.006), (0.012, 0.015), (-0.012, 0.015), (-0.026, 0.006)], 0.005, 3), 0.0050, 'zincado',
                 marco_xy(q + e * 0.0028, (0, 0.35, 1), e), bisel=0.0008, seg=1, huecos=[circulo(0.0078, 18)] + [circulo(0.0034, 10, (s * 0.019, 0)) for s in (1, -1)])
        x = marco_xy(q, (0, 0.35, 1), e).to_3x3().col[0]
        for s in (1, -1):
            p.tornillo(q + e * 0.0053 + x * 0.019 * s, e, 6, 0.018, 'brida', nombre='Perno del caño de la EGR')
    c = suavizar([a - V(0.005, 0, 0), a - V(0.022, 0, 0), b + V(0.032, 0, 0.010), b + V(0.005, 0, 0.0014)], 0.0012)
    N = len(c)
    p.barrido(circulo(1.0, 10), c, 'acero_estampado', escala=lambda t: 0.0082 + (0.0014 * (0.5 - 0.5 * math.cos(2 * PI * t * N / 5)) if 0.20 < t < 0.80 else 0))


P_ACEL = V(0.9980, 0.2700, 0.7280)                               # el cable del acelerador llega al torpedo
P_VACIO = V(1.1120, 0.0500, 0.6900)                              # espiga (+Z) de la manguera de vacío del servofreno, que dibuja g_chasis
P_MAP = V(1.160, -0.112, 0.6420)                                 # sensor MAP: se enchufa hacia +X en el pleno
P_EGR = V(1.2620, 0.0400, 0.6610)                                # brida de salida de la válvula EGR (mira a -X)
P_TP = V(MAR.x + 0.0400, MAR.y, 0.7080)                          # sensor TP, en la punta delantera del eje (mira a +X)
P_IAC = V(MAR.x, MAR.y + 0.0400, 0.7040)                         # válvula IAC (mira a +Y)


def cuerpo_aceleracion(p):
    """Cuerpo de aceleración de aluminio: garganta con mariposa y eje, asientos del TP y de la IAC, tambor del cable."""
    x, y = MAR.x, MAR.y
    z0, z1 = Z_MAR
    p.prisma([(a - x, b - y) for a, b in redondear([(x + s * 0.0385, y + t * 0.0385) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.012)], 0.0010, 'junta', marco((x, y, z0 + 0.0004)), bisel=0, seg=1, huecos=[circulo(0.0262, 30)])
    m = Masa((x - 0.056, y - 0.050, z0 - 0.002), (x + 0.052, y + 0.052, z1 + 0.006), 0.0013)
    m.cil((x, y, z0 + 0.002), (x, y, z1), 0.0300, red=0.0008)
    m.torno([(0.024, -0.004), (0.0313, -0.004), (0.0318, -0.002), (0.0313, 0.0), (0.024, 0.0)], (x, y, z1), (0, 0, 1), k=0.001)
    m.prisma(redondear([(x + s * 0.0390, y + t * 0.0390) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.012), z0 + 0.0010, z0 + 0.0095, 'z', red=0.0008, k=0.003)
    m.cil((x - 0.0440, y, P_TP.z), (x + 0.0385, y, P_TP.z), 0.0088, red=0.001, k=0.004)
    m.prisma(redondear([(y - 0.0205, P_TP.z - 0.0125), (y + 0.0205, P_TP.z - 0.0125), (y + 0.0205, P_TP.z + 0.0125), (y - 0.0205, P_TP.z + 0.0125)], 0.007), x + 0.0290, x + 0.0400, 'x', red=0.001, k=0.004)
    m.prisma(redondear([(x - 0.0190, P_IAC.z - 0.0165), (x + 0.0190, P_IAC.z - 0.0165), (x + 0.0190, P_IAC.z + 0.0165), (x - 0.0190, P_IAC.z + 0.0165)], 0.007), y + 0.018, P_IAC.y, 'y', red=0.001, k=0.005)
    for s in (1, -1):                                             # tomas de agua tibia
        m.cil((x + s * 0.018, y - 0.026, z0 + 0.0180), (x + s * 0.018, y - 0.038, z0 + 0.0180), 0.0068, red=0.001, k=0.003)
    c0 = Pieza().cil((x, y, z0 - 0.02), (x, y, z1 + 0.02), 0.0250, 'aluminio', bisel=0, segs=44)
    c1 = Pieza().cil((x, y + 0.028, P_IAC.z + 0.0040), (x, y + 0.06, P_IAC.z + 0.0040), 0.0070, 'aluminio', bisel=0, segs=16)
    colar(p, m, 'aluminio_fundido', 4300, c0, c1)
    for s in (1, -1):
        for t in (1, -1):
            p.tornillo((x + s * 0.0312, y + t * 0.0312, z0 + 0.0095), (0, 0, 1), 8, 0.024, 'brida' if s * t > 0 else 'tuerca_brida', par=25, nombre='Fijación del cuerpo de aceleración')
        a = V(x + s * 0.018, y - 0.0370, z0 + 0.0180)
        p.torno([(0.0025, 0), (0.0040, 0), (0.0040, 0.007), (0.0047, 0.009), (0.0040, 0.013), (0.0038, 0.017), (0.0025, 0.017)], 'bronce', a, (0, -1, 0), segs=14, cerrado=True)
    # eje y mariposa (casi cerrada), con sus dos tornillos avellanados
    with p.parte('mariposa'):
        p.cil((x - 0.0560, y, P_TP.z), (x + 0.0440, y, P_TP.z), 0.0040, 'acero_pulido', segs=16)
        G = marco((x, y, P_TP.z)) @ Matrix.Rotation(math.radians(6), 4, 'X')
        with p.en(G):
            p.torno([(0, -0.0008), (0.0247, -0.0008), (0.0249, 0.0008), (0, 0.0008)], 'bronce', (0, 0, 0.0), segs=44)
            for s in (1, -1):
                p.torno([(0, 0.0052), (0.0022, 0.0050), (0.0034, 0.0040), (0.0034, 0.0030), (0, 0.0030)][::-1], 'acero', (s * 0.0105, 0, 0), segs=14)
        # tambor del cable: garganta, tope y tuerca
        X = marco_xy((x - 0.0500, y, P_TP.z), (0, -1, 0), (-1, 0, 0))
        with p.en(X):
            leva = [pol(0.0200, a) for a in range(-60, 171, 10)] + [pol(0.0085, 190), pol(0.0085, 240)]
            for z in (-0.0030, 0.0030):
                p.prisma(leva, 0.0016, 'zincado_amarillo', Matrix.Translation((0, 0, z)), bisel=0.0003, seg=1)
            p.prisma([(a * 0.86, b * 0.86) for a, b in leva], 0.0050, 'zincado_amarillo', bisel=0, seg=1)
            p.cil((*pol(0.0155, 160), -0.0045), (*pol(0.0155, 160), 0.0045), 0.0030, 'zincado', segs=12)
            p.torno([(0.004, 0.0045), (0.0070, 0.0045), (0.0070, 0.0085), (0.004, 0.0085)], 'zincado', segs=6, cerrado=True)
    # resorte de retorno, tope regulable y soporte de la funda del cable
    p.resorte((x - 0.0455, y, P_TP.z), (x - 0.0335, y, P_TP.z), 0.0115, 0.0009, 5, 'acero', n=70, segs=5)
    p.prisma(redondear([(-0.030, 0.0), (0.008, 0.0), (0.008, 0.012), (-0.010, 0.016), (-0.052, 0.044), (-0.062, 0.036), (-0.040, 0.010)], 0.003, 3), 0.0022, 'zincado', marco_xy((x - 0.0600, y + 0.004, z0 + 0.011), (0, -1, 0), (-1, 0, 0)), bisel=0.0004, seg=1)
    p.caja((x - 0.0475, y + 0.0150, z0 + 0.0110), (0.0270, 0.0300, 0.0022), 'zincado', 0.0006, seg=1)
    q = V(x - 0.0520, y + 0.0600, z0 + 0.0500)
    p.cil(q + V(0, 0.016, -0.006), q - V(0, 0.018, -0.0068), 0.0040, 'zincado', segs=12)
    for t in (-0.0035, 0.0065):
        p.cil(q - V(0, t, -t * 0.38), q - V(0, t + 0.0040, -(t + 0.0040) * 0.38), 0.0072, 'zincado', segs=6)
    p.tubo([q + V(0, 0.014, -0.005), q + V(-0.004, 0.044, -0.010), V(1.0470, 0.2660, 0.7230), V(1.0220, 0.2720, 0.7280), P_ACEL], 0.0033, 'cable_negro', segs=8, paso=0.008)
    p.torno([(0.0030, 0.030), (0.0062, 0.030), (0.0066, 0.024), (0.0062, 0.008), (0.0095, 0.006), (0.0095, 0.0), (0.0030, 0.0)], 'plastico_negro', P_ACEL, (1, 0, 0), segs=18)
    p.tubo([q - V(0, 0.018, -0.0068), V(x - 0.0500, y - 0.004, P_TP.z + 0.0180)], 0.0009, 'acero', segs=6, suave=False)


def riel_combustible(p):
    """Riel de aluminio con las cuatro copas de los inyectores, dos patas atornilladas y la toma rápida."""
    x, z = RIEL_C.x, RIEL_C.z
    y0, y1 = -0.372, -0.004
    p.barrido(redondear([(-0.0095, -0.0080), (0.0095, -0.0080), (0.0095, 0.0080), (-0.0095, 0.0080)], 0.0045, 3), [V(x, y0, z), V(x, y1, z)], 'aluminio', arriba=(-INY_EJE.x * 0 + 0, 0, 1))
    for y in (y0, y1):
        p.cil((x, y - 0.0050, z), (x, y + 0.0050, z), 0.0112, 'zincado', segs=6)
    e = INY_EJE.normalized()
    for y in CIL_Y:
        c = V(x, y, z)
        with p.en(marco(c, -e)):
            p.torno([(0.0072, 0.0050), (0.0104, 0.0050), (0.0104, 0.0200), (0.0114, 0.0210), (0.0114, 0.0232), (0.0080, 0.0232), (0.0072, 0.0205)], 'aluminio', segs=24, cerrado=True)
    for y in (-0.290, -0.110):                                   # patas hasta la pestaña de la culata
        p.barrido(rect(0.018, 0.0030, 0.001, 1), [V(x + 0.0040, y, z + 0.0085), V(x + 0.0140, y, z + 0.0040), V(x + 0.0175, y, z - 0.0080), V(x + 0.0175, y, 0.7250)], 'aluminio', arriba=(0.7, 0, 0.7))
        p.tornillo((x + 0.0150, y, 0.7360), (-1, 0, 0), 8, 0.022, 'brida', par=25, nombre='Perno del riel de combustible')
    a = V(x, y1 + 0.004, z)
    p.tubo([a, a + V(0, 0.020, 0), a + V(-0.012, 0.030, 0), a + V(-0.032, 0.030, 0)], 0.0042, 'zincado', segs=14, paso=0.005)
    b = a + V(-0.030, 0.030, 0)
    p.torno([(0, 0), (0.0062, 0), (0.0080, 0.002), (0.0080, 0.018), (0.0066, 0.020), (0.0055, 0.034), (0, 0.034)], 'plastico_natural', b, (-1, 0, 0), segs=20)
    for s in (1, -1):
        p.caja(b + V(-0.010, 0, s * 0.0082), (0.0110, 0.0070, 0.0022), 'plastico_azul', 0.0006, seg=1)
    p.tubo([b - V(0.030, 0, 0), (1.120, 0.010, 0.7780), (1.030, -0.020, 0.7600), (0.985, -0.045, 0.7050), (0.968, -0.050, 0.6400)], 0.0052, 'plastico_negro', segs=12, paso=0.014)


# ------------------------------------------------------------------ múltiple de escape con catalizador
CAT = V(1.600, -0.200, 0)                                        # eje (vertical) del catalizador
Z_CATB = 0.2806                                                  # cara de la brida que recibe el tubo n.° 1
P_O2 = [(V(1.6030, -0.1600, 0.5060), V(0.12, 0.90, 0.42)), (V(1.5985, -0.1580, 0.3130), V(-0.05, 0.96, 0.28))]


def multiple_escape(p):
    """Múltiple de fundición 4 en 1 con el catalizador delantero, pantallas térmicas estampadas y bocas de las sondas."""
    MF = 'hierro_fundido'
    x0 = X_ESC + 0.0014
    m = Masa((1.480, -0.392, 0.468), (1.650, -0.006, 0.698), 0.0018)
    J = V(CAT.x, CAT.y, 0.4750)
    R = [[(x0 - 0.004, CIL_Y[0], Z_ESC), (1.512, -0.335, 0.6520), (1.553, -0.316, 0.6390), (1.585, -0.262, 0.5970), (1.598, -0.216, 0.5400), J],
         [(x0 - 0.004, CIL_Y[1], Z_ESC), (1.514, -0.245, 0.6550), (1.562, -0.238, 0.6440), (1.596, -0.214, 0.5960), (1.602, -0.202, 0.5400), J],
         [(x0 - 0.004, CIL_Y[2], Z_ESC), (1.514, -0.155, 0.6550), (1.562, -0.162, 0.6440), (1.596, -0.186, 0.5960), (1.602, -0.198, 0.5400), J],
         [(x0 - 0.004, CIL_Y[3], Z_ESC), (1.512, -0.065, 0.6520), (1.553, -0.084, 0.6390), (1.585, -0.138, 0.5970), (1.598, -0.184, 0.5400), J]]
    for r in R:
        m.tubo(r, lambda t: 0.0205, k=0.009, paso=0.010)
    m.cil((CAT.x, CAT.y, 0.545), J, 0.0330, 0.0470, red=0.002, k=0.010)
    m.cil(J - V(0, 0, 0.003), J + V(0, 0, 0.007), 0.0560, red=0.001, k=0.003)
    PB = [(max(-0.374, min(-0.020, y)), z) for y in Y_BANC for z in (0.634, 0.679)]
    m.prisma(redondear([(-0.386, 0.6240), (-0.010, 0.6240), (-0.010, 0.6890), (-0.386, 0.6890)], 0.009), x0, x0 + 0.0100, 'x', red=0.001, k=0.004)
    for y, z in PB:
        m.cil((x0, y, z), (x0 + 0.0120, y, z), 0.0100, red=0.001, k=0.003)
    q, u = P_O2[0]
    m.cil(q - u * 0.016, q, 0.0125, red=0.001, k=0.005)
    for P in P_PANT:
        m.cil(P - V(0.024, 0, 0.012), P, 0.0070, red=0.001, k=0.005)
    pantalla = m.copia()
    pantalla.elipsoide((1.600, -0.200, 0.5750), (0.028, 0.050, 0.055), k=0.020)
    interior = m.copia()
    interior.d[:] = 1.0
    for r in R:
        interior.tubo(r, 0.0160, k=0.004, paso=0.012)
    interior.cil((CAT.x, CAT.y, 0.545), J - V(0, 0, 0.02), 0.0290, 0.0440, k=0.003)
    m.combinar(interior, '-', k=0.0005)
    # escotaduras de la brida entre cilindros, para la dilatación
    for y in (-0.290, -0.200, -0.110):
        m.caja((x0 + 0.004, y, 0.6565), (0.022, 0.010, 0.022), 0.003, op='-', k=0.001)
    c0 = Pieza().caja((x0 - 0.02, -0.2, 0.65), (0.04, 0.5, 0.2), 'acero', 0)
    c1 = Pieza()
    for y, z in PB:
        c1.cil((x0 - 0.01, y, z), (x0 + 0.04, y, z), 0.0050, 'acero', bisel=0, segs=12)
    u = u.normalized()
    c1.cil(q - u * 0.04, q + u * 0.01, 0.0080, 'acero', bisel=0, segs=16)
    c2 = Pieza().caja((CAT.x, CAT.y, 0.4720 - 0.02), (0.2, 0.2, 0.04), 'acero', 0)
    colar(p, m, MF, 8000, c0, c2, c1)
    p.prisma(rect(0.374, 0.0620, 0.008, 3, (-0.198, 0.6565)), 0.0012, 'junta', marco_xy((X_ESC + 0.0007, 0, 0), (0, 1, 0), (1, 0, 0)), bisel=0, seg=1,
             huecos=[circulo(0.0170, 24, (y, Z_ESC)) for y in CIL_Y])
    for i, (y, z) in enumerate(PB):
        esp = 2 <= i <= 7
        p.tornillo((x0 + 0.0120, y, z), (1, 0, 0), 10, 0.012 if esp else 0.034, 'tuerca_brida' if esp else 'brida', 'acero_negro', par=50, nombre=('Tuerca' if esp else 'Perno') + ' del múltiple de escape')
    # catalizador: cáscara con bordes engarzados, manto y panal a la vista en el corte
    esc = 'escape_caliente'
    p.torno([(0.0555, 0.4780), (0.0575, 0.4700), (0.0520, 0.4620), (0.0520, 0.4560), (0.0540, 0.4520), (0.0540, 0.3600), (0.0520, 0.3560), (0.0520, 0.3490), (0.0480, 0.3380), (0.0360, 0.3120), (0.0310, 0.3000), (0.0305, 0.2850),
             (0.0285, 0.2850), (0.0290, 0.3010), (0.0340, 0.3130), (0.0460, 0.3390), (0.0500, 0.3500), (0.0500, 0.4700)], esc, CAT, (0, 0, 1), segs=52, cerrado=True)
    p.cano((CAT.x, CAT.y, 0.3560), (CAT.x, CAT.y, 0.4600), 0.0499, 0.0462, 'ceramica', segs=44)
    p.cil((CAT.x, CAT.y, 0.3600), (CAT.x, CAT.y, 0.4560), 0.0461, 'ceramica', segs=44)
    n = 9                                                         # panal: tabiques en las dos caras
    for z in (0.3592, 0.4568):
        for i in range(-n // 2 + 1, n // 2 + 1):
            t = i * 0.0100
            L = 2 * math.sqrt(0.0455 ** 2 - t ** 2)
            p.caja((CAT.x + t, CAT.y, z), (0.0010, L, 0.0020), 'ceramica', 0, seg=1)
            p.caja((CAT.x, CAT.y + t, z), (L, 0.0010, 0.0020), 'ceramica', 0, seg=1)
    con = redondear([(-0.052, -0.050), (0.050, -0.054), (0.054, 0.046), (-0.048, 0.054)], 0.014, 5)
    hq = [(-0.040, -0.039), (0.039, -0.041), (0.042, 0.035), (-0.037, 0.041)]
    p.prisma(con, 0.0090, esc, marco((CAT.x, CAT.y, Z_CATB + 0.0045)), bisel=0.0014, huecos=[circulo(0.0285, 36)] + [circulo(0.0045, 14, h) for h in hq])
    # segunda boca de sonda
    q, u = P_O2[1]
    u = u.normalized()
    p.torno([(0.0080, -0.012), (0.0125, -0.012), (0.0125, 0), (0.0080, 0)], 'acero', q, u, segs=22, cerrado=True)
    # refuerzo del catalizador al bloque
    p.prisma(redondear([(1.4712, 0.352), (1.4990, 0.352), (1.5560, 0.3640), (1.5560, 0.4120), (1.4990, 0.3920), (1.4712, 0.3920)], 0.006), 0.0040, 'acero_negro', marco_xy((0, -0.2160, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0008, seg=1, huecos=[circulo(0.0085, 16, (1.518, 0.3820))])
    p.caja((1.4735, -0.2010, 0.3720), (0.0042, 0.0340, 0.0400), 'acero_negro', 0.0010, seg=1)
    p.caja((1.5545, -0.2010, 0.3880), (0.0042, 0.0340, 0.0480), 'acero_negro', 0.0010, seg=1)
    p.tornillo((1.4757, -0.2000, 0.3720), (1, 0, 0), 10, 0.030, 'brida', par=50, nombre='Perno del refuerzo del múltiple de escape')
    # pantallas térmicas: chapa estampada que sigue a los conductos, y media caña con nervios sobre el catalizador
    f = pantalla
    f.d = np.abs(f.d - 0.0100) - 0.0014
    X, Y, Z = f.ax[0][:, None, None], f.ax[1][None, :, None], f.ax[2][None, None, :]
    corte = np.maximum(np.maximum(1.640 - 0.83 * X - 0.55 * Z, 0.5300 - Z), np.maximum(-0.352 - Y, Y + 0.048))
    f.d = np.maximum(f.d, corte.astype(np.float32))
    colar(p, f, 'escape_aluminizado', 4500)
    for P in P_PANT:
        p.torno([(0.0045, 0.0118), (0.0100, 0.0118), (0.0100, 0.0130), (0.0045, 0.0130)], 'zincado', P - V(0, 0, 0.0), (1, 0, 0.5), segs=20, cerrado=True)
        e = V(1, 0, 0.5).normalized()
        p.tornillo(P + e * 0.0131, e, 6, 0.022, 'brida', par=11, nombre='Perno de la pantalla térmica')
    pr = [(0.0565, 0.3620)]
    for i in range(5):
        z = 0.3700 + 0.0170 * i
        pr += [(0.0565, z), (0.0582, z + 0.0030), (0.0582, z + 0.0060), (0.0565, z + 0.0090)]
    pr += [(0.0565, 0.4520)]
    pr = pr + [(r - 0.0009, z) for r, z in pr[::-1]]
    p.torno(pr, 'escape_aluminizado', CAT, (0, 0, 1), segs=40, a0=-78, a1=70, cerrado=True)


P_PANT = [V(1.6040, -0.2980, 0.6330), V(1.6040, -0.1020, 0.6330)]


# ------------------------------------------------------------------ termostato
P_TERM = V(1.2640, -0.3370, 0.5470)                              # cara del bloque donde apoya la caja del termostato
P_RETORNO = V(1.2640, 0.0320, 0.5700)                            # punta del caño de entrada de agua
P_CALEF = [V(0.9550, 0.100, 0.720), V(0.9550, 0.160, 0.700)]   # caños del radiador de calefacción en el torpedo (g_chasis)


def termostato(p):
    """Caja del termostato con su válvula de cera, tapa con pico y caño n.° 1 de entrada de agua."""
    x, y0, z = P_TERM
    m = Masa((x - 0.050, y0 - 0.002, z - 0.040), (x + 0.040, y0 + 0.100, z + 0.050), 0.0014)
    m.cil((x, y0 + 0.0006, z), (x, y0 + 0.0360, z), 0.0280, red=0.001)
    for s in (1, -1):
        m.cil((x + s * 0.0315, y0 + 0.0006, z + s * 0.010), (x + s * 0.0315, y0 + 0.0360, z + s * 0.010), 0.0080, red=0.001, k=0.005)
    m.cil((x - 0.018, y0 + 0.0180, z + 0.016), (x - 0.034, y0 + 0.0180, z + 0.036), 0.0080, red=0.001, k=0.004)
    c = Pieza().cil((x, y0 - 0.01, z), (x, y0 + 0.05, z), 0.0235, 'aluminio', bisel=0, segs=36)
    colar(p, m, 'aluminio_fundido', 1500, c)
    m = Masa((x - 0.050, y0 + 0.030, z - 0.040), (x + 0.050, y0 + 0.120, z + 0.040), 0.0014)
    m.torno([(0, 0.0376), (0.0290, 0.0376), (0.0290, 0.0440), (0.0230, 0.0520), (0.0175, 0.0600), (0.0150, 0.0700), (0.0150, 0.0930), (0, 0.0930)], (x, y0, z), (0, 1, 0), red=0.0004)
    m.torno([(0.010, 0.0840), (0.0163, 0.0850), (0.0163, 0.0890), (0.010, 0.0900)], (x, y0, z), (0, 1, 0), k=0.001)
    for s in (1, -1):
        m.cil((x + s * 0.0315, y0 + 0.0376, z + s * 0.010), (x + s * 0.0315, y0 + 0.0450, z + s * 0.010), 0.0082, red=0.001, k=0.005)
    c = Pieza().torno([(0, 0.030), (0.0240, 0.030), (0.0240, 0.0430), (0.0130, 0.0600), (0.0120, 0.0700), (0.0120, 0.12), (0, 0.12)], 'aluminio', (x, y0, z), (0, 1, 0), segs=36)
    colar(p, m, 'aluminio_fundido', 1500, c)
    p.torno([(0.0237, 0.0358), (0.0282, 0.0358), (0.0282, 0.0378), (0.0237, 0.0378)], 'goma', (x, y0, z), (0, 1, 0), segs=36, cerrado=True)
    for s in (1, -1):
        p.tornillo((x + s * 0.0315, y0 + 0.0450, z + s * 0.010), (0, 1, 0), 6, 0.055, 'brida', par=11, nombre='Perno de la tapa del termostato')
    # válvula: plato, puente, cápsula de cera y resorte
    with p.en(marco((x, y0 + 0.0366, z), (0, 1, 0))):
        p.torno([(0.0140, -0.0008), (0.0245, -0.0008), (0.0245, 0.0008), (0.0140, 0.0008)], 'acero_pulido', segs=32, cerrado=True)
        p.torno([(0, -0.0022), (0.0150, -0.0022), (0.0150, -0.0008), (0.0040, 0.0022), (0, 0.0022)], 'bronce', segs=28)
        p.torno([(0, -0.0280), (0.0055, -0.0280), (0.0060, -0.0270), (0.0060, -0.0060), (0.0040, -0.0022), (0, -0.0022)], 'cobre', segs=20)
        p.resorte((0, 0, -0.0225), (0, 0, -0.0022), lambda t: 0.0080 + 0.0040 * t, 0.0007, 5, 'acero', n=90, segs=6)
        for s in (1, -1):
            p.tubo([(s * 0.0165, 0, 0), (s * 0.0160, 0, 0.0080), (s * 0.0050, 0, 0.0130), (0, 0, 0.0135)], 0.0013, 'acero_pulido', segs=6, paso=0.003)
            p.tubo([(s * 0.0165, 0, 0), (s * 0.0160, 0, -0.0180), (s * 0.0060, 0, -0.0238)], 0.0011, 'acero_pulido', segs=6, paso=0.004)
    # pico del desvío (viene de la calefacción)
    e = V(-0.016, 0, 0.020).normalized()
    b = V(x - 0.0330, y0 + 0.0180, z + 0.0350)
    p.torno([(0.0062, 0), (0.0080, 0), (0.0080, 0.020), (0.0090, 0.022), (0.0078, 0.028), (0.0062, 0.028)], 'zincado', b, e, segs=18, cerrado=True)
    # caño n.° 1 de acero, con sus pestañas y el soporte
    q = [V(x, y0 + 0.1020, z), V(x, y0 + 0.130, z), V(x, -0.080, z), V(x, -0.030, z + 0.0080), V(P_RETORNO.x, 0.000, P_RETORNO.z), P_RETORNO]
    p.tubo(q, 0.0140, 'zincado', segs=22, paso=0.012)
    for a, e in ((q[0], V(0, 1, 0)), (q[-1], V(0, -1, 0))):
        p.torno([(0.0110, 0.0), (0.0138, 0.0), (0.0152, 0.0040), (0.0152, 0.0065), (0.0138, 0.0095)], 'zincado', a, e, segs=24)
        p.torno([(0, 0.0002), (0.0118, -0.0003), (0.0118, 0.0002)], 'plastico_liso', a, e, segs=22)
    c = V(x, -0.130, z)
    p.torno([(0.0139, -0.008), (0.0158, -0.008), (0.0158, 0.008), (0.0139, 0.008)], 'zincado', c, (0, 1, 0), segs=24, cerrado=True)
    p.prisma(redondear([(0.004, -0.009), (0.0440, -0.009), (0.0440, 0.009), (0.004, 0.009)], 0.006), 0.0030, 'zincado', marco_xy(c + V(0, 0, 0.0160), (1, 0, 0), (0, 0, 1)), bisel=0.0006, seg=1)
    p.tornillo(c + V(0.0350, 0, 0.0176), (0, 0, 1), 6, 0.014, 'brida', par=11, nombre='Perno del caño de entrada de agua')
    # manguito corto entre la tapa y el caño
    manguera(p, [(x, y0 + 0.0640, z), (x, y0 + 0.0820, z), (x, y0 + 0.1020, z), (x, y0 + 0.1290, z)], 0.0182, pared=0.0032, metidas=(0.013, 0.013), segs=24)


# ------------------------------------------------------------------ mangueras de refrigeración
P_RAD_SUP = V(1.7080, 0.1500, 0.6810)                            # pico de entrada del radiador (mira a -X)
P_RAD_INF = V(1.7080, 0.3380, 0.3190)                            # pico de salida
P_LLENADO = V(1.6700, 0.2680, 0.7010)                            # espiga del cuello de carga (mira a +Y)


def mangueras(p):
    """Mangueras superior e inferior del radiador, de la calefacción, del cuerpo de aceleración y del depósito."""
    a = V(BOCA_SUP)
    manguera(p, [a - V(0.026, 0, 0), a, a + V(0.040, 0.002, 0), a + V(0.100, 0.028, 0.006), a + V(0.160, 0.088, -0.001), P_RAD_SUP - V(0.030, 0, 0), P_RAD_SUP, P_RAD_SUP + V(0.0180, 0, 0)], 0.0190, metidas=(0.013, 0.016), segs=24, arriba=((0, 0, 1), (0, 0, -1)))
    b = P_RETORNO
    manguera(p, [b - V(0, 0.026, 0), b, b + V(0.010, 0.030, 0.016), (1.3200, 0.0820, 0.6060), (1.4200, 0.0940, 0.6040), (1.5150, 0.1060, 0.5680), (1.5760, 0.1500, 0.4800), (1.5980, 0.2300, 0.3850), (1.6350, 0.3100, 0.3280),
                 P_RAD_INF - V(0.030, 0, 0), P_RAD_INF, P_RAD_INF + V(0.0180, 0, 0)], 0.0190, metidas=(0.013, 0.016), segs=24, arriba=((-1, 0, 0), (0, 0, 1)))
    # calefacción: ida desde la salida de agua, vuelta al termostato
    ida = [CAL_IDA - CAL_EJE * 0.016, CAL_IDA + CAL_EJE * 0.012, (1.3650, 0.0760, 0.6420), (1.2800, 0.0950, 0.6220), (1.2000, 0.1050, 0.5800), (1.1200, 0.1080, 0.5640), (1.0600, 0.1020, 0.6050), (1.0350, 0.1000, 0.6850), P_CALEF[0] + V(0.030, 0, 0), P_CALEF[0] - V(0.0100, 0, 0)]
    manguera(p, ida, 0.0118, pared=0.0032, metidas=(0.012, 0.012), segs=16, paso=0.012)
    x, y0, z = P_TERM
    e = V(-0.016, 0, 0.020).normalized()
    t = V(x - 0.0330, y0 + 0.0180, z + 0.0350)
    manguera(p, [t + e * 0.006, t + e * 0.034, (1.1900, -0.318, 0.6000), (1.1000, -0.3150, 0.5700), (1.0300, -0.2600, 0.5600), (1.0020, -0.1500, 0.5700), (0.9950, 0.0000, 0.6050), (0.9950, 0.1000, 0.6400), P_CALEF[1] + V(0.032, 0, 0), P_CALEF[1] - V(0.0100, 0, 0)], 0.0118, pared=0.0032, metidas=(0.012, 0.012), segs=16, paso=0.012)
    # agua tibia del cuerpo de aceleración
    for s, fin in ((1, [(1.150, 0.056, 0.7000), (1.215, 0.050, 0.6970), (1.300, 0.0900, 0.6860), (1.3900, 0.0960, 0.6850), AGUA_MAR + V(0, 0.022, 0), AGUA_MAR + V(0, 0.002, 0)]), ):
        a = V(MAR.x + s * 0.018, MAR.y - 0.0400, Z_MAR[0] + 0.0180)
        manguera(p, [a + V(0, 0.002, 0), a - V(0, 0.018, 0)] + [V(q) for q in fin], 0.0065, pared=0.002, metidas=(0.009, 0.009), segs=12, paso=0.010)
    # del cuello del radiador al depósito
    a = P_LLENADO
    manguera(p, [a, a + V(-0.002, 0.024, 0), (1.6600, 0.3150, 0.7180), (1.6380, 0.3500, 0.7380), P_DEP + V(0, 0, 0.024), P_DEP + V(0, 0, 0.002)], 0.0058, pared=0.0018, metidas=(0.008, 0.008), segs=12, paso=0.008, arriba=((0, 0, 1), (1, 0, 0)))


CAL_IDA, CAL_EJE = V(1.3850, 0.0362, 0.6540), V(-0.30, 0.10, -0.06).normalized()        # espiga de calefacción de la salida de agua
AGUA_MAR = V(1.4370, 0.0520, 0.6720)
P_DEP = V(1.6200, 0.3750, 0.7130)                                # espiga de la tapa del depósito


# ------------------------------------------------------------------ radiador
X_RAD = 1.7360
RAD_Y, RAD_Z = 0.352, (0.3420, 0.6540)                           # medio ancho y alturas del panal


def radiador(p):
    """Radiador de flujo descendente: panal de aluminio con tubos planos y aletas onduladas, tanques plásticos
    engarzados, tapa a presión, grifo de drenaje y tacos de goma."""
    z0, z1 = RAD_Z
    H = z1 - z0
    n = 47
    dy = (2 * RAD_Y - 0.010) / n
    # aletas: una banda por hueco (la textura dibuja las ondas) y los tubos planos por delante y por detrás
    p.caja((X_RAD, 0, (z0 + z1) / 2), (0.0138, 2 * RAD_Y - 0.008, H), 'radiador_aleta', 0, seg=1)
    perf = [(-0.0080, -0.0006), (-0.0074, -0.0011), (0.0074, -0.0011), (0.0080, -0.0006), (0.0080, 0.0006), (0.0074, 0.0011), (-0.0074, 0.0011), (-0.0080, 0.0006)]
    for i in range(n + 1):
        y = -RAD_Y + 0.005 + dy * i
        p.prisma(perf, H + 0.012, 'aluminio', marco((X_RAD, y, (z0 + z1) / 2)), bisel=0, seg=1)
    for s in (1, -1):                                             # chapas laterales y placas colectoras
        p.caja((X_RAD, s * (RAD_Y - 0.0010), (z0 + z1) / 2), (0.0220, 0.0030, H + 0.010), 'aluminio', 0.0008, seg=1)
        p.caja((X_RAD + 0.0095, s * (RAD_Y - 0.0045), (z0 + z1) / 2), (0.0022, 0.0080, H), 'aluminio', 0.0006, seg=1)
        p.caja((X_RAD - 0.0095, s * (RAD_Y - 0.0045), (z0 + z1) / 2), (0.0022, 0.0080, H), 'aluminio', 0.0006, seg=1)
    for z in (z0 - 0.0030, z1 + 0.0030):
        p.caja((X_RAD, 0, z), (0.0400, 2 * RAD_Y + 0.006, 0.0085), 'aluminio', 0.0020, seg=1)
        for i in range(58):                                       # lengüetas del engarce
            y = -RAD_Y + 0.006 + (2 * RAD_Y - 0.012) * i / 57
            for s in (1, -1):
                p.caja((X_RAD + s * 0.0195, y, z + (0.0050 if z > 0.5 else -0.0050)), (0.0016, 0.0080, 0.0055), 'aluminio', 0, seg=1)
    # tanques
    Za, Zb = (0.2990, 0.3360), (0.6600, 0.6960)
    m = Masa((X_RAD - 0.050, -0.372, 0.286), (X_RAD + 0.032, 0.372, 0.345), 0.0019)
    m.caja((X_RAD, 0, 0.3175), (0.0350, 2 * RAD_Y - 0.002, 0.0370), 0.009, k=0)
    m.caja((X_RAD, 0, 0.3330), (0.0380, 2 * RAD_Y + 0.002, 0.0060), 0.001, k=0.002)
    for i in range(25):
        m.caja((X_RAD, -0.336 + 0.028 * i, 0.3180), (0.0378, 0.0024, 0.0340), 0.001, k=0.0015)
    m.cil(P_RAD_INF, V(X_RAD, P_RAD_INF.y, P_RAD_INF.z), 0.0152, red=0.001, k=0.005)
    m.torno([(0.012, 0.004), (0.0166, 0.005), (0.0158, 0.010), (0.012, 0.0105)], P_RAD_INF, (1, 0, 0), k=0.001)
    for s in (1, -1):
        m.cil((X_RAD, s * 0.300, 0.3050), (X_RAD, s * 0.300, 0.2890), 0.0085, red=0.002, k=0.004)
    m.cil((X_RAD - 0.012, -0.2900, 0.3080), (X_RAD - 0.0270, -0.2900, 0.3080), 0.0090, red=0.001, k=0.004)
    c = Pieza().cil(P_RAD_INF - V(0.01, 0, 0), P_RAD_INF + V(0.030, 0, 0), 0.0122, 'plastico_liso', bisel=0, segs=22)
    colar(p, m, 'plastico_negro', 4000, c)
    m = Masa((X_RAD - 0.100, -0.372, 0.645), (X_RAD + 0.032, 0.372, 0.722), 0.0019)
    m.caja((X_RAD, 0, 0.6780), (0.0350, 2 * RAD_Y - 0.002, 0.0360), 0.009, k=0)
    m.caja((X_RAD, 0, 0.6630), (0.0380, 2 * RAD_Y + 0.002, 0.0060), 0.001, k=0.002)
    for i in range(25):
        m.caja((X_RAD, -0.336 + 0.028 * i, 0.6770), (0.0378, 0.0024, 0.0330), 0.001, k=0.0015)
    m.cil(P_RAD_SUP, V(X_RAD, P_RAD_SUP.y, P_RAD_SUP.z), 0.0152, red=0.001, k=0.005)
    m.torno([(0.012, 0.004), (0.0166, 0.005), (0.0158, 0.010), (0.012, 0.0105)], P_RAD_SUP, (1, 0, 0), k=0.001)
    x = P_LLENADO.x
    m.tubo([(1.7300, 0.2300, 0.6830), (1.6950, 0.2300, 0.6830), (1.6680, 0.2300, 0.6890)], 0.0150, k=0.006)
    m.cil((1.6690, 0.2300, 0.6880), (1.6640, 0.2300, 0.7080), 0.0190, red=0.001, k=0.004)                                             # cuello de carga
    m.cil((1.6680, 0.232, P_LLENADO.z - 0.0010), P_LLENADO - V(0, 0.016, 0), 0.0055, red=0.001, k=0.003)
    c = Pieza().cil(P_RAD_SUP - V(0.01, 0, 0), P_RAD_SUP + V(0.030, 0, 0), 0.0122, 'plastico_liso', bisel=0, segs=22)
    colar(p, m, 'plastico_negro', 4000, c)
    p.torno([(0, 0), (0.0042, 0), (0.0042, 0.012), (0.0050, 0.014), (0.0036, 0.019), (0, 0.019)], 'plastico_negro', P_LLENADO - V(0, 0.017, 0), (0, 1, 0), segs=14)
    # tapa a presión con orejas y rótulo
    e = V(-0.0015, 0, 0.0080).normalized()
    b = V(1.6640, 0.2300, 0.7080)
    p.torno([(0, 0.0001), (0.0245, 0.0001), (0.0250, 0.0010), (0.0250, 0.0060), (0.0238, 0.0078), (0.0100, 0.0088), (0, 0.0088)], 'aluminio', b, e, segs=36)
    B = marco_xy(b + e * 0.0088, (0, 1, 0), e)
    with p.en(B):
        for s in (1, -1):
            p.caja((s * 0.0270, 0, -0.0050), (0.0100, 0.0150, 0.0055), 'aluminio', 0.0012, seg=1)
        p.torno([(0, 0), (0.0195, -0.0004), (0.0195, 0.0002), (0, 0.0005)], 'etiqueta_amarilla', segs=32)
        p.texto('NO ABRIR EN CALIENTE', 0.0021, 'plastico_negro', Matrix.Translation((0, 0.0060, 0.0004)), 0.0002)
        p.texto('108 kPa', 0.0046, 'plastico_negro', Matrix.Translation((0, -0.0020, 0.0004)), 0.0002)
        p.texto('1.1 kg/cm2', 0.0026, 'plastico_negro', Matrix.Translation((0, -0.0085, 0.0004)), 0.0002)
    # grifo de drenaje, tacos inferiores y soportes superiores con goma
    q = V(X_RAD - 0.0270, -0.2900, 0.3080)
    p.torno([(0, 0), (0.0065, 0), (0.0065, 0.006), (0.0050, 0.008), (0, 0.008)], 'plastico_blanco', q, (-1, 0, 0), segs=18)
    p.caja(q + V(-0.0120, 0, 0), (0.0100, 0.0030, 0.0180), 'plastico_blanco', 0.0010, seg=1)
    for s in (1, -1):
        p.torno([(0.0080, 0), (0.0150, 0), (0.0160, 0.002), (0.0160, 0.0050), (0.0120, 0.0060), (0.0120, 0.010), (0.0080, 0.010)], 'goma', (X_RAD, s * 0.300, 0.2885), (0, 0, 1), segs=22, cerrado=True)
        y = -0.2800 if s < 0 else 0.0600                          # espigas superiores con taco, dentro del travesaño
        p.cil((1.7260, y, 0.6900), (1.7260, y, 0.7060), 0.0070, 'plastico_negro', segs=18)
        p.torno([(0.0071, 0), (0.0150, 0), (0.0160, 0.002), (0.0160, 0.0070), (0.0110, 0.0105), (0.0071, 0.0105)], 'goma', (1.7260, y, 0.6968), (0, 0, 1), segs=22, cerrado=True)
    # etiqueta de servicio en la cara trasera del tanque superior
    M = marco_xy((X_RAD - 0.0191, -0.110, 0.6790), (0, -1, 0), (-1, 0, 0))
    p.prisma(rect(0.072, 0.020, 0.0015), 0.0006, 'etiqueta_blanca', M, bisel=0.0001, seg=1)
    p.texto('REFRIGERANTE 50/50', 0.0044, 'plastico_azul', M @ Matrix.Translation((0, 0.0025, 0.0003)), 0.0002)
    p.texto('ETILENGLICOL  SIN SILICATOS', 0.0024, 'plastico_negro', M @ Matrix.Translation((0, -0.0050, 0.0003)), 0.0002)


# ------------------------------------------------------------------ electroventilador
C_VENT = V(1.6960, -0.0200, 0.4850)                              # centro de las aspas (eje X)
R_VENT = 0.1480


def electroventilador(p):
    """Electroventilador del radiador: carenado plástico con brazos, motor, ventilador de siete aspas y conector."""
    yc, zc = C_VENT.y, C_VENT.z
    xa = 1.7230                                                   # cara contra el panal
    ya, yb, za, zb = -0.268, 0.262, 0.3230, 0.6520
    con = redondear([(ya, za), (yb, za), (yb, zb - 0.02), (yb - 0.03, zb), (ya + 0.03, zb), (ya, zb - 0.02)], 0.018)
    m = Masa((1.655, ya - 0.030, za - 0.016), (xa + 0.002, yb + 0.030, zb + 0.022), 0.0022)
    m.prisma(con, xa - 0.0180, xa, 'x', red=0.002, k=0)
    m.op(lambda X, Y, Z: np.sqrt((Y - yc) ** 2 + (Z - zc) ** 2) - (R_VENT + 0.0085) - 0.010 * np.clip((X - 1.690) / 0.020, 0, 1) ** 2 + 0 * X, (1.6790, yc - 0.17, zc - 0.17), (xa - 0.004, yc + 0.17, zc + 0.17), '+', 0.004)
    m.d = np.maximum(m.d, (1.6780 - m.ax[0])[:, None, None])
    hueco = m.copia()
    hueco.d[:] = 1.0
    hueco.prisma([(yc + (y - yc) * 0.985, zc + (z - zc) * 0.980) for y, z in con], xa - 0.0155, xa + 0.01, 'x', red=0.002, k=0)
    hueco.cil((1.640, yc, zc), (xa + 0.010, yc, zc), R_VENT + 0.0055, k=0.004)
    m.combinar(hueco, '-', k=0.0005)
    m.cil((1.6740, yc, zc), (1.6800, yc, zc), 0.0560, red=0.001, k=0)
    for k in range(-4, 5):                                        # nervios de la placa
        y = yc + 0.062 * k
        for z, h in ((za + 0.012, 0.020), (zb - 0.012, 0.020)):
            if abs(y) < 0.25:
                m.caja((xa - 0.0200, y, z), (0.0060, 0.0022, h), 0.0008, k=0.002)
    PF = [(ya + 0.006, zb + 0.010), (yb - 0.006, zb + 0.010), (ya + 0.006, za - 0.006), (yb - 0.006, za - 0.006)]
    for y, z in PF:
        m.cil((xa - 0.0120, y, z), (xa - 0.0040, y, z), 0.0095, red=0.001, k=0.006)
    c = Pieza().cil((1.60, yc, zc), (1.75, yc, zc), 0.0290, 'plastico_liso', bisel=0, segs=30)
    for y, z in PF:
        c.cil((1.68, y, z), (1.75, y, z), 0.0034, 'plastico_liso', bisel=0, segs=10)
    colar(p, m, 'plastico_negro', 6500, c)
    for y, z in PF:
        p.tornillo((xa - 0.0120, y, z), (-1, 0, 0), 6, 0.018, 'brida', par=11, nombre='Perno del carenado del electroventilador')
    for i in range(9):                                            # brazos curvos que sostienen el motor
        q = []
        for r in (0.050, 0.075, 0.100, 0.125, R_VENT + 0.0070):
            y, z = pol(r, 40 * i + 12 + (r - 0.05) * 160)
            q.append((1.6770, yc + y, zc + z))
        p.barrido(rect(0.0046, 0.0100, 0.0016, 2), q, 'plastico_negro', arriba=(1, 0, 0))
    for k in range(12):                                           # nervios radiales de la placa
        a = 30 * k + 15
        r0 = R_VENT + 0.0190
        dy, dz = pol(1, a)
        L = min((( yb - 0.008 - yc) if dy > 0 else (yc - ya - 0.008)) / max(abs(dy), 1e-3), ((zb - 0.010 - zc) if dz > 0 else (zc - za - 0.010)) / max(abs(dz), 1e-3))
        if L - r0 > 0.012:
            p.caja((xa - 0.0195, yc + dy * (r0 + L) / 2, zc + dz * (r0 + L) / 2), (0.0050, L - r0, 0.0024), 'plastico_negro', 0.0006, Matrix.Rotation(math.radians(a), 3, 'X'), seg=1)
    # motor: vaso embutido con pestaña, orificios de ventilación y tapa
    F = marco_xy((0, yc, zc), (0, 1, 0), (1, 0, 0))
    with p.en(F):
        p.torno([(0, 1.6350), (0.0120, 1.6350), (0.0130, 1.6362), (0.0130, 1.6390), (0.0360, 1.6400), (0.0400, 1.6440), (0.0400, 1.6715), (0.0540, 1.6720), (0.0540, 1.6738), (0, 1.6738)], 'acero_negro', segs=44)
        p.torno([(0, 1.6738), (0.0285, 1.6738), (0.0285, 1.6800), (0.0100, 1.6830), (0, 1.6830)], 'zincado', segs=32)
        for k in range(3):
            q = pol(0.0480, 120 * k + 30)
            p.tornillo((*q, 1.6720), (0, 0, -1), 5, 0.012, 'phillips', nombre='Tornillo del motor del electroventilador')
        for k in range(6):
            p.caja((*pol(0.0398, 60 * k), 1.6580), (0.0020, 0.0100, 0.0140), 'plastico_liso', 0.0008, Matrix.Rotation(math.radians(60 * k), 3, 'Z'), seg=1)
        with p.parte('aspas'):
            p.cil((0, 0, 1.6800), (0, 0, 1.7120), 0.0040, 'acero_pulido', segs=14)
            p.torno([(0.0040, 1.7090), (0.0300, 1.7090), (0.0400, 1.7060), (0.0430, 1.7010), (0.0430, 1.6850), (0.0405, 1.6850), (0.0405, 1.7000), (0.0380, 1.7040), (0.0290, 1.7065), (0.0040, 1.7065)], 'plastico_negro', segs=44, cerrado=True)
            p.tornillo((0, 0, 1.7120), (0, 0, 1), 6, 0.010, 'tuerca', nombre='Tuerca del ventilador')
            for k in range(7):
                secc = []
                for j in range(12):
                    t = j / 11
                    r = 0.0415 + (R_VENT - 0.0030 - 0.0415) * t
                    fl = -14 * t + 26 * t * t                    # flecha del aspa
                    cu = math.radians(56 - 24 * t) / 1.0        # paso: ángulo respecto del eje
                    w = 0.0330 + 0.0190 * t - 0.0100 * t * t
                    s_ = []
                    for u in [i / 6 for i in range(7)]:
                        s_.append((u, 1))
                    for u in [1 - i / 6 for i in range(1, 6)]:
                        s_.append((u, -1))
                    pts = []
                    for u, lado in s_:
                        d = (u - 0.5) * w * 2
                        comba = 0.10 * w * 2 * (1 - (2 * u - 1) ** 2)
                        e_ = 0.0013 * math.sqrt(max(0, 1 - (2 * u - 1) ** 4)) * lado
                        tang = d * math.sin(cu) + 0.0
                        eje = d * math.cos(cu) * 0.42 + (comba + e_)
                        a = math.radians(360 * k / 7 + fl) + tang / r
                        pts.append((r * math.cos(a), r * math.sin(a), 1.6960 + eje * 0.85))
                    secc.append(pts)
                p.loft(secc, 'plastico_negro')
            p.torno([(R_VENT - 0.0040, 1.6880), (R_VENT + 0.0004, 1.6880), (R_VENT + 0.0004, 1.7060), (R_VENT - 0.0014, 1.7060), (R_VENT - 0.0014, 1.6900), (R_VENT - 0.0040, 1.6900)], 'plastico_negro', segs=60, cerrado=True)
    # cable y conector sujetos al carenado
    a = V(1.6500, yc + 0.030, zc + 0.026)
    k = V(1.6930, -0.1500, zb + 0.0030)
    p.tubo([a, a + V(0.002, 0.020, 0.016), V(1.6660, yc + 0.010, zc + 0.080), V(1.6700, yc - 0.120, zc + 0.130), k + V(-0.004, -0.034, -0.004), k + V(0, -0.012, 0)], 0.0036, 'corrugado', segs=8, paso=0.012)
    p.caja(k, (0.0160, 0.0280, 0.0140), 'plastico_gris', 0.0020)
    conector_hembra(p, k + V(0, 0.0130, 0), (0, 1, 0), (1, 0, 0), 0.0190, 0.0140, 0.0200, 'plastico_gris', 2)
    p.caja(k + V(0.004, 0, -0.0100), (0.0080, 0.0160, 0.0100), 'plastico_negro', 0.0015, seg=1)


# ------------------------------------------------------------------ depósito de refrigerante
def deposito_refrigerante(p):
    """Depósito de expansión translúcido con marcas de nivel, tapa y soporte, delante de la batería."""
    x, y = 1.6150, 0.3850
    za, zb = 0.5350, 0.6920
    m = Masa((x - 0.040, y - 0.056, za - 0.004), (x + 0.040, y + 0.056, zb + 0.016), 0.0018)
    m.prisma(redondear([(x - 0.0310, y - 0.0480), (x + 0.0310, y - 0.0480), (x + 0.0310, y + 0.0400), (x + 0.0180, y + 0.0480), (x - 0.0310, y + 0.0480)], 0.013), za, zb, 'z', red=0.010, k=0)
    m.caja((x, y, (za + zb) / 2 + 0.010), (0.0665, 0.1010, 0.0032), 0.001, k=0.002)                                                             # costura del soplado
    for z in (za + 0.035, za + 0.055):
        m.caja((x - 0.0320, y, z), (0.0030, 0.070, 0.0060), 0.001, op='-', k=0.002)
    m.cil((P_DEP.x, y - 0.010, zb - 0.004), (P_DEP.x, y - 0.010, zb + 0.0090), 0.0200, red=0.001, k=0.004)
    colar(p, m, 'plastico_natural', 2800)
    # tapa con la espiga de la manguera
    c = V(P_DEP.x, P_DEP.y, zb + 0.0090)
    p.torno([(0, 0), (0.0225, 0), (0.0230, 0.0010), (0.0230, 0.0080), (0.0215, 0.0098), (0, 0.0098)], 'plastico_negro', c, segs=32)
    for i in range(20):
        a = 18 * i
        p.caja(c + V(*pol(0.0230, a), 0.0045), (0.0022, 0.0030, 0.0070), 'plastico_negro', 0.0005, Matrix.Rotation(math.radians(a), 3, 'Z'), seg=1)
    p.torno([(0, 0), (0.0040, 0), (0.0040, 0.008), (0.0048, 0.010), (0.0038, 0.016), (0, 0.016)], 'plastico_negro', c + V(0, 0, 0.0095), segs=14)
    p.cil((c.x, c.y, za + 0.012), (c.x, c.y, zb - 0.02), 0.0030, 'plastico_negro', segs=8)
    # niveles, en la cara que mira al motor
    for z, t in ((0.6500, 'FULL'), (0.5850, 'LOW')):
        M = marco_xy((x - 0.0309, y + 0.014, z), (0, -1, 0), (-1, 0, 0))
        p.caja((x - 0.0311, y - 0.0180, z), (0.0010, 0.0250, 0.0013), 'plastico_negro', 0.0003, seg=1)
        p.texto(t, 0.0075, 'plastico_negro', M, 0.0006)
    # soporte de chapa hacia el travesaño y perno de la oreja
    p.prisma(redondear([(-0.034, -0.012), (0.020, -0.012), (0.020, 0.150), (-0.034, 0.150)], 0.008), 0.0024, 'acero_negro', marco_xy((x + 0.0335, y, za + 0.004), (0, 1, 0), (1, 0, 0)), bisel=0.0005, seg=1, huecos=[rect(0.026, 0.080, 0.008, 3, (-0.007, 0.070))])
    p.caja((x + 0.004, y - 0.007, za - 0.0025), (0.0610, 0.0540, 0.0024), 'acero_negro', 0.0008, seg=1)
    p.barrido(rect(0.030, 0.0024, 0.0006, 1), [V(x + 0.0345, y - 0.007, zb - 0.006), V(x + 0.0360, y - 0.007, zb + 0.0100), V(x + 0.0460, y - 0.007, zb + 0.0220), V(1.6900, y - 0.012, zb + 0.0420)], 'acero_negro', arriba=(-1, 0, 0.3))
    p.tornillo((1.6800, y - 0.012, zb + 0.0400), (-0.3, 0, 1), 6, 0.016, 'brida', par=11, nombre='Perno del soporte del depósito')
    p.tornillo((x + 0.0322, y - 0.007, zb - 0.012), (-1, 0, 0), 6, 0.010, 'brida', par=11, nombre='Perno del depósito de refrigerante') 


# ------------------------------------------------------------------ filtro de aire
C_MAF = V(1.1220, 0.0230, 0.8650)                                # eje (+Y) de la caja del sensor MAF, sobre la salida del filtro


def filtro_aire(p):
    """Caja del filtro de aire sobre el motor: base y tapa con nervios y broches, elemento de papel, resonador,
    toma corrugada hacia el frente, caja del MAF y manguera corrugada hasta la mariposa."""
    xa, xb, ya, yb = 1.0820, 1.3080, -0.2620, 0.0120
    zm = 0.8880                                                   # unión de base y tapa
    con = redondear([(xa, ya + 0.020), (xa + 0.020, ya), (xb - 0.020, ya), (xb, ya + 0.020), (xb, yb - 0.030), (xb - 0.030, yb), (xa, yb)], 0.016)
    den = _agrandar(con, -0.0036)
    m = Masa((1.04, -0.280, 0.835), (1.330, 0.030, 0.900), 0.0021)
    m.prisma(con, 0.8520, zm, 'z', red=0.008, k=0)
    m.prisma(_agrandar(con, 0.0055), zm - 0.0060, zm - 0.0006, 'z', red=0.001, k=0.002)
    for i in range(8):
        x = xa + 0.034 + 0.0265 * i
        m.caja((x, (ya + yb) / 2, 0.8720), (0.0024, yb - ya + 0.004, 0.0280), 0.001, k=0.002)
    m2 = m.copia()
    m2.d[:] = 1.0
    m2.prisma(den, 0.8545, 0.92, 'z', red=0.006, k=0)
    m.combinar(m2, '-', k=0.0005)
    m.caja(((xa + xb) / 2, ya + 0.050, 0.8560), (0.10, 0.004, 0.010), 0.001, k=0.002)
    for x, y in ((1.270, -0.225), (1.290, -0.080), (1.104, -0.215)):              # patas con goma
        m.cil((x, y, 0.8460), (x, y, 0.8560), 0.0110, red=0.001, k=0.003)
    m.cil((C_MAF.x, -0.006, C_MAF.z + 0.016), (C_MAF.x, C_MAF.y + 0.0370, C_MAF.z - 0.0205), 0.0326, op='-', k=0.0005)      # paso del cuello, que baja hacia el MAF
    colar(p, m, 'plastico_negro', 4500)
    m = Masa((1.04, -0.280, 0.815), (1.330, 0.040, 0.945), 0.0021)
    def tapa(M, o):                                               # el techo baja hacia el frente, como el capó
        def f(X, Y, Z):
            techo = 0.9350 - 0.055 * np.clip((X - 1.17) / 0.13, 0, 1) ** 1.5 * 0.45 - o
            return np.maximum(_dist_poli(X, Y, con if o == 0 else den), np.maximum(Z - techo, zm - (0.004 if o else 0) - Z)) + 0 * Z
        M.op(f, (xa, ya, 0.880), (xb, yb, 0.940), '+', 0)
    tapa(m, 0)
    for i in range(7):
        y = -0.226 + 0.032 * i
        m.tubo([(1.090, y, 0.9345), (1.165, y, 0.9345), (1.210, y, 0.9310), (1.250, y, 0.9210), (1.285, y, 0.9120)], 0.0030, 0.0040, (0, 1, 0), k=0.003, paso=0.02)
    m.prisma(_agrandar(con, 0.0055), zm + 0.0004, zm + 0.0060, 'z', red=0.001, k=0.002)
    m.cil((C_MAF.x, -0.004, C_MAF.z + 0.015), (C_MAF.x, C_MAF.y + 0.0270, C_MAF.z - 0.0150), 0.0330, red=0.001, k=0.004)
    m.caja((C_MAF.x, C_MAF.y + 0.0515, C_MAF.z), (0.12, 0.10, 0.12), 0.0003, op='-', k=0)          # el cuello termina a ras de la brida del MAF
    m2 = m.copia()
    m2.d[:] = 1.0
    tapa(m2, 0.0028)
    m2.cil((C_MAF.x, -0.014, C_MAF.z + 0.0205), (C_MAF.x, C_MAF.y + 0.0370, C_MAF.z - 0.0205), 0.0295, k=0.001)
    m.combinar(m2, '-', k=0.0005)
    colar(p, m, 'plastico_negro', 5000)
    # elemento de papel plisado con marco de goma
    n = 46
    cx, cy, w, h = (xa + xb) / 2, (ya + yb) / 2 - 0.004, 0.174, 0.226
    q = [(cx - w / 2 + w * i / n, 0.8655 if i % 2 else 0.8940) for i in range(n + 1)]
    v = [(a, cy + s * h / 2, b) for a, b in q for s in (-1, 1)]
    p.agregar(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], 'etiqueta_amarilla')
    p.prisma(rect(w + 0.018, h + 0.018, 0.010, 4, (cx, cy)), 0.0052, 'goma', marco((0, 0, 0.8890)), bisel=0.0010, seg=1, huecos=[rect(w, h, 0.004, 3, (cx, cy))])
    p.prisma(_agrandar(con, 0.0045), 0.0014, 'goma', marco((0, 0, zm)), bisel=0, seg=1, huecos=[_agrandar(con, -0.0050)])
    # broches de alambre
    for (x, y), (dx, dy) in (((xb, -0.190), (1, 0)), ((xb, -0.080), (1, 0)), ((xa, -0.190), (-1, 0)), ((xa, -0.060), (-1, 0)), ((1.180, ya), (0, -1))):
        with p.en(marco_xy((x + dx * 0.0050, y + dy * 0.0050, zm), (-dy, dx, 0), (dx, dy, 0))):
            p.caja((0, -0.0120, 0.0024), (0.0200, 0.0050, 0.0070), 'plastico_negro', 0.0010, seg=1)
            p.tubo([(-0.0080, -0.0120, 0.0050), (-0.0085, -0.0020, 0.0070), (-0.0080, 0.0085, 0.0040), (0, 0.0105, 0.0020), (0.0080, 0.0085, 0.0040), (0.0085, -0.0020, 0.0070), (0.0080, -0.0120, 0.0050)], 0.0011, 'zincado', segs=6, paso=0.004)
            p.caja((0, 0.0040, 0.0068), (0.0150, 0.0095, 0.0014), 'zincado', 0.0005, seg=1)
    for x, y in ((1.270, -0.225), (1.290, -0.080), (1.104, -0.215)):
        p.torno([(0, 0), (0.0080, 0), (0.0095, 0.002), (0.0095, 0.0055), (0, 0.0055)], 'goma', (x, y, 0.8412), segs=20)
    # toma: boca en el frente de la base, resonador y conducto corrugado hasta detrás de la parrilla
    T = [V(1.2300, 0.0100, 0.8700), V(1.2320, 0.0300, 0.8700), V(1.2550, 0.0800, 0.8680), V(1.3300, 0.1450, 0.8600), V(1.4500, 0.2050, 0.8400), V(1.5600, 0.2600, 0.8080), V(1.6350, 0.2900, 0.7800), V(1.7000, 0.3000, 0.7680), V(1.7500, 0.3000, 0.7660)]
    c = suavizar(T, 0.0048)
    N = len(c)
    base = redondear([(-0.0340, -0.0130), (0.0340, -0.0130), (0.0340, 0.0130), (-0.0340, 0.0130)], 0.0120, 4)
    def esc(t):
        if 0.10 < t < 0.40 or 0.58 < t < 0.80:
            return 1.0 + 0.055 * (0.5 - 0.5 * math.cos(2 * PI * t * N / 3))
        return 1.0
    p.barrido(base, c, 'plastico_negro', escala=esc, arriba=(0, 0, 1), tapas=False)
    e = (V(c[-1]) - V(c[-2])).normalized()
    B = marco_xy(c[-1], e.cross(V(0, 0, 1)), e)
    ext, inn = [(a * 1.12, b * 1.22) for a, b in base], [(a * 0.94, b * 0.86) for a, b in base]
    p.loft([[tuple(B @ V(a, b, z)) for a, b in q] for q, z in ((base, -0.012), (ext, 0.0), (ext, 0.004), (inn, 0.004), (inn, -0.060))], 'plastico_negro')
    B = marco_xy(c[0], (V(c[1]) - V(c[0])).normalized().cross(V(0, 0, 1)), V(c[1]) - V(c[0]))
    p.prisma([(a * 1.13, b * 1.24) for a, b in base], 0.0090, 'plastico_negro', B @ Matrix.Translation((0, 0, 0.0080)), bisel=0.0015, seg=1)
    # resonador: botella colgada del conducto
    m = Masa((1.330, 0.150, 0.782), (1.430, 0.245, 0.860), 0.0020)
    m.caja((1.3780, 0.1960, 0.8120), (0.066, 0.060, 0.044), 0.012, k=0)
    m.caja((1.3780, 0.1960, 0.8120), (0.070, 0.064, 0.0030), 0.001, k=0.002)
    m.cil((1.3820, 0.1740, 0.8300), (1.3830, 0.1720, 0.8460), 0.0110, k=0.005)
    colar(p, m, 'plastico_negro', 1600)
    # soporte de la toma en el travesaño
    p.caja((1.7120, 0.3000, 0.7460), (0.0260, 0.0220, 0.0180), 'plastico_negro', 0.0020, seg=1)
    p.tornillo((1.7000, 0.2650, 0.7420), (0, 0, 1), 6, 0.016, 'brida', par=11, nombre='Perno de la toma de aire')
    p.caja((1.7040, 0.2740, 0.7400), (0.0220, 0.0440, 0.0040), 'plastico_negro', 0.0012, seg=1)
    # caja del MAF con rejilla y asiento del sensor
    x, y, z = C_MAF
    m = Masa((x - 0.052, y - 0.012, z - 0.044), (x + 0.044, y + 0.072, z + 0.050), 0.0015)
    m.cil((x, y + 0.0020, z), (x, y + 0.0640, z), 0.0335, red=0.001, k=0)
    m.prisma(redondear([(x - 0.044, z - 0.034), (x + 0.036, z - 0.034), (x + 0.036, z + 0.030), (x - 0.044, z + 0.030)], 0.012), y + 0.0010, y + 0.0070, 'y', red=0.001, k=0.003)
    m.torno([(0.026, 0.0560), (0.0350, 0.0570), (0.0350, 0.0600), (0.026, 0.0610)], (x, y, z), (0, 1, 0), k=0.001)
    m.caja((x - 0.026, y + 0.032, z + 0.022), (0.034, 0.030, 0.026), 0.003, k=0.004, rot=Matrix.Rotation(math.radians(-45), 3, 'Y'))
    c = Pieza().cil((x, y - 0.02, z), (x, y + 0.09, z), 0.0300, 'plastico_liso', bisel=0, segs=36)
    colar(p, m, 'plastico_negro', 2300, c)
    for i in range(-5, 6):
        t = i * 0.0050
        L = 2 * math.sqrt(0.0298 ** 2 - t * t)
        p.caja((x + t, y + 0.0090, z), (0.0007, 0.0012, L), 'plastico_liso', 0, seg=1)
        p.caja((x, y + 0.0090, z + t), (L, 0.0012, 0.0007), 'plastico_liso', 0, seg=1)
    for a, b in ((-0.0375, -0.0270), (0.0300, -0.0270), (0.0300, 0.0235)):
        p.tornillo((x + a, y + 0.0070, z + b), (0, 1, 0), 5, 0.016, 'phillips', nombre='Tornillo de la caja del sensor MAF')
    # manguera corrugada hasta la mariposa, con sus dos abrazaderas de tornillo
    T = [V(x, y + 0.0440, z), V(x, y + 0.0680, z), V(x, y + 0.0920, z - 0.0120), V(x, MAR.y - 0.004, z - 0.0460), V(MAR.x, MAR.y, z - 0.0760), V(MAR.x, MAR.y, Z_MAR[1] + 0.0200), V(MAR.x, MAR.y, Z_MAR[1] - 0.0110)]
    c = suavizar(T, 0.0032)
    N = len(c)
    def esc2(t):
        r = 0.0370 - 0.0020 * t
        return r + (0.0048 * (0.5 - 0.5 * math.cos(2 * PI * t * N / 3)) if 0.28 < t < 0.72 else 0)
    p.barrido(circulo(1.0, 26), c, 'goma', escala=esc2, tapas=False)
    for i, r in ((int(0.10 * N), 0.0370), (int(0.90 * N), 0.0352)):
        abrazadera(p, c[i], V(c[i + 1]) - V(c[i - 1]), r, 'sinfin', (-1, 0, 0.2))
    for a, b, r in ((c[0], c[1], 0.0370), (c[-1], c[-2], 0.0350)):
        p.torno([(r - 0.0032, -0.0002), (r - 0.0002, -0.0002), (r - 0.0002, 0.0060), (r - 0.0032, 0.0060)], 'goma', a, V(b) - V(a), segs=26, cerrado=True)
    # espiga de la ventilación del cárter
    p.torno([(0, 0), (0.0055, 0), (0.0055, 0.014), (0.0066, 0.016), (0.0050, 0.024), (0, 0.024)], 'plastico_negro', (1.2100, ya + 0.004, 0.8700), (0, -1, 0), segs=14)
    p.tubo([(1.2100, ya - 0.006, 0.8700), (1.2100, ya - 0.034, 0.8660), (1.2200, -0.3180, 0.8300), (1.2280, -0.3300, 0.7900), (1.2440, -0.3300, 0.7860)], 0.0078, 'goma_manguera', segs=12, paso=0.008)


# ------------------------------------------------------------------ soportes del motor
S_DER = V(1.4320, -0.4710, 0.5085)                               # base del soporte derecho, sobre el larguero
S_IZQ = V(1.3300, 0.4700, 0.5085)                                # base del soporte izquierdo
S_TRA = V(1.0480, 0.1350, 0.2700)                                # buje del soporte trasero (eje Y)


def _apoyo(p, b, d, alto, r, giro=0.0):
    """Taco de goma hidráulico: base de chapa con dos orejas, vaso embutido, goma y espárrago. d: lado de las orejas."""
    M = marco_xy(b, d, (0, 0, 1))
    with p.en(M):
        p.prisma(redondear([(-0.050, -0.012), (-0.030, -0.030), (0.030, -0.030), (0.050, -0.012), (0.050, 0.012), (0.030, 0.026), (-0.030, 0.026), (-0.050, 0.012)], 0.008), 0.0036, 'acero_negro', Matrix.Translation((0, 0, 0.0020)), bisel=0.0008, seg=1)
        p.torno([(0, 0.0036), (r - 0.003, 0.0036), (r, 0.0060), (r, alto * 0.52), (r + 0.0030, alto * 0.54), (r + 0.0030, alto * 0.60), (r - 0.0010, alto * 0.62), (0, alto * 0.62)], 'acero_negro', segs=40)
        p.torno([(0, alto * 0.60), (r - 0.0015, alto * 0.60), (r - 0.0030, alto * 0.70), (r - 0.0100, alto * 0.82), (r - 0.0120, alto * 0.94), (0, alto * 0.94)], 'goma', segs=36)
        p.torno([(0, alto * 0.90), (0.0165, alto * 0.90), (0.0165, alto), (0, alto)], 'zincado', segs=28)
        for s in (1, -1):
            p.tornillo((s * 0.0400, 0, 0.0040), (0, 0, 1), 10, 0.030, 'brida', par=55, nombre='Perno del soporte del motor a la carrocería')


def soportes_motor(p):
    """Soporte derecho hidráulico con su brazo a la tapa de distribución, soporte izquierdo de la caja y tirante trasero."""
    AF = 'aluminio_fundido'
    # derecho
    b, h = S_DER, 0.0720
    _apoyo(p, b, (1, 0, 0), h, 0.0290)
    zt = b.z + h
    m = Masa((1.370, -0.512, 0.532), (1.478, -0.4385, 0.642), 0.0016)
    m.cil((b.x, b.y, zt), (b.x, b.y, zt + 0.0120), 0.0230, red=0.002)
    for x, z in SOP_DER:
        m.cil((x, Y_SOP - 0.0002, z), (x, Y_SOP - 0.0150, z), 0.0130, red=0.0015, k=0.006)
        m.tubo([(x, Y_SOP - 0.0085, z), (b.x + (x - b.x) * 0.55, b.y + 0.020, zt + 0.007), (b.x, b.y, zt + 0.0065)] if z > 0.57 else [(x, Y_SOP - 0.0080, z), (1.4215, Y_SOP - 0.0080, 0.585)], 0.0070, 0.0030, (1, 0, 0), k=0.008)
    m.caja((1.4210, Y_SOP - 0.0045, 0.5900), (0.050, 0.0090, 0.0100), 0.002, k=0.006)
    c = Pieza().cil((b.x, b.y, 0.55), (b.x, b.y, 0.66), 0.0062, 'aluminio', bisel=0, segs=16)
    for x, z in SOP_DER:
        c.cil((x, -0.43, z), (x, -0.47, z), 0.0052, 'aluminio', bisel=0, segs=14)
    colar(p, m, AF, 4000, c)
    for x, z in SOP_DER:
        p.tornillo((x, Y_SOP - 0.0150, z), (0, -1, 0), 10, 0.028, 'brida', par=55, nombre='Perno del brazo derecho a la tapa de distribución')
    p.tornillo((b.x, b.y, zt + 0.0120), (0, 0, 1), 12, 0.040, 'tuerca_brida', par=65, nombre='Tuerca del soporte derecho del motor')
    # izquierdo: taco sobre el larguero y brazo hasta los tres apoyos de la caja
    b, h = S_IZQ, 0.0480
    _apoyo(p, b, (1, 0, 0), h, 0.0270)
    zt = b.z + h
    P = [(1.300, 0.330, 0.5070), (1.362, 0.330, 0.5070), (1.362, 0.222, 0.5070)]                     # g_tren.P_MONTAJE
    m = Masa((1.280, 0.200, 0.500), (1.386, 0.500, 0.585), 0.0018)
    m.cil((b.x, b.y, zt), (b.x, b.y, zt + 0.0090), 0.0210, red=0.002)
    for x, y, z in P:
        m.cil((x, y, z + 0.0002), (x, y, z + 0.0140), 0.0135, red=0.0015, k=0.005)
    m.prisma(redondear([(1.290, 0.318), (1.352, 0.210), (1.374, 0.212), (1.374, 0.345), (1.290, 0.345)], 0.010), 0.5078, 0.5160, 'z', red=0.0015, k=0.006)
    for x in (1.302, 1.358):
        m.tubo([(x, 0.325, 0.5125), (x, 0.368, 0.5130), (x, 0.390, 0.5270), (b.x + (x - b.x) * 0.55, 0.425, zt + 0.004), (b.x + (x - b.x) * 0.3, b.y, zt + 0.0045)], 0.0062, 0.0040, (1, 0, 0), k=0.007)
    m.tubo([(1.330, 0.335, 0.5125), (1.330, 0.370, 0.5130), (1.330, 0.392, 0.5290), (1.330, 0.425, zt + 0.003), (b.x, b.y, zt + 0.0045)], 0.0040, 0.020, (1, 0, 0), k=0.005)
    c = Pieza().cil((b.x, b.y, 0.54), (b.x, b.y, 0.60), 0.0062, 'aluminio', bisel=0, segs=16)
    for x, y, z in P:
        c.cil((x, y, 0.49), (x, y, 0.55), 0.0052, 'aluminio', bisel=0, segs=14)
    colar(p, m, AF, 3600, c)
    for x, y, z in P:
        p.tornillo((x, y, z + 0.0140), (0, 0, 1), 10, 0.040, 'brida', par=55, nombre='Perno del brazo izquierdo a la caja')
    p.tornillo((b.x, b.y, zt + 0.0090), (0, 0, 1), 12, 0.036, 'tuerca_brida', par=55, nombre='Tuerca del soporte izquierdo del motor')
    # trasero: buje de goma con eje Y entre la caja y el bastidor
    q = S_TRA
    with p.en(marco(q, (0, 1, 0))):
        p.cano((0, 0, -0.0220), (0, 0, 0.0220), 0.0215, 0.0190, 'acero_negro', segs=36)
        p.torno([(0.0080, -0.0225), (0.0185, -0.0200), (0.0191, -0.0180), (0.0191, 0.0180), (0.0185, 0.0200), (0.0080, 0.0225)], 'goma', segs=32, cerrado=True)
        p.cano((0, 0, -0.0275), (0, 0, 0.0275), 0.0085, 0.0055, 'zincado', segs=22)
    m = Masa((1.058, 0.090, 0.240), (1.082, 0.180, 0.300), 0.0015)
    m.prisma(redondear([(0.0955, 0.2540), (0.1745, 0.2540), (0.1745, 0.2820), (0.1550, 0.2920), (0.1150, 0.2920), (0.0955, 0.2820)], 0.008), 1.0700, 1.0798, 'x', red=0.0015)
    m.caja((1.0680, 0.1350, 0.2700), (0.0160, 0.0400, 0.0300), 0.003, k=0.006)
    c = Pieza().cil((q.x, 0.05, q.z), (q.x, 0.22, q.z), 0.0213, 'aluminio', bisel=0, segs=36)
    c2 = Pieza()
    for y in (0.110, 0.160):
        c2.cil((1.05, y, 0.268), (1.10, y, 0.268), 0.0052, 'aluminio', bisel=0, segs=14)
    colar(p, m, AF, 2000, c, c2)
    for y in (0.110, 0.160):
        p.tornillo((1.0700, y, 0.268), (-1, 0, 0), 10, 0.030, 'brida', par=55, nombre='Perno del soporte trasero a la caja')
    for s in (1, -1):                                             # orejas soldadas a la base
        p.prisma(redondear([(-0.040, -0.0330), (0.0000, -0.0330), (0.0170, -0.010), (0.0150, 0.0130), (0.0, 0.0190), (-0.0150, 0.0130), (-0.0220, -0.006)], 0.007), 0.0040, 'acero_negro', marco_xy(q + V(0, s * 0.0296, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0008, seg=1, huecos=[circulo(0.0055, 14)])
    p.prisma(redondear([(-0.042, -0.092), (0.000, -0.092), (0.000, 0.092), (-0.042, 0.092)], 0.010), 0.0036, 'acero_negro', marco((q.x, q.y, 0.2370)), bisel=0.0008, seg=1)
    for s in (1, -1):
        p.tornillo((q.x - 0.0130, q.y + s * 0.0720, 0.2390), (0, 0, 1), 10, 0.028, 'brida', par=55, nombre='Perno del soporte trasero al bastidor')
    p.tornillo(q + V(0, 0.0317, 0), (0, 1, 0), 10, 0.072, 'brida', par=55, nombre='Perno del buje del soporte trasero')
    p.tornillo(q - V(0, 0.0317, 0), (0, -1, 0), 10, 0.010, 'tuerca_brida', nombre='Tuerca del buje del soporte trasero')


PIEZAS_MOTOR = {'bloque': bloque, 'culata': culata, 'distribucion': distribucion, 'tapa_valvulas': tapa_valvulas, 'correas': correas, 'alternador': alternador, 'compresor_ac': compresor_ac, 'arranque': arranque, 'admision': admision, 'multiple_escape': multiple_escape, 'termostato': termostato, 'mangueras': mangueras, 'radiador': radiador, 'electroventilador': electroventilador, 'deposito_refrigerante': deposito_refrigerante, 'filtro_aire': filtro_aire, 'soportes_motor': soportes_motor}


def construir():
    solo = [s for s in os.environ.get('SOLO', '').split(',') if s]
    for pid, f in PIEZAS_MOTOR.items():
        if solo and pid not in solo:
            continue
        p = Pieza(pid)
        f(p)
        p.terminar()
