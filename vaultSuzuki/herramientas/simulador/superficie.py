"""Superficie exterior del Swift como función implícita F(x, y, z) = 0 (negativa adentro).

La forma es la intersección suavizada de cuatro superficies explícitas, cada una sacada de una vista:
  costado  y = lado_y(x, z)     (ancho a cada altura, vista de frente, y achique en planta)
  techo    z = techo_z(x, y)    (perfil medido en la foto lateral: capó, parabrisas, techo)
  trompa   x = trompa_x(y, z)   (perfil del frente y curva en planta)
  cola     x = cola_x(y, z)
Sobre esa función se apoyan todos los paneles (ver panel()): un panel es un contorno 2D en alguna
proyección, que se triangula y se levanta tirando rayos contra F. Las normales salen del gradiente,
así que los reflejos quedan continuos aunque los paneles estén separados.
Largo 3755, ancho 1690, alto 1510 mm y distancia entre ejes 2390 mm son los del catálogo; el resto es aproximado.
"""
import math
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from comun import XF, XR, ZA

ANCHO = 0.845


def hermite(keys):
    """Interpolador monótono (PCHIP) vectorizado por puntos (x, y)."""
    k = sorted(keys)
    X, Y = np.array([a for a, _ in k], float), np.array([b for _, b in k], float)
    h = np.diff(X)
    d = np.diff(Y) / h
    m = np.zeros_like(Y)
    for i in range(1, len(X) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]

    def f(x):
        x = np.asarray(x, float)
        i = np.clip(np.searchsorted(X, x) - 1, 0, len(X) - 2)
        t = np.clip((x - X[i]) / h[i], -0.0, 1.0)
        fuera = np.where(x < X[0], (x - X[0]) * m[0], np.where(x > X[-1], (x - X[-1]) * m[-1], 0))
        t2, t3 = t * t, t * t * t
        return (2 * t3 - 3 * t2 + 1) * Y[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (-2 * t3 + 3 * t2) * Y[i + 1] + (t3 - t2) * h[i] * m[i + 1] + fuera
    return f


def suave(keys, r=0.03):
    """hermite + promedio gaussiano corto: saca los quiebres de curvatura que se ven en los reflejos."""
    f = hermite(keys)
    q = np.linspace(-2, 2, 9)
    w = np.exp(-q * q)
    w /= w.sum()
    a, b = min(k[0] for k in keys) - 0.3, max(k[0] for k in keys) + 0.3
    xs = np.linspace(a, b, 1600)
    ys = sum(wi * f(xs + qi * r) for qi, wi in zip(q, w))
    return lambda x: np.interp(np.asarray(x, float), xs, ys)


# ------------------------------------------------------------------ perfil central (foto lateral)
PERFIL = suave([(-1.60, 1.500), (-1.29, 1.478), (-1.15, 1.485), (-1.00, 1.492), (-0.80, 1.502), (-0.50, 1.509), (-0.25, 1.510), (0.0, 1.503),
                (0.15, 1.489), (0.28, 1.468), (0.38, 1.440), (0.46, 1.402), (0.55, 1.354), (0.65, 1.297), (0.75, 1.238), (0.85, 1.178), (0.95, 1.119),
                (1.03, 1.073), (1.08, 1.047), (1.13, 1.030), (1.20, 1.014), (1.30, 0.992), (1.43, 0.960), (1.55, 0.922), (1.66, 0.876), (1.76, 0.818),
                (1.84, 0.755), (1.90, 0.690), (1.95, 0.620)], 0.014)
TROMPA = suave([(0.10, 1.840), (0.20, 1.880), (0.26, 1.905), (0.34, 1.927), (0.44, 1.935), (0.54, 1.932), (0.62, 1.916), (0.70, 1.888), (0.80, 1.845), (1.0, 1.72)], 0.02)
COLA = suave([(0.10, -1.72), (0.24, -1.775), (0.32, -1.805), (0.42, -1.820), (0.54, -1.819), (0.620, -1.806), (0.665, -1.790), (0.74, -1.778), (0.86, -1.750), (0.95, -1.712),
              (1.02, -1.668), (1.08, -1.618), (1.17, -1.535), (1.27, -1.440), (1.36, -1.352), (1.44, -1.272), (1.55, -1.16)], 0.014)
# caída en planta del frente y de la cola según |y| (vista de arriba)
CAIDA_F = suave([(0.0, 0.0), (0.15, 0.004), (0.30, 0.018), (0.42, 0.042), (0.52, 0.078), (0.62, 0.137), (0.70, 0.210), (0.76, 0.300), (0.81, 0.420), (0.85, 0.56)], 0.03)
CAIDA_C = suave([(0.0, 0.0), (0.20, 0.006), (0.40, 0.026), (0.52, 0.050), (0.62, 0.090), (0.70, 0.150), (0.76, 0.230), (0.81, 0.350), (0.85, 0.50)], 0.03)
# ancho a cada altura (vista de frente): panza, hombro y caída de los vidrios
SECCION = suave([(0.10, 0.770), (0.20, 0.800), (0.27, 0.826), (0.35, 0.8395), (0.45, 0.8445), (0.55, 0.845), (0.66, 0.842), (0.77, 0.833), (0.86, 0.819), (0.94, 0.799),
                 (1.00, 0.778), (1.045, 0.757), (1.09, 0.736), (1.16, 0.702), (1.25, 0.657), (1.34, 0.611), (1.42, 0.569), (1.50, 0.526)], 0.022)
ACHIQUE = suave([(-2.2, 0.10), (-1.80, 0.050), (-1.55, 0.024), (-1.30, 0.008), (-1.0, 0.001), (-0.6, 0.0), (0.7, 0.0), (1.0, 0.001), (1.30, 0.008), (1.55, 0.026), (1.80, 0.060), (2.2, 0.13)], 0.06)
ACHIQUE_VID = suave([(-2.0, 0.125), (-1.5, 0.070), (-1.2, 0.040), (-0.9, 0.018), (-0.5, 0.004), (-0.1, 0.0), (0.3, 0.002), (0.7, 0.010), (1.1, 0.024), (1.6, 0.03)], 0.06)


def lado_y(x, z):
    k = np.clip((z - 1.00) / 0.14, 0, 1)
    k = k * k * (3 - 2 * k)
    y = SECCION(z) - ACHIQUE(x) * (1 - k) - ACHIQUE_VID(x) * k
    # labio de los pasaruedas: el borde sale unos milímetros y se funde en el panel
    for xa, r, am in ((XF, 0.362, 0.0075), (XR, 0.366, 0.0085)):
        d = np.hypot(x - xa, (z - ZA)) - r
        y = y + am * np.exp(-(np.clip(d, -0.02, None) / 0.050) ** 2) * (z > 0.12)
    # nervadura baja de las puertas
    y = y + 0.0040 * np.exp(-((z - 0.395 - 0.012 * x) / 0.020) ** 2) * _ventana(x, -0.80, 0.80, 0.12)
    return y


def _ventana(x, a, b, s):
    return 1 / (1 + np.exp(-(x - a) / s * 4)) / (1 + np.exp((x - b) / s * 4))


CURV_PLANTA = suave([(-1.6, 0.0), (0.0, 0.02), (0.35, 0.16), (0.60, 0.25), (0.95, 0.34), (1.10, 0.33), (1.30, 0.20), (1.6, 0.10), (2.0, 0.05)], 0.06)
CORONA = suave([(-1.6, 0.100), (-0.9, 0.086), (0.2, 0.080), (0.45, 0.045), (0.9, 0.03), (1.10, 0.055), (1.35, 0.085), (1.7, 0.10), (2.0, 0.10)], 0.06)


def techo_z(x, y):
    y2 = y * y
    z = PERFIL(x + CURV_PLANTA(x) * y2) - CORONA(x) * y2 * (0.55 + 0.9 * y2)
    # los dos pliegues suaves del capó
    cx = _ventana(x, 1.12, 1.82, 0.16)
    z = z + 0.0055 * cx * np.exp(-((np.abs(y) - 0.40 + 0.16 * (x - 1.1)) / 0.050) ** 2)
    return z


def trompa_x(y, z):
    return TROMPA(z) - CAIDA_F(np.abs(y))


def cola_x(y, z):
    k = np.clip((z - 0.62) / 0.09, 0, 1)
    k = k * k * (3 - 2 * k)
    return COLA(z) + CAIDA_C(np.abs(y)) * (1.0 + 0.10 * k)


def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return b + (a - b) * h + k * h * (1 - h)


K_TL = suave([(-2.0, 0.06), (-1.2, 0.052), (0.2, 0.050), (0.45, 0.030), (0.95, 0.028), (1.15, 0.085), (1.40, 0.110), (1.9, 0.10)], 0.05)


def _pend(f, a, b, e=0.004):
    """1 / |gradiente| de una superficie explícita, para que las distancias sean parejas al mezclar."""
    v = f(a, b)
    ga, gb = (f(a + e, b) - v) / e, (f(a, b + e) - v) / e
    return v, 1 / np.sqrt(1 + ga * ga + gb * gb)


def F(p):
    p = np.asarray(p, float)
    x, y, z = p[..., 0], np.abs(p[..., 1]), p[..., 2]
    v, k = _pend(lado_y, x, z)
    s = (y - v) * k
    v, k = _pend(techo_z, x, y)
    t = (z - v) * k
    v, k = _pend(trompa_x, y, z)
    f = (x - v) * k
    v, k = _pend(cola_x, y, z)
    c = (v - x) * k
    a = smax(s, t, K_TL(x))
    a = smax(a, f, 0.050)
    a = smax(a, c, np.where(z > 1.02, 0.050, 0.045))
    return a


def normal(p, e=0.0015):
    p = np.asarray(p, float)
    g = np.stack([F(p + np.eye(3)[i] * e) - F(p - np.eye(3)[i] * e) for i in range(3)], -1)
    return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)


