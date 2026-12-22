"""Juntas entre los paneles de la carrocería y ayudas para armarlos.

Las juntas entre paneles se definen UNA vez como líneas 3D sobre la
superficie (lado izquierdo) y cada panel arma su contorno con esas líneas: por eso las luces quedan parejas.
Los contornos se midieron en las fotos de referencia; los espesores y la estructura interior son aproximados.
"""
import math
import os
import numpy as np
from mathutils import Matrix, Vector
import superficie as S
from superficie import LADO, ARRIBA, FRENTE, ATRAS, giratoria, oblicua, panel, normal, correr, densificar
from comun import (V, XF, XR, YF, YR, ZA, Pieza, circulo, copiar, espejar, marco, marco_xy, rect, redondear, suavizar, remuestrear)

ESP = Matrix.Diagonal((1, -1, 1, 1))
R_D, R_T = 0.362, 0.366


# ------------------------------------------------------------------ líneas sobre la superficie
def lin(pro, pts, curva=False, paso=0.010):
    """Línea 3D sobre la superficie: puntos 2D de una proyección, rectos o curva suave."""
    if curva:
        q = suavizar([(a, b, 0) for a, b in pts], paso)[:, :2]
    else:
        q = densificar(np.array(pts, float), paso, cerrado=False)
    return pro.sube(q)


def une(*ls):
    """Encadena líneas en un contorno cerrado sin puntos repetidos."""
    out = []
    for l in ls:
        for p in np.asarray(l):
            if not out or np.linalg.norm(p - out[-1]) > 0.002:
                out.append(p)
    while np.linalg.norm(out[0] - out[-1]) < 0.002:
        out.pop()
    return np.array(out)


def esp(l):
    return np.asarray(l) * np.array([1, -1, 1])


def sim(l):
    """Línea desde el centro hacia la izquierda → línea completa de derecha a izquierda."""
    return np.concatenate([esp(l)[::-1], l])


def arco(xa, r, a0, a1, n=40):
    a = np.radians(np.linspace(a0, a1, n))
    return LADO.sube(np.stack([xa + r * np.cos(a), ZA + r * np.sin(a)], 1))


GIR_D, GIR_T = giratoria(1.00, 0, 0.9), giratoria(-1.00, 0, 0.8, math.pi)
OB_LAT = oblicua((0.25, -1, -0.45))
OB_GUA = oblicua((-0.30, -1, -0.50))
OB_FARO = oblicua((-1, -0.62, -0.35))
OB_CALA = oblicua((0.8, -1, -0.10))
OB_COLA = oblicua((1, 0, -0.9))
OB_PTA = oblicua((0, -1, -0.12))
OB_PAR = oblicua((-0.35, -1, -0.6))
OB_VID = oblicua((-1, 0, -1.2))

# juntas del frente
faro_int = lin(FRENTE, [(.452, .614), (.470, .665), (.505, .745), (.545, .815), (.600, .862), (.665, .882)], True)
faro_sup = lin(FRENTE, [(.665, .882), (.692, .877), (.712, .858)], True)
faro_ext = lin(FRENTE, [(.712, .858), (.717, .80), (.715, .72), (.706, .652)], True)
faro_inf = lin(FRENTE, [(.706, .652), (.690, .640), (.60, .627), (.50, .616), (.452, .614)])
A_BD = 55.5
junta_pd = une(faro_ext[-1:], lin(LADO, [(faro_ext[-1][0], .652), (1.52, .622), (XF + R_D * math.cos(math.radians(A_BD)), ZA + R_D * math.sin(math.radians(A_BD)))], True))
_k = int(np.argmin(np.abs(faro_int[:, 2] - .745)))
capo_frente = lin(FRENTE, [(0, .747), (.20, .7465), (.398, .744), (faro_int[_k][1], faro_int[_k][2])])
capo_lado = une(faro_int[-1:], lin(ARRIBA, [(faro_int[-1][0], .665), (1.32, .678), (1.14, .675), (1.02, .655), (.945, .605)], True))
CB = lambda x0, k, ys: [(x0 - k * y * y, y) for y in ys]
capo_atras = lin(ARRIBA, CB(1.0834, .387, np.linspace(.605, 0, 30)))
vid_base = lin(ARRIBA, CB(1.022, .36, np.linspace(0, .600, 30)))
vid_lado = lin(ARRIBA, [(1.022 - .36 * .36, .600), (.60, .556), (.311, .505)], True)
vid_techo = lin(ARRIBA, CB(.385, .29, np.linspace(.505, 0, 26)))
parante_pie = lin(ARRIBA, [(.945, .605), (.890, .650)])
# costado
P_ESQ = (.745, 1.018)
puerta_frente = lin(LADO, [(.8196, .316), (.8196, .985), (.812, 1.000), P_ESQ])
parante_puerta = lin(LADO, [P_ESQ, (.60, 1.185), (.47, 1.322), (.41, 1.376), (.36, 1.404), (.28, 1.416)], True)
puerta_techo = lin(LADO, [(.28, 1.416), (0, 1.424), (-.2145, 1.425), (-.60, 1.424), (-.93, 1.418)], True)
puerta_cola = lin(LADO, [(-.93, 1.418), (-1.00, 1.406), (-1.045, 1.350), (-1.10, 1.235), (-1.149, 1.110), (-1.171, .960), (-1.160, .830), (-1.110, .699), (-1.040, .605),
                         (-.966, .529), (-.880, .440), (-.8196, .372), (-.790, .335), (-.760, .316)], True)