def rayo(O, D, t0=0.0, t1=2.5, n=90):
    """Primer cruce de O + t·D con la superficie viniendo de AFUERA (t creciente hacia adentro)."""
    O, D = np.asarray(O, float), np.asarray(D, float)
    a = np.full(len(O), float(t0))                      # marcha: F es casi una distancia
    b = np.full(len(O), np.nan)
    ant = a.copy()
    ix = np.arange(len(O))
    for _ in range(n):
        v = F(O[ix] + D[ix] * a[ix, None])
        hit = v < 1e-5
        b[ix[hit]] = a[ix[hit]]
        ix, v = ix[~hit], v[~hit]
        if not len(ix):
            break
        ant[ix] = a[ix]
        a[ix] += np.clip(v * .75, 5e-5, .5)
        ix = ix[a[ix] < t1 + 1]
    t = np.where(np.isnan(b), a, b)
    for _ in range(12):                                 # la marcha puede pasarse: se acota entre afuera y adentro
        m = (ant + t) / 2
        v = F(O + D * m[:, None]) < 0
        t, ant = np.where(v, m, t), np.where(v, ant, m)
    for _ in range(2):                                  # ajuste fino (Newton)
        p = O + D * t[:, None]
        v = F(p)
        g = (F(p + D * 1e-4) - v) / 1e-4
        t = t - np.clip(v / np.where(np.abs(g) < .05, -.05, g), -.004, .004)
    return O + D * t[:, None]


# ------------------------------------------------------------------ proyecciones
class Proy:
    """Proyección: a2d lleva puntos 3D al plano del panel (en metros); sube los devuelve a la superficie."""

    def __init__(self, a2d, rayos):
        self.a2d, self._r = a2d, rayos

    def sube(self, uv, off=0.0):
        uv = np.asarray(uv, float)
        O, D = self._r(uv)
        p = rayo(O, D)
        return p if off is None or (np.isscalar(off) and off == 0) else p + normal(p) * np.reshape(off, (-1, 1) if np.ndim(off) else ())


def _c(n, v):
    return np.tile(np.array(v, float), (n, 1))


LADO = Proy(lambda p: np.asarray(p)[:, [0, 2]], lambda q: (np.stack([q[:, 0], np.full(len(q), 1.2), q[:, 1]], 1), _c(len(q), (0, -1, 0))))
ARRIBA = Proy(lambda p: np.asarray(p)[:, [0, 1]], lambda q: (np.stack([q[:, 0], q[:, 1], np.full(len(q), 2.0)], 1), _c(len(q), (0, 0, -1))))
FRENTE = Proy(lambda p: np.asarray(p)[:, [1, 2]], lambda q: (np.stack([np.full(len(q), 2.3), q[:, 0], q[:, 1]], 1), _c(len(q), (-1, 0, 0))))
ATRAS = Proy(lambda p: np.asarray(p)[:, [1, 2]], lambda q: (np.stack([np.full(len(q), -2.3), q[:, 0], q[:, 1]], 1), _c(len(q), (1, 0, 0))))