_d = puerta_cola[:, [0, 2]] - (XR, ZA)                   # el borde de la puerta rodea el arco de la rueda (queda una franja de 26 mm)
_r = np.linalg.norm(_d, axis=1)
_m = (_r < R_T + .026) & (puerta_cola[:, 2] < .72)
puerta_cola[_m] = LADO.sube((_d * ((R_T + .026) / _r)[:, None] + (XR, ZA))[_m])
piso_t = lin(LADO, [(-.760, .316), (-.2145, .316)])
piso_d = lin(LADO, [(-.2145, .316), (.8196, .316)])
moldura = une(vid_techo[:1], lin(ARRIBA, [(.311, .505), (0, .494), (-.6, .484), (-1.225, .462)], True))
# cola
porton_techo = une(moldura[-1:], lin(ARRIBA, [(-1.225, .462), (-1.243, .36), (-1.250, 0)], True))
porton_lado = une(moldura[-1:], lin(ATRAS, [(.470, 1.455), (.505, 1.405), (.548, 1.300), (.600, 1.165), (.638, 1.075), (.652, 1.028)], True))
cala_int = une(porton_lado[-1:], lin(ATRAS, [(.652, 1.028), (.644, 1.00), (.606, .918), (.520, .735)], True))
porton_bajo = une(cala_int[-1:], lin(ATRAS, [(.520, .735), (.482, .665), (.462, .645), (.430, .638)], True), lin(ATRAS, [(.430, .638), (0, .636)]))
cala_ext = une(porton_lado[-1:], lin(LADO, [(porton_lado[-1][0], 1.028), (-1.40, 1.058), (-1.355, 1.055), (-1.385, 1.020), (-1.47, .950), (-1.545, .860), (-1.585, .780), (-1.600, .735)], True))
cala_inf = une(cala_int[-1:], lin(ATRAS, [(.520, .735), (.700, .735)]), cala_ext[-1:])
A_BT = 137.5
junta_pt = une(cala_ext[-1:], lin(LADO, [(-1.600, .735), (-1.572, .665), (-1.520, .590), (XR + R_T * math.cos(math.radians(A_BT)), ZA + R_T * math.sin(math.radians(A_BT)))], True))


def dos(p, f, *a, **k):
    """Agrega lo que dibuja f en el lado izquierdo y su espejo."""
    b = Pieza()
    f(b, *a, **k)
    p.sumar(b)
    if getattr(f, 'boca', False):                          # la boca de carga va solo a la izquierda
        b = Pieza()
        f(b, *a, **dict(k, hueco=False))
    p.sumar(b, ESP)


def pan(p, proy, lineas, mat, huecos=(), **k):
    """Panel con contorno 3D (líneas encadenadas) y huecos 3D."""
    return panel(p, proy, proy.a2d(une(*lineas)), mat, [proy.a2d(h) for h in huecos], **k)




# ------------------------------------------------------------------ ayudas
EMB = [(-1.15, 0.30), (0.10, 1.30), (1.15, 0.52), (0.62, 0.14), (0.10, 0.52), (-0.18, 0.30),
       (1.15, -0.30), (-0.10, -1.30), (-1.15, -0.52), (-0.62, -0.14), (-0.10, -0.52), (0.18, -0.30)]


def marco_sup(pos, hacia=(0, 0, 1), off=0.0):
    """Marco apoyado en la superficie en el punto pos: Z sale de la chapa, Y lo más parecido a 'hacia'."""
    pos = np.array(pos, float)
    n = Vector(normal(pos[None])[0])
    y = Vector(hacia)
    y = (y - n * y.dot(n)).normalized()
    return marco_xy(Vector(pos) + n * off, y.cross(n), n)


def punto(pro, u, v):
    return pro.sube(np.array([[u, v]]))[0]