def giratoria(cx, cy, R, a0=0.0):
    """Proyección cilíndrica alrededor del eje vertical (cx, cy): u = ángulo · R, v = z."""
    def a2d(p):
        p = np.asarray(p)
        a = np.arctan2(p[:, 1] - cy, p[:, 0] - cx) - a0
        a = (a + np.pi) % (2 * np.pi) - np.pi
        return np.stack([a * R, p[:, 2]], 1)

    def r(q):
        a = q[:, 0] / R + a0
        d = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        return np.array([cx, cy, 0.0]) + d * 1.6 + np.stack([0 * a, 0 * a, q[:, 1]], 1), -d
    return Proy(a2d, r)


def oblicua(d, arriba=(0, 0, 1)):
    """Proyección paralela en la dirección d (de afuera hacia adentro)."""
    d = np.array(d, float) / np.linalg.norm(d)
    v = np.array(arriba, float) - d * np.dot(arriba, d)
    v /= np.linalg.norm(v)
    u = np.cross(v, -d)
    c = np.array([0, 0, 0.6])
    return Proy(lambda p: np.stack([(np.asarray(p) - c) @ u, (np.asarray(p) - c) @ v], 1),
                lambda q: (c + q[:, :1] * u + q[:, 1:2] * v - d * 2.6, _c(len(q), d)))


# ------------------------------------------------------------------ polígonos 2D
def densificar(poli, paso, cerrado=True):
    out = []
    n = len(poli)
    for i in range(n if cerrado else n - 1):
        a, b = np.array(poli[i], float), np.array(poli[(i + 1) % n], float)
        k = max(1, int(math.ceil(np.linalg.norm(b - a) / paso)))
        out += [a + (b - a) * j / k for j in range(k)]
    if not cerrado:
        out.append(np.array(poli[-1], float))
    return np.array(out)


def area(p):
    p = np.asarray(p)
    q = np.roll(p, -1, 0)
    return 0.5 * float(np.sum(p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]))


def correr(poli, d):
    """Corre un polígono cerrado hacia adentro (d > 0) o afuera (d < 0) por las normales."""
    p = np.asarray(poli, float)
    p = p[np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > 1e-6]
    s = 1 if area(p) > 0 else -1
    e = np.roll(p, -1, 0) - p
    e /= np.linalg.norm(e, axis=1)[:, None]
    n = np.stack([-e[:, 1], e[:, 0]], 1) * s
    n0 = np.roll(n, 1, 0)
    m = n + n0
    m /= np.maximum(np.linalg.norm(m, axis=1), 1e-6)[:, None]
    k = 1 / np.maximum(np.sum(m * n, 1), 0.45)
    return p + m * (d * k)[:, None]


def dentro(p, poli):
    x, y = p[:, 0], p[:, 1]
    q = np.asarray(poli)
    r = np.zeros(len(p), bool)
    j = len(q) - 1
    for i in range(len(q)):
        xi, yi, xj, yj = *q[i], *q[j]
        if yi != yj:
            r ^= ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi) + xi)
        j = i
    return r


def dist_poli(p, poli):
    q = np.asarray(poli)
    d = np.full(len(p), 1e9)
    for a, b in zip(q, np.roll(q, -1, 0)):
        e = b - a
        L = max(float(e @ e), 1e-12)
        t = np.clip(((p - a) @ e) / L, 0, 1)
        d = np.minimum(d, np.linalg.norm(p - a - t[:, None] * e, axis=1))
    return d


def triangular(poli, huecos=(), h=0.018):
    """Triangula un polígono con agujeros: borde respetado + puntos interiores en red. Devuelve (puntos, caras)."""
    lazos = [np.asarray(poli)] + [np.asarray(q) for q in huecos]
    pts, ed = [], []
    for q in lazos:
        b = len(pts)
        pts += [tuple(x) for x in q]
        ed += [(b + i, b + (i + 1) % len(q)) for i in range(len(q))]
    lo, hi = lazos[0].min(0), lazos[0].max(0)
    gx, gy = np.arange(lo[0], hi[0] + h, h), np.arange(lo[1], hi[1] + h, h * 0.866)
    g = np.array([(x + (h / 2 if j % 2 else 0), y) for j, y in enumerate(gy) for x in gx])
    ok = dentro(g, lazos[0])
    for q in lazos[1:]:
        ok &= ~dentro(g, q)
    g = g[ok]
    for q in lazos:
        if len(g):
            g = g[dist_poli(g, q) > h * 0.55]
    pts += [tuple(x) for x in g]
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-7)
    v = np.array([tuple(x) for x in v])
    f = np.array([tuple(x) for x in f if len(x) == 3])
    c = v[f].mean(1)
    ok = dentro(c, lazos[0])
    for q in lazos[1:]:
        ok &= ~dentro(c, q)
    f = f[ok]
    a = v[f]
    ar = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])
    f = np.where((ar < 0)[:, None], f[:, ::-1], f)[np.abs(ar) > 1e-12]
    return v, f


# ------------------------------------------------------------------ paneles
def panel(p, proy, contorno, mat, huecos=(), h=0.018, borde=0.011, luz=0.0018, off=0.0, vuelta=0.012, radio=0.0016,
          mat_borde=None, vuelta_huecos=True, extra=None):
    """Panel de chapa: contorno y huecos en 2D de la proyección (metros).
    luz: cuánto se achica el borde (media separación entre paneles); vuelta: ancho del doblez hacia adentro;
    radio: canto redondeado; off: corrimiento por la normal (negativo = hacia adentro); extra(p3, uv) -> off adicional."""
    mb = mat_borde or mat
    c = densificar(np.asarray(contorno), borde)
    if luz:
        c = correr(c, luz)
    hs = [densificar(np.asarray(q), borde) for q in huecos]
    if luz:
        hs = [correr(q, -luz) for q in hs]
    ci = correr(c, radio) if vuelta else c
    hi = [correr(q, -radio) for q in hs] if vuelta and vuelta_huecos else hs
    v, f = triangular(ci, hi, h)
    v3 = proy.sube(v, off)
    if extra is not None:
        v3 = v3 + normal(v3) * extra(v3, v)[:, None]
    # orientar hacia afuera
    a = v3[f]
    n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    if np.sum(n * normal(a.mean(1))) < 0:
        f = f[:, ::-1]
    p.agregar(v3, f.tolist(), mat)
    if vuelta:
        for q, qi, s in [(c, ci, 1)] + ([(a_, b_, -1) for a_, b_ in zip(hs, hi)] if vuelta_huecos else []):
            fil = []
            for t, d in ((0.0, 0.0), (0.35, 0.10), (0.75, 0.42), (1.0, 1.0)):
                w = qi + (q - qi) * t
                fil.append(proy.sube(w, off - radio * d) if extra is None else _con_extra(proy, w, off - radio * d, extra))
            fil.append(proy.sube(q, off - vuelta) if extra is None else _con_extra(proy, q, off - vuelta, extra))
            _cinta(p, fil, mb)
    return v3, f


def _con_extra(proy, w, off, extra):
    p = proy.sube(w, off)
    return p + normal(p) * extra(p, w)[:, None]


def _cinta(p, filas, mat, cerrado=True):
    n = len(filas[0])
    v = np.concatenate(filas)
    f = []
    for i in range(len(filas) - 1):
        for j in range(n if cerrado else n - 1):
            k = (j + 1) % n
            f.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
    # orientación: la cara del doblez mira hacia la separación (afuera del panel)
    q = v[np.array(f[:n])]
    p.agregar(v, f, mat)


def labio(p, proy, linea, mat, off0, off1, ancho, cerrado=False):
    """Tira que sigue una línea 2D: ancho en el plano de la proyección, corrida de off0 a off1."""
    c = densificar(np.asarray(linea), 0.012, cerrado)
    if cerrado:
        d = correr(c, ancho)
    else:
        t = np.gradient(c, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        d = c + np.stack([-t[:, 1], t[:, 0]], 1) * ancho
    _cinta(p, [proy.sube(c, off0), proy.sube(d, off1)], mat, cerrado)


def curva2(pts, n=None, paso=0.01):
    """Curva suave 2D por los puntos."""
    from comun import suavizar
    P3 = [(a, b, 0) for a, b in pts]
    return suavizar(P3, paso, n=n)[:, :2]