def recorte(poli, clip):
    """Recorta un polígono con otro convexo (Sutherland-Hodgman)."""
    c = np.asarray(clip, float)
    if S.area(c) < 0:
        c = c[::-1]
    out = [np.array(q, float) for q in poli]
    for a, b in zip(c, np.roll(c, -1, 0)):
        e = b - a
        lado = lambda q: e[0] * (q[1] - a[1]) - e[1] * (q[0] - a[0])
        ent, out = out, []
        for i, q in enumerate(ent):
            r = ent[i - 1]
            sq, sr = lado(q), lado(r)
            if (sq >= 0) != (sr >= 0):
                out.append(r + (q - r) * sr / (sr - sq))
            if sq >= 0:
                out.append(q)
        if not out:
            return None
    return np.array(out)


def envolvente(q):
    """Envolvente convexa de puntos 2D."""
    q = sorted(map(tuple, q))
    r = []
    for paso_ in (q, q[::-1]):
        b = len(r)
        for x in paso_:
            while len(r) >= b + 2 and (r[-1][0] - r[-2][0]) * (x[1] - r[-2][1]) - (r[-1][1] - r[-2][1]) * (x[0] - r[-2][0]) <= 0:
                r.pop()
            r.append(x)
        r.pop()
    return np.array(r)


def celdas(cont, polis, margen, minimo):
    """Recorta cada celda con el contorno achicado; descarta las que quedan muy chicas."""
    c = envolvente(correr(np.asarray(cont), margen))
    r = [recorte(q, c) for q in polis]
    lim = []
    for q in r:
        if q is None:
            continue
        q = q[np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 0.0012]
        if len(q) >= 3 and abs(S.area(q)) > minimo:
            lim.append(q)
    return lim


def rejilla(p, pro, cont, huecos, mat, off, vuelta=.010, h=.02):
    """Placa con muchos agujeros (panal, ranuras), con las paredes de cada agujero."""
    v, f = S.triangular(cont, huecos, h)
    v3 = pro.sube(v, off)
    n = np.cross(v3[f[:, 1]] - v3[f[:, 0]], v3[f[:, 2]] - v3[f[:, 0]])
    if np.sum(n * normal(v3[f].mean(1))) < 0:
        f = f[:, ::-1]
    p.agregar(v3, f.tolist(), mat)
    for q in [cont, *huecos]:
        S._cinta(p, [pro.sube(q, off), pro.sube(q, off - vuelta)], mat)


def cuenco(p, anillo, fondo, mat, estrias=0.0, paso=.007, n=12, exp=2.0, eje=0):
    """Reflector: superficie que va del anillo 3D al punto 'fondo' con perfil parabólico y estrías verticales."""
    a, c = np.asarray(anillo, float), np.asarray(fondo, float)
    filas = []
    for s in np.linspace(1, .10, n):
        q = c + (a - c) * s
        q[:, eje] = c[eje] + (a[:, eje] - c[eje]) * s ** exp
        if estrias:
            q[:, eje] += estrias * np.cos(q[:, 1] / paso * 2 * math.pi) * min(1, (1 - s) * 6) * (s > .2)
        filas.append(q)
    S._cinta(p, filas, mat)
    p.agregar(filas[-1], [tuple(range(len(a)))], mat)


def elipse(c, a, b, n=48):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([c[0] + a * np.cos(t), c[1] + b * np.sin(t)], 1)


def nervio(p, pts, ancho, alto, mat, arriba=(0, 0, 1), r=.004, cerrado=False):
    """Barra de sección rectangular redondeada que sigue una línea 3D."""
    p.barrido(redondear(rect(ancho, alto), min(r, ancho * .45, alto * .45), 3), pts, mat, arriba=arriba, cerrado=cerrado)


def chapa(p, f, us, vs, mat, esp=0.0015, mat2=None):
    """Chapa delgada de dos caras: f(U, V) -> xyz sobre una red, con los bordes cerrados."""
    U, W = np.meshgrid(us, vs, indexing='ij')
    q = np.stack(f(U, W), -1)
    du, dv = np.gradient(q, axis=0), np.gradient(q, axis=1)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    a, b = len(us), len(vs)
    c = [(i * b + j, (i + 1) * b + j, (i + 1) * b + j + 1, i * b + j + 1) for i in range(a - 1) for j in range(b - 1)]
    p.agregar(q.reshape(-1, 3), c, mat)
    p.agregar((q - n * esp).reshape(-1, 3), [x[::-1] for x in c], mat2 or mat)
    bor = [(i, 0) for i in range(a)] + [(a - 1, j) for j in range(1, b)] + [(i, b - 1) for i in range(a - 2, -1, -1)] + [(0, j) for j in range(b - 2, 0, -1)]
    e = np.array([q[i, j] for i, j in bor])
    m = np.array([n[i, j] for i, j in bor])
    S._cinta(p, [e, e - m * esp], mat)
