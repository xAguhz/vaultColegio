"""Interior del Swift ZC21S adaptado a la Argentina, con volante a la izquierda y caja manual: tablero, consola, asientos, puertas, techo, mandos,
volante, columna con asistencia eléctrica, instrumentos, freno de mano, palanca de cambios, airbag y cinturones.

Fuentes: manual de taller 6B (volante y columna), 6C (EPS), 5B (palanca y cables M15), 5C y 4A (pedales),
4D (freno de mano), 7A (mandos de climatización), 8A (cinturones), 8B (airbag), 9C (cuadro y tablero),
9G (asientos) y 9H (consola, techo y alfombra). El manual no da medidas de estas formas: son aproximadas y
se ajustaron a la carrocería y a los puntos de unión con los otros grupos. Los pares son los del manual.

SOLO=pid1,pid2 construye nada más que esas piezas."""
import math
import os
import numpy as np
from mathutils import Matrix, Vector
import superficie as S
from comun import (Pieza, V, marco, marco_xy, circulo, redondear, rect, suavizar, remuestrear)

PI = math.pi
FUENTE = '/usr/share/fonts/liberation/LiberationSans-Bold.ttf'
FUENTE = FUENTE if os.path.exists(FUENTE) else None
ESPEJO_Y = Matrix.Diagonal((1, -1, 1, 1))


def derecho(p, M):
    """Marco para un texto o un símbolo: si lo que lo rodea se arma espejado, lo da vuelta para que se lea bien."""
    return M @ Matrix.Diagonal((-1, 1, 1, 1)) if (p._mtx[-1] @ M).to_3x3().determinant() < 0 else M



# puntos duros
VOL = V(0.36, 0.37, 0.985)                     # centro del volante
NV = V(-0.90, 0, 0.44).normalized()            # hacia el conductor
CUADRO = V(0.598, 0.37, 0.974)                 # centro de la cara del cuadro
N_CUADRO = V(-0.97, 0, 0.24).normalized()
Y_ASIENTO = 0.38                               # plano medio de cada butaca
PALANCA = V(0.42, 0, 0.605)                    # base visible de la palanca de cambios


# ------------------------------------------------------------------ ayudas propias del grupo
def escalon(a, b, x):
    """0 → 1 suave entre a y b."""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def interp(claves, x):
    """Interpolación suave por tramos entre claves (x, valor)."""
    k = sorted(claves)
    if x <= k[0][0]:
        return k[0][1]
    for (x0, y0), (x1, y1) in zip(k[:-1], k[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * escalon(x0, x1, x)
    return k[-1][1]


def lineal(claves, x):
    k = sorted(claves)
    return float(np.interp(x, [a for a, _ in k], [b for _, b in k]))


def abrir(poli, d):
    """Corre un contorno antihorario hacia afuera (d > 0) o hacia adentro (d < 0)."""
    P = np.array(poli, float)
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    a /= np.maximum(np.linalg.norm(a, axis=1), 1e-9)[:, None]
    b /= np.maximum(np.linalg.norm(b, axis=1), 1e-9)[:, None]
    t = a + b
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    c = np.clip(np.abs((a * t).sum(1)), 0.5, 1)
    n = np.stack([t[:, 1], -t[:, 0]], 1)
    return [tuple(q) for q in P + n * (d / c)[:, None]]


def tapa(p, F, cont, alto, mat, r=0.002, comba=0.0, anillos=4, base=0.0, nb=3, hundir=0.0, mat_centro=None, desde=0.6):
    """Placa moldeada de contorno redondeado: canto recto, arista en cuarto de círculo de radio r y cara
    combada. F: matriz 4x4 o función (x, y, z) -> punto, para apoyarla en una superficie curva. hundir hace una
    depresión en el centro (botones de dedo)."""
    c = np.mean(np.array(cont), 0)
    r = min(r, alto * 0.98)
    filas = [(np.array(cont, float), base)]
    for k in range(nb + 1):
        a = PI / 2 * k / nb
        filas.append((np.array(abrir(cont, -r * (1 - math.cos(a)))), base + alto - r + r * math.sin(a)))
    ult = filas[-1][0]
    for k in range(1, anillos):
        s = 1 - k / anillos
        filas.append((c + (ult - c) * s, base + alto + comba * (1 - s * s) - hundir * (1 - s * s)))
    n = len(cont)
    pts = [(x, y, z) for P, z in filas for x, y in P]
    f, m = [], []
    for i in range(len(filas) - 1):
        for j in range(n):
            l = (j + 1) % n
            f.append((i * n + j, i * n + l, (i + 1) * n + l, (i + 1) * n + j))
            m.append(mat_centro if mat_centro and i > nb and 1 - (i - nb - 1) / anillos <= desde else mat)
    k = (len(filas) - 1) * n
    f.append(tuple(range(k, k + n)))
    m.append(mat_centro or mat)
    f.append(tuple(range(n))[::-1])
    m.append(mat)
    if callable(F):
        p.agregar([tuple(F(*q)) for q in pts], f, m)
    else:
        with p.en(F):
            p.agregar(pts, f, m)
    return p


def _muestras(base, focos, d):
    """Une una serie uniforme con puntos apretados alrededor de los focos (costuras)."""
    fijo = sorted({round(q + k * d, 5) for q in focos for k in (-1.6, -0.75, 0, 0.75, 1.6)})
    out = list(fijo)
    for b in base:
        if all(abs(b - q) > d * 0.8 for q in fijo):
            out.append(b)
    return sorted(out)


def almohada(p, M, largo, ancho, alto, perfil=None, eje=None, cost=(), trans=(), centro=0.6, mats=('tela_asiento', 'tela_lateral'),
             nx=24, ny=20, r_punta=0.05, r_lado=0.03, n=3.2, surco=0.006, sig=0.006, hilo=True, nb=7, mat_dorso=None):
    """Cuerpo de espuma tapizado. Local: X a lo ancho, Y a lo largo (0..largo), Z hacia la cara.
    ancho(t), alto(t): medidas; perfil(s, t): relieve extra de la cara (s = -1..1); eje(t): corrimiento en Z.
    cost: costuras a lo largo (valores de s); trans: costuras cruzadas (t, s0, s1). centro: |s| hasta donde va la
    tela central. Los bordes salen de una superelipse, por eso se ven blandos."""
    ancho = ancho if callable(ancho) else (lambda t, a=ancho: a)
    alto = alto if callable(alto) else (lambda t, a=alto: a)
    perfil = perfil or (lambda s, t: 0.0)
    eje = eje or (lambda t: 0.0)
    W = ancho(0.5) / 2
    # superelipse: posición por longitud de arco
    u = np.linspace(0, PI, 721)
    cx = np.sign(np.cos(u)) * np.abs(np.cos(u)) ** (2 / n)
    cz = np.abs(np.sin(u)) ** (2 / n)
    q = 0.55                                                # relación alto/ancho para repartir los puntos
    d = np.r_[0, np.cumsum(np.hypot(np.diff(cx), np.diff(cz) * q))]
    d = 1 - 2 * d / d[-1]                                    # s: 1 → -1
    fx = lambda s: np.interp(s, d[::-1], cx[::-1])
    fz = lambda s: np.interp(s, d[::-1], cz[::-1])
    S = np.array(_muestras(np.linspace(-1, 1, nx + 1), list(cost), sig / W))
    te = r_punta / largo
    ts = sorted({te * (1 - math.cos(PI / 2 * k / 7)) for k in range(8)} | {1 - te * (1 - math.cos(PI / 2 * k / 7)) for k in range(8)} |
                {te + (1 - 2 * te) * k / ny for k in range(1, ny)})
    T = _muestras(ts, [a[0] for a in trans], sig / largo)
    T = [t for t in T if 0 <= t <= 1]
    if T[0] > 0:
        T = [0.0] + T
    if T[-1] < 1:
        T = T + [1.0]
    b = np.linspace(-1, 1, nb + 2)[1:-1]                    # puntos del dorso
    top, bot = [], []
    for t in T:
        g = min(t, 1 - t) / te
        k = math.sqrt(max(0.0, 1 - (1 - g) ** 2)) if g < 1 else 1.0
        k = max(k, 0.03)
        w, h = ancho(t) / 2 - r_lado * (1 - k), alto(t) / 2 * k
        z0 = eje(t)
        xs, zs = fx(S) * w, fz(S) * h + z0
        zs = zs + np.array([perfil(s, t) for s in S]) * k
        top.append(np.stack([xs, np.full(len(S), t * largo), zs], 1))
        bs = b[::-1]
        bot.append(np.stack([np.sign(bs) * np.abs(bs) ** 0.8 * w, np.full(nb, t * largo), z0 - h * (1 - np.abs(bs) ** 4) ** 0.5], 1))
    A = np.array(top)
    N = np.cross(np.gradient(A, axis=1), np.gradient(A, axis=0))
    N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[:, :, None]
    G = np.zeros(A.shape[:2])
    for s0 in cost:
        G = np.maximum(G, np.exp(-((S[None, :] - s0) * W / sig) ** 2) * np.array([escalon(0, te * 0.8, min(t, 1 - t)) for t in T])[:, None])
    for t0, sa, sb in trans:
        e = np.array([1.0 if sa - 1e-6 <= s <= sb + 1e-6 else 0.0 for s in S])
        G = np.maximum(G, np.exp(-((np.array(T)[:, None] - t0) * largo / sig) ** 2) * e[None, :])
    A = A + N * (-surco * G)[:, :, None]
    ns, k = len(S), len(S) + nb
    L = np.concatenate([A, np.array(bot)], 1)
    f, m = [], []
    for i in range(len(T) - 1):
        for j in range(k):
            l = (j + 1) % k
            f.append((i * k + j, i * k + l, (i + 1) * k + l, (i + 1) * k + j))
            sm = (S[j] + S[l]) / 2 if l < ns and j < ns - 1 else 2
            m.append(mats[0] if abs(sm) < centro else (mats[1] if j < ns - 1 or not mat_dorso else mat_dorso))
    f += [tuple(range(k))[::-1], tuple((len(T) - 1) * k + j for j in range(k))]
    m += [mats[1]] * 2
    with p.en(M):
        p.agregar(L.reshape(-1, 3), f, m)
        if hilo:                                            # hilo de la costura en el fondo del surco
            for s0 in cost:
                j = int(np.argmin(np.abs(S - s0)))
                i0 = [i for i, t in enumerate(T) if te * 0.3 < t < 1 - te * 0.3]
                c = A[i0, j] + N[i0, j] * 0.0004
                p.barrido(circulo(0.0011, 4), remuestrear(c, 0.02), 'tela_lateral', tapas=False)
    return lambda s, t: V(*[float(np.interp(t, T, [np.interp(s, S, A[i, :, c]) for i in range(len(T))])) for c in range(3)])


def boton(p, M, w, h, mat='plastico_liso', alto=0.004, r=0.0012, rr=0.002, hundir=0.0, n=3):
    return tapa(p, M, rect(w, h, rr, n), alto, mat, r, anillos=2, nb=2, hundir=hundir)


def perilla(p, M, r, h, mat='plastico_gris', estrias=0, marca='impreso_blanco', aro=None):
    """Perilla giratoria con estrías de agarre, arista redondeada y raya indicadora."""
    with p.en(M):
        if aro:
            p.torno([(r * 1.02, 0), (r * 1.13, 0), (r * 1.13, 0.002), (r * 1.07, 0.0035), (r * 1.02, 0.0030)], aro, segs=40, cerrado=True)
        n = estrias or 36
        pr = [(1.0, 0.0), (0.985, h * 0.80), (0.94, h * 0.93), (0.86, h), (0.55, h * 0.985), (0.28, h * 0.96)]
        secs = []
        for q, z in pr:
            g = 0.055 if estrias and q > 0.9 else 0.0
            secs.append([(r * q * (1 - g * (i % 2)) * math.cos(PI * i / n), r * q * (1 - g * (i % 2)) * math.sin(PI * i / n), z) for i in range(2 * n if estrias else n * 2)])
        p.loft(secs, mat)
        if marca:
            p.caja((0, r * 0.66, h * 0.99), (r * 0.09, r * 0.48, 0.0012), marca, 0.0003, seg=1)
    return p


def conector(p, M, w, h, l, mat='plastico_negro', cables=(), sale=(0, 0, 1)):
    """Conector de mazo: cuerpo con refuerzos, traba y manojo de cables que sale por detrás."""
    with p.en(M):
        p.caja((0, 0, l / 2), (w, h, l), mat, 0.0012)
        p.caja((0, 0, l * 0.12), (w * 1.10, h * 1.14, l * 0.18), mat, 0.0010)
        p.caja((0, h * 0.56, l * 0.52), (w * 0.34, h * 0.16, l * 0.62), mat, 0.0008, seg=1)
        p.caja((0, h * 0.66, l * 0.80), (w * 0.26, h * 0.12, l * 0.12), mat, 0.0006, seg=1)
        for k, c in enumerate(cables):
            x = (k - (len(cables) - 1) / 2) * w * 0.8 / max(1, len(cables))
            p.cil((x, 0, l), (x * 0.8, 0, l + 0.012), 0.0011, c, segs=6)
    return p


def canal(w, h, e, labio=0.0):
    """Perfil en U (abierto hacia +Y) de chapa de espesor e, como lazo cerrado antihorario."""
    a = [(-w / 2 + labio, h), (-w / 2, h), (-w / 2, 0), (w / 2, 0), (w / 2, h), (w / 2 - labio, h)] if labio else [(-w / 2, h), (-w / 2, 0), (w / 2, 0), (w / 2, h)]
    if labio:
        i = [(w / 2 - labio, h - e), (w / 2 - e, h - e), (w / 2 - e, e), (-w / 2 + e, e), (-w / 2 + e, h - e), (-w / 2 + labio, h - e)]
    else:
        i = [(w / 2 - e, h), (w / 2 - e, e), (-w / 2 + e, e), (-w / 2 + e, h)]
    return a + i


def emblema(p, M, s, alto, mat='cromo'):
    M = derecho(p, M)
    q = [(-1.15, 0.30), (0.10, 1.30), (1.15, 0.52), (0.62, 0.14), (0.10, 0.52), (-0.18, 0.30),
         (1.15, -0.30), (-0.10, -1.30), (-1.15, -0.52), (-0.62, -0.14), (-0.10, -0.52), (0.18, -0.30)]
    p.prisma([(x * s, y * s) for x, y in q], alto, mat, M, bisel=alto * 0.25)


# ------------------------------------------------------------------ asientos
def apoyacabezas(p, M, w, h, e, postes=0.14, largo=0.10, ny=9, nx=14):
    """M: centro inferior, X a lo ancho, Y hacia arriba, Z hacia la cara."""
    almohada(p, M, h, lambda t: w * (0.90 + 0.10 * math.sin(PI * min(1, t * 0.9 + 0.1))), lambda t: e * (0.80 + 0.30 * math.sin(PI * (0.15 + 0.6 * t))),
             perfil=lambda s, t: -0.006 * (1 - s * s), cost=(-0.62, 0.62), centro=0.62, nx=nx, ny=ny, r_punta=0.045, r_lado=0.035, n=2.7, surco=0.004, sig=0.005, nb=6)
    with p.en(M):
        for s in (1, -1):
            x = s * postes / 2
            p.cil((x, 0.012, 0), (x, -largo, 0), 0.0058, 'cromo', segs=14)
            p.torno([(0.0062, 0), (0.0165, 0), (0.0175, 0.003), (0.0150, 0.0085), (0.0100, 0.0110), (0.0062, 0.0110)], 'plastico_liso',
                    (x, -0.046, 0), (0, 1, 0), segs=20, cerrado=True)
        p.caja((postes / 2 + 0.017, -0.040, 0), (0.010, 0.007, 0.012), 'plastico_liso', 0.0015, seg=1)
        for k in range(4):                                  # muescas de altura del poste
            p.torno([(0.0060, 0), (0.0064, 0.0008), (0.0060, 0.0016)], 'acero', (postes / 2, -0.030 + 0.008 * k - 0.0, 0), (0, 1, 0), segs=14)


def hebilla(p, base, punta, ancho=(0, 1, 0)):
    """Hebilla con su vaina, botón rojo y soporte de chapa. ancho: dirección del lado ancho."""
    base, punta = V(base), V(punta)
    d = (punta - base).normalized()
    M = marco_xy(punta, ancho, d)
    L = (punta - base).length
    with p.en(M):
        c = rect(0.040, 0.024, 0.007, 4)
        p.loft([[(x * k, y * k, z) for x, y in c] for z, k in ((-0.062, 0.62), (-0.060, 0.70), (-0.050, 0.80), (-0.018, 0.98), (-0.004, 1.0), (-0.001, 0.97), (0.0, 0.90))],
               'plastico_liso')
        p.caja((0, 0.0045, 0.0005), (0.028, 0.0105, 0.0032), 'plastico_rojo', 0.0010)
        p.caja((0, -0.0062, 0.0002), (0.027, 0.0026, 0.0014), 'negro_brillo', 0.0002, seg=1)
        p.caja((0, 0, -0.058 - (L - 0.058) / 2 + 0.004), (0.026, 0.0065, L - 0.058 + 0.008), 'plastico_liso', 0.0024)
        p.cil((0, -0.0060, -L), (0, 0.0060, -L), 0.0155, 'zincado', segs=24)
        p.tornillo((0, 0.0060, -L), (0, 1, 0), 11, 0.020, 'brida', par=35, nombre='Perno de la hebilla del cinturón')


def lengueta(p, pos, d, ancho):
    """Lengüeta de la hebilla: cuerpo plástico y hoja de acero con su ventana. d: hacia la punta."""
    d = V(d).normalized()
    M = marco_xy(pos, ancho, V(d).cross(V(ancho)))
    M = M @ Matrix.Rotation(0 if (M.to_3x3() @ V(0, 1, 0)).dot(d) > 0 else PI, 4, 'Z')
    tapa(p, M @ Matrix.Translation((0, 0.006, -0.0045)), redondear([(-0.031, -0.012), (0.031, -0.012), (0.028, 0.016), (-0.028, 0.016)], 0.006, 4), 0.009, 'plastico_liso', 0.0035, anillos=2)
    p.prisma(redondear([(-0.0105, 0.0), (0.0105, 0.0), (0.0105, 0.052), (-0.0105, 0.052)], [0, 0, 0.005, 0.005], 4), 0.0024, 'cromo', M @ Matrix.Translation((0, 0.006, 0)), bisel=0.0004,
             huecos=[rect(0.012, 0.010, 0.002, 2, c=(0, 0.036))[::-1]])


def riel(p, y, x0, x1, z0):
    """Corredera: riel fijo con patas al piso y riel móvil."""
    L = x1 - x0
    pts = [(x0 + L * i / 4, y, 0) for i in range(5)]
    p.barrido(canal(0.036, 0.020, 0.0022, 0.009), [(x, y, z0) for x, y, _ in pts], 'acero_estampado', arriba=(0, 0, 1))
    a = [(x0 + 0.03 + (L - 0.05) * i / 4, y, z0 + 0.0085) for i in range(5)]
    p.barrido(canal(0.014, 0.026, 0.0022), a, 'acero_negro', arriba=(0, 0, 1))
    for i in range(9):                                      # ventanas del trinquete
        p.caja((x0 + L * (0.30 + 0.05 * i), y + 0.0182, z0 + 0.011), (0.0085, 0.0008, 0.0075), 'plastico_liso', 0.0002, seg=1)
    for x in (x0 + 0.012, x1 - 0.012):
        s = 1 if x > (x0 + x1) / 2 else -1
        t = [(x - s * 0.035, z0 + 0.001), (x + s * 0.004, z0 - 0.002), (x + s * 0.014, z0 - 0.019), (x + s * 0.044, z0 - 0.022)]
        q = suavizar([(a, y, b) for a, b in t], 0.012)
        p.barrido(rect(0.030, 0.0030, 0.0010, 2), q, 'acero_negro', arriba=(0, 0, 1))
        p.tornillo((x + s * 0.028, y, z0 - 0.0195), (0, 0, 1), 10, 0.025, 'brida', par=23, nombre='Perno de montaje del asiento')


INC = math.radians(15)                                      # inclinación del respaldo


def marco_respaldo(x, y, z, a=INC):
    return marco_xy((x, y, z), (0, 1, 0), (math.cos(a), 0, math.sin(a)))


def cara_respaldo(t, lado):
    """Punto apenas delante del respaldo del conductor (lado = -1..1 hacia afuera), para apoyar el cinturón."""
    return marco_respaldo(-0.105, 0, 0.470) @ V(lado * 0.24, t * 0.60, 0.075)


def butaca(p, conductor):
    """Butaca en coordenadas del lado derecho (afuera = -Y)."""
    yc = -Y_ASIENTO
    a = math.radians(6)
    M = marco_xy((-0.150, yc, 0.418), (0, -1, 0), (-math.sin(a), 0, math.cos(a)))

    def lomo(s, t):                                         # laterales del almohadón más altos y centro ahuecado
        q = escalon(0.52, 0.80, abs(s)) * (1 - escalon(0.90, 1.0, abs(s)))
        return 0.040 * q * (0.55 + 0.45 * math.sin(PI * min(1, t * 1.15))) - 0.012 * (1 - (s / 0.6) ** 2 if abs(s) < 0.6 else 0) * math.sin(PI * min(1, t * 1.3))
    almohada(p, M, 0.495, lambda t: 0.485 + 0.030 * math.sin(PI * t * 0.9), lambda t: 0.125 + 0.018 * escalon(0.6, 1.0, t), lomo, lambda t: -0.010 * escalon(0.82, 1.0, t),
             cost=(-0.56, 0.56), trans=((0.47, -0.56, 0.56),), centro=0.56, nx=26, ny=15, r_punta=0.062, r_lado=0.052, surco=0.009, sig=0.007, mat_dorso='tela_lateral')

    B = marco_respaldo(-0.105, yc, 0.470)

    def lomo2(s, t):
        q = escalon(0.50, 0.78, abs(s)) * (1 - escalon(0.90, 1.0, abs(s)))
        return 0.054 * q * interp([(0, 0.55), (0.35, 1.0), (0.75, 0.75), (1, 0.15)], t) + 0.014 * math.exp(-((t - 0.28) / 0.16) ** 2) * (1 if abs(s) < 0.5 else max(0, 1 - (abs(s) - 0.5) * 5))
    with p.parte('respaldo'):
        almohada(p, B, 0.600, lambda t: interp([(0, 0.44), (0.30, 0.49), (0.62, 0.490), (1.0, 0.400)], t), lambda t: interp([(0, 0.135), (0.45, 0.125), (1, 0.088)], t), lomo2,
                 lambda t: 0.004 - 0.016 * math.sin(PI * t), cost=(-0.54, 0.54), trans=((0.60, -0.54, 0.54),), centro=0.54, nx=26, ny=19, r_punta=0.060, r_lado=0.055,
                 surco=0.009, sig=0.007, mat_dorso='tela_lateral')
        apoyacabezas(p, B @ Matrix.Translation((0, 0.638, 0.012)), 0.255, 0.165, 0.092)
        # bolsillo portamapas del respaldo
        with p.en(B @ Matrix.Diagonal((1, 1, -1, 1))):
            def bolsa(x, y, z):
                return x, y, z + 0.0705 - 0.085 * (x / 0.24) ** 4 * 0.35 - 0.020 * ((y - 0.22) / 0.2) ** 2 + 0.010 * math.sin(PI * min(1, max(0, (y - 0.08) / 0.30)))
            tapa(p, lambda x, y, z: bolsa(x, y, z), redondear([(-0.155, 0.10), (0.155, 0.10), (0.165, 0.375), (-0.165, 0.375)], [0.05, 0.05, 0.012, 0.012], 5), 0.007, 'tela_lateral', 0.003, anillos=6)
            c = [bolsa(x, 0.369, 0.0075) for x in np.linspace(-0.155, 0.155, 15)]
            p.barrido(circulo(0.0045, 8), c, 'tela_cinturon')
    # base: cuna de chapa, travesaños y correderas
    with p.en(M):
        cuna = redondear([(-0.205, 0.03), (0.205, 0.03), (0.205, 0.43), (-0.205, 0.43)], 0.03, 4)
        tapa(p, Matrix.Translation((0, 0, -0.092)), cuna, 0.040, 'acero_negro', 0.010, anillos=2)
        for y in (0.10, 0.36):
            p.cil((-0.205, y, -0.098), (0.205, y, -0.098), 0.011, 'acero_negro', segs=16)
    for s in (1, -1):
        y = yc + s * 0.192
        riel(p, y, -0.175, 0.240, 0.283)
        for x, z in ((-0.120, 0.342), (0.225, 0.372)):
            p.caja((x, y, (z + 0.306) / 2), (0.050, 0.0032, z - 0.306 + 0.022), 'acero_negro', 0.0012)
            p.tornillo((x, y - 0.0016, 0.322), (0, -1, 0), 8, 0.016, 'tuerca_brida', par=35, nombre='Tuerca de la corredera al almohadón')
        # articulación del respaldo
        q = V(-0.112, yc + s * 0.236, 0.452)
        pl = redondear([(-0.055, -0.075), (0.040, -0.075), (0.030, 0.02), (0.012, 0.13), (-0.050, 0.12), (-0.035, 0.02)], 0.012, 3)
        p.prisma(pl, 0.0040, 'acero_negro', marco_xy(q, (1, 0, 0), (0, -1, 0)), bisel=0.0008)
        p.cil(q + V(0, -0.009, 0), q + V(0, 0.009, 0), 0.030, 'zincado_amarillo', segs=36, bisel=0.002)
        p.tornillo(q + V(-0.030, s * 0.002, -0.052), (0, s, 0), 10, 0.020, 'brida', par=35, nombre='Perno de la articulación del respaldo')
    # barra delantera para correr el asiento
    y0, y1 = yc - 0.180, yc + 0.180
    p.tubo([(0.10, y0, 0.302), (0.27, y0, 0.302), (0.335, y0 + 0.012, 0.330), (0.348, y0 + 0.05, 0.338), (0.348, y1 - 0.05, 0.338), (0.335, y1 - 0.012, 0.330), (0.27, y1, 0.302), (0.10, y1, 0.302)],
           0.0065, 'acero_negro', segs=10, paso=0.02)
    # cubierta lateral de afuera con la palanca de reclinación (y la bomba de altura en el del conductor)
    F = marco_xy((0, yc - 0.246, 0), (1, 0, 0), (0, -1, 0))
    cub = redondear([(-0.185, 0.500), (-0.150, 0.535), (-0.090, 0.520), (-0.050, 0.440), (0.080, 0.405), (0.290, 0.412), (0.325, 0.385), (0.300, 0.345), (0.050, 0.330), (-0.150, 0.340), (-0.180, 0.400)][::-1],
                    [0.03, 0.03, 0.03, 0.04, 0.05, 0.02, 0.015, 0.02, 0.05, 0.02, 0.05][::-1], 4)

    def lat(x, y, z):
        return F @ V(x, y, z - 0.012 + 0.006 * math.sin(PI * (x + 0.19) / 0.52))
    # la cubierta no es estrellada: se arma por tiras verticales
    xs = np.linspace(-0.183, 0.320, 34)
    sup = lambda x: interp([(-0.186, 0.470), (-0.165, 0.520), (-0.130, 0.532), (-0.095, 0.520), (-0.045, 0.440), (0.02, 0.415), (0.10, 0.408), (0.280, 0.410), (0.322, 0.385)], x)
    inf = lambda x: interp([(-0.186, 0.440), (-0.165, 0.360), (-0.10, 0.338), (0.10, 0.332), (0.295, 0.345), (0.322, 0.375)], x)
    secs = []
    for x in xs:
        a0, a1 = inf(x), sup(x)
        h = 0.010 + 0.006 * math.sin(PI * (x + 0.19) / 0.52)
        r = min(0.010, (a1 - a0) * 0.3)
        ys = [(a0, -0.010), (a0, h - r), (a0 + r * 0.3, h - r * 0.3), (a0 + r, h), ((a0 + a1) / 2, h + 0.004), (a1 - r, h), (a1 - r * 0.3, h - r * 0.3), (a1, h - r), (a1, -0.010)]
        secs.append([tuple(F @ V(x, y, z)) for y, z in ys])
    p.loft(secs, 'plastico_negro')
    e = V(-0.128, yc - 0.2665, 0.462)
    p.cil(e, e + V(0, -0.012, 0), 0.0215, 'plastico_liso', bisel=0.003, segs=32)
    # palanca de reclinación
    m = marco_xy(e + V(0, -0.008, 0), (1, 0, 0), (0, -1, 0))
    pal = [(t, 0.013 - 0.004 * t, w) for t, w in ((0, 0.017), (0.15, 0.0175), (0.4, 0.014), (0.75, 0.013), (0.95, 0.011), (1.0, 0.005))]
    secs = []
    for t, h, w in pal:
        x, y = 0.012 + 0.135 * t, -0.016 * t - 0.030 * t * t
        secs.append([tuple(m @ V(x, y + b * w, 0.001 + c * h)) for b, c in ((-1, 0.1), (-0.95, 0.7), (-0.7, 1.0), (0, 1.12), (0.7, 1.0), (0.95, 0.7), (1, 0.1))])
    p.loft(secs, 'plastico_liso')
    p.tornillo(e + V(0.215, 0.001, -0.068), (0, -1, 0), 5, 0.014, 'phillips', 'zincado', nombre='Tornillo de la cubierta del asiento')
    if conductor:                                           # palanca larga de ajuste de altura
        q = V(0.085, yc - 0.2645, 0.378)
        p.cil(q, q + V(0, -0.012, 0), 0.0190, 'plastico_liso', bisel=0.003, segs=32)
        m = marco_xy(q + V(0, -0.006, 0), (1, 0, 0), (0, -1, 0))
        secs = []
        for t, w in ((0, 0.0165), (0.12, 0.0170), (0.35, 0.0125), (0.7, 0.0140), (0.93, 0.0125), (1.0, 0.006)):
            x, y = 0.205 * t, -0.006 * math.sin(PI * t) + 0.012 * t * t
            secs.append([tuple(m @ V(x, y + b * w, 0.001 + c * 0.012)) for b, c in ((-1, 0.1), (-0.95, 0.7), (-0.7, 1.0), (0, 0.80), (0.7, 1.0), (0.95, 0.7), (1, 0.1))])
        p.loft(secs, 'plastico_liso')
    # hebilla del lado del túnel y mazo del asiento
    hebilla(p, (-0.085, yc + 0.250, 0.360), (-0.028, yc + 0.258, 0.525), (1, 0, 0))
    p.tubo([(-0.070, yc + 0.245, 0.345), (0.00, yc + 0.215, 0.318), (0.10, yc + 0.12, 0.330), (0.16, yc + 0.05, 0.300), (0.19, yc + 0.02, 0.272)], 0.0032, 'corrugado', segs=8, paso=0.02)
    conector(p, marco_xy((0.185, yc + 0.022, 0.268), (0, 1, 0), (0.6, -0.3, -0.05)), 0.020, 0.012, 0.024, 'plastico_blanco')


def asiento_der(p):
    with p.en(Matrix.Translation((0, 0, DZ_BUTACA))):
        butaca(p, False)


def asiento_izq(p):
    with p.en(ESPEJO_Y @ Matrix.Translation((0, 0, DZ_BUTACA))):
        butaca(p, True)


def asiento_trasero(p):
    """Banco enterizo y respaldo partido 60/40 (la parte ancha a la izquierda), 9G."""
    with p.en(Matrix.Translation((0, 0, 0.045))):              # el piso sube a 0,39 debajo del banco
        _asiento_trasero(p)


def _asiento_trasero(p):
    a = math.radians(6)
    M = marco_xy((-1.045, 0, 0.395), (0, -1, 0), (-math.sin(a), 0, math.cos(a)))
    plazas = (-0.36, 0.36)

    def lomo(s, t):
        x = s * 0.62
        q = sum(math.exp(-((x - c) / 0.13) ** 2) for c in plazas)
        return -0.016 * q * math.sin(PI * min(1, t * 1.25)) + 0.010 * math.exp(-(x / 0.10) ** 2) + 0.016 * escalon(0.80, 0.93, abs(s)) * (1 - escalon(0.95, 1, abs(s)))
    k = 0.62
    almohada(p, M, 0.470, 1.235, lambda t: 0.100 + 0.050 * escalon(0.15, 1, t), lomo, cost=(-0.79, -0.17, 0.17, 0.79), trans=((0.52, -0.79, 0.79),), centro=0.79,
             nx=27, ny=11, r_punta=0.065, r_lado=0.045, surco=0.009, sig=0.007, n=3.6)
    def limite(q, c, y0=0.533):                                       # el pasarruedas entra en las esquinas de atrás y de abajo
        y = np.abs(q[:, 1])
        return np.where(y > 0.38, np.sign(q[:, 1]) * (0.38 + (y - 0.38) * (y0 + (0.622 - y0) * c - 0.38) / (0.622 - 0.38)), q[:, 1])
    for q in p.v:                                           # la espuma copia el piso y el lomo del túnel
        q[:, 1] = limite(q, np.clip((q[:, 0] + 0.905) / 0.10, 0, 1), 0.438)
        cab = np.exp(-((q[:, 0] + 0.684) / 0.05) ** 2 - ((np.abs(q[:, 1]) - 0.549) / 0.05) ** 2) > 0.12     # cable del sensor de rueda
        q[:, 2] = np.where(cab, np.maximum(q[:, 2], 0.482), q[:, 2])
        q[:, 2] = np.maximum(q[:, 2], [z_chapa(x, y) + 0.027 for x, y in q[:, :2]])
    inc = math.radians(14)
    apoyo = {}
    for y0, y1, cab in ((-0.115, 0.622, (0.0, 0.40)), (-0.622, -0.122, (-0.40,))):
        yc, w = (y0 + y1) / 2, y1 - y0
        B = marco_xy((-1.000, yc, 0.455), (0, 1, 0), (math.cos(inc), 0, math.sin(inc)))
        W = w / 2
        fuera = 1 if yc > 0 else -1

        def ancho(t):
            return w
        c0 = [(c - yc) / W for c in ((0.36,) if yc > 0 else (-0.36,))]

        def lomo2(s, t, c0=c0, W=W, fuera=fuera):
            q = sum(math.exp(-((s - c) * W / 0.13) ** 2) for c in c0)
            return -0.016 * q * (1 - 0.4 * t) + 0.022 * escalon(0.66, 0.86, s * fuera) * (1 - escalon(0.93, 1, s * fuera)) * (1 - 0.5 * t) + 0.012 * math.exp(-((t - 0.25) / 0.18) ** 2)
        n0 = len(p.v)
        with p.parte('respaldo_izq' if fuera > 0 else 'respaldo_der'):
            c1 = (-0.42, 0.70) if yc > 0 else (-0.62, 0.72)
            apoyo[fuera] = B, W, yc, almohada(p, B, 0.560, ancho, lambda t: interp([(0, 0.135), (0.4, 0.125), (1, 0.095)], t), lomo2, cost=c1, trans=((0.62, min(c1), max(c1)),), centro=0.70 if yc > 0 else 0.62,
                     nx=int(11 + w * 13), ny=12, r_punta=0.050, r_lado=0.040, surco=0.009, sig=0.007, n=3.6, mat_dorso='alfombra')
            for q in p.v[n0:]:
                q[:, 1] = limite(q, np.clip((q[:, 2] - 0.755) / 0.10, 0, 1), 0.438)
                # el dorso se afina delante del resorte y del respiradero del tanque
                xm = np.interp(q[:, 2], [0.62, 0.76, 0.83], [-1.044, -1.076, -1.20])
                q[:, 0] = np.where(np.abs(q[:, 1]) > 0.40, np.maximum(q[:, 0], xm), q[:, 0])
            for c in cab:
                ch = abs(c) < 0.1
                apoyacabezas(p, B @ Matrix.Translation((c - yc, 0.560 + (0.020 if ch else 0.032), 0.004)), 0.225 if ch else 0.245, 0.105 if ch else 0.130, 0.075 if ch else 0.082, 0.12, 0.07, ny=7, nx=12)
            # perilla de rebatimiento con su marco, arriba y afuera
            q = B @ Matrix.Translation((fuera * (W - 0.050), 0.548, -0.004))
            q = q @ Matrix.Rotation(-PI / 2, 4, 'X')
            tapa(p, q, rect(0.052, 0.036, 0.008), 0.006, 'plastico_liso', 0.002, anillos=2)
            p.cil(q @ V(0, 0, 0.004), q @ V(0, 0, 0.024), 0.0075, 'plastico_liso', bisel=0.002, segs=20)
            p.cil(q @ V(0, 0, 0.020), q @ V(0, 0, 0.030), 0.0125, 'plastico_liso', bisel=0.003, segs=24)
            p.cil(q @ V(0, 0, 0.0285), q @ V(0, 0, 0.0304), 0.0070, 'plastico_rojo', segs=16)
        # bisagras inferiores
        for y in (max(y0 + 0.012, -0.400), min(y1 - 0.012, 0.400)):
            pl = redondear([(-0.030, -0.075), (0.030, -0.075), (0.022, 0.0), (0.018, 0.085), (-0.018, 0.085), (-0.022, 0.0)], 0.010, 3)
            p.prisma(pl, 0.0040, 'acero_negro', marco_xy((-1.052, y, 0.430), (1, 0, 0), (0, 1, 0)), bisel=0.0008)
            p.cil((-1.052, y - 0.007, 0.445), (-1.052, y + 0.007, 0.445), 0.014, 'zincado', segs=24)
            p.tornillo((-1.052, y + (0.002 if y > yc else -0.002), 0.475), (0, 1 if y > yc else -1, 0), 10, 0.02, 'brida', par=23, nombre='Perno de la articulación del respaldo trasero')
    # cuna del almohadón, bisagras delanteras y tapas
    for y in (0.36, -0.36):
        q = suavizar([(-0.655, y, 0.400), (-0.625, y, 0.386), (-0.618, y, 0.368), (-0.640, y, 0.351), (-0.720, y, 0.3495)], 0.010)
        p.barrido(rect(0.050, 0.0035, 0.001, 2), q, 'acero_negro', arriba=(0.3, 0, 1))
        p.tornillo((-0.672, y, 0.3525), (0, 0, 1), 10, 0.022, 'brida', par=35, nombre='Perno de la bisagra del asiento trasero')
    # molduras alfombradas entre el respaldo y el pasarruedas: tapan la manguera de la boca de carga y el resorte
    for s in (1, -1):
        planta = suavizar([(-1.055, 0.4425, 0), (-0.945, 0.4425, 0), (-0.918, 0.470, 0), (-0.916, 0.540, 0), (-0.930, 0.625, 0)], 0.018)
        planta = [tuple(q) for q in remuestrear([tuple(q)[:2] for q in planta], n=13)]
        filas = [(0.360, 1.16), (0.410, 1.10), (0.470, 1.0), (0.690, 1.0), (0.735, 0.97), (0.762, 0.84), (0.776, 0.60), (0.780, 0.25)]
        n = len(planta)
        cara = lambda e: [(-1.055 + (x + 1.055) * k - e * 0.7 * k, s * (0.625 + (y - 0.625) * k + e * 0.7 * k), z - e * (1 - k)) for z, k in filas for x, y in planta]
        fs = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(filas) - 1) for j in range(n - 1)]
        N = n * len(filas)
        fs = [q[::s] for q in fs] + [tuple(k + N for k in q[::-s]) for q in fs]
        p.agregar(cara(0) + cara(0.0035), fs, 'alfombra')
    # hebillas de las tres plazas y pasacintas del cinturón central
    for y, x in ((0.150, -0.950), (-0.165, -0.950), (-0.085, -0.950)):
        hebilla(p, (x - 0.020, y, 0.400), (x + 0.032, y, 0.520), (0, 1, 0))
    tapa(p, marco_xy((-1.137, 0.115, 1.000), (0, 1, 0), (0.0, 0, 1)), rect(0.075, 0.044, 0.010), 0.014, 'plastico_liso', 0.004, anillos=2)
    B, W, yc, sup = apoyo[1]
    c = [(-1.128, 0.115, 1.012), (-1.108, 0.115, 1.013)] + [tuple(B @ (sup((0.115 - 0.02 * (1 - t) - yc) / W, t) + V(0, 0, 0.0115))) for t in (0.95, 0.88, 0.76, 0.62, 0.48, 0.34, 0.24)] + [(-0.915, 0.092, 0.520), (-0.862, 0.090, 0.5030)]
    c = suavizar(c, 0.022)
    p.barrido(rect(0.046, 0.0014), c, 'tela_cinturon', arriba=lambda t: (1, 0, 0.35))
    lengueta(p, (-0.862, 0.090, 0.5035), (1, 0, 0.02), (0, 1, 0))


# ------------------------------------------------------------------ paneles de puerta

def panel_puerta(p, x0, x1, borde_tras, brazo, delantera, teclas):
    """Panel moldeado de la puerta izquierda. Local: X = x del auto, Y = z, Z hacia la cabina."""
    # el plano medio acompaña la caída de la contrachapa y el dorso la copia punto a punto
    F = marco_xy((0, 0.7991, 0), (1, 0, 0), (0, -0.9965, -0.0837))

    def dorso(z):
        return -(interp([(0.35, 0.773), (0.45, 0.777), (0.55, 0.778), (0.65, 0.775), (0.75, 0.767), (0.85, 0.753), (0.93, 0.733), (0.97, 0.717), (1.00, 0.703)], z) - 0.0015 - (0.7991 - 0.084 * z))

    def zm(z):                                              # la parte de arriba se estira hasta el borde del vidrio
        return z if z < 0.7625 else 0.7625 + (z - 0.7625) * 1.53
    # estaciones de altura: (z, salida del brazo, salida sin brazo, material de la franja que sigue hacia arriba)
    filas = [(0.398, -0.006, -0.006, 'plastico_negro'), (0.402, 0.004, 0.004, 'plastico_negro'), (0.412, 0.010, 0.010, 'plastico_negro'), (0.46, 0.012, 0.012, 'plastico_negro'),
             (0.49, 0.012, 0.012, 'plastico_negro'), (0.52, 0.012, 0.012, 'plastico_negro'), (0.55, 0.012, 0.012, 'plastico_negro'), (0.58, 0.012, 0.012, 'plastico_negro'),
             (0.605, 0.012, 0.012, 'plastico_negro'), (0.625, 0.012, 0.012, 'plastico_negro'), (0.645, 0.013, 0.012, 'plastico_negro'),
             (0.668, 0.018, 0.012, 'plastico_negro'), (0.690, 0.036, 0.012, 'plastico_negro'), (0.706, 0.047, 0.012, 'plastico_negro'), (0.722, 0.0535, 0.012, 'plastico_negro'),
             (0.738, 0.0555, 0.012, 'plastico_negro'), (0.750, 0.0545, 0.012, 'plastico_negro'), (0.757, 0.0495, 0.012, 'plastico_negro'), (0.7605, 0.041, 0.011, 'plastico_negro'),
             (0.7615, 0.028, 0.009, 'plastico_negro'), (0.7625, 0.013, 0.006, 'tela_asiento'), (0.768, 0.008, 0.006, 'tela_asiento'), (0.785, 0.0115, 0.010, 'tela_asiento'), (0.81, 0.013, 0.012, 'tela_asiento'),
             (0.835, 0.0115, 0.0115, 'tela_asiento'), (0.848, 0.006, 0.006, 'tablero_grano'), (0.852, 0.008, 0.008, 'tablero_grano'), (0.857, 0.015, 0.015, 'tablero_grano'), (0.870, 0.021, 0.021, 'tablero_grano'),
             (0.890, 0.0235, 0.0235, 'tablero_grano'), (0.907, 0.021, 0.021, 'tablero_grano'), (0.918, 0.0215, 0.0215, 'tablero_grano'), (0.924, 0.0200, 0.0200, 'tablero_grano'), (0.925, 0.0180, 0.0180, 'tablero_grano')]
    # la línea del apoyabrazos sube hacia adelante y se funde con la moldura superior
    def ola(x, z):
        return 0.042 * escalon(x1 - 0.42, x1 - 0.02, x) * escalon(0.60, 0.75, z) * (1 - escalon(0.80, 0.93, z)) - 0.030 * escalon(x0 + 0.30, x0, x) * escalon(0.60, 0.73, z) * (1 - escalon(0.80, 0.92, z))
    nx = 32
    pts, f, m = [], [], []
    us = np.r_[0, 0.004, 0.012, np.linspace(0.03, 0.97, nx - 5), 0.988, 0.996, 1.0]
    n = len(us)
    for k, (z, ha, hs, mat) in enumerate(filas):
        esq = 0.020 * max(0.0, 1 - (z - 0.398) / 0.030) ** 2 + 0.012 * max(0.0, 1 - (0.925 - z) / 0.018) ** 2
        xa, xb = borde_tras(zm(z)) + esq, x1 - esq - (0.030 * escalon(0.60, 0.40, z) if delantera else 0.0)
        for u in us:
            x = xa + (xb - xa) * u
            h = hs + (ha - hs) * brazo(x)
            q = min(u, 1 - u) * (xb - xa)
            h = -0.006 + (h + 0.006) * math.sqrt(max(0, 1 - max(0.0, 1 - q / 0.012) ** 2)) if q < 0.012 else h
            pts.append((x, zm(z + ola(x, z)), h))
    for i in range(len(filas) - 1):
        for j in range(n - 1):
            f.append((i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j))
            m.append(filas[i][3])
    N = len(filas)
    orilla = [j for j in range(n)] + [i * n + n - 1 for i in range(1, N)] + [(N - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(N - 2, 0, -1)]
    base = len(pts)                                         # canto y dorso plano
    pts += [(pts[i][0], pts[i][1], dorso(pts[i][1])) for i in orilla]
    for k in range(len(orilla)):
        l = (k + 1) % len(orilla)
        f.append((orilla[l], orilla[k], base + k, base + l))
        m.append('plastico_liso')
    izq = [0] + list(range(len(orilla) - 1, len(orilla) - N + 1, -1)) + [len(orilla) - N + 1]
    der = list(range(n - 1, n + N - 1))
    for k in range(N - 1):
        f.append((base + izq[k + 1], base + der[k + 1], base + der[k], base + izq[k]))
        m.append('plastico_liso')
    with p.en(F):
        p.agregar(pts, f, m)
        # burlete rascavidrio
        p.barrido(rect(0.007, 0.006, 0.002, 2), [(x, zm(0.926), 0.0175) for x in np.linspace(borde_tras(0.985) + 0.015, x1 - 0.015, 12)], 'goma', arriba=(0, 1, 0))
        L = x1 - x0
        # manija interior cromada en su cazoleta
        xm = x1 - (0.20 if delantera else 0.13)
        c = redondear([(-0.062, -0.026), (0.056, -0.026), (0.064, 0.0), (0.056, 0.026), (-0.062, 0.026)], [0.016, 0.016, 0.02, 0.016, 0.016], 5)
        with p.en(Matrix.Translation((xm, zm(0.806 + ola(xm, 0.806)), 0.0125))):
            p.barrido(rect(0.008, 0.007, 0.0025, 3), [(*q, 0.0035) for q in remuestrear(c + [c[0]], n=32)[:-1]], 'plata_mate', cerrado=True, arriba=(0, 0, 1))
            tapa(p, Matrix.Translation((0, 0, 0.0)), abrir(c, -0.002), 0.0038, 'plastico_liso', 0.001, anillos=4, hundir=0.002)
            secs = []                                       # gatillo curvo cromado
            for t in np.linspace(0, 1, 13):
                x = 0.044 - 0.082 * t
                w = 0.0125 + 0.003 * math.sin(PI * t) - 0.006 * escalon(0.90, 1, t) - 0.003 * escalon(0.12, 0, t)
                z = 0.0065 + 0.0095 * math.sin(PI * (0.12 + 0.80 * t))
                secs.append([(x, b * w, z + c) for b, c in ((-1, 0), (-0.85, 0.0022), (0, 0.0032), (0.85, 0.0022), (1, 0), (0.85, -0.0016), (0, -0.0010), (-0.85, -0.0016))])
            p.loft(secs, 'cromo')
            p.caja((0.0515, 0.0, 0.0065), (0.009, 0.020, 0.0085), 'plastico_liso', 0.002)       # traba del seguro
            p.caja((0.0515, 0.006, 0.0108), (0.0045, 0.004, 0.0008), 'plastico_rojo', 0.0002, seg=1)
        # parlante: aro, malla abombada y perforaciones
        xp, zp, rp = (x1 - 0.145, 0.535, 0.080) if delantera else (x1 - 0.130, 0.535, 0.068)
        with p.en(Matrix.Translation((xp, zp, 0.0105))):
            p.torno([(rp, -0.002), (rp + 0.009, -0.002), (rp + 0.0085, 0.0045), (rp + 0.004, 0.0085), (rp - 0.001, 0.0080), (rp - 0.003, 0.0045)], 'plastico_liso', segs=56, cerrado=True)
            zc = lambda r: 0.0050 + 0.0045 * (1 - (r / rp) ** 2)
            p.torno([(rp - 0.002, 0.0)] + [(rp * k, zc(rp * k)) for k in (0.97, 0.75, 0.5, 0.25, 0)], 'plastico_negro', segs=48)
            v, g = [], []
            paso = 0.0112
            for i in range(-9, 10):
                for j in range(-9, 10):
                    x, y = paso * (i + 0.5 * (j % 2)), paso * 0.866 * j
                    r = math.hypot(x, y)
                    if r < rp * 0.93:
                        b = len(v)
                        v += [(x + 0.0038 * math.cos(PI * k / 3), y + 0.0038 * math.sin(PI * k / 3), zc(r) + 0.00035) for k in range(6)]
                        g.append(tuple(range(b, b + 6)))
            _orientado(p, v, g, 'sellador')
        # portamapas con labio
        xa, xb = (x0 + 0.10, x1 - 0.275) if delantera else (x0 + 0.27, x1 - 0.235)
        secs = []
        e = [(1 - math.cos(PI / 2 * i / 8)) * 0.045 / (xb - xa) for i in range(9)]
        for t in e + [0.2, 0.35, 0.5, 0.65, 0.8] + [1 - q for q in e[::-1]]:
            x = xa + (xb - xa) * t
            q = min(1.0, min(t, 1 - t) * (xb - xa) / 0.045)
            k = math.sqrt(max(0.0, 1 - (1 - q) ** 2))
            h = 0.010 + 0.036 * max(k, 0.04)
            zt = 0.570 + 0.026 * t * t - 0.006 * (1 - k)
            z0 = 0.430 + 0.016 * (1 - k)
            secs.append([(x, z0, 0.008), (x, z0 + 0.002, 0.012 + (h - 0.012) * 0.55), (x, z0 + 0.014, h - 0.003), (x, z0 + 0.04, h), (x, zt - 0.02, h + 0.002 * k), (x, zt - 0.004, h + 0.0025 * k), (x, zt, h - 0.001),
                         (x, zt - 0.002, h - 0.0045), (x, zt - 0.02, h - 0.0055 * k - 0.001), (x, 0.50, max(0.009, h - 0.010)), (x, 0.480, 0.0085)])
        p.loft(secs, 'plastico_negro')
        # base de mandos sobre el apoyabrazos: teclas levantavidrios y hueco para tirar
        xs = 0.360 if delantera else -0.550
        A = marco_xy((xs, 0.7605, 0.0325), (1, 0, 0), (0, 1, 0.03))   # X adelante, Y hacia la puerta (-Z local), Z arriba
        largo = 0.150 if teclas == 4 else 0.062
        tapa(p, A, rect(largo, 0.036, 0.010, 5), 0.0032, 'negro_brillo' if teclas == 4 else 'plastico_liso', 0.0012, anillos=2)
        pos = [(-0.052, -0.008), (-0.052, 0.009), (-0.022, -0.008), (-0.022, 0.009)] if teclas == 4 else [(0, 0)]
        for x, y in pos:
            q = A @ Matrix.Translation((x, y, 0.003))
            w, h = (0.021, 0.0125) if teclas == 4 else (0.030, 0.020)
            secs = []                                       # tecla basculante: nariz levantada
            for t in np.linspace(0, 1, 7):
                z = 0.0022 + 0.0034 * t ** 2
                secs.append([tuple(q @ V(-w / 2 + w * t, b * h, c * z)) for b, c in ((-0.5, 0), (-0.5, 0.8), (-0.42, 1), (0.42, 1), (0.5, 0.8), (0.5, 0))])
            p.loft(secs, 'plastico_gris')
            p.caja(q @ V(-w * 0.12, 0, 0.0028), (w * 0.30, 0.0006, 0.0010), 'impreso_blanco', 0.0002, seg=1)
        if teclas == 4:                                     # bloqueo de vidrios y perilla de los espejos
            boton(p, A @ Matrix.Translation((0.008, -0.007, 0.003)), 0.016, 0.012, 'plastico_gris', 0.003)
            boton(p, A @ Matrix.Translation((0.008, 0.008, 0.003)), 0.016, 0.012, 'plastico_gris', 0.003)
            perilla(p, A @ Matrix.Translation((0.044, 0.0, 0.003)), 0.0125, 0.010, 'plastico_liso', 14, aro='plastico_gris')
        # manija de tiro: hueco con reborde en el apoyabrazos
        A = marco_xy((xs - (0.150 if teclas == 4 else 0.115), 0.7605, 0.0330), (1, 0, 0), (0, 1, 0.03))
        c = rect(0.100, 0.026, 0.012, 6)
        p.barrido(circulo(0.0022, 8), [tuple(A @ V(*q, 0.0012)) for q in remuestrear(c + [c[0]], n=40)[:-1]], 'plastico_liso', cerrado=True)
        tapa(p, A, abrir(c, -0.001), 0.0014, 'sellador', 0.0005, anillos=2)
        # tapón y tornillos
        for x, z, h in ((xs + 0.115, 0.735, 0.012 + 0.0435 * brazo(xs + 0.115)), (x0 + 0.05 if delantera else x1 - 0.045, 0.425, 0.0112), (x1 - 0.035, zm(0.890), 0.0235)):
            p.torno([(0, 0), (0.0068, 0), (0.0064, 0.0014), (0.0045, 0.0018), (0, 0.0012)], 'plastico_liso', (x, z, h - 0.0004), segs=20)
        p.tornillo((xs - (0.150 if teclas == 4 else 0.115), 0.7622, 0.0335), (0, 1, 0), 5, 0.02, 'phillips', nombre='Tornillo del panel de la puerta')


def _orientado(p, v, caras, mat, alto=0.0003):
    """Placas sueltas muy finas (perforaciones, símbolos): caja mínima para que la normal quede bien definida."""
    V2, F2 = [], []
    for c in caras:
        b = len(V2)
        q = [v[i] for i in c]
        n = len(q)
        ce = np.mean(np.array(q), 0)
        V2 += q + [tuple(ce + np.array((0, 0, -alto * 2.0)))]
        F2.append(tuple(range(b, b + n)))
        F2 += [(b + (k + 1) % n, b + k, b + n) for k in range(n)]
    p.agregar(V2, F2, mat)


def tapizados(p, chofer):
    def tras_del(z):
        return interp([(0.40, -0.096), (0.60, -0.106), (0.93, -0.124)], z)

    def tras_tra(z):
        r = 0.385
        if z < 0.66:
            return max(-1.068, -1.195 + math.sqrt(max(0.0, r * r - (z - 0.3015) ** 2)))
        return -1.068
    with p.parte('del'):
        panel_puerta(p, -0.110, 0.755, tras_del, lambda x: 1 - escalon(0.36, 0.56, x), True, 4 if chofer else 1)
    with p.parte('tra'):
        panel_puerta(p, -1.068, -0.330, tras_tra, lambda x: (1 - escalon(-0.52, -0.42, x)) * escalon(-1.02, -0.90, x), False, 1)


def tapizado_izq(p):
    tapizados(p, True)


def tapizado_der(p):
    with p.en(ESPEJO_Y):
        tapizados(p, False)



# ------------------------------------------------------------------ tablero
def lip(y):
    """x del labio trasero del acolchado: se adelanta hacia las puntas."""
    return 0.553 + 0.062 * (abs(y) / 0.67) ** 2.2


def frente(y):
    return 0.945 - 0.150 * (abs(y) / 0.67) ** 2.4


def cresta(y):
    return 1.030 - 0.020 * (abs(y) / 0.67) ** 2


def z_tapa(x, y):
    """Altura del acolchado superior."""
    a, b = lip(y) + 0.10, frente(y)
    return cresta(y) - 0.045 * escalon(a, b, x) if x > a else cresta(y) - 0.030 * ((a - x) / 0.10) ** 3


def _medio(y):
    l, z = lip(y), cresta(y) - 0.070
    v = 0.052 - 0.018 * escalon(0.12, 0.30, y)              # vuelta corta delante de los conductos de climatización
    return [(l + v, z), (l + 0.034, z - 0.001), (l + 0.027, z - 0.008), (l + 0.022, 0.93), (l + 0.020, 0.90), (l + 0.021, 0.868), (l + 0.025, 0.848), (l + 0.032, 0.840), (l + v, 0.838)]


def _bajo(y):
    l = lip(y)
    c = [(0.052 - 0.018 * escalon(0.12, 0.30, y), 0.832), (0.030, 0.831), (0.021, 0.825), (0.017, 0.812), (0.0175, 0.79), (0.021, 0.765), (0.030, 0.735), (0.044, 0.702), (0.062, 0.670),
         (0.080, 0.647), (0.096, 0.634), (0.115, 0.628), (0.135, 0.628)]
    # del lado del acompañante (y > 0 en el marco espejado) termina antes de la caja de climatización
    m = 0.135 + (min(0.135, 0.670 - l) - 0.135) * escalon(0.09, 0.16, y)
    return [(l + (d if d <= 0.030 or z > 0.80 else 0.030 + (d - 0.030) * (m - 0.030) / 0.105), z) for d, z in c]


def x_cara(y, z):
    """x de la cara del tablero (paneles medio y bajo) a la altura z."""
    c = _medio(y)[1:-1] if z > 0.836 else _bajo(y)[1:-1]
    return float(np.interp(z, [q[1] for q in c][::-1], [q[0] for q in c][::-1]))


def EN_CARA(X, Z, h):
    """Apoya un punto (X hacia la derecha del que mira, Z, salida) sobre la cara del tablero."""
    e = 0.004
    t = V(x_cara(-X, Z + e) - x_cara(-X, Z - e), 0, 2 * e).normalized()
    return V(x_cara(-X, Z) - t.z * h, -X, Z + t.x * h)


def cascara(p, perfil, ys, e, mat, cortes=(), bisel=0.0):
    """Panel de espesor e: perfil(y) = [(x, z)] de adelante hacia abajo, recorrido por afuera."""
    secs = []
    for y in ys:
        q = np.array(perfil(y), float)
        t = np.gradient(q, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        i = q + np.stack([-t[:, 1], t[:, 0]], 1) * (-e if _mano(q) else e)
        secs.append([(a, y, b) for a, b in q] + [(a, y, b) for a, b in i[::-1]])
    b = Pieza().loft(secs, mat)
    if cortes:
        p.booleana(b, *cortes, bisel=bisel)
    else:
        p.sumar(b)


def _mano(q):
    """True si el lado interior queda a la derecha del recorrido (el interior del tablero está hacia +X y abajo)."""
    c = np.array((0.80, 0.80))
    k = len(q) // 2
    t = q[k] - q[k - 1]
    n = np.array((-t[1], t[0]))
    return n @ (c - q[k]) < 0


def tapa_cara(p, X0, X1, z0, z1, rc, alto, mat, r=0.0035, comba=0.003, fondo=0.012, nx=18, nz=10):
    """Tapa moldeada que sigue la cara curva del tablero (guantera): bordes en cuarto de círculo."""
    def orilla(a, b, n):                                    # (posición, hundimiento) con el borde redondeado
        q = [(r * (1 - math.sin(t)), r * (1 - math.cos(t))) for t in np.linspace(PI / 2, 0, 4)]
        L = b - a
        return [(a, r + fondo)] + [(a + u, d) for u, d in q] + [(a + r + (L - 2 * r) * k / n, 0.0) for k in range(1, n)] + [(b - u, d) for u, d in q[::-1]] + [(b, r + fondo)]
    us = orilla(X0, X1, nx)
    pts, f = [], []
    for x, dx in us:
        e = min(x - X0, X1 - x)
        c = rc - math.sqrt(max(0.0, rc * rc - (rc - e) ** 2)) if e < rc else 0.0
        for z, dz in orilla(z0 + c, z1 - c, nz):
            q = (1 - (2 * (x - X0) / (X1 - X0) - 1) ** 2) * (1 - (2 * (z - z0) / (z1 - z0) - 1) ** 2)
            pts.append(tuple(EN_CARA(x, z, alto - max(dx, dz) + comba * q)))
    n = nz + 9
    N = len(us)
    f = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(N - 1) for j in range(n - 1)]
    o = [i * n for i in range(N)] + [(N - 1) * n + j for j in range(1, n)] + [i * n + n - 1 for i in range(N - 2, -1, -1)] + [j for j in range(n - 2, 0, -1)]
    f.append(tuple(o[::-1]))
    p.agregar(pts, f, mat)


def rejilla_redonda(p, M, r):
    """Difusor redondo orientable: aro plateado, bola con aletas y rueda de cierre."""
    with p.en(M):
        p.torno([(r - 0.003, -0.030), (r + 0.002, -0.004), (r + 0.0065, -0.001), (r + 0.0070, 0.0025), (r + 0.0045, 0.0050), (r + 0.0015, 0.0045), (r - 0.0005, 0.0015), (r - 0.0055, -0.030)], 'plata_mate', segs=56, cerrado=True)
        p.torno([(r - 0.0058, -0.022), (r - 0.0012, -0.010), (r - 0.0014, 0.0005), (r - 0.0045, 0.0020), (r - 0.0065, -0.0005), (r - 0.0085, -0.022)], 'plastico_liso', segs=48, cerrado=True)
        ri = r - 0.0052
        p.torno([(0, -0.0205), (ri, -0.0205), (ri, -0.0195), (0, -0.0195)], 'sellador', segs=40)
        for k in range(-3, 4):
            y = k * ri * 0.27
            w = math.sqrt(max(0.0, ri * ri - y * y)) - 0.0008
            with p.en(Matrix.Translation((0, y, -0.0065)) @ Matrix.Rotation(math.radians(28), 4, 'X')):
                p.prisma(rect(0.012, 0.0020, 0.0009, 2), 2 * w, 'plastico_liso', marco_xy((0, 0, 0), (0, 0, 1), (1, 0, 0)), bisel=0.0002, seg=1)
        for k in (-1, 0, 1):
            p.caja((k * ri * 0.5, 0, -0.0160), (0.0016, 2 * math.sqrt(ri * ri * (1 - k * k * 0.25)) - 0.002, 0.006), 'plastico_liso', 0.0)
        p.caja((0, 0, 0.0005), (0.016, 0.0080, 0.010), 'plastico_gris', 0.0022)
        for k in (-1, 0, 1):
            p.caja((k * 0.004, 0, 0.0056), (0.0010, 0.0066, 0.0008), 'plastico_liso', 0.0)


def rejilla_rect(p, M, w, h, r=0.008):
    """Difusor rectangular orientable del centro."""
    with p.en(M):
        c = rect(w, h, r, 5)
        ci = abrir(c, -0.0045)
        fil = [(c, -0.004), (c, 0.0015), (abrir(c, -0.0012), 0.0030), (abrir(c, -0.0032), 0.0028), (ci, 0.0008), (ci, -0.020)]
        n = len(c)
        pts = [(x, y, z) for q, z in fil for x, y in q]
        f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(5) for j in range(n)]
        f += [tuple((5 * n + j) for j in range(n))]
        p.agregar(pts, f + [tuple(range(n))[::-1]], ['plastico_liso'] * (5 * n) + ['sellador', 'plastico_liso'])
        wi, hi = w - 0.0095, h - 0.0095
        for k in range(4):
            y = (k - 1.5) * hi / 4
            with p.en(Matrix.Translation((0, y, -0.0050)) @ Matrix.Rotation(math.radians(24), 4, 'X')):
                p.prisma(rect(0.011, 0.0019, 0.0008, 2), wi - (0.004 if k in (0, 3) else 0), 'plastico_liso', marco_xy((0, 0, 0), (0, 0, 1), (1, 0, 0)), bisel=0.0002, seg=1)
        for k in range(7):
            p.caja(((k - 3) * wi / 7.5, 0, -0.0140), (0.0014, hi, 0.006), 'plastico_liso', 0.0)
        p.caja((0, hi / 8, -0.0005), (0.011, 0.0072, 0.013), 'plastico_gris', 0.002)


def linea(p, pts, mat='sellador', r=0.0009, cerrado=True):
    """Junta entre paneles: cordón oscuro muy fino hundido en la cara."""
    p.barrido(circulo(r, 6), pts, mat, cerrado=cerrado)


def interruptor(p, M, w, h, dibujo=None, testigo=False):
    """Interruptor de tablero: marco, tecla con depresión, símbolo y testigo."""
    with p.en(M):
        tapa(p, Matrix.Translation((0, 0, -0.003)), rect(w, h, 0.0025, 3), 0.0045, 'plastico_liso', 0.0010, anillos=1, nb=2)
        tapa(p, Matrix.Translation((0, 0, 0.0008)), rect(w - 0.0035, h - 0.0035, 0.002, 3), 0.0030, 'plastico_negro', 0.0010, anillos=3, nb=2, hundir=0.0012)
        if dibujo:
            dibujo(p, Matrix.Translation((0, 0.003, 0.0028)))
        if testigo:
            p.caja((0, -h * 0.32, 0.0034), (0.006, 0.0016, 0.0008), 'lente_ambar', 0.0003, seg=1)


def trazo(p, M, pts, r=0.00045, mat='impreso_blanco', cerrado=False):
    """Símbolo serigrafiado: línea en relieve de sección rectangular."""
    P = [tuple(M @ V(x, y, 0.0002)) for x, y in pts]
    p.barrido(rect(2 * r, 0.0006), P, mat, cerrado=cerrado, arriba=tuple(M.to_3x3() @ V(0, 0, 1)))


def sim_faro(p, M):
    M = derecho(p, M)
    trazo(p, M, [(0.0010 + 0.0035 * math.cos(a), 0.0035 * math.sin(a)) for a in np.linspace(-PI / 2, PI / 2, 9)] + [(0.001, 0.0035)][:0], cerrado=True)
    for k in (-1, 0, 1):
        trazo(p, M, [(-0.001, k * 0.0022), (-0.0055, k * 0.0022 - 0.0010)])


def sim_espejo(p, M):
    M = derecho(p, M)
    trazo(p, M, [(x, y) for x, y in rect(0.009, 0.006, 0.002, 3)], cerrado=True)
    trazo(p, M, [(-0.002, -0.0055), (0.0, -0.0075), (0.002, -0.0055)])


def sim_capo(p, M):
    M = derecho(p, M)
    trazo(p, M, [(-0.011, -0.003), (-0.011, 0.001), (-0.006, 0.002), (-0.003, 0.005), (0.004, 0.005), (0.008, 0.001), (0.011, 0.0), (0.011, -0.003)], cerrado=True)
    trazo(p, M, [(-0.0065, 0.0024), (-0.0115, 0.0060)])


Z_PISO = 0.240                                              # cara de arriba de la alfombra (chapa a 0,222)
DZ_BUTACA = 0.0135                                          # las butacas apoyan sobre los travesaños del piso
FRENTE_CENTRO = redondear([(-0.112, -0.172), (0.112, -0.172), (0.128, -0.10), (0.142, 0.05), (0.142, 0.148), (-0.142, 0.148), (-0.142, 0.05), (-0.128, -0.10)],
                          [0.016, 0.016, 0.15, 0.10, 0.014, 0.014, 0.10, 0.15], 6)


def z_chapa(x, y):
    """Piso de la carrocería (sin nervaduras): escalón bajo el asiento trasero, túnel y subida al torpedo."""
    z = 0.222 + 0.165 * escalon(0.50, 0.64, -x)
    t = 0.135 * (1 - 0.55 * escalon(0.10, 0.55, -x)) * (1 - escalon(0.60, 0.72, -x))
    return z + t * (1 - escalon(0.085, 0.150, abs(y))) + 0.055 * escalon(0.74, 0.93, x)


def z_alfombra(x, y):
    ay = abs(y)
    z = z_chapa(x, y) + 0.018
    for c in (0.24, -0.18):                                 # travesaños de las butacas
        z = max(z, z_chapa(x, y) + 0.018 + 0.034 * (1 - escalon(0.040, 0.056, abs(x - c))) * escalon(0.13, 0.16, ay))
    if x < -0.33:                                           # deja pasar los cables de freno, el tanque y los bujes del eje trasero
        z = max(z, lineal([(-0.66, 0.392), (-0.62, 0.376), (-0.58, 0.362), (-0.545, 0.312), (-0.50, 0.294), (-0.43, 0.290), (-0.33, 0.240)], x))
        z = max(z, 0.372 * (1 - escalon(0.050, 0.075, 0.600 - ay)) * escalon(0.500, 0.545, -x))
    if -0.45 < x < -0.30:
        z = max(z, z + (0.308 - z) * (1 - escalon(0.175, 0.200, ay)) * escalon(0.30, 0.355, -x))
    if -0.66 < x < -0.48:                                   # asoman los largueros traseros
        z = max(z, 0.346 * (1 - escalon(0.055, 0.085, abs(ay - 0.475))))
    q = x + 0.10 * escalon(0.40, 0.62, ay) * escalon(0.45, 0.80, x)          # el pasarruedas adelanta el plano inclinado
    z = max(z, lineal([(-0.86, 0.1), (0.69, 0.225), (0.725, 0.262), (0.80, 0.318), (0.90, 0.452), (0.95, 0.560), (1.10, 0.80)], q))
    return max(z, z + (0.318 - z) * escalon(0.680, 0.692, ay) * (1 - escalon(0.50, 0.75, x)))


def alfombras(p):
    xs = [-0.655, -0.62, -0.58, -0.545, -0.50, -0.475, -0.43, -0.38, -0.33, -0.236, -0.220, -0.140, -0.124, 0.0, 0.10, 0.184, 0.200, 0.280, 0.296, 0.42, 0.55, 0.66] + list(np.linspace(0.70, 0.922, 9))
    ys = [0, 0.05, 0.085, 0.10, 0.115, 0.13, 0.15, 0.175, 0.200, 0.32, 0.38, 0.42, 0.475, 0.525, 0.550, 0.600, 0.650, 0.676, 0.686, 0.692]
    ys = [-y for y in ys[:0:-1]] + ys
    n = len(ys)

    def capa(d):
        out = []
        for x in xs:
            for y in ys:
                X = x - (0.10 * escalon(0.40, 0.62, abs(y)) * escalon(0.55, 0.922, x))
                out.append((X, y, min(z_alfombra(X, y), 0.575) - d))
        for z0 in (0.570, 0.64, 0.70):
            for y in ys:
                z = z0 - (z0 - 0.570) * 0.42 * escalon(0.40, 0.46, y)     # más bajo detrás del soplador
                out.append((0.926 - 0.070 * escalon(0.40, 0.60, abs(y)) + d, y, z - d * 0.5))
        return out
    N = len(xs) + 3
    a, b = capa(0), capa(0.007)
    f = []
    for i in range(N - 1):
        for j in range(n - 1):
            q = (i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1)
            f += [q, tuple(k + N * n for k in q[::-1])]
    o = [j for j in range(n)] + [i * n + n - 1 for i in range(1, N)] + [(N - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(N - 2, 0, -1)]
    f += [(o[k], o[(k + 1) % len(o)], o[(k + 1) % len(o)] + N * n, o[k] + N * n) for k in range(len(o))]
    p.agregar(a + b, f, 'alfombra')
    # cuatro cubrealfombras de goma con ribete, estrías y botones de fijación
    for s in (1, -1):
        for x0, x1, w in ((0.300, 0.742, 0.205), (-0.428, -0.245, 0.180)):
            yc = s * 0.385
            F = lambda x, y, z: (x, y, z_alfombra(x, y) + 0.0015 + z)
            c = redondear([(x0, yc - w), (x1, yc - w * (0.92 if x0 > 0 else 1)), (x1, yc + w * (0.92 if x0 > 0 else 1)), (x0, yc + w)], 0.045, 6)
            c = [tuple(q) for q in remuestrear(c + [c[0]], n=43)[:-1]]
            tapa(p, F, c, 0.006, 'alfombra', 0.002, anillos=5, nb=2)
            p.barrido(circulo(0.0040, 6), [F(x, y, 0.0045) for x, y in abrir(c, -0.003)], 'goma', cerrado=True)
            if s < 0 and x0 > 0:                            # talonera del conductor
                h = rect(0.150, 0.230, 0.02, 4, c=(0.560, yc + 0.02))
                tapa(p, F, h, 0.0085, 'goma', 0.002, anillos=2, nb=2)
                for k in range(9):
                    y = yc + 0.02 + (k - 4) * 0.022
                    p.caja((0.560, y, z_alfombra(0.560, y) + 0.0108), (0.118, 0.0060, 0.0030), 'goma', 0.0010, seg=1)
            for d in (1, -1):
                q = F(x0 + 0.04, yc + d * w * 0.70, 0.006)
                p.torno([(0, 0), (0.0150, 0), (0.0140, 0.0030), (0.009, 0.0042), (0, 0.0035)], 'plastico_liso', q, segs=24)


def tablero(p):
    with p.en(ESPEJO_Y):                                   # el tablero se describe con el conductor en y < 0
        _tablero(p)


def apoyapie(p):
    """Apoyapié a la izquierda del embrague, sobre el plano inclinado (marco espejado del tablero)."""
    x, y = 0.752, -0.628
    a, b = z_alfombra(x - 0.03, y), z_alfombra(x + 0.03, y)
    n = V(a - b, 0, 0.06).normalized()
    taco(p, marco_xy(V(x, y, z_alfombra(x, y)) + n * 0.0075, (0, -1, 0), n), 0.050, 0.150, 9, True)


def _tablero(p):
    Y = 0.664
    ys = [Y * math.sin(PI / 2 * t) if False else Y * t for t in np.linspace(-1, 1, 45)]
    # contorno del hueco del cuadro (y, z) y del centro
    yc = -CUADRO.y
    arco = [(yc - 0.173, 0.904), (yc + 0.173, 0.904), (yc + 0.173, 0.945)] + [(yc + 0.173 * math.cos(a), 0.945 + 0.122 * math.sin(a)) for a in np.linspace(0.15, PI - 0.15, 15)] + [(yc - 0.173, 0.945)]
    MX = marco_xy((0.60, 0, 0), (0, 1, 0), (1, 0, 0))
    hueco = lambda: Pieza().prisma(arco, 0.20, 'plastico_liso', MX, bisel=0)
    centro = lambda: Pieza().prisma([(x, 0.815 + y) for x, y in abrir(FRENTE_CENTRO, 0.0012)], 0.30, 'plastico_liso', MX, bisel=0)
    vents = [Pieza().cil((0.45, s * 0.592, 0.905), (0.72, s * 0.592, 0.905), 0.0530, 'plastico_liso', bisel=0, segs=56) for s in (1, -1)]

    # 1. acolchado superior, con la ranura del desempañador
    def arriba(y):
        l, f, z = lip(y), frente(y), cresta(y)
        pr = [(f, z_tapa(f, y) - 0.022), (f + 0.001, z_tapa(f, y) - 0.006), (f - 0.004, z_tapa(f, y) - 0.001)]
        for x in np.linspace(f - 0.015, l + 0.10, 11):
            pr.append((x, z_tapa(x, y)))
        pr += [(l + 0.070, z - 0.0012), (l + 0.044, z - 0.0055), (l + 0.024, z - 0.0130), (l + 0.010, z - 0.0240), (l + 0.002, z - 0.0370), (l, z - 0.048), (l + 0.004, z - 0.0585), (l + 0.015, z - 0.0655), (l + 0.032, z - 0.067), (l + 0.052, z - 0.066)]
        return pr
    xd = lambda y: frente(y) - 0.052
    cd = Pieza()
    cd.barrido(rect(0.032, 0.05, 0.0), [(xd(y), y, z_tapa(xd(y), y)) for y in np.linspace(-0.44, 0.44, 25)], 'plastico_liso', arriba=(0, 0, 1))
    cascara(p, arriba, ys, 0.0040, 'tablero_grano', [hueco(), cd])
    # rejilla del desempañador: marco, fondo y aletas
    c = [(xd(y) + s * 0.0145, y) for s, r in ((1, np.linspace(-0.438, 0.438, 25)), (-1, np.linspace(0.438, -0.438, 25))) for y in r]
    p.barrido(rect(0.0050, 0.0050, 0.0015, 2), [(x, y, z_tapa(x, y) + 0.0002) for x, y in c], 'plastico_liso', cerrado=True, arriba=(0, 0, 1))
    p.barrido(rect(0.030, 0.0020), [(xd(y), y, z_tapa(xd(y), y) - 0.0120) for y in np.linspace(-0.438, 0.438, 25)], 'sellador', arriba=(0, 0, 1))
    for y in np.linspace(-0.429, 0.429, 56):
        p.caja((xd(y), y, z_tapa(xd(y), y) - 0.0040), (0.0270, 0.0026, 0.0070), 'plastico_liso', 0.0)
    p.barrido(rect(0.0026, 0.0062), [(xd(y), y, z_tapa(xd(y), y) - 0.0040) for y in np.linspace(-0.434, 0.434, 25)], 'plastico_liso', arriba=(0, 0, 1))
    for s in (1, -1):                                       # rejillas chicas de los vidrios laterales
        M = marco_xy((0.755, s * 0.605, z_tapa(0.755, 0.605) + 0.0002), (0.25, -s, 0), (0.05, s * 0.03, 1))
        tapa(p, M, rect(0.070, 0.030, 0.008, 4), 0.0030, 'plastico_liso', 0.0012, anillos=1)
        for k in range(6):
            p.caja(M @ V((k - 2.5) * 0.0098, 0, 0.0030), (0.018, 0.0050, 0.0010), 'sellador', 0.0, (M.to_3x3() @ Matrix.Rotation(PI / 2, 3, 'Z')))
    # sensor de luz en el centro del acolchado
    q = V(0.835, 0.0, z_tapa(0.835, 0))
    p.torno([(0, -0.002), (0.0145, -0.002), (0.0145, 0.0010), (0.0120, 0.0025), (0.0090, 0.0060), (0.0050, 0.0080), (0, 0.0085)], 'negro_brillo', q, (0, 0, 1), segs=28)

    # 2. visera del cuadro de instrumentos
    secs = []
    est = [(0.5290, 0.1870, 1.0820, 0.905, 0.048), (0.5275, 0.1895, 1.0860, 0.905, 0.048), (0.5310, 0.1920, 1.0895, 0.905, 0.047), (0.5450, 0.1930, 1.0910, 0.90, 0.042),
           (0.580, 0.1930, 1.0910, 0.90, 0.034), (0.630, 0.1885, 1.0860, 0.92, 0.020), (0.690, 0.1750, 1.0720, 0.95, 0.010), (0.740, 0.1560, 1.0530, 0.97, 0.0), (0.785, 0.1200, 1.0270, 0.98, 0.0), (0.818, 0.0800, 1.0030, 0.985, 0.0)]
    est = est[:4] + [tuple(q) for q in suavizar(est[3:], n=15)[1:]]
    for x, w, zt, zb, ra in est:
        def arq(w, zt, m=2.35):
            o = []
            for a in np.linspace(0, PI, 29):
                cy, sz = math.cos(a), math.sin(a)
                k = abs(sz) ** (2 / m)
                o.append((x + ra * (1 - k) ** 1.3, yc + w * math.copysign(abs(cy) ** (2 / m), cy), zb + (zt - zb) * k))
            return o
        e = 0.0065
        secs.append(arq(w, zt) + arq(w - e, zt - e)[::-1])
    p.loft(secs, 'tablero_grano')

    # 3. panel medio (acompañante y conductor) con las bocas
    llave = Pieza().cil((0.50, yc - 0.0, 0.888), (0.70, yc, 0.800), 0.070, 'plastico_liso', bisel=0, segs=40)
    cascara(p, _medio, ys, 0.0032, 'tablero_grano', [hueco(), centro(), llave, *vents])
    # 4. panel inferior con guantera y rodillera
    guan = redondear([(-0.612, 0.655), (-0.172, 0.655), (-0.172, 0.816), (-0.612, 0.816)], 0.016, 4)
    lleno = Pieza()
    tapa(lleno, EN_CARA, [tuple(q) for q in remuestrear(abrir(guan, 0.0014) + [abrir(guan, 0.0014)[0]], n=61)[:-1]], 0.05, 'plastico_negro', 0.001, anillos=6, base=-0.025, nb=1)
    banco = Pieza().caja((x_cara(0.585, 0.790), -0.585, 0.788), (0.06, 0.1015, 0.0325), 'plastico_liso', 0.0)
    cascara(p, _bajo, ys, 0.0032, 'plastico_negro', [centro(), Pieza().cil((0.50, yc, 0.888), (0.70, yc, 0.790), 0.070, 'plastico_liso', bisel=0, segs=40), lleno, banco])
    tapa_cara(p, -0.612, -0.172, 0.655, 0.816, 0.016, 0.0010, 'plastico_negro')
    tapa(p, EN_CARA, [tuple(q) for q in remuestrear(abrir(guan, 0.010) + [abrir(guan, 0.010)[0]], n=41)[:-1]], 0.002, 'sellador', 0.0005, anillos=4, base=-0.0205, nb=1)
    # cajón de la guantera detrás de la tapa, y su cerradura
    p.caja((0.6225, 0.372, 0.729), (0.035, 0.370, 0.082), 'plastico_liso', 0.008)
    m = redondear([(-0.040, -0.0145), (0.040, -0.0145), (0.040, 0.0145), (-0.040, 0.0145)], 0.0085, 4)
    G = lambda x, y, h: EN_CARA(-0.392 + x, 0.786 + y, h + 0.0040)
    tapa(p, G, m, 0.0030, 'plastico_liso', 0.0010, anillos=3, hundir=0.0012)
    tapa(p, lambda x, y, h: G(x, y - 0.0035, h + 0.0015), [(a * 0.90, b * 0.55) for a, b in m], 0.0062, 'plastico_negro', 0.0022, anillos=2)

    # 5. molduras plateadas a los dos lados del centro, entre el panel medio y el inferior
    for a, b in ((0.146, 0.655), (-0.146, -0.290), (-0.450, -0.655)):
        t = np.linspace(a, b, max(4, int(abs(b - a) / 0.025)))
        p.barrido(redondear([(-0.0045, -0.004), (0.0045, -0.004), (0.0045, 0.0035), (0, 0.0055), (-0.0045, 0.0035)], 0.0015, 2), [(x_cara(y, 0.850) + 0.0035, y, 0.8355) for y in t], 'plata_mate',
                  arriba=(-1, 0, 0))
    # 6. aireadores de las puntas
    for s in (1, -1):
        q = V(x_cara(0.592, 0.905) - 0.0010, s * 0.592, 0.905)
        n = V(-1, -s * 0.10, 0.03)
        rejilla_redonda(p, marco_xy(q, (0, -1, 0), n), 0.0470)
        p.fuelle(q - n.normalized() * 0.028, q - n.normalized() * 0.075, 0.044, 0.036, 3, 'plastico_liso', prof=0.06, segs=24)
    # 7. tapa del airbag del acompañante: línea de rotura y leyenda
    c = redondear([(-0.522, 0.868), (-0.218, 0.868), (-0.218, 0.938), (-0.522, 0.938)], 0.010, 4)
    linea(p, [tuple(EN_CARA(x, z, 0.0)) for x, z in remuestrear(c + [c[0]], n=70)[:-1]], r=0.0011)
    d = EN_CARA(-0.245, 0.880, 0) - EN_CARA(-0.305, 0.880, 0)
    p.texto('SRS AIRBAG', 0.0075, 'plastico_gris', derecho(p, marco_xy(EN_CARA(-0.275, 0.880, 0.0005), d, V(0, 0, 1).cross(d) * -1)), 0.0010, fuente=FUENTE)
    # 8. lado del conductor: teclas, tapa de fusibles, palanca del capó
    p.caja((x_cara(0.585, 0.790) + 0.013, -0.585, 0.788), (0.010, 0.115, 0.045), 'sellador', 0.001, seg=1)
    for k, d in enumerate((sim_faro, sim_espejo, None)):
        q = EN_CARA(0.585 + (k - 1) * 0.0335, 0.788, 0.0002)
        interruptor(p, marco_xy(q, (0, -1, 0), (-1, 0, -0.06)), 0.0315, 0.0300, d, k == 0)
    c = redondear([(0.172, 0.652), (0.650, 0.652), (0.650, 0.762), (0.172, 0.762)], 0.012, 4)
    linea(p, [tuple(EN_CARA(x, z, 0.0)) for x, z in remuestrear(c + [c[0]], n=80)[:-1]], r=0.0011)
    c = rect(0.110, 0.060, 0.008, 4, c=(0.590, 0.705))
    tapa(p, EN_CARA, [tuple(q) for q in remuestrear(c + [c[0]], n=41)[:-1]], 0.0030, 'plastico_negro', 0.0014, anillos=3)
    tapa(p, EN_CARA, rect(0.030, 0.007, 0.003, 3, c=(0.590, 0.683)), 0.0042, 'plastico_liso', 0.001, anillos=2, hundir=0.0010)
    q = V(lip(-0.50) + 0.098, -0.500, 0.640)
    M = marco_xy(q, (0, -1, 0), (-0.80, 0, -0.45))
    tapa(p, M, rect(0.070, 0.036, 0.009, 4), 0.020, 'plastico_liso', 0.0055, comba=0.0015, anillos=3)
    sim_capo(p, M @ Matrix.Translation((0, 0.001, 0.0212)))
    for x in (0.215, 0.360, 0.620):
        p.tornillo(EN_CARA(x, 0.664, 0.0), (EN_CARA(x, 0.664, 1.0) - EN_CARA(x, 0.664, 0.0)), 5, 0.016, 'phillips', 'acero_negro', nombre='Tornillo de la tapa inferior del tablero')
    # 9. tapas laterales
    for s in (1, -1):
        A, B, C = arriba(s * Y), _medio(s * Y), _bajo(s * Y)
        borde = [(x, z) for x, z in A[1:-2]] + [(x, z) for x, z in B[1:-1]] + [(x, z) for x, z in C[1:]] + [(0.755, 0.655), (0.765, 0.80), (frente(Y) - 0.004, 0.86)]
        p.prisma(abrir(borde[::-1], -0.0010), 0.0040, 'tablero_grano', marco_xy((0, s * (Y + 0.0022), 0), (1, 0, 0), (0, -1, 0)), bisel=0.0012)
    # 10. travesaño metálico del tablero, con placas de fijación a los parantes y riostras al túnel
    p.cano((0.775, -0.640, 0.880), (0.775, 0.640, 0.880), 0.0225, 0.0205, 'acero_negro', segs=32)
    for s in (1, -1):
        pl = redondear([(-0.045, -0.060), (0.045, -0.060), (0.045, 0.030), (0.020, 0.045), (-0.020, 0.045), (-0.045, 0.030)], 0.010, 3)
        p.prisma(pl, 0.0035, 'acero_negro', marco_xy((0.775, s * 0.6420, 0.885), (1, 0, 0), (0, 1, 0)), bisel=0.0006)
        for z in (0.846, 0.912):
            p.tornillo((0.800, s * 0.6400, z), (0, -s, 0), 8, 0.025, 'brida', par=23, nombre='Perno de montaje del tablero')
        t = suavizar([(0.606, s * 0.100, 0.690), (0.609, s * 0.100, 0.620), (0.614, s * 0.096, 0.520), (0.624, s * 0.091, 0.450), (0.632, s * 0.082, 0.392), (0.615, s * 0.070, 0.368)], 0.03)
        p.barrido(canal(0.030, 0.014, 0.0025), t, 'acero_negro', arriba=(0, s, 0.05))
        p.tornillo((0.628, s * 0.0760, 0.383), (0, s, 0.5), 6, 0.016, 'brida', nombre='Perno de la riostra del tablero')
    alfombras(p)
    apoyapie(p)


# ------------------------------------------------------------------ consola
CS = marco_xy((0.556, 0, 0.815), (0, -1, 0), (-1, 0, 0.06))   # frente del centro: X a la derecha del que mira, Y arriba


def audio(p, M):
    with p.en(M):
        tapa(p, Matrix.Translation((0, 0, -0.004)), rect(0.186, 0.100, 0.006, 4), 0.0075, 'plastico_liso', 0.0018, anillos=2)
        z = 0.0032
        tapa(p, Matrix.Translation((0, 0.0300, z)), rect(0.118, 0.0270, 0.004, 4), 0.0016, 'pantalla', 0.0006, anillos=2)
        p.barrido(rect(0.0016, 0.0016, 0.0004, 1), [(x, y + 0.0300, z + 0.0010) for x, y in rect(0.1205, 0.0295, 0.005, 4)], 'plata_mate', cerrado=True, arriba=(0, 0, 1))
        p.texto('FM1  98.1', 0.0120, 'impreso_blanco', Matrix.Translation((-0.010, 0.0300, z + 0.0018)), 0.0005, fuente=FUENTE)
        p.texto('MHz', 0.0050, 'impreso_blanco', Matrix.Translation((0.041, 0.0258, z + 0.0018)), 0.0004, fuente=FUENTE)
        p.texto('ST', 0.0042, 'impreso_blanco', Matrix.Translation((0.041, 0.0372, z + 0.0018)), 0.0004, fuente=FUENTE)
        # ranura del CD con su labio
        tapa(p, Matrix.Translation((0, 0.0080, z)), rect(0.128, 0.0060, 0.0028, 4), 0.0010, 'plastico_negro', 0.0004, anillos=1, nb=2)
        p.caja((0, 0.0080, z + 0.0009), (0.122, 0.0022, 0.0010), 'sellador', 0.0)
        p.texto('COMPACT DISC', 0.0026, 'impreso_blanco', Matrix.Translation((0, 0.0018, z + 0.0002)), 0.0003)
        for s in (1, -1):                                   # columnas laterales
            for k, t in enumerate((('EJECT', 'FM/AM', 'CD', 'DISP') if s < 0 else ('AUX', 'AUDIO', 'RPT', 'RDM'))):
                q = Matrix.Translation((s * 0.0765, 0.0375 - k * 0.0170, z))
                boton(p, q, 0.0235, 0.0130, 'plastico_gris', 0.0030, 0.0010, 0.0028)
                p.texto(t, 0.0034, 'impreso_blanco', q @ Matrix.Translation((0, 0, 0.0031)), 0.0003)
        for k in range(6):                                  # memorias
            q = Matrix.Translation(((k - 2.5) * 0.0205, -0.0085, z))
            boton(p, q, 0.0190, 0.0100, 'plastico_gris', 0.0030, 0.0010, 0.0022)
            p.texto(str(k + 1), 0.0048, 'impreso_blanco', q @ Matrix.Translation((0, 0, 0.0031)), 0.0003, fuente=FUENTE)
        perilla(p, Matrix.Translation((0, -0.0315, z)), 0.0145, 0.0150, 'plastico_liso', 26, aro='plata_mate')
        for s in (1, -1):
            for j, (w, t) in enumerate((('SEEK', 1), ('TUNE', 0))):
                q = Matrix.Translation((s * 0.0385, -0.0255 - j * 0.0145, z))
                boton(p, q, 0.0340, 0.0115, 'plastico_gris', 0.0030, 0.0010, 0.0030)
                x = s * 0.0095
                p.prisma([(x - s * 0.0020, -0.0022), (x + s * 0.0024, 0), (x - s * 0.0020, 0.0022)][::s], 0.0006, 'impreso_blanco', q @ Matrix.Translation((0, 0, 0.0031)), bisel=0)
                p.texto(w, 0.0030, 'impreso_blanco', q @ Matrix.Translation((-s * 0.0040, 0, 0.0031)), 0.0003)


def clima(p, M):
    """Mandos de climatización: temperatura, ventilador y salida de aire, con A/C, recirculación y luneta (7A)."""
    with p.en(M):
        c = redondear([(-0.092, -0.038), (0.092, -0.038), (0.107, 0.0), (0.107, 0.040), (-0.107, 0.040), (-0.107, 0.0)], [0.020, 0.020, 0.03, 0.006, 0.006, 0.03], 5)
        tapa(p, Matrix.Translation((0, 0, -0.004)), c, 0.0070, 'plastico_negro', 0.0018, anillos=2)
        z = 0.0030
        for k, x in enumerate((-0.0710, 0, 0.0710)):
            y = 0.004
            q = Matrix.Translation((x, y, z))
            p.torno([(0.0240, -0.001), (0.0350, -0.001), (0.0345, 0.0010), (0.0330, 0.0016), (0.0250, 0.0014)], 'plastico_liso', (x, y, z), segs=48, cerrado=True)
            with p.en(q):
                # perilla: falda, cuerpo estriado y aleta de agarre
                p.torno([(0.0235, 0), (0.0235, 0.0060), (0.0225, 0.0090), (0.0205, 0.0105), (0, 0.0108)], 'plastico_gris', segs=48)
                p.torno([(0.0236, 0.0015), (0.0244, 0.0020), (0.0244, 0.0042), (0.0236, 0.0048)], 'plata_mate', segs=48)
                a0 = (-35, 0, 48)[k]
                with p.en(Matrix.Rotation(math.radians(-a0), 4, 'Z')):
                    secs = []
                    for t in np.linspace(-1, 1, 9):
                        w = 0.0068 * (1 - 0.25 * t * t)
                        h = 0.0235 - 0.0050 * t * t - 0.006 * max(0, abs(t) - 0.85) / 0.15
                        secs.append([(b * w, t * 0.0215, zz) for b, zz in ((-1.15, 0.0095), (-1.0, h - 0.003), (-0.8, h - 0.0008), (0, h), (0.8, h - 0.0008), (1.0, h - 0.003), (1.15, 0.0095))])
                    p.loft(secs, 'plastico_gris')
                    p.caja((0, 0.0140, 0.0226), (0.0016, 0.0100, 0.0012), 'impreso_blanco', 0.0003, seg=1)
            if k == 0:                                      # azul → rojo
                for i in range(11):
                    a = math.radians(225 - 27 * i)
                    p.caja((x + 0.0300 * math.cos(a), y + 0.0300 * math.sin(a), z + 0.0017), (0.0034, 0.0022, 0.0006), 'cable_azul' if i < 5 else 'cable_rojo' if i > 5 else 'impreso_blanco', 0.0,
                           Matrix.Rotation(a + PI / 2, 3, 'Z'))
            elif k == 1:
                for i, t in enumerate('01234'):
                    a = math.radians(210 - 60 * i)
                    p.texto(t, 0.0050, 'impreso_blanco', Matrix.Translation((x + 0.0298 * math.cos(a), y + 0.0298 * math.sin(a), z + 0.0017)), 0.0004, fuente=FUENTE)
            else:                                           # salidas: cara, cara+pies, pies, pies+vidrio, vidrio
                for i in range(5):
                    a = math.radians(200 - 55 * i)
                    q2 = Matrix.Translation((x + 0.0300 * math.cos(a), y + 0.0300 * math.sin(a), z + 0.0014))
                    if i < 4:
                        p.torno([(0, 0), (0.0009, 0), (0.0009, 0.0006), (0, 0.0006)], 'impreso_blanco', q2 @ V(0.0006, 0.0021, 0), segs=8)
                        trazo(p, q2, [(0.0008, 0.0010), (0.0002, -0.0012), (-0.0018, -0.0014), (-0.0020, -0.0030)], 0.00035)
                    if i in (0, 1):
                        trazo(p, q2, [(-0.0036, 0.0016), (-0.0010, 0.0016)], 0.0003)
                    if i in (1, 2, 3):
                        trazo(p, q2, [(-0.0036, -0.0024), (-0.0024, -0.0026)], 0.0003)
                    if i in (3, 4):
                        for j in (-1, 0, 1):
                            trazo(p, q2, [(0.0020 + j * 0.0012, -0.0026), (0.0024 + j * 0.0012, -0.0008), (0.0020 + j * 0.0012, 0.0008)], 0.00022)
        for x, y, t in ((-0.0355, -0.0245, 'A/C'), (0.0355, -0.0245, None), (-0.0355, 0.0305, 'REC')):
            q = Matrix.Translation((x, y, z))
            p.torno([(0.0072, 0), (0.0088, 0), (0.0088, 0.0012), (0.0080, 0.0018), (0.0072, 0.0012)], 'plata_mate', (x, y, z), segs=28, cerrado=True)
            p.torno([(0.0070, 0), (0.0070, 0.0022), (0.0062, 0.0030), (0, 0.0026)], 'plastico_gris', (x, y, z), segs=28)
            if t == 'A/C':
                p.texto(t, 0.0038, 'impreso_blanco', q @ Matrix.Translation((0, 0, 0.0028)), 0.0004, fuente=FUENTE)
            elif t == 'REC':
                trazo(p, q @ Matrix.Translation((0, 0, 0.0026)), [(0.0036 * math.cos(a), 0.0024 * math.sin(a)) for a in np.linspace(0.6, 5.4, 12)], 0.0003)
            else:
                trazo(p, q @ Matrix.Translation((0, 0, 0.0026)), rect(0.0076, 0.0052, 0.001, 2), 0.0003, cerrado=True)
                for j in (-1, 0, 1):
                    trazo(p, q @ Matrix.Translation((0, 0, 0.0026)), [(j * 0.0019, -0.0018), (j * 0.0019 + 0.0004, 0), (j * 0.0019, 0.0018)], 0.00025)
            p.caja((x + 0.0118, y, z + 0.0002), (0.0016, 0.0030, 0.0008), 'lente_ambar', 0.0, seg=1)


def toma_12v(p, M):
    with p.en(M):
        p.torno([(0.0105, -0.030), (0.0135, -0.004), (0.0180, -0.001), (0.0185, 0.0016), (0.0165, 0.0032), (0.0125, 0.0030), (0.0108, 0.0008), (0.0095, -0.030)], 'plastico_liso', segs=36, cerrado=True)
        p.torno([(0, -0.028), (0.0104, -0.028), (0.0104, -0.002), (0.0098, -0.002), (0.0098, -0.026), (0, -0.026)], 'acero', segs=32)
        p.cil((0, 0, -0.026), (0, 0, -0.020), 0.0035, 'bronce', segs=14)
        p.texto('12V', 0.0042, 'impreso_blanco', Matrix.Translation((0, 0.0225, 0.0016)), 0.0005, fuente=FUENTE)


def consola(p):
    # frente plateado con los cuatro huecos
    cont = FRENTE_CENTRO
    with p.en(CS):
        b = Pieza()
        tapa(b, Matrix.Translation((0, 0, -0.018)), cont, 0.018, 'plata_mate', 0.0050, comba=0.0, anillos=1, nb=4)
        h = Pieza()
        for s in (1, -1):
            h.prisma(rect(0.1040, 0.0440, 0.009, 5, c=(s * 0.0790, 0.1150)), 0.1, 'plastico_liso', bisel=0)
        h.prisma(rect(0.0290, 0.0320, 0.006, 4, c=(0, 0.1150)), 0.1, 'plastico_liso', bisel=0)
        h.prisma(rect(0.1880, 0.1020, 0.007, 4, c=(0, 0.0300)), 0.1, 'plastico_liso', bisel=0)
        c = redondear([(-0.092, -0.038), (0.092, -0.038), (0.107, 0.0), (0.107, 0.040), (-0.107, 0.040), (-0.107, 0.0)], [0.020, 0.020, 0.03, 0.006, 0.006, 0.03], 5)
        h.prisma([(x, y - 0.0690) for x, y in abrir(c, 0.0010)], 0.1, 'plastico_liso', bisel=0)
        h.prisma(rect(0.1900, 0.0440, 0.010, 5, c=(0, -0.1385)), 0.1, 'plastico_liso', bisel=0)
        p.booleana(b, h, bisel=0.0012, seg=2)
        # cuerpo negro de atrás (carcasas)
        tapa(p, Matrix.Translation((0, 0, -0.080)), abrir(cont, -0.004), 0.050, 'plastico_liso', 0.002, anillos=1)
        for s in (1, -1):
            rejilla_rect(p, Matrix.Translation((s * 0.0790, 0.1150, -0.0010)), 0.1030, 0.0430)
        # balizas
        q = Matrix.Translation((0, 0.1150, -0.0040))
        tapa(p, q, rect(0.0275, 0.0305, 0.005, 4), 0.0075, 'plastico_liso', 0.0020, anillos=3, hundir=0.0008)
        for e, m in ((0.0086, 'plastico_rojo'), (0.0050, 'plastico_rojo')):
            t = [(e * math.cos(a), e * math.sin(a) - 0.001) for a in (PI / 2, PI * 7 / 6, PI * 11 / 6)]
            trazo(p, q @ Matrix.Translation((0, 0, 0.0070)), t, 0.0007, m, cerrado=True)
        audio(p, Matrix.Translation((0, 0.0300, -0.0010)))
        clima(p, Matrix.Translation((0, -0.0690, -0.0010)))
        # bandeja inferior con toma de 12 V
        tapa(p, Matrix.Translation((0, -0.1385, -0.028)), rect(0.1880, 0.0420, 0.009, 5), 0.0030, 'plastico_negro', 0.001, anillos=1)
        c = rect(0.1885, 0.0425, 0.0095, 5, c=(0, -0.1385))
        n = len(c)
        cc = abrir(c, -0.0030)
        p.agregar([(x, y, z) for q, z in ((c, -0.028), (c, -0.0010), (cc, -0.0020), (cc, -0.0265)) for x, y in q],
                  [(i * n + j, i * n + (j + 1) % n, ((i + 1) % 4) * n + (j + 1) % n, ((i + 1) % 4) * n + j) for i in range(4) for j in range(n)], 'plastico_negro')
        toma_12v(p, Matrix.Translation((0.055, -0.1400, -0.0180)))
        q = Matrix.Translation((-0.030, -0.1385, -0.0200))
        tapa(p, q, rect(0.0900, 0.0290, 0.004, 3), 0.0120, 'plastico_liso', 0.003, anillos=2, hundir=0.001)

    # consola delantera: túnel moldeado con portavasos y marco de la palanca
    est = [(0.630, 0.1120, 0.0990, 0.640), (0.590, 0.1120, 0.0990, 0.638), (0.560, 0.1110, 0.0980, 0.632), (0.520, 0.1090, 0.0950, 0.617), (0.470, 0.1070, 0.0920, 0.609), (0.400, 0.1050, 0.0890, 0.6040),
           (0.352, 0.1040, 0.0870, 0.6000), (0.332, 0.1035, 0.0865, 0.5880), (0.318, 0.1030, 0.0865, 0.5600), (0.308, 0.1030, 0.0865, 0.5420), (0.292, 0.1025, 0.0860, 0.5360), (0.250, 0.1010, 0.0850, 0.5340), (0.216, 0.0990, 0.0835, 0.5330),
           (0.203, 0.0970, 0.0810, 0.5290), (0.198, 0.0930, 0.0770, 0.5200)]
    b = Pieza()
    secs = []
    for x, wb, wt, zt in est:
        r = 0.022
        z0 = 0.3725
        lado = [(wb, z0), (wb - 0.001, z0 + 0.06), ((wb + wt) / 2, (z0 + zt) / 2), (wt + 0.002, zt - r * 1.4), (wt - 0.0010, zt - r * 0.7), (wt - r * 0.35, zt - r * 0.28), (wt - r, zt - 0.0010), (wt - r * 2, zt), (0, zt + 0.0008)]
        secs.append([(x, y, z) for y, z in lado] + [(x, -y, z) for y, z in lado[-2::-1]])
    b.loft(secs, 'plastico_negro')
    vasos = []
    for s in (1, -1):
        vasos.append(Pieza().cil((0.2555, s * 0.0405, 0.468), (0.2555, s * 0.0405, 0.60), 0.0365, 'plastico_liso', bisel=0, segs=48))
    c = Pieza()
    c.prisma(redondear([(0.352, -0.062), (0.490, -0.066), (0.490, 0.066), (0.352, 0.062)], 0.022, 5), 0.10, 'plastico_liso', Matrix.Translation((0, 0, 0.605)), bisel=0)
    p.booleana(b, c, *vasos, bisel=0.0014, seg=2)
    for s in (1, -1):
        p.torno([(0.0368, 0), (0.0392, 0), (0.0392, 0.0012), (0.0380, 0.0022), (0.0368, 0.0012)], 'plata_mate', (0.2555, s * 0.0405, 0.5335), segs=56, cerrado=True, a0=18, a1=342)
    # marco plateado de la funda de la palanca
    m = redondear([(0.352, -0.062), (0.490, -0.066), (0.490, 0.066), (0.352, 0.062)], 0.022, 6)
    zf = lambda x: float(np.interp(x, [e[0] for e in est][::-1], [e[3] for e in est][::-1]))
    p.barrido(redondear([(-0.0060, -0.006), (0.0060, -0.006), (0.0060, 0.0010), (0.0020, 0.0036), (-0.0030, 0.0036), (-0.0060, 0.0010)], 0.0012, 2),
              [(x, y, zf(x) + 0.0010) for x, y in remuestrear(m + [m[0]], n=61)[:-1]], 'plata_mate', cerrado=True, arriba=(0, 0, 1))
    for s in (1, -1):
        p.tornillo((0.560, s * 0.1095, 0.41), (0, s, 0), 5, 0.016, 'phillips', 'acero_negro', nombre='Clip de la consola delantera')

    # consola trasera: tapa el sector del freno de mano y lleva un hueco para objetos
    est = [(0.066, 0.052, 0.044, 0.408), (0.060, 0.056, 0.047, 0.418), (0.030, 0.062, 0.050, 0.432), (-0.010, 0.068, 0.053, 0.450), (-0.050, 0.072, 0.056, 0.468), (-0.085, 0.074, 0.058, 0.488), (-0.115, 0.075, 0.060, 0.512), (-0.135, 0.076, 0.061, 0.522),
           (-0.200, 0.076, 0.062, 0.526), (-0.275, 0.075, 0.061, 0.524), (-0.300, 0.073, 0.058, 0.517), (-0.312, 0.069, 0.053, 0.500), (-0.316, 0.064, 0.047, 0.480)]
    b = Pieza()
    secs = []
    for x, wb, wt, zt in est:
        r, z0 = 0.014, 0.362
        lado = [(wb, z0), (wb - 0.0005, z0 + 0.012), ((wb + wt) / 2, (z0 + zt) / 2), (wt + 0.002, zt - r * 1.4), (wt - 0.0010, zt - r * 0.7), (wt - r * 0.35, zt - r * 0.28), (wt - r, zt - 0.0010), (wt - r * 1.8, zt), (0, zt + 0.0008)]
        secs.append([(x, y, z) for y, z in lado] + [(x, -y, z) for y, z in lado[-2::-1]])
    b.loft(secs, 'plastico_negro')
    c = Pieza()
    c.caja((-0.020, 0, 0.470), (0.190, 0.0400, 0.200), 'plastico_liso', 0.006)
    c.caja((-0.215, 0, 0.520), (0.110, 0.086, 0.090), 'plastico_liso', 0.012, seg=3)
    p.booleana(b, c, bisel=0.0016, seg=2)
    tapa(p, Matrix.Translation((-0.215, 0, 0.4755)), rect(0.104, 0.080, 0.010, 4), 0.0020, 'alfombra', 0.0008, anillos=1)
    for s in (1, -1):
        p.torno([(0, 0), (0.0085, 0), (0.0080, 0.0018), (0.004, 0.0024), (0, 0.0016)], 'plastico_liso', (-0.270, s * 0.0745, 0.372), (0, s, 0), segs=20)


# ------------------------------------------------------------------ cuadro de instrumentos
def reloj(p, x, y, r):
    """Cuadrante hundido con su aro."""
    p.torno([(0, 0.0058), (r, 0.0058), (r, 0.0066), (0, 0.0066)], 'cuadrante', (x, y, 0), segs=64)
    p.torno([(r - 0.0005, 0.004), (r + 0.0052, 0.004), (r + 0.0058, 0.0070), (r + 0.0046, 0.0130), (r + 0.0030, 0.0140), (r + 0.0016, 0.0132), (r + 0.0002, 0.0072)], 'plata_mate', (x, y, 0), segs=72, cerrado=True)


def marca(p, x, y, a, r0, r1, w, mat='impreso_blanco', z=0.0067):
    c, s = math.cos(a), math.sin(a)
    r = (r0 + r1) / 2
    p.caja((x + r * c, y + r * s, z), (r1 - r0, w, 0.0006), mat, 0.0, Matrix.Rotation(a, 3, 'Z'))


def aguja(p, x, y, a, l, cola=0.012, hub=0.0075, z=0.0098):
    with p.en(Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z')):
        p.loft([[(q, -w, 0), (q, w, 0), (q, w * 0.4, 0.0011), (q, -w * 0.4, 0.0011)] for q, w in ((-cola, 0.0013), (0, 0.0016), (l * 0.6, 0.0011), (l, 0.00045))], 'aguja')
        p.torno([(hub, -0.0030), (hub, 0.0022), (hub - 0.0012, 0.0036), (0, 0.0042)], 'negro_brillo', segs=32)


def arco_plano(p, x, y, r0, r1, a0, a1, mat, z=0.0067):
    n = max(4, int(abs(a1 - a0) / 0.10))
    q = [(x + r * math.cos(a), y + r * math.sin(a)) for r, l in ((r1, np.linspace(a0, a1, n)), (r0, np.linspace(a1, a0, n))) for a in l]
    if a1 < a0:
        q = q[::-1]
    p.prisma(q, 0.0005, mat, Matrix.Translation((0, 0, z)), bisel=0)


def testigos(p, z):
    """Símbolos normalizados de los testigos, en relieve."""
    T = lambda x, y, k=1.0: Matrix.Translation((x, y, z)) @ Matrix.Scale(k, 4)
    # flechas de giro
    for s in (1, -1):
        c = [(0.0055, 0), (0.0005, 0.0045), (0.0005, 0.0020), (-0.0045, 0.0020), (-0.0045, -0.0020), (0.0005, -0.0020), (0.0005, -0.0045)]
        c = [(s * a, b) for a, b in c]
        p.prisma(c if s < 0 else c[::-1], 0.0005, 'plastico_verde', T(s * 0.0100, 0.0290, 0.85), bisel=0)
    # luz alta
    M = T(0.0, 0.0225, 0.62)
    trazo(p, M, [(0.001 + 0.0040 * math.cos(a), 0.0038 * math.sin(a)) for a in np.linspace(-PI / 2, PI / 2, 9)], 0.0005, 'cable_azul', cerrado=True)
    for k in (-1, 0, 1):
        trazo(p, M, [(-0.0012, k * 0.0024), (-0.0062, k * 0.0024)], 0.0005, 'cable_azul')
    # aceite, batería, motor, freno, airbag, cinturón, ABS, EPS, puerta
    M = T(-0.110, -0.0330, 0.62)
    trazo(p, M, [(-0.0045, -0.002), (0.003, -0.002), (0.0075, 0.0025), (0.0035, 0.0008), (0.0025, 0.0020), (-0.0045, 0.0020)], 0.0005, 'aguja', cerrado=True)
    trazo(p, M, [(-0.001, 0.0022), (-0.001, 0.0038)], 0.0005, 'aguja')
    M = T(-0.098, -0.0350, 0.62)
    trazo(p, M, rect(0.0110, 0.0070, 0.0006, 1), 0.0005, 'aguja', cerrado=True)
    for a, q in ((-0.0028, [(-0.0012, 0), (0.0012, 0)]), (0.0028, [(-0.0012, 0), (0.0012, 0)]), (0.0028, [(0, -0.0012), (0, 0.0012)])):
        trazo(p, M, [(a + u, v) for u, v in q], 0.0004, 'aguja')
    M = T(-0.086, -0.0330, 0.62)
    trazo(p, M, [(-0.006, -0.0025), (-0.006, 0.002), (-0.003, 0.0035), (0.002, 0.0035), (0.0035, 0.0018), (0.0055, 0.0018), (0.0055, -0.0035), (-0.001, -0.0035), (-0.003, -0.0015)], 0.0005, 'impreso_naranja', cerrado=True)
    M = T(-0.0560, -0.0535, 0.62)
    trazo(p, M, circulo(0.0042, 18), 0.0005, 'aguja', cerrado=True)
    for s in (1, -1):
        trazo(p, M, [(s * 0.0060 * math.cos(a), 0.0060 * math.sin(a)) for a in np.linspace(-0.8, 0.8, 7)], 0.0005, 'aguja')
    p.texto('!', 0.0055, 'aguja', M, 0.0005, fuente=FUENTE)
    M = T(-0.0420, -0.0545, 0.62)
    p.torno([(0, 0), (0.0018, 0), (0.0018, 0.0006), (0, 0.0006)], 'aguja', M @ V(-0.002, 0.0032, 0), segs=12)
    trazo(p, M, [(-0.003, 0.0004), (-0.0015, -0.004), (0.0035, -0.005)], 0.0008, 'aguja')
    trazo(p, M, circulo(0.0026, 14, (0.0030, 0.0012)), 0.0005, 'aguja', cerrado=True)
    p.texto('ABS', 0.0034, 'impreso_naranja', T(0.0420, -0.0545), 0.0005, fuente=FUENTE)
    p.texto('EPS', 0.0034, 'impreso_naranja', T(0.0560, -0.0535), 0.0005, fuente=FUENTE)


def cuadro_instrumentos(p):
    M = marco_xy(CUADRO, (0, -1, 0), N_CUADRO)
    cont = redondear([(-0.156, -0.066), (0.156, -0.066), (0.1625, 0.000), (0.140, 0.052), (0.080, 0.079), (0.0, 0.0855), (-0.080, 0.079), (-0.140, 0.052), (-0.1625, 0.000)],
                     [0.014, 0.014, 0.05, 0.05, 0.08, 0.1, 0.08, 0.05, 0.05], 5)
    with p.en(M):
        # caja trasera, máscara y visera interior
        tapa(p, Matrix.Translation((0, 0, -0.036)), abrir(cont, -0.006), 0.036, 'plastico_blanco', 0.003, anillos=1)
        tapa(p, Matrix.Translation((0, 0, -0.002)), cont, 0.0075, 'plastico_negro', 0.002, anillos=4, nb=2)
        n = len(cont)                                       # faldón que une la máscara con la visera
        c2 = abrir(cont, 0.0030)
        c3 = [(x * 1.02, y * 1.02) for x, y in c2]
        p.agregar([(x, y, z) for q, z in ((abrir(cont, -0.003), 0.004), (c3, 0.030), (abrir(c3, 0.002), 0.030), (c2, 0.000)) for x, y in q],
                  [(i * n + j, i * n + (j + 1) % n, ((i + 1) % 4) * n + (j + 1) % n, ((i + 1) % 4) * n + j) for i in range(4) for j in range(n)], 'plastico_negro')
        g = math.radians
        # velocímetro 0-180
        x, y, r = 0.0, 0.0085, 0.0540
        reloj(p, x, y, r)
        f = lambda v: g(222 - 264 * v / 180)
        for v in range(0, 181, 5):
            may, med = v % 20 == 0, v % 10 == 0
            marca(p, x, y, f(v), r - (0.0095 if may else 0.0068 if med else 0.0045), r - 0.0015, 0.0013 if may else 0.0008 if med else 0.0005)
        for v in range(0, 181, 20):
            a, q = f(v), 0.0360
            p.texto(str(v), 0.0072, 'impreso_blanco', Matrix.Translation((x + q * math.cos(a), y + q * math.sin(a) * 0.98, 0.0067)), 0.0005, fuente=FUENTE)
        p.texto('km/h', 0.0045, 'impreso_blanco', Matrix.Translation((x, y - 0.0205, 0.0067)), 0.0005, fuente=FUENTE)
        with p.parte('aguja_vel'):
            aguja(p, x, y, f(0), 0.0440)
        # pantalla del odómetro
        tapa(p, Matrix.Translation((x, y - 0.0365, 0.0062)), rect(0.040, 0.0140, 0.002, 3), 0.0012, 'negro_brillo', 0.0005, anillos=1, nb=2)
        tapa(p, Matrix.Translation((x, y - 0.0365, 0.0070)), rect(0.0370, 0.0112, 0.001, 2), 0.0008, 'pantalla', 0.0003, anillos=1, nb=1)
        p.texto('086420', 0.0050, 'impreso_blanco', Matrix.Translation((x + 0.0040, y - 0.0342, 0.0079)), 0.0004, fuente=FUENTE)
        p.texto('km', 0.0026, 'impreso_blanco', Matrix.Translation((x + 0.0158, y - 0.0352, 0.0079)), 0.0004)
        p.texto('TRIP A   12.6', 0.0027, 'impreso_blanco', Matrix.Translation((x, y - 0.0398, 0.0079)), 0.0004)
        # tacómetro 0-8
        x, y, r = -0.0985, -0.0085, 0.0420
        reloj(p, x, y, r)
        f = lambda v: g(228 - 250 * v / 8)
        arco_plano(p, x, y, r - 0.0068, r - 0.0016, f(6.5), f(8), 'aguja')
        for k in range(33):
            v = k / 4
            may, med = k % 4 == 0, k % 2 == 0
            marca(p, x, y, f(v), r - (0.0080 if may else 0.0058 if med else 0.0040), r - 0.0015, 0.0012 if may else 0.0007 if med else 0.0005, 'impreso_blanco', 0.0070)
        for v in range(9):
            p.texto(str(v), 0.0072, 'impreso_blanco' if v < 7 else 'aguja', Matrix.Translation((x + 0.0278 * math.cos(f(v)), y + 0.0278 * math.sin(f(v)), 0.0067)), 0.0005, fuente=FUENTE)
        p.texto('x1000 r/min', 0.0034, 'impreso_blanco', Matrix.Translation((x, y + 0.0118, 0.0067)), 0.0005, fuente=FUENTE)
        with p.parte('aguja_rpm'):
            aguja(p, x, y, f(0), 0.0330, 0.010, 0.0065)
        # combustible y temperatura
        x, y, r = 0.0985, -0.0085, 0.0420
        reloj(p, x, y, r)
        for yy, s, t0, t1, frac in ((0.0060, 1, 'E', 'F', 0.75), (-0.0060, -1, 'C', 'H', 0.38)):
            a0, a1 = g(s * 160), g(s * 20)
            for k in range(9):
                a = a0 + (a1 - a0) * k / 8
                fin = (k == 0 and s > 0) or (k == 8 and s < 0)
                marca(p, x, y + yy, a, 0.0245 if k % 4 == 0 else 0.0265, 0.0310, 0.0012 if k % 4 == 0 else 0.0006, 'aguja' if fin else 'impreso_blanco')
            for t, a in ((t0, a0), (t1, a1)):
                p.texto(t, 0.0065, 'impreso_blanco', Matrix.Translation((x + 0.0195 * math.cos(a), y + yy + 0.0195 * math.sin(a), 0.0067)), 0.0005, fuente=FUENTE)
            with p.parte('aguja_nafta' if s > 0 else 'aguja_temp'):
                aguja(p, x, y + yy, a0 + (a1 - a0) * frac, 0.0255, 0.006, 0.0048)
        q = Matrix.Translation((x, y + 0.0235, 0.0067)) @ Matrix.Scale(0.8, 4)              # surtidor
        trazo(p, q, [(-0.0022, -0.003), (0.0012, -0.003), (0.0012, 0.003), (-0.0022, 0.003)], 0.0004, cerrado=True)
        trazo(p, q, [(0.0012, 0.0005), (0.0026, 0.0002), (0.0026, -0.0018), (0.0036, -0.0018), (0.0036, 0.0015), (0.0022, 0.0028)], 0.00035)
        trazo(p, q, [(-0.0014, 0.0014), (0.0004, 0.0014)], 0.0004)
        q = Matrix.Translation((x, y - 0.0235, 0.0067)) @ Matrix.Scale(0.8, 4)              # termómetro
        trazo(p, q, [(0, -0.0014), (0, 0.0032)], 0.0006)
        p.torno([(0, 0), (0.0014, 0), (0.0014, 0.0006), (0, 0.0006)], 'impreso_blanco', q @ V(0, -0.0018, 0), segs=10)
        for k in (0.0008, 0.0022):
            trazo(p, q, [(0.0004, k), (0.0018, k)], 0.0003)
        trazo(p, q, [(-0.0036, -0.0036), (-0.0018, -0.0030), (0, -0.0038), (0.0018, -0.0030), (0.0036, -0.0036)], 0.0003)
        testigos(p, 0.0068)
        # botón del parcial y cristal combado
        p.cil((0.0560, 0.0440, 0.004), (0.0560, 0.0440, 0.0240), 0.0028, 'plastico_liso', bisel=0.0008, segs=16)
        tapa(p, Matrix.Translation((0, 0, 0.0195)), abrir(cont, 0.0020), 0.0016, 'lente_tablero', 0.0005, comba=0.005, anillos=6, nb=1)
        for s in (1, -1):
            p.tornillo((s * 0.149, -0.0585, 0.0055), (0, 0, 1), 4, 0.016, 'phillips', 'zincado', nombre='Tornillo del cuadro de instrumentos')
            p.caja((s * 0.165, -0.040, -0.010), (0.016, 0.018, 0.003), 'plastico_blanco', 0.0008)
        # dorso: conector de 32 vías y ventilaciones
        conector(p, Matrix.Translation((0.020, 0.012, -0.040)) @ Matrix.Rotation(PI, 4, 'X'), 0.062, 0.017, 0.020, 'plastico_blanco', ['cable_' + c for c in ('negro', 'rojo', 'azul', 'blanco', 'verde', 'amarillo', 'marron', 'negro')])
        for k in range(6):
            p.caja((-0.085 + k * 0.007, 0.010, -0.0363), (0.003, 0.030, 0.0010), 'plastico_negro', 0.0, seg=1)


# ------------------------------------------------------------------ volante
MV = marco_xy(VOL, (0, -1, 0), NV)                          # X a la derecha del conductor, Y arriba, Z hacia el conductor


def volante(p):
    with p.en(MV):
        # aro forrado: sección ovalada, más gruesa en los apoyos de los pulgares
        secs = []
        N, R0 = 84, 0.1715
        for i in range(N):
            a = 2 * PI * i / N
            g = max(math.exp(-(((math.degrees(a) - c + 180) % 360 - 180) / 13) ** 2) for c in (32, 148))
            b = max(math.exp(-(((math.degrees(a) - c + 180) % 360 - 180) / 7) ** 2) for c in (18, 162))
            ra, rz = 0.0132 + 0.0014 * g, 0.0152 + 0.0016 * g
            s = []
            for k in range(18):
                t = 2 * PI * k / 18
                q = 1 - 0.10 * max(0, -math.cos(t)) * (1 - 0.6 * g)     # más plano hacia adentro
                x = R0 + ra * math.cos(t) * q - 0.004 * b * max(0, -math.cos(t - 0.6))
                z = rz * math.sin(t) + 0.0015 * g * max(0, math.sin(t))
                s.append((x * math.cos(a), x * math.sin(a), z))
            secs.append(s)
        p.loft(secs, 'cuero_volante', anillo=True)
        p.barrido(circulo(0.0007, 5), [((R0 - 0.0122) * math.cos(a), (R0 - 0.0122) * math.sin(a), -0.0052) for a in np.linspace(0, 2 * PI, 64, endpoint=False)], 'plastico_gris', cerrado=True)
        # rayos y cuenco del cubo, de una sola moldura
        b = Pieza()
        b.torno([(0.0, -0.058), (0.040, -0.058), (0.052, -0.052), (0.064, -0.030), (0.069, -0.012), (0.062, -0.008), (0.0, -0.008)], 'cuero_volante', segs=48)

        def rayo(a0, a1, w0, w1, e0=0.020, e1=0.014, r0=0.045, r1=0.168, z0=-0.022, z1=-0.001):
            ss = []
            for t in np.linspace(0, 1, 12):
                r = r0 + (r1 - r0) * t
                a = math.radians(a0 + (a1 - a0) * t)
                c = V(r * math.cos(a), r * math.sin(a), z0 + (z1 - z0) * escalon(0, 0.95, t))
                d = V(-math.sin(a), math.cos(a), 0)
                w = w0 + (w1 - w0) * t - 0.006 * math.sin(PI * t)
                e = e0 + (e1 - e0) * t
                ss.append([tuple(c + d * w * math.cos(q) * (abs(math.cos(q)) ** -0.35 if abs(math.cos(q)) > 1e-3 else 1) + V(0, 0, e * 0.62 * math.sin(q))) for q in np.linspace(0, 2 * PI, 20, endpoint=False)])
            b.loft(ss, 'cuero_volante')
        rayo(-2, 6, 0.032, 0.0215)
        rayo(182, 174, 0.032, 0.0215)
        rayo(-62, -66, 0.021, 0.0150)
        rayo(-118, -114, 0.021, 0.0150)
        p.fundir(b, 'cuero_volante', voxel=0.0026, suave=5, caras=5200)
        # insertos plateados: rayos laterales y rayo inferior en V
        sup = lambda r: -0.022 + 0.021 * escalon(0, 0.95, (r - 0.045) / 0.123)
        for s in (1, -1):
            secs = []
            for t in np.linspace(0, 1, 13):
                r = 0.074 + 0.079 * t
                a = math.radians(-62 - 4 * (r - 0.045) / 0.123)
                w = 0.0105 * math.sqrt(max(0.02, 1 - (2 * t - 1) ** 6)) - 0.0020 * math.sin(PI * t)
                z = sup(r) + (0.020 + (0.014 - 0.020) * (r - 0.045) / 0.123) * 0.62 - 0.0010
                secs.append([(s * (r * math.cos(a) - k * w * math.sin(a)), r * math.sin(a) + k * w * math.cos(a), z + h) for k, h in ((-1, -0.003), (-0.95, 0.0015), (-0.7, 0.0026), (0, 0.0031), (0.7, 0.0026), (0.95, 0.0015), (1, -0.003))])
            p.loft(secs, 'plata_mate')
            # mandos en los rayos laterales
            c = redondear([(0.083, -0.020), (0.128, -0.013), (0.131, 0.024), (0.084, 0.025)], 0.008, 4)
            c = c if s > 0 else [(-x, y) for x, y in c[::-1]]
            F = lambda x, y, z: (x, y, z + sup(abs(x)) + 0.0095 - 0.0045 * escalon(0.08, 0.13, abs(x)))
            tapa(p, F, c, 0.0055, 'plastico_liso', 0.002, anillos=3, nb=2)
            for k, (u, v, w, h) in enumerate(((0.107, 0.0145, 0.030, 0.0095), (0.107, 0.0030, 0.030, 0.0095), (0.106, -0.0080, 0.026, 0.0085))):
                tapa(p, lambda x, y, z: F(x, y, z + 0.0045), rect(w, h, 0.003, 3, c=(s * u, v)), 0.0030, 'plastico_gris', 0.0010, anillos=1, nb=2)
                q = Matrix.Translation(V(*F(s * u, v, 0.0076)))
                if k == 0:
                    p.caja(q.translation, (0.0050, 0.0009, 0.0006), 'impreso_blanco', 0.0, seg=1)
                    p.caja(q.translation, (0.0009, 0.0050, 0.0006), 'impreso_blanco', 0.0, seg=1)
                elif k == 1:
                    p.caja(q.translation, (0.0050, 0.0009, 0.0006), 'impreso_blanco', 0.0, seg=1)
                else:
                    trazo(p, q, [(-0.0025, -0.0018), (0.0, 0.0018), (0.0025, -0.0018)], 0.0004, cerrado=True)
        # tapa del airbag con la línea de rotura y el emblema
        c = redondear([(-0.046, -0.078), (0.046, -0.078), (0.076, -0.020), (0.079, 0.030), (0.056, 0.056), (-0.056, 0.056), (-0.079, 0.030), (-0.076, -0.020)], [0.022, 0.022, 0.05, 0.028, 0.03, 0.03, 0.028, 0.05], 5)
        tapa(p, Matrix.Translation((0, 0, -0.024)), c, 0.0290, 'plastico_negro', 0.0085, comba=0.0115, anillos=9, nb=5)
        cc = np.mean(np.array(c), 0)
        d = [(cc[0] + (x - cc[0]) * 0.70, cc[1] + (y - cc[1]) * 0.70, 0.005 + 0.0115 * (1 - 0.49) + 0.0001) for x, y in abrir(c, -0.0085)]
        p.barrido(circulo(0.0006, 5), d, 'sellador', cerrado=True)
        emblema(p, Matrix.Translation((0, 0.004, 0.0170)), 0.0135, 0.0030)
        p.texto('SRS AIRBAG', 0.0050, 'plastico_gris', Matrix.Translation((0, -0.0530, 0.0095)) @ Matrix.Rotation(math.radians(14), 4, 'X'), 0.0012, fuente=FUENTE)
        # núcleo de acero, tuerca y cable espiral
        p.torno([(0.0082, -0.066), (0.019, -0.066), (0.021, -0.060), (0.021, -0.034), (0.017, -0.026), (0.0082, -0.026)], 'acero_negro', segs=32, cerrado=True)
        p.tornillo((0, 0, -0.026), (0, 0, 1), 12, 0.03, 'tuerca', par=33, nombre='Tuerca del volante')
        for s in (1, -1):
            p.cil((s * 0.0570, -0.010, -0.034), (s * 0.0660, -0.010, -0.036), 0.0085, 'plastico_liso', segs=20)
            p.tornillo((s * 0.0650, -0.010, -0.036), (s, 0, -0.18), 6, 0.022, 'torx', par=9, nombre='Perno del módulo de airbag del conductor')
        p.torno([(0.024, -0.082), (0.046, -0.082), (0.0480, -0.080), (0.0480, -0.0665), (0.0465, -0.0655), (0.0465, -0.0605), (0.044, -0.0590), (0.024, -0.0590)], 'plastico_liso', segs=48, cerrado=True)
        for a in (30, 150, 270):
            with p.en(Matrix.Rotation(math.radians(a), 4, 'Z')):
                p.caja((0.0500, 0, -0.0760), (0.012, 0.014, 0.0050), 'plastico_liso', 0.001)
        conector(p, marco_xy((0.018, -0.032, -0.0780), (1, 0, 0), (0, 0, -1)), 0.020, 0.010, 0.016, 'cable_amarillo')
        for k, m in enumerate(('cable_amarillo', 'cable_amarillo', 'cable_negro')):
            p.tubo([(0.012 + k * 0.004, 0.030, -0.060), (0.014 + k * 0.004, 0.036, -0.048), (0.010 + k * 0.003, 0.030, -0.036), (0.0, 0.018, -0.030)], 0.0011, m, segs=6)


# ------------------------------------------------------------------ columna de dirección con EPS
def junta_universal(p, c, d1, d2, partes, mat='acero_negro'):
    """Junta de cruceta entre dos ejes que salen de c con direcciones d1 y d2; cada horquilla lleva su abrazadera."""
    c, d1, d2 = V(c), V(d1).normalized(), V(d2).normalized()
    n = d1.cross(d2).normalized()
    for d, a, nom in ((d1, n, partes[0]), (d2, d2.cross(n).normalized(), partes[1])):
        M = marco_xy(c, a, d)                               # X local = eje de la cruceta de esta horquilla
        with p.en(M), p.parte(nom):
            for s in (1, -1):
                secs = []
                for z, x, w, e in ((-0.0095, 0.0150, 0.0060, 0.0042), (-0.0080, 0.0152, 0.0085, 0.0046), (0.0, 0.0154, 0.0105, 0.0048), (0.0085, 0.0152, 0.0100, 0.0050), (0.016, 0.0140, 0.0100, 0.0056), (0.023, 0.0110, 0.0105, 0.0070), (0.029, 0.0085, 0.0105, 0.0085)):
                    secs.append([(s * x + u * e / 2, v * w, z) for u, v in ((-1, -0.8), (-0.7, -1), (0.7, -1), (1, -0.8), (1, 0.8), (0.7, 1), (-0.7, 1), (-1, 0.8))])
                p.loft(secs, mat)
                p.cil((s * 0.0110, 0, 0), (s * 0.0186, 0, 0), 0.0072, 'acero', segs=24)
            p.cil((-0.0165, 0, 0), (0.0165, 0, 0), 0.0050, 'acero', segs=16)
            p.torno([(0.0072, 0.024), (0.0125, 0.024), (0.0142, 0.0265), (0.0142, 0.050), (0.0130, 0.0515), (0.0072, 0.0515)], mat, segs=32, cerrado=True)
            for s in (1, -1):                               # orejas de la abrazadera
                p.caja((s * 0.0042, 0.0165, 0.0385), (0.0050, 0.0150, 0.0190), mat, 0.0018)
            p.caja((0, 0.0150, 0.0385), (0.0030, 0.0130, 0.0200), 'sellador', 0.0, seg=1)
            p.tornillo((0.0067, 0.0185, 0.0385), (1, 0, 0), 8, 0.020, 'brida', par=25, nombre='Perno de la junta universal de la dirección')


def estriado(p, a, b, r, mat='acero', n=26):
    M = marco(a, V(b) - V(a))
    L = (V(b) - V(a)).length
    pol = [((r if i % 2 else r * 0.90) * math.cos(PI * i / n), (r if i % 2 else r * 0.90) * math.sin(PI * i / n)) for i in range(2 * n)]
    with p.en(M):
        p.loft([[(x * k, y * k, z) for x, y in pol] for z, k in ((0, 0.9), (0.001, 1), (L - 0.001, 1), (L, 0.9))], mat)


def palanca_mando(p, s, giro):
    """Palanca del conmutador (s = 1: luces y giros; s = -1: limpiaparabrisas; en el marco espejado de la columna s = 1 queda a la izquierda)."""
    M = Matrix.Translation((s * 0.040, 0.012, -0.0960)) @ Matrix.Rotation(math.radians(6 * s), 4, 'Z') @ Matrix.Rotation(math.radians(-7 * s), 4, 'Y')
    secs = []
    for x, a, b in ((0.0, 0.0085, 0.0060), (0.020, 0.0080, 0.0058), (0.045, 0.0068, 0.0052), (0.070, 0.0078, 0.0056), (0.086, 0.0098, 0.0066), (0.0885, 0.0100, 0.0068)):
        secs.append([(s * x, a * math.copysign(abs(math.sin(t)) ** 0.8, math.sin(t)), b * math.copysign(abs(math.cos(t)) ** 0.8, math.cos(t))) for t in np.linspace(0, 2 * PI, 20, endpoint=False)])
    with p.en(M):
        p.loft(secs, 'plastico_liso')
        # maza giratoria estriada, aro fijo y punta
        n = 24
        secs = []
        for x, k in ((0.0890, 0.97), (0.0900, 1.0), (0.1080, 1.0), (0.1090, 0.97)):
            secs.append([(s * x, 0.0112 * k * (1 - 0.05 * (i % 2)) * math.sin(PI * i / n), 0.0080 * k * (1 - 0.05 * (i % 2)) * math.cos(PI * i / n)) for i in range(2 * n)])
        p.loft(secs, 'plastico_negro')
        secs = []
        for x, k in ((0.1100, 0.98), (0.1105, 1.0), (0.1230, 1.0), (0.1290, 0.92), (0.1320, 0.74), (0.1330, 0.45)):
            secs.append([(s * x, 0.0112 * k * math.sin(t), 0.0080 * k * math.cos(t)) for t in np.linspace(0, 2 * PI, 20, endpoint=False)])
        p.loft(secs, 'plastico_liso')
        for k in range(3):
            p.caja((s * (0.0925 + 0.0065 * k), 0.0, 0.0081), (0.0024, 0.0012 + 0.0012 * k, 0.0006), 'impreso_blanco', 0.0, seg=1)
        q = Matrix.Translation((s * 0.0790, 0, 0.0062))
        if s > 0:
            sim_faro(p, q @ Matrix.Scale(0.75, 4))
        else:
            trazo(p, derecho(p, q), [(0.0050 * math.cos(a), 0.0050 * math.sin(a) - 0.0025) for a in np.linspace(0.5, PI - 0.5, 9)] + [(0, -0.0025)], 0.0003, cerrado=True)


def columna_eps(p):
    with p.en(ESPEJO_Y):                                   # motor de la EPS hacia el centro, como en el tablero
        _columna_eps(p)


def _columna_eps(p):
    MV = marco_xy((VOL.x, -VOL.y, VOL.z), (0, -1, 0), NV)      # espejado: X a la izquierda del conductor
    E = lambda d, x=0.0, y=0.0: MV @ V(x, y, d)
    with p.en(MV):
        # punta estriada del eje con la rosca de la tuerca
        with p.parte('eje_sup'):
            estriado(p, (0, 0, -0.070), (0, 0, -0.032), 0.0082)
            p.cil((0, 0, -0.034), (0, 0, -0.012), 0.0060, 'acero')
            p.cil((0, 0, -0.200), (0, 0, -0.066), 0.0100, 'acero')
        # cuerpo de los conmutadores
        p.caja((0, 0.004, -0.0975), (0.072, 0.052, 0.024), 'plastico_liso', 0.004)
        p.torno([(0.020, -0.086), (0.034, -0.086), (0.036, -0.084), (0.036, -0.0835), (0.020, -0.0835)], 'plastico_blanco', segs=36, cerrado=True)
        for s in (1, -1):
            palanca_mando(p, s, 0)
            conector(p, marco_xy((s * 0.026, 0.004, -0.108), (1, 0, 0), (0, 0, -1)), 0.024, 0.014, 0.018, 'plastico_blanco', ('cable_negro', 'cable_rojo', 'cable_azul', 'cable_verde'))
        # cubiertas de la columna: dos medias cáscaras unidas por una junta fina
        est = [(-0.0850, 0.046, 0.034, 0.050), (-0.0860, 0.0500, 0.0385, 0.0550), (-0.0900, 0.0520, 0.0405, 0.0575), (-0.115, 0.0535, 0.0410, 0.0620), (-0.145, 0.0525, 0.0395, 0.0630), (-0.160, 0.0505, 0.0370, 0.0590), (-0.1765, 0.0470, 0.0320, 0.0500), (-0.1780, 0.0450, 0.0300, 0.0470)]
        for lado in (1, -1):
            secs = []
            for z, w, up, dn in est:
                h = up * 0.86 if lado > 0 else dn
                arr = []
                for t in np.linspace(0, PI, 21):
                    c, q = math.cos(t), math.sin(t)
                    arr.append((w * math.copysign(abs(c) ** 0.62, c), lado * (0.0008 + h * q ** 0.66), z))
                ins = [(x * 0.94, lado * 0.0008 + (y - lado * 0.0008) * 0.93, z) for x, y, _ in arr]
                secs.append(arr + ins[::-1])
            p.loft(secs, 'plastico_negro')
        p.barrido(rect(0.0012, 0.0012), [(x, 0, z) for x, z in ((0.0525, -0.092), (0.0530, -0.115), (0.0520, -0.145), (0.0500, -0.160), (0.0465, -0.176))], 'sellador', arriba=(0, 1, 0))
        for x, y, z in ((0.030, -0.0570, -0.112), (-0.030, -0.0570, -0.112), (0, -0.0615, -0.150)):
            p.tornillo((x, y, z), (0, -1, 0), 4, 0.018, 'phillips', 'acero_negro', nombre='Tornillo de la tapa de la columna')
        # cerradura de encendido con la llave
        d = V(-0.42, -0.20, 0.88).normalized()
        q = V(-0.050, -0.026, -0.122)
        p.fundir(Pieza().cil(q - d * 0.050, q - d * 0.004, 0.0165, 'aluminio_fundido').caja((-0.012, -0.010, -0.150), (0.050, 0.046, 0.034), 'aluminio_fundido', 0.006), 'aluminio_fundido', voxel=0.0022, suave=3, caras=900)
        with p.en(marco_xy(q, (0, 1, 0), d)):
            p.torno([(0.0, 0.0), (0.0165, -0.006), (0.0185, -0.003), (0.0185, 0.0030), (0.0165, 0.0050), (0.0135, 0.0052), (0.0128, 0.0030), (0.0125, 0.0008), (0, 0.0008)], 'plastico_liso', segs=40)
            p.torno([(0, 0), (0.0118, 0), (0.0118, 0.0042), (0.0108, 0.0052), (0, 0.0054)], 'cromo', segs=32)
            p.caja((0, 0, 0.0055), (0.0115, 0.0030, 0.0010), 'sellador', 0.0, seg=1)
            p.caja((0, 0, 0.0120), (0.0088, 0.0020, 0.0160), 'acero_pulido', 0.0003, seg=1)
            Q = marco_xy((0, 0, 0.030), (1, 0, 0), (0, 1, 0))
            ll = redondear([(-0.0130, -0.0110), (0.0130, -0.0110), (0.0165, 0.0060), (0.0110, 0.0240), (-0.0110, 0.0240), (-0.0165, 0.0060)], 0.006, 5)
            p.prisma([(x, -y) for x, y in ll[::-1]], 0.0085, 'plastico_liso', Q, bisel=0.0028, seg=3, huecos=[rect(0.012, 0.0040, 0.0019, 3, c=(0, -0.0190))[::-1]])
            for s in (1, -1):
                emblema(p, Q @ Matrix.Translation((0, 0.0005 - 0.0040, s * 0.0043)) @ (Matrix.Identity(4) if s > 0 else Matrix.Rotation(PI, 4, 'Y')), 0.0044, 0.0008, 'plastico_gris')
        for t, a in (('LOCK', 210), ('ACC', 150), ('ON', 95), ('START', 40)):
            pass
        # tubo de columna, ménsula de inclinación y palanca de ajuste
        p.cano((0, 0, -0.355), (0, 0, -0.160), 0.0235, 0.0210, 'acero_negro', segs=40)
        p.cano((0, 0, -0.300), (0, 0, -0.225), 0.0262, 0.0236, 'zincado', segs=40)
        for s in (1, -1):
            pl = redondear([(-0.030, -0.270), (0.018, -0.270), (0.040, -0.290), (0.040, -0.338), (0.018, -0.338), (-0.030, -0.315)], 0.007, 3)
            m = marco_xy((s * 0.0315, 0, 0), (0, 1, 0), (s, 0, 0))
            pl = [(a, b if s > 0 else -b) for a, b in (pl if s > 0 else pl[::-1])]
            ran = [(0.0045 * math.cos(t) - 0.016, 0.010 * math.copysign(1, math.sin(t)) * 0.6 + 0.0045 * math.sin(t) - 0.292) for t in np.linspace(0.01, 2 * PI - 0.01, 16)]
            ran = [(a, b if s > 0 else -b) for a, b in (ran if s < 0 else ran[::-1])]
            p.prisma(pl, 0.0035, 'acero_negro', m, bisel=0.0007, huecos=[ran])
            ala = redondear([(0.029, -0.340), (0.078, -0.332), (0.078, -0.292), (0.029, -0.288)], 0.008, 3)
            p.prisma([(s * a, b) for a, b in (ala if s > 0 else ala[::-1])][::1], 0.0035, 'acero_negro', marco_xy((0, 0.0400, 0), (1, 0, 0), (0, -1, 0)) @ Matrix.Diagonal((1, 1, 1, 1)), bisel=0.0007) if False else \
                p.caja((s * 0.0535, 0.0400, -0.314), (0.048, 0.0035, 0.046), 'acero_negro', 0.0014)
            p.tornillo((s * 0.062, 0.0382, -0.314), (0, -1, 0), 8, 0.024, 'tuerca_brida', par=14, nombre='Tuerca de montaje de la columna (superior)')
        p.cil((-0.040, -0.0160, -0.292), (0.040, -0.0160, -0.292), 0.0050, 'zincado', segs=20)
        p.torno([(0, 0), (0.0100, 0), (0.0100, 0.006), (0, 0.006)], 'zincado', (0.0335, -0.016, -0.292), (1, 0, 0), segs=6)
        t = suavizar([(-0.041, -0.016, -0.292), (-0.044, -0.034, -0.284), (-0.044, -0.066, -0.262), (-0.040, -0.088, -0.232), (-0.036, -0.098, -0.205)], 0.010)
        p.barrido(rect(0.0040, 0.0150, 0.0018, 3), t, 'acero_negro', arriba=(0, 0.6, 0.8))
        secs = []
        for k in np.linspace(0, 1, 8):
            w = 0.0110 * math.sqrt(max(0.05, 1 - (2 * k - 1) ** 4))
            c = V(-0.0365, -0.0965 - 0.012 * k, -0.2100 + 0.050 * k)
            secs.append([tuple(c + V(w * math.cos(a), 0.0048 * math.sin(a) * (w / 0.011), 0)) for a in np.linspace(0, 2 * PI, 14, endpoint=False)])
        p.loft(secs, 'plastico_liso')
        # sensor de par, reductor de sinfín y motor
        b = Pieza()
        b.torno([(0, -0.432), (0.020, -0.432), (0.022, -0.428), (0.024, -0.414), (0.047, -0.411), (0.050, -0.407), (0.050, -0.384), (0.047, -0.380), (0.034, -0.378), (0.0335, -0.348), (0.031, -0.345), (0, -0.345)], 'aluminio_fundido', segs=48)
        b.cil((-0.052, -0.046, -0.3955), (0.048, -0.046, -0.3955), 0.0175, 'aluminio_fundido')
        b.torno([(0, 0), (0.0365, 0), (0.0365, 0.008), (0.024, 0.016), (0, 0.016)], 'aluminio_fundido', (-0.062, -0.046, -0.3955), (1, 0, 0), segs=40)
        for a in range(0, 360, 60):                         # nervios del alojamiento
            with b.en(Matrix.Rotation(math.radians(a), 4, 'Z')):
                b.caja((0.040, 0, -0.366), (0.022, 0.0040, 0.026), 'aluminio_fundido', 0.001)
        for a in (0, 180):
            b.cil((0.049 * math.cos(math.radians(a)), 0.0, -0.412), (0.049 * math.cos(math.radians(a)), 0.0, -0.378), 0.0075, 'aluminio_fundido')
        for s in (1, -1):
            b.caja((s * 0.036, 0.026, -0.424), (0.030, 0.012, 0.018), 'aluminio_fundido', 0.003)
        c = Pieza()
        c.torno([(0.0445, -0.3965), (0.06, -0.3965), (0.06, -0.3950), (0.0445, -0.3950)], 'aluminio', segs=48, cerrado=True)   # junta entre mitades
        p.fundir(b, 'aluminio_fundido', voxel=0.0019, suave=3, caras=4200, cortes=None)
        for a in (0, 180):
            x = 0.049 * math.cos(math.radians(a))
            p.tornillo((x, 0, -0.378), (0, 0, 1), 6, 0.030, 'brida', nombre='Perno del reductor de la EPS')
        for s in (1, -1):
            p.tornillo((s * 0.043, 0.0200, -0.424), (0, -1, 0), 8, 0.024, 'tuerca_brida', par=14, nombre='Tuerca de montaje de la columna (inferior)')
        p.cil((0.048, -0.046, -0.3955), (0.054, -0.046, -0.3955), 0.0130, 'zincado', segs=6)
        with p.en(marco_xy((-0.062, -0.046, -0.3955), (0, 0, 1), (-1, 0, 0))):          # motor de corriente continua
            p.torno([(0.0, 0.0), (0.0365, 0.0), (0.0375, 0.001), (0.0375, 0.0050), (0.0335, 0.0065), (0.0335, 0.0790), (0.0320, 0.0830), (0.0280, 0.0850), (0.0140, 0.0850), (0.0125, 0.0905), (0, 0.0910)], 'acero_negro', segs=48)
            for z in (0.020, 0.066):
                p.torno([(0.0334, z), (0.0342, z + 0.0008), (0.0342, z + 0.0022), (0.0334, z + 0.003)], 'acero_negro', segs=48)
            p.prisma(rect(0.044, 0.022, 0.001, 1), 0.0004, 'etiqueta_blanca', marco_xy((0.0337, 0, 0.044), (0, 0, 1), (1, 0, 0)), bisel=0) if False else None
            for s in (1, -1):
                p.tornillo((0.0, s * 0.0300, 0.0068), (0, 0, 1), 6, 0.016, 'brida', nombre='Perno del motor de la EPS')
            p.caja((0, -0.0360, 0.0160), (0.024, 0.014, 0.018), 'plastico_liso', 0.002)
        p.tubo([(-0.076, -0.082, -0.3955), (-0.070, -0.100, -0.380), (-0.040, -0.104, -0.360), (-0.010, -0.085, -0.355), (0.010, -0.060, -0.365)], 0.0042, 'corrugado', segs=10)
        p.caja((0, 0.0390, -0.3620), (0.034, 0.014, 0.022), 'plastico_liso', 0.002)              # conector del sensor de par
        conector(p, marco_xy((0, 0.045, -0.358), (1, 0, 0), (0, 0.3, 1)), 0.022, 0.012, 0.020, 'plastico_blanco', ('cable_blanco', 'cable_negro', 'cable_rojo', 'cable_verde'))
        p.cil((0, 0, -0.436), (0, 0, -0.428), 0.0130, 'goma')
        with p.parte('eje_sup'):
            p.cil((0, 0, -0.462), (0, 0, -0.430), 0.0090, 'acero')
    # juntas y eje inferior telescópico hasta el piñón de la cremallera
    u1, u2 = E(-0.492), V(1.035, -0.250, 0.500)
    e = (u2 - u1).normalized()
    pin = V(-0.085, 0.305, -0.949).normalized()
    junta_universal(p, u1, NV, e, ('eje_sup', 'eje_medio'))
    junta_universal(p, u2, -e, pin, ('eje_medio', 'eje_inf'))
    L = (u2 - u1).length
    with p.parte('eje_medio'):
        estriado(p, u1 + e * 0.045, u1 + e * (L * 0.60), 0.0088)
        p.cano(u1 + e * (L * 0.46), u2 - e * 0.046, 0.0128, 0.0090, 'acero_negro', segs=28)
        p.torno([(0.0090, 0), (0.0136, 0), (0.0146, 0.002), (0.0146, 0.010), (0.0130, 0.012), (0.0090, 0.012)], 'goma', u1 + e * (L * 0.46 - 0.004), e, segs=28, cerrado=True)
    q = u1 + e * ((0.921 - u1.x) / e.x)                       # guardapolvo del paso del torpedo
    p.fuelle(q - e * 0.018, q + e * 0.022, 0.026, 0.0150, 3, 'goma', prof=0.12, segs=22)
    p.torno([(0.014, 0), (0.036, 0), (0.037, 0.002), (0.034, 0.0045), (0.014, 0.0045)], 'goma', q, (1, 0, 0), segs=40, cerrado=True)


# ------------------------------------------------------------------ freno de mano
def freno_mano(p):
    with p.en(Matrix.Translation((0, 0, 0.027))):              # apoya sobre el túnel de la carrocería
        _freno_mano(p)


def _freno_mano(p):
    P = V(-0.085, 0, 0.405)
    a = math.radians(21)
    M = marco_xy(P, (math.cos(a), 0, math.sin(a)), (0, -1, 0))   # X a lo largo de la palanca, Y arriba
    # soporte de chapa con dos patas abulonadas al túnel
    for s in (1, -1):
        pl = redondear([(-0.046, -0.072), (0.050, -0.072), (0.040, -0.030), (0.034, 0.020), (0.006, 0.040), (-0.030, 0.028), (-0.040, -0.030)], 0.009, 4)
        p.prisma(pl, 0.0028, 'zincado', marco_xy(P + V(0, s * 0.0165, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0006, huecos=[circulo(0.0062, 16)[::-1], circulo(0.0045, 12, (0.018, -0.045))[::-1]])
        x = 0.030 if s > 0 else -0.030
        t = suavizar([(P.x + x, s * 0.0165, 0.345), (P.x + x, s * 0.0180, 0.3385), (P.x + x, s * 0.0230, 0.3350), (P.x + x, s * 0.050, 0.3348)], 0.004)
        p.barrido(rect(0.034, 0.0030, 0.0008, 1), t, 'zincado', arriba=(0, s * 0.4, 0.9))
        p.tornillo((P.x + x, s * 0.040, 0.3364), (0, 0, 1), 8, 0.022, 'brida', par=25, nombre='Perno de la palanca del freno de estacionamiento')
    p.caja((P.x - 0.018, 0, 0.352), (0.040, 0.034, 0.0030), 'zincado', 0.0010)
    # sector dentado fijo
    dientes = []
    for i in range(33):
        t = math.radians(70 + 95 * i / 32)
        r = 0.050 if i % 2 else 0.0462
        dientes.append((r * math.cos(t), r * math.sin(t)))
    p.prisma([(0.018, -0.014)] + dientes + [(-0.024, -0.014)], 0.0042, 'acero', marco_xy(P + V(0, 0.0095, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0005, huecos=[circulo(0.0062, 16)[::-1]])
    p.cil(P + V(0, -0.0205, 0), P + V(0, 0.0205, 0), 0.0062, 'acero')
    for s in (1, -1):
        p.torno([(0, 0), (0.0095, 0), (0.0095, 0.0014), (0.0062, 0.0034), (0, 0.0036)], 'zincado', P + V(0, s * 0.0180, 0), (0, s, 0), segs=24)
    with p.en(M), p.parte('palanca'):
        # caña de chapa en U y empuñadura de uretano
        secs = []
        for x, w, up, dn in ((-0.030, 0.0118, 0.014, 0.016), (-0.022, 0.0120, 0.020, 0.024), (0.0, 0.0120, 0.0240, 0.0280), (0.040, 0.0116, 0.0190, 0.0180), (0.085, 0.0104, 0.0120, 0.0110), (0.120, 0.0098, 0.0100, 0.0095)):
            o = [(x, -dn, w), (x, up * 0.6, w), (x, up * 0.93, w * 0.80), (x, up, w * 0.40), (x, up, -w * 0.40), (x, up * 0.93, -w * 0.80), (x, up * 0.6, -w), (x, -dn, -w)]
            i = [(x, -dn, -w + 0.0022), (x, up * 0.6, -w + 0.0022), (x, up * 0.85, -w * 0.6), (x, up * 0.85, w * 0.6), (x, up * 0.6, w - 0.0022), (x, -dn, w - 0.0022)]
            secs.append(o + i)
        p.loft(secs, 'acero_negro')
        secs = []
        for x in np.linspace(0, 1, 25):
            X = 0.098 + 0.150 * x
            k = 1.0
            if x < 0.06:
                k = 0.80 + 0.20 * math.sqrt(1 - (1 - x / 0.06) ** 2)
            if x > 0.94:
                k = 0.74 + 0.26 * math.sqrt(max(0, 1 - ((x - 0.94) / 0.06) ** 2))
            w, h = 0.0148 * k, (0.0172 + 0.0020 * math.sin(PI * x)) * k
            dedo = 0.0014 * math.sin(PI * 7 * max(0, x - 0.10)) ** 2 if 0.10 < x < 0.92 else 0
            sec = []
            for t in np.linspace(0, 2 * PI, 24, endpoint=False):
                c, s = math.cos(t), math.sin(t)
                sec.append((X, h * math.copysign(abs(s) ** 0.85, s) + (dedo if s < -0.4 else 0) + 0.0005, w * math.copysign(abs(c) ** 0.85, c)))
            secs.append(sec)
        p.loft(secs, 'cuero_volante')
        p.torno([(0, 0.0), (0.0115, 0.0), (0.0128, 0.0010), (0.0122, 0.0040), (0.0088, 0.0050), (0, 0.0050)], 'plata_mate', (0.2455, 0.0005, 0), (1, 0, 0), segs=32)
        p.torno([(0.0072, 0.0), (0.0072, 0.0095), (0.0064, 0.0118), (0.0040, 0.0130), (0, 0.0133)], 'cromo', (0.2500, 0.0005, 0), (1, 0, 0), segs=28)
        # trinquete y su varilla
        p.prisma(redondear([(0.030, 0.034), (0.052, 0.020), (0.060, 0.010), (0.050, 0.004), (0.036, 0.014), (0.026, 0.028)], 0.003, 2), 0.0040, 'acero', Matrix.Translation((-0.004, 0.004, -0.0010)), bisel=0.0005)
        p.cil((0.052, 0.012, -0.001), (0.110, 0.0025, 0), 0.0022, 'acero', segs=10)
    # tirante roscado con tuerca de ajuste, igualador y los dos cables
    t0, t1 = P + V(-0.006, -0.002, -0.022), V(-0.192, 0, 0.352)
    d = (t1 - t0).normalized()
    p.cil(t0, t1, 0.0032, 'zincado', segs=14)
    p.cil(P + V(-0.006, -0.013, -0.022), P + V(-0.006, 0.013, -0.022), 0.0060, 'zincado', segs=20)
    p.torno([(0.0050, 0), (0.0062, 0), (0.0062, 0.0065), (0.0050, 0.0065)], 'zincado', t0 - d * 0.013, d, segs=6, cerrado=True)
    eq = redondear([(-0.024, -0.010), (0.024, -0.010), (0.024, 0.004), (0.012, 0.012), (-0.012, 0.012), (-0.024, 0.004)], 0.004, 3)
    p.prisma(eq, 0.0032, 'zincado_amarillo', marco_xy(t1, (0, 1, 0), (0.12, 0, 1)), bisel=0.0006)
    for s in (1, -1):
        q = t1 + V(-0.002, s * 0.0175, 0.003)
        p.cil(q + V(0, 0, -0.005), q + V(0, 0, 0.005), 0.0042, 'zincado', segs=16)
        p.tubo([q, q + V(-0.030, 0, -0.004), q + V(-0.075, s * 0.002, -0.010)], 0.0016, 'acero', segs=8)
        p.torno([(0.0018, 0), (0.0068, 0), (0.0074, 0.002), (0.0074, 0.012), (0.0056, 0.015), (0.0056, 0.034), (0.0018, 0.034)], 'plastico_liso', q + V(-0.062, s * 0.002, -0.009), (-1, 0, -0.10), segs=20, cerrado=True)
        p.tubo([q + V(-0.092, s * 0.002, -0.012), q + V(-0.130, s * 0.004, -0.012), q + V(-0.158, s * 0.008, -0.014), q + V(-0.185, s * 0.012, -0.030), q + V(-0.215, s * 0.016, -0.052)], 0.0050, 'cable_negro', segs=10)
    p.caja((-0.262, 0, 0.3425), (0.022, 0.066, 0.0030), 'zincado', 0.0010)
    for s in (1, -1):
        p.caja((-0.262, s * 0.0195, 0.3475), (0.0030, 0.022, 0.012), 'zincado', 0.0008)
        p.tornillo((-0.262, s * 0.0275, 0.3440), (0, 0, 1), 8, 0.018, 'brida', par=25, nombre='Perno del soporte del cable de estacionamiento')
    # interruptor del testigo de freno de mano
    p.caja(P + V(-0.040, -0.0225, -0.028), (0.014, 0.010, 0.024), 'plastico_liso', 0.0015)
    p.cil(P + V(-0.040, -0.0225, -0.016), P + V(-0.040, -0.0225, -0.009), 0.0024, 'plastico_blanco', segs=12)


# ------------------------------------------------------------------ palanca de cambios
def palanca(p):
    piv = V(0.425, 0, 0.418)
    D = Matrix.Translation((0, 0, 0.022))                     # la base apoya sobre el túnel
    with p.en(D):
        # base moldeada con cuatro apoyos y nervios (5B)
        b = Pieza()
        b.caja((0.430, 0, 0.3560), (0.190, 0.104, 0.010), 'plastico_liso', 0.003)
        b.torno([(0, 0), (0.040, 0), (0.036, 0.030), (0.029, 0.052), (0.027, 0.066), (0, 0.066)], 'plastico_liso', (0.425, 0, 0.358), segs=40)
        for s in (1, -1):
            b.caja((0.455, s * 0.044, 0.372), (0.150, 0.0050, 0.036), 'plastico_liso', 0.0015)
            for x in (0.352, 0.505):
                b.cil((x, s * 0.050, 0.350), (x, s * 0.050, 0.374), 0.0140, 'plastico_liso', bisel=0.002)
            for x in (0.390, 0.470):
                b.caja((x, s * 0.034, 0.374), (0.0045, 0.030, 0.034), 'plastico_liso', 0.001)
            b.cil((0.500, s * 0.024, 0.390), (0.522, s * 0.024, 0.390), 0.0165, 'plastico_liso')
            b.caja((0.512, s * 0.024, 0.370), (0.016, 0.030, 0.030), 'plastico_liso', 0.002)
        c = Pieza()
        for s in (1, -1):
            c.cil((0.480, s * 0.024, 0.390), (0.60, s * 0.024, 0.390), 0.0100, 'plastico_liso', bisel=0, segs=24)
        c.torno([(0, 0), (0.0185, 0), (0.0215, 0.05), (0, 0.05)], 'plastico_liso', (0.425, 0, 0.412), segs=32)
        p.fundir(b, 'plastico_liso', voxel=0.0022, suave=3, caras=3000, cortes=c)
        for s in (1, -1):
            for x in (0.352, 0.505):
                p.cano((x, s * 0.050, 0.3480), (x, s * 0.050, 0.3755), 0.0080, 0.0050, 'goma', segs=20)
                p.tornillo((x, s * 0.050, 0.3755), (0, 0, 1), 8, 0.020, 'tuerca_brida', par=13, nombre='Tuerca de la palanca de cambios')
        # rótula, caña doblada y perilla
        with p.parte('pomo'):
            p.esfera(piv, 0.0175, 'plastico_blanco', segs=28)
        p.torno([(0.0150, 0), (0.0215, 0), (0.0225, 0.002), (0.0215, 0.005), (0.0140, 0.007)], 'zincado', piv + V(0, 0, 0.004), segs=32, cerrado=True)
    cana = [(0.427, 0, 0.382), piv + V(0, 0, 0.022), (0.428, 0, 0.50), (0.440, 0, 0.60), (0.436, 0, 0.68), (0.418, 0, 0.745), (0.4075, 0, 0.785)]
    with p.parte('pomo'):
        p.tubo(cana, 0.0062, 'acero_negro', segs=14, paso=0.012)
        top = V(0.400, 0, 0.8145)
        e = V(-0.24, 0, 0.97).normalized()
        M = marco_xy(top, (0, -1, 0), e)
        with p.en(M):
            pr = [(0.0085, -0.040), (0.0125, -0.040), (0.0135, -0.037), (0.0140, -0.030), (0.0175, -0.022), (0.0225, -0.012), (0.0245, 0.0), (0.0238, 0.010), (0.0205, 0.0175), (0.0160, 0.0215)]
            pr = [tuple(q) for q in suavizar([(*q, 0) for q in pr], 0.004)[:, :2]]
            p.torno(pr, 'cuero_volante', segs=30)
            p.torno([(0.0162, 0.0195), (0.0178, 0.0205), (0.0174, 0.0222), (0.0158, 0.0228), (0.0150, 0.0215)], 'plata_mate', segs=40, cerrado=True)
            p.torno([(0.0156, 0.018), (0.0154, 0.0222), (0.0100, 0.0236), (0, 0.0240)], 'negro_brillo', segs=36)
            z = 0.0239                                          # esquema de marchas: 1-3-5 arriba, 2-4-R abajo
            for x in (-0.0060, 0, 0.0060):
                p.caja((x, 0, z), (0.0007, 0.0092, 0.0008), 'impreso_blanco', 0.0, seg=1)
            p.caja((0, 0, z), (0.0127, 0.0007, 0.0008), 'impreso_blanco', 0.0, seg=1)
            for t, x, y in (('1', -0.0060, 1), ('3', 0, 1), ('5', 0.0060, 1), ('2', -0.0060, -1), ('4', 0, -1), ('R', 0.0060, -1)):
                p.texto(t, 0.0040, 'impreso_blanco', Matrix.Translation((x, y * 0.0074, z - 0.0002)), 0.0008, fuente=FUENTE)
            p.torno([(0.0086, -0.050), (0.0130, -0.050), (0.0142, -0.047), (0.0140, -0.042), (0.0120, -0.0395), (0.0086, -0.0395)], 'plata_mate', segs=32, cerrado=True)
    # funda de cuero con pliegues
    base = redondear([(0.360, -0.058), (0.484, -0.062), (0.484, 0.062), (0.360, 0.058)], 0.020, 9)
    base = remuestrear(base + [base[0]], n=73)[:-1]
    cuello = V(0.421, 0, 0.768)
    secs = []
    for t in np.linspace(0, 1, 19):
        cx = 0.422 + (0.4365 - 0.422) * math.sin(PI * min(1, t * 1.1)) * 0.8 + (cuello.x - 0.422) * t * t
        k = (1 - t) ** 1.25 * 0.82 + 0.18 * (1 - t) ** 0.3 if t < 1 else 0.0
        k = k * (1 + 0.075 * math.sin(2 * PI * (t * 3.1 + 0.15)) * escalon(0, 0.12, t) * (1 - escalon(0.80, 1, t)))
        s = []
        for x, y in base:
            a = math.atan2(y, x - 0.422)
            pl = 0.0032 * math.sin(4 * a + 2.0 * math.sin(3 * t) + PI / 4) * math.sin(PI * t) ** 0.8
            r = math.hypot(x - 0.422, y) * k + 0.0145 * (1 - k) + pl
            s.append((cx + r * math.cos(a), r * math.sin(a), 0.604 + (cuello.z - 0.604) * t - 0.004 * (1 - t)))
        secs.append(s)
    p.loft(secs, 'cuero_volante', tapas=False)
    for a in (PI / 4, 3 * PI / 4, -PI / 4, -3 * PI / 4):      # costuras en las esquinas
        j = min(range(len(base)), key=lambda i: abs(((math.atan2(base[i][1], base[i][0] - 0.422) - a + PI) % (2 * PI)) - PI))
        c = [(q[j][0] + 0.0012 * math.cos(a), q[j][1] + 0.0012 * math.sin(a), q[j][2] + 0.0006) for q in secs[:-1]]
        p.barrido(circulo(0.0009, 5), c, 'plastico_gris')
    with p.parte('pomo'):
        p.torno([(0.0120, 0), (0.0152, 0), (0.0158, 0.0015), (0.0152, 0.006), (0.0120, 0.006)], 'plastico_liso', cuello - V(0, 0, 0.004), (-0.16, 0, 1), segs=28, cerrado=True)
    # balancín de selección y horquillas de los cables
    with p.en(D):
        p.prisma(redondear([(-0.012, -0.030), (0.012, -0.030), (0.012, 0.010), (0.0, 0.020), (-0.012, 0.010)], 0.006, 3), 0.0050, 'zincado_amarillo', marco_xy((0.458, 0.024, 0.402), (0, 1, 0), (0, 0, 1)), bisel=0.0008)
        p.cil((0.458, 0.040, 0.372), (0.458, 0.040, 0.410), 0.0050, 'zincado', segs=16)
    for dy, ley in ((-0.024, 'cambio'), (0.024, 'selección')):
        x0 = 0.452
        with p.en(D):
            p.cil((x0, dy, 0.384), (x0, dy, 0.399), 0.0042, 'acero', segs=16)
            p.torno([(0.0044, -0.005), (0.0092, -0.005), (0.0100, -0.003), (0.0100, 0.003), (0.0092, 0.005), (0.0044, 0.005)], 'plastico_blanco', (x0, dy, 0.390), segs=24, cerrado=True)
            p.caja((x0 + 0.016, dy, 0.390), (0.018, 0.009, 0.0075), 'plastico_blanco', 0.002)
            p.cil((x0 + 0.022, dy, 0.390), (0.560, dy, 0.390), 0.0028, 'acero', segs=12)
            p.torno([(0.0040, 0), (0.0098, 0), (0.0125, 0.002), (0.0125, 0.0055), (0.0098, 0.0075), (0.0098, 0.013), (0.0125, 0.015), (0.0125, 0.0185), (0.0085, 0.0205), (0.0040, 0.0205)], 'plastico_liso', (0.502, dy, 0.390), (1, 0, 0), segs=20, cerrado=True)
            p.fuelle((0.524, dy, 0.390), (0.560, dy, 0.390), 0.0100, 0.0070, 4, 'goma', prof=0.22, segs=16)
        # funda del cable: por el túnel, a través del pasamuros y hasta la caja
        yk = 0.25 + (0.02 if dy > 0 else -0.02)
        fin = V(1.200, yk, 0.580)
        c = [(0.555, dy, 0.412), (0.640, dy * 0.95, 0.416), (0.740, dy * 0.85, 0.434), (0.830, dy * 0.75, 0.472), (0.900, dy * 0.75, 0.507), (0.970, dy * 0.75 + 0.012, 0.518), (1.035, yk * 0.50, 0.512), (1.100, yk * 0.84, 0.522), fin - V(0.065, 0.004, 0.036)]
        p.tubo(c, 0.0062, 'cable_negro', segs=9, paso=0.019)
        d = V(0.065, 0.004, 0.036).normalized()
        q = V(*c[-1])
        p.torno([(0.0050, -0.012), (0.0084, -0.012), (0.0092, -0.009), (0.0092, 0.0), (0.0130, 0.002), (0.0130, 0.006), (0.0092, 0.008), (0.0092, 0.013), (0.0130, 0.015), (0.0130, 0.019), (0.0080, 0.022), (0.0050, 0.022)], 'plastico_liso', q, d, segs=18, cerrado=True)
        p.fuelle(q + d * 0.021, q + d * 0.050, 0.0085, 0.0055, 4, 'goma', prof=0.25, segs=16)
        p.cil(q + d * 0.045, fin - d * 0.008, 0.0028, 'zincado', segs=12)
        n = V(0, 1, 0) if dy < 0 else V(0, 0, 1)
        n = (n - d * n.dot(d)).normalized()
        p.torno([(0.0048, -0.006), (0.0095, -0.006), (0.0105, -0.0045), (0.0105, 0.0045), (0.0095, 0.006), (0.0048, 0.006)], 'zincado_amarillo', fin, n, segs=28, cerrado=True)
        p.torno([(0.0034, -0.0064), (0.0049, -0.0064), (0.0049, 0.0064), (0.0034, 0.0064)], 'goma', fin, n, segs=20, cerrado=True)
    # pasamuros
    M = marco_xy((0.9385, 0.006, 0.5150), (0, 1, 0), (1, 0, 0))
    tapa(p, M, rect(0.074, 0.048, 0.016, 5), 0.0040, 'zincado', 0.0010, anillos=1, nb=2)
    tapa(p, M @ Matrix.Translation((0, 0, -0.010)), rect(0.062, 0.034, 0.015, 5), 0.022, 'goma', 0.005, anillos=1)
    for s in (1, -1):
        p.tornillo(M @ V(s * 0.031, s * 0.012, 0.0), M.to_3x3() @ V(0, 0, -1), 6, 0.016, 'brida', par=10, nombre='Perno del ojal del cable de cambios')


# ------------------------------------------------------------------ pedalera
def brazo_pedal(p, pts, ancho, e=0.0050):
    """Brazo estampado: pletina doblada con el canto redondeado, más ancha en la zona de esfuerzo."""
    c = suavizar(pts, 0.012)
    n = len(c)
    secs = []
    for i in range(n):
        t = (c[min(i + 1, n - 1)] - c[max(i - 1, 0)])
        t = V(*t).normalized()
        u = V(0, 1, 0)
        w = t.cross(u).normalized()
        u = w.cross(t).normalized()
        k = i / (n - 1)
        h = ancho(k) / 2
        q = [(-1, -0.55), (-0.90, -1), (0.90, -1), (1, -0.55), (1, 0.55), (0.90, 1), (-0.90, 1), (-1, 0.55)]
        secs.append([tuple(V(*c[i]) + w * a * h + u * b * e / 2) for a, b in q])
    p.loft(secs, 'acero_negro')


def taco(p, M, w, h, n, vertical=False):
    """Pastilla de goma estriada con reborde sobre la planchuela del pedal."""
    with p.en(M):
        F = lambda x, y, z: (x, y, z - 0.9 * (y ** 2))       # apenas curva
        tapa(p, F, rect(w - 0.006, h - 0.006, 0.006, 4), 0.0040, 'acero_negro', 0.001, base=-0.0065, anillos=2)
        tapa(p, F, rect(w, h, 0.009, 5), 0.0080, 'goma', 0.0025, base=-0.0050, anillos=3)
        for k in range(n):
            y = (k - (n - 1) / 2) * (h - 0.014) / (n - 1)
            x1 = w - 0.014 - (0.012 if k in (0, n - 1) else 0)
            if vertical:
                p.caja(F(0, y, 0.0035), (x1, 0.0050, 0.0028), 'goma', 0.0011, seg=1)
            else:
                for s in (-1, 0, 1):
                    p.caja(F(s * x1 / 3, y, 0.0035), (x1 / 3 - 0.004, 0.0052, 0.0028), 'goma', 0.0011, seg=1)


def muelle_torsion(p, c, r, n, l, puntas):
    """Muelle de retorno enrollado sobre el eje, con sus dos patas."""
    c = V(c)
    pts = [tuple(c + V(r * math.cos(2 * PI * n * t), l * (t - 0.5), r * math.sin(2 * PI * n * t))) for t in np.linspace(0, 1, int(n * 14) + 1)]
    pts = [tuple(c + V(*puntas[0]))] + pts + [tuple(c + V(*puntas[1]))]
    p.barrido(circulo(0.0011, 7), pts, 'acero')


def pedalera(p):
    # ---- freno: soporte de chapa en U entre el torpedo y el travesaño
    e = V(-0.80, 0, 0.60)
    yb, piv = 0.425, V(0.800, 0.425, 0.740)                # corrido 25 mm a la izquierda de la junta de la dirección, sobre el mismo eje
    lado = redondear([(0.772, 0.690), (0.806, 0.640), (0.868, 0.664), (0.898, 0.700), (0.941, 0.668), (0.941, 0.780), (0.880, 0.800), (0.785, 0.802), (0.768, 0.770)], [0.012, 0.02, 0.02, 0.02, 0.004, 0.006, 0.012, 0.012, 0.012], 4)
    for s in (1, -1):
        p.prisma(lado, 0.0026, 'acero_estampado', marco_xy((0, yb + s * 0.026, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0006,
                 huecos=[circulo(0.0060, 16, (piv.x, piv.z))[::-1], redondear([(0.848, 0.690), (0.900, 0.722), (0.900, 0.762), (0.850, 0.762)], 0.010, 3)[::-1]])
    p.caja((0.832, yb, 0.8015), (0.104, 0.0546, 0.0026), 'acero_estampado', 0.0010)
    p.caja((0.9415, yb - 0.004, 0.724), (0.0026, 0.092, 0.120), 'acero_estampado', 0.0010)
    for y, z in ((0.033, 0.770), (-0.041, 0.770), (0.033, 0.680), (-0.041, 0.680)):
        p.tornillo((0.9402, yb + y, z), (-1, 0, 0), 8, 0.020, 'tuerca_brida', par=13, nombre='Tuerca del servofreno y del soporte del pedal')
    p.tornillo((0.815, yb, 0.8030), (0, 0, 1), 8, 0.020, 'brida', par=13, nombre='Perno del soporte del pedal de freno')
    p.cil(piv + V(0, -0.0225, 0), piv + V(0, 0.0225, 0), 0.0115, 'acero_negro')
    for s in (1, -1):
        p.torno([(0.0065, 0), (0.0140, 0), (0.0140, 0.0016), (0.0110, 0.0022), (0.0065, 0.0022)], 'plastico_blanco', piv + V(0, s * 0.0222, 0), (0, s, 0), segs=24, cerrado=True)
    p.tornillo(piv + V(0, -0.0274, 0), (0, -1, 0), 8, 0.060, 'hex', nombre='Eje del pedal de freno')
    p.tornillo(piv + V(0, 0.0274, 0), (0, 1, 0), 8, 0.006, 'tuerca_brida', nombre='Tuerca del eje del pedal de freno')
    with p.parte('freno'):
        brazo_pedal(p, [(0.802, yb, 0.756), (0.798, yb, 0.700), (0.786, yb, 0.620), (0.772, yb - 0.004, 0.540), (0.752, yb - 0.012, 0.470), (0.727, yb - 0.018, 0.420)],
                    lambda k: interp([(0, 0.022), (0.2, 0.034), (0.6, 0.027), (1, 0.020)], k), 0.0065)
        taco(p, marco_xy((0.7185, yb - 0.018, 0.4115), (0, -1, 0), e), 0.092, 0.058, 6)
    muelle_torsion(p, piv, 0.0145, 4.5, 0.026, ((0.050, -0.012, 0.020), (-0.012, 0.010, -0.075)))
    # horquilla y varilla de empuje hasta el servofreno
    q = V(0.795, yb, 0.672)
    fin = V(0.955, 0.400, 0.820)
    d = (fin - q).normalized()
    for s in (1, -1):
        p.caja(q + V(0.004, s * 0.0085, 0.002), (0.026, 0.0030, 0.020), 'zincado_amarillo', 0.0012)
    p.caja(q + V(0.018, 0, 0.004), (0.0060, 0.0200, 0.020), 'zincado_amarillo', 0.0018)
    p.cil(q + V(0, -0.0135, 0), q + V(0, 0.0135, 0), 0.0050, 'zincado', segs=16)
    p.cil(q + d * 0.020, fin, 0.0052, 'zincado', segs=16)
    p.torno([(0.0052, 0), (0.0078, 0), (0.0078, 0.006), (0.0052, 0.006)], 'zincado', q + d * 0.030, d, segs=6, cerrado=True)
    # ---- embrague: soporte propio (5C), pedal y varilla de la bomba
    yc, piv = 0.520, V(0.800, 0.520, 0.735)
    lado = redondear([(0.780, 0.700), (0.812, 0.668), (0.9365, 0.652), (0.9365, 0.800), (0.860, 0.812), (0.790, 0.790), (0.776, 0.750)], [0.012, 0.02, 0.006, 0.006, 0.02, 0.012, 0.012], 4)
    for s in (1, -1):
        p.prisma(lado, 0.0024, 'acero_estampado', marco_xy((0, yc + s * 0.0225, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0006, huecos=[circulo(0.0060, 16, (piv.x, piv.z))[::-1], circulo(0.0150, 20, (0.880, 0.735))[::-1]])
    p.caja((0.850, yc, 0.8045), (0.080, 0.0474, 0.0024), 'acero_estampado', 0.0010, Matrix.Rotation(math.radians(8), 3, 'Y') if False else None)
    p.caja((0.9370, yc, 0.728), (0.0024, 0.074, 0.150), 'acero_estampado', 0.0010)
    for y, z in ((0.031, 0.780), (-0.031, 0.780), (0.031, 0.676)):
        p.tornillo((0.9358, yc + y, z), (-1, 0, 0), 8, 0.020, 'tuerca_brida', par=13, nombre='Tuerca del soporte del pedal de embrague')
    p.tornillo((0.850, yc, 0.8058), (0, 0, 1), 8, 0.020, 'brida', par=13, nombre='Perno del soporte del pedal de embrague')
    p.cil(piv + V(0, -0.0195, 0), piv + V(0, 0.0195, 0), 0.0110, 'acero_negro')
    for s in (1, -1):
        p.torno([(0.0065, 0), (0.0135, 0), (0.0135, 0.0014), (0.0105, 0.0020), (0.0065, 0.0020)], 'plastico_blanco', piv + V(0, s * 0.0192, 0), (0, s, 0), segs=24, cerrado=True)
    p.tornillo(piv + V(0, 0.0238, 0), (0, 1, 0), 8, 0.052, 'hex', nombre='Perno del eje del pedal de embrague')
    p.tornillo(piv + V(0, -0.0238, 0), (0, -1, 0), 8, 0.006, 'tuerca_brida', par=23, nombre='Tuerca del eje del pedal de embrague')
    with p.parte('embrague'):
        brazo_pedal(p, [(0.802, yc, 0.752), (0.796, yc, 0.690), (0.775, yc, 0.610), (0.768, yc + 0.004, 0.530), (0.752, yc + 0.012, 0.465), (0.727, yc + 0.018, 0.420)],
                    lambda k: interp([(0, 0.020), (0.2, 0.028), (0.6, 0.023), (1, 0.018)], k), 0.0060)
        taco(p, marco_xy((0.7185, yc + 0.018, 0.4115), (0, -1, 0), e), 0.062, 0.056, 6)
    muelle_torsion(p, piv, 0.0140, 4.5, 0.022, ((0.045, -0.010, 0.030), (-0.010, 0.009, -0.060)))
    q, fin = V(0.794, yc, 0.690), V(0.970, 0.520, 0.780)
    d = (fin - q).normalized()
    p.cil(q + V(0, -0.012, 0), q + V(0, 0.012, 0), 0.0050, 'zincado', segs=16)
    p.torno([(0.0052, -0.005), (0.0090, -0.005), (0.0090, 0.005), (0.0052, 0.005)], 'zincado', q + V(0, -0.010, 0), (0, 1, 0), segs=20, cerrado=True)
    p.cil(q + V(0, -0.010, 0) + d * 0.007, fin, 0.0042, 'zincado', segs=14)
    p.tornillo(V(0.783, yc, 0.783), (-1, 0, 0.1), 6, 0.016, 'hex', nombre='Tope del pedal de embrague')
    p.cil((0.782, yc, 0.700), (0.776, yc, 0.700), 0.0065, 'goma', segs=20)
    # ---- acelerador: varilla con su soporte, muelle y extremo del cable
    with p.en(Matrix.Translation((0.048, 0, 0.020))):          # apoyado en el torpedo
        ya, piv = 0.270, V(0.862, 0.270, 0.610)
        tapa(p, marco_xy((0.898, ya - 0.028, 0.612), (0, 1, 0), (-1, 0, 0)), rect(0.060, 0.058, 0.008, 3), 0.0026, 'acero_estampado', 0.0008, anillos=1, nb=2)
        for s in (1, -1):
            pl = redondear([(0.848, 0.596), (0.8965, 0.588), (0.8965, 0.634), (0.852, 0.624)], 0.006, 3)
            p.prisma(pl, 0.0024, 'acero_estampado', marco_xy((0, ya - 0.028 + s * 0.0145, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0005, huecos=[circulo(0.0058, 14, (piv.x, piv.z))[::-1]])
            p.tornillo((0.8955, ya - 0.028 + s * 0.0240, 0.612), (-1, 0, 0), 6, 0.016, 'brida', nombre='Perno del soporte del acelerador')
        with p.parte('acelerador'):
            p.tubo([(piv.x, ya - 0.049, piv.z), (piv.x, ya - 0.028, piv.z), (piv.x, ya - 0.008, piv.z), (piv.x - 0.004, ya, piv.z - 0.012), (0.846, ya + 0.002, 0.540), (0.820, ya + 0.004, 0.450), (0.786, ya + 0.002, 0.388), (0.772, ya, 0.368)], 0.0052, 'acero_negro', segs=12, paso=0.010)
            p.tubo([(piv.x, ya - 0.048, piv.z), (piv.x + 0.001, ya - 0.053, piv.z + 0.012), (piv.x + 0.004, ya - 0.052, 0.690)], 0.0050, 'acero_negro', segs=12)
            p.caja((piv.x + 0.004, ya - 0.052, 0.696), (0.006, 0.016, 0.024), 'acero_negro', 0.002)
            p.cil((piv.x - 0.004, ya - 0.052, 0.700), (piv.x + 0.012, ya - 0.052, 0.700), 0.0045, 'plastico_blanco', segs=14)
        p.tubo([(piv.x, ya - 0.052, 0.700), (0.899, ya - 0.030, 0.7025), (0.950, ya, 0.708)], 0.0010, 'acero', segs=6)
        p.torno([(0.0016, 0), (0.0075, 0), (0.0115, 0.002), (0.0115, 0.006), (0.0075, 0.008), (0.0060, 0.026), (0.0016, 0.026)], 'goma', (0.899, ya - 0.030, 0.7025), (0.86, 0.5, 0.10), segs=22, cerrado=True)
        muelle_torsion(p, piv + V(0, -0.028, 0), 0.0095, 4.5, 0.018, ((0.030, -0.006, 0.015), (-0.014, 0.004, -0.040)))
        with p.parte('acelerador'):
            M = marco_xy((0.7625, ya, 0.3520), (0, -1, 0), (-0.82, 0, 0.57))
            taco(p, M, 0.052, 0.128, 11, True)
            p.caja(M @ V(0, 0.018, -0.0105), (0.018, 0.034, 0.010), 'acero_negro', 0.002, M.to_3x3())


    # ------------------------------------------------------------------ airbag del acompañante
def airbag_acompanante(p):
    with p.en(ESPEJO_Y):
        _airbag_acompanante(p)


def _airbag_acompanante(p):
    """Módulo detrás del panel medio: caja de chapa con ganchos, bolsa plegada, inflador redondo y dos ménsulas (8B)."""
    c = V(0.0, 0.370, 0.905)
    x0, x1 = 0.6290, 0.692
    M = marco_xy((x0, c.y, c.z), (0, -1, 0), (-1, 0, 0))     # Z hacia el acompañante
    with p.en(M):
        # cuba abierta hacia la cabina, con pestaña y embuticiones
        cont = rect(0.268, 0.078, 0.012, 5)
        prof = x1 - x0
        filas = [(cont, 0.0), (abrir(cont, 0.007), 0.0), (abrir(cont, 0.007), -0.0018), (abrir(cont, 0.0016), -0.0018), (abrir(cont, 0.0012), -prof + 0.010), (abrir(cont, -0.002), -prof + 0.002), (abrir(cont, -0.009), -prof),
                 (abrir(cont, -0.010), -prof + 0.0016), (abrir(cont, -0.0030), -prof + 0.0040), (abrir(cont, -0.0004), -prof + 0.012)]
        n = len(cont)
        pts = [(x, y, z) for q, z in filas for x, y in q]
        N = len(filas)
        f = [(i * n + j, i * n + (j + 1) % n, ((i + 1) % N) * n + (j + 1) % n, ((i + 1) % N) * n + j) for i in range(N) if i != 6 for j in range(n)]
        f += [tuple(6 * n + j for j in range(n))[::-1], tuple(7 * n + j for j in range(n))]
        p.agregar(pts, f, 'zincado')
        # bolsa plegada en acordeón y su envoltorio
        for k in range(6):
            y = (k - 2.5) * 0.0118
            secs = []
            for t in np.linspace(-1, 1, 11):
                x = 0.127 * t
                h = 0.0060 * (1 - 0.35 * abs(t) ** 6)
                w = 0.0008 * math.sin(7 * t + k)
                secs.append([(x, y + w + h * math.cos(a), -0.014 + 0.012 * math.sin(a) + 0.0012 * math.sin(5 * t + 2 * k)) for a in np.linspace(0, 2 * PI, 12, endpoint=False)])
            p.loft(secs, 'etiqueta_blanca')
        p.caja((0, 0, -0.037), (0.246, 0.066, 0.030), 'etiqueta_blanca', 0.010)
        for x in (-0.070, 0.070):
            p.caja((x, 0, -0.0008), (0.020, 0.0705, 0.0010), 'tela_cinturon', 0.0004, seg=1)
        for s in (1, -1):                                   # ganchos que agarran la tapa del tablero
            for k in range(5):
                x = (k - 2) * 0.052
                t = [(x, s * 0.0440, -0.010), (x, s * 0.0475, 0.0), (x, s * 0.0475, 0.006), (x, s * 0.0445, 0.0085), (x, s * 0.0420, 0.006)]
                p.barrido(rect(0.016, 0.0016), t, 'zincado', arriba=(0, s, 0.2))
        for y in (-0.020, 0.020):                           # nervios de la cuba
            for s in (1, -1):
                p.caja((s * 0.1345, y, -0.034), (0.0024, 0.0070, 0.036), 'zincado', 0.0010)
        # inflador de disco con brida, cuatro tuercas y conector
        z = -prof
        p.torno([(0.0, -0.030), (0.014, -0.030), (0.016, -0.0285), (0.0175, -0.0255), (0.036, -0.0225), (0.0395, -0.0190), (0.0405, -0.0050), (0.0520, -0.0030), (0.0530, 0.0), (0.0, 0.0)], 'acero_estampado', (0, 0, z), (0, 0, 1), segs=56)
        p.torno([(0.0300, -0.0236), (0.0315, -0.0248), (0.0330, -0.0234)], 'acero_estampado', (0, 0, z), segs=48)
        for a in (45, 135, 225, 315):
            q = V(0.0465 * math.cos(math.radians(a)) * 1.0, 0.0465 * math.sin(math.radians(a)) * 0.72, z - 0.0030)
            p.tornillo(q, (0, 0, -1), 5, 0.012, 'tuerca_brida', nombre='Tuerca del inflador')
        conector(p, marco_xy((0, 0, z - 0.028), (1, 0, 0), (0, 0, -1)), 0.017, 0.013, 0.012, 'cable_amarillo')
        p.tubo([(0, 0, z - 0.040), (0.010, -0.010, z - 0.052), (0.040, -0.022, z - 0.050), (0.090, -0.030, z - 0.030), (0.125, -0.026, z + 0.005)], 0.0034, 'cable_amarillo', segs=10)
        conector(p, marco_xy((0.125, -0.026, z + 0.004), (0, 1, 0), (0.2, 0.05, 1)), 0.016, 0.012, 0.024, 'cable_amarillo')
        p.prisma(rect(0.080, 0.036, 0.002, 2), 0.0004, 'etiqueta_amarilla', marco_xy((0.0, 0.0412, -0.036), (1, 0, 0), (0, 1, 0)), bisel=0)
        p.prisma([(-0.006, -0.005), (0.006, -0.005), (0, 0.006)], 0.0005, 'sellador', marco_xy((-0.027, 0.0414, -0.036), (1, 0, 0), (0, 1, 0)), bisel=0)
        for k in range(4):
            p.caja((0.010, 0.0414, -0.025 - 0.007 * k), (0.046 - 0.008 * (k == 3), 0.0005, 0.0022), 'sellador', 0.0, seg=1)
    for s in (1, -1):                                       # ménsulas al travesaño
        y = c.y + s * 0.0850
        t = suavizar([(x1 - 0.050, y, 0.9478), (x1 - 0.005, y, 0.9482), (x1 + 0.020, y, 0.9465), (x1 + 0.050, y, 0.9280), (x1 + 0.083, y, 0.9055), (x1 + 0.106, y, 0.9048)], 0.010)
        p.barrido(redondear([(-0.019, -0.0013), (0.019, -0.0013), (0.019, 0.0013), (0.005, 0.0013), (0.003, 0.0034), (-0.003, 0.0034), (-0.005, 0.0013), (-0.019, 0.0013)], 0.0005, 1), t, 'zincado', arriba=(0, 0, 1))
        p.tornillo((x1 + 0.083, y, 0.9075), (0.1, 0, 1), 8, 0.020, 'brida', par=23, nombre='Perno del módulo de airbag del pasajero')
        p.tornillo((x1 - 0.035, y, 0.9500), (0, 0, 1), 6, 0.010, 'tuerca_brida', nombre='Tuerca de la ménsula del airbag')


# ------------------------------------------------------------------ cinturones delanteros
def cinta(p, pts, arr, paso=0.030):
    """Cinta de 46 mm. arr: normales de la cinta en cada punto de control."""
    c = suavizar(pts, paso)
    P = np.array([tuple(q) for q in pts], float)
    A = np.array(arr, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    d /= d[-1]
    f = lambda t: tuple(np.interp(t, d, A[:, k]) for k in range(3))
    p.barrido(redondear([(-0.023, -0.0007), (0.023, -0.0007), (0.023, 0.0007), (-0.023, 0.0007)], 0.0004, 1), c, 'tela_cinturon', arriba=f)


def pretensor(p):
    """Lado izquierdo: retractor con pretensor, cinta, guía superior regulable, lengüeta y anclaje inferior."""
    R = V(-0.213, 0.7150, 0.392)
    with p.en(Matrix.Translation(R)):
        # bastidor de chapa en U y carrete con la cinta enrollada
        p.caja((0, 0.022, 0.010), (0.062, 0.0026, 0.120), 'zincado', 0.0010)
        for s in (1, -1):
            pl = redondear([(-0.020, -0.034), (0.022, -0.034), (0.022, 0.036), (-0.008, 0.036), (-0.020, 0.018)], 0.006, 3)
            p.prisma(pl, 0.0026, 'zincado', marco_xy((s * 0.0300, 0, 0), (0, 1, 0), (1, 0, 0)), bisel=0.0006)
        p.torno([(0, -0.0245), (0.0240, -0.0245), (0.0255, -0.022), (0.0255, 0.022), (0.0240, 0.0245), (0, 0.0245)], 'tela_cinturon', (0, 0, 0), (1, 0, 0), segs=36)
        for k in range(3):
            p.torno([(0.0256, -0.0232), (0.0262, -0.0230), (0.0262, 0.0230), (0.0256, 0.0232)], 'tela_cinturon', (0, 0, 0), (1, 0, 0), segs=36, a0=60 * k, a1=60 * k + 200) if k == 0 else None
        # tapa del resorte (atrás) y mecanismo de bloqueo (adelante)
        p.torno([(0, 0), (0.0310, 0), (0.0330, 0.002), (0.0325, 0.012), (0.0290, 0.0150), (0.012, 0.0165), (0, 0.0165)], 'plastico_liso', (-0.0315, 0, 0), (-1, 0, 0), segs=40)
        tapa(p, marco_xy((0.0315, 0, -0.004), (0, 1, 0), (1, 0, 0)), redondear([(-0.030, -0.034), (0.026, -0.034), (0.030, 0.0), (0.020, 0.036), (-0.024, 0.036)], 0.010, 5), 0.0190, 'plastico_liso', 0.004, anillos=2)
        p.caja((0.0420, -0.004, -0.045), (0.020, 0.030, 0.022), 'plastico_liso', 0.003)
        # tubo del pretensor con el generador de gas y conector amarillo trabado
        p.tubo([(0.022, -0.012, 0.036), (0.022, -0.024, 0.024), (0.021, -0.031, 0.0), (0.020, -0.028, -0.030), (0.020, -0.018, -0.046)], 0.0085, 'zincado', segs=16, paso=0.006)
        p.torno([(0, 0), (0.0100, 0), (0.0112, 0.0015), (0.0112, 0.018), (0.0095, 0.021), (0.0095, 0.030), (0, 0.030)], 'acero_negro', (0.022, -0.0125, 0.033), (0, 0.55, 0.83), segs=28)
        conector(p, marco_xy((0.022, 0.0035, 0.0575), (1, 0, 0), (0, 0.55, 0.83)), 0.018, 0.013, 0.016, 'cable_amarillo', ('cable_amarillo', 'cable_amarillo'))
        p.prisma(rect(0.030, 0.022, 0.001, 1), 0.0004, 'etiqueta_blanca', marco_xy((-0.004, 0.0, 0.0), (1, 0, 0), (0, -1, 0)) @ Matrix.Translation((0, 0, 0.0268)), bisel=0)
        for k in range(3):
            p.caja((-0.004, -0.0271, 0.0060 - 0.0055 * k), (0.022, 0.0004, 0.0014), 'sellador', 0.0, seg=1)
        # guía de salida y patas
        tapa(p, Matrix.Translation((0, 0.004, 0.034)), rect(0.060, 0.018, 0.006, 4), 0.0090, 'plastico_liso', 0.003, anillos=1)
        p.tornillo((0, 0.0205, 0.060), (0, -1, 0), 6, 0.016, 'brida', par=5.5, nombre='Perno superior del retractor')
        p.caja((0, 0.022, -0.062), (0.034, 0.0030, 0.030), 'zincado', 0.0012)
        p.tornillo((0, 0.0200, -0.064), (0, -1, 0), 11, 0.024, 'brida', par=35, nombre='Perno inferior del retractor')
    # guía superior sobre el parante B, con regulador de altura
    G = V(-0.214, 0.5430, 1.205)
    n = V(0.0, -0.895, -0.445).normalized()                   # hacia la cabina, siguiendo el parante
    M = marco_xy(G, (1, 0, 0), n)
    with p.en(M):
        ext = redondear([(-0.036, -0.026), (0.036, -0.026), (0.036, -0.008), (0.018, 0.024), (-0.018, 0.024), (-0.036, -0.008)], 0.010, 5)
        ran = redondear([(-0.0265, -0.0185), (0.0265, -0.0185), (0.0265, -0.0125), (-0.0265, -0.0125)], 0.0028, 3)
        p.prisma(ext, 0.0070, 'plastico_liso', Matrix.Identity(4), bisel=0.0030, seg=3, huecos=[ran[::-1]])
        tapa(p, Matrix.Translation((0, 0.012, 0.003)), circulo(0.0145, 28), 0.0090, 'plastico_liso', 0.0040, comba=0.001, anillos=2)
        p.tornillo((0, 0.012, 0.0035), (0, 0, 1), 11, 0.028, 'brida', par=35, nombre='Perno del anclaje superior del cinturón')
        p.caja((0, -0.002, -0.0130), (0.026, 0.120, 0.0050), 'zincado', 0.0014)
        p.caja((0, 0.012, -0.0085), (0.034, 0.044, 0.0060), 'plastico_liso', 0.002)
        for y in (-0.052, 0.048):
            p.tornillo((0, y, -0.0105), (0, 0, 1), 8, 0.018, 'brida', par=35, nombre='Perno del regulador de altura del cinturón')
    ran = M @ V(0, -0.0155, 0)
    # tramo del retractor a la guía, por dentro del parante
    cinta(p, [R + V(0, 0.004, 0.030), R + V(-0.002, 0.004, 0.10), (-0.213, 0.732, 0.70), (-0.213, 0.690, 0.93), (-0.214, 0.615, 1.090), (-0.214, 0.5905, 1.147), tuple(ran + n * -0.0130 + V(0, 0, -0.012)), tuple(ran + n * -0.0015), tuple(ran + n * 0.0045 + V(0.002, 0, -0.0085))],
          [(0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, -0.1), (0, -0.95, -0.3), (0, -0.9, -0.4), (0, -0.8, 0.3), (0.0, -0.45, 0.85), (0.15, -0.95, 0.25)])
    # tramo del pecho apoyado sobre el respaldo, hasta la hebilla
    B = marco_respaldo(-0.105, Y_ASIENTO, 0.470 + DZ_BUTACA)
    hb, ha = V(-0.028, 0.122, 0.525 + DZ_BUTACA), V(-0.085, 0.130, 0.360 + DZ_BUTACA)
    d = (hb - ha).normalized()
    lg = hb + d * 0.030
    f = B.to_3x3() @ V(0, 0, 1)
    pech = [B @ V(0.165, 0.565, 0.078), B @ V(0.115, 0.490, 0.082), B @ V(0.045, 0.385, 0.086), B @ V(-0.035, 0.265, 0.098), B @ V(-0.115, 0.170, 0.121), B @ V(-0.185, 0.110, 0.136)]
    cinta(p, [tuple(ran + n * 0.0045 + V(0.002, 0, -0.0085)), tuple(ran + n * 0.020 + V(0.012, -0.030, -0.045))] + [tuple(q) for q in pech] + [tuple(lg + V(0.002, 0.008, 0.010))],
          [(0.15, -0.95, 0.25), (0.55, -0.80, 0.20)] + [tuple(f + V(0, 0.10, 0))] * 6 + [(0.75, 0.55, 0.25)])
    # lengüeta metida en la hebilla del asiento
    lengueta(p, lg + d * 0.004, -d, (0.75, -0.62, -0.2) if False else (1, 0, 0.34))
    # tramo de la falda y anclaje al zócalo
    cinta(p, [tuple(lg + V(0.0, 0.006, 0.006)), (0.010, 0.170, 0.588), (0.022, 0.240, 0.579), (0.026, 0.340, 0.561), (0.022, 0.440, 0.562), (0.008, 0.540, 0.583), (-0.012, 0.612, 0.582), (-0.040, 0.6620, 0.520), (-0.066, 0.6830, 0.420), (-0.078, 0.6855, 0.332)],
          [(0.5, 0.2, 0.85), (0.2, 0.1, 1), (0.1, 0.15, 1), (0, 0.05, 1), (0, -0.05, 1), (0, -0.12, 1), (0.1, 0.35, 0.9), (0.2, 0.9, 0.4), (0.1, 1, 0.1), (0.0, 1, 0.0)])
    q = V(-0.080, 0.6860, 0.318)
    pl = redondear([(-0.030, 0.006), (-0.020, -0.034), (0.020, -0.034), (0.030, 0.006), (0.030, 0.018), (-0.030, 0.018)], 0.006, 4)
    p.prisma(pl, 0.0030, 'zincado', marco_xy(q, (1, 0, 0), (0, -1, 0)), bisel=0.0008, huecos=[rect(0.050, 0.005, 0.002, 2, c=(0, 0.0105))[::-1]])
    p.tornillo(q + V(0, -0.0016, -0.018), (0, -1, 0), 11, 0.024, 'brida', par=35, nombre='Perno del anclaje inferior del cinturón')


def pretensores(p):
    pretensor(p)
    with p.en(ESPEJO_Y):
        pretensor(p)


# ------------------------------------------------------------------ techo
def ancho_techo(x):
    return interp([(-1.17, 0.84), (-1.0, 0.90), (-0.80, 0.93), (-0.55, 0.935), (0.10, 0.94), (0.25, 0.96), (0.41, 0.95)], x)


def z_techo(x, y):
    """Cara visible del tapizado: 37 mm debajo de la piel del techo (deja lugar a las cerchas) y baja hacia los costados."""
    return float(S.techo_z(x, y)) - 0.037 - 0.026 * (max(0.0, abs(y) - 0.43) / 0.07) ** 1.9


def _parante(p, pts, anchos, caras, prof=0.022, mat='plastico_claro', n=16):
    """Guarnición de parante: sección en media caña a lo largo de pts. anchos: ancho en cada punto; caras: normal."""
    c = suavizar(pts, n=n)
    P = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    d /= d[-1]
    secs = []
    for i in range(n):
        t = i / (n - 1)
        T = V(*(c[min(i + 1, n - 1)] - c[max(i - 1, 0)])).normalized()
        N = V(*[np.interp(t, d, [q[k] for q in caras]) for k in range(3)])
        N = (N - T * N.dot(T)).normalized()
        U = N.cross(T)
        w = float(np.interp(t, d, anchos)) / 2
        h = float(np.interp(t, d, prof)) if isinstance(prof, list) else prof
        k = 0.88 if i in (0, n - 1) else 1.0
        o = [(a, b) for a, b in ((-1.0, -0.35), (-0.985, 0.10), (-0.93, 0.45), (-0.80, 0.75), (-0.55, 0.93), (0, 1.0), (0.55, 0.93), (0.80, 0.75), (0.93, 0.45), (0.985, 0.10), (1.0, -0.35))]
        secs.append([tuple(V(*c[i]) + U * a * w * k + N * b * h * k) for a, b in o] + [tuple(V(*c[i]) + U * a * (w - 0.003) * k + N * (b * h - 0.003) * k) for a, b in o[::-1]])
    p.loft(secs, mat)


def tapon(p, q, n, r=0.0085, mat='plastico_claro'):
    p.torno([(0, 0), (r, 0), (r * 0.96, 0.0016), (r * 0.6, 0.0028), (0, 0.0030)], mat, q, n, segs=22)


def techo_interior(p):
    # tapizado moldeado de una pieza
    xs = np.r_[np.linspace(-1.170, 0.25, 19), 0.30, 0.345, 0.385, 0.405]
    ys = [0, 0.09, 0.18, 0.27, 0.35, 0.41, 0.45, 0.475, 0.50, 0.52, 0.532]
    ys = [-y for y in ys[:0:-1]] + ys
    n, N = len(ys), len(xs)

    ancho = ancho_techo
    a = [(x - 0.040 * (y / 0.532) ** 2 * escalon(0.0, 0.40, x), y * ancho(x), z_techo(x, y) + (0.004 if j in (0, n - 1) else 0)) for x in xs for j, y in enumerate(ys)]
    b = [(x, y, z + 0.006) for x, y, z in a]
    f = []
    for i in range(N - 1):
        for j in range(n - 1):
            q = (i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j)
            f += [q, tuple(k + N * n for k in q[::-1])]
    o = [j for j in range(n)] + [i * n + n - 1 for i in range(1, N)] + [(N - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(N - 2, 0, -1)]
    f += [(o[(k + 1) % len(o)], o[k], o[k] + N * n, o[(k + 1) % len(o)] + N * n) for k in range(len(o))]
    p.agregar(a + b, f, 'techo_tela')

    def bajo(x, y, d=0.0):
        """Marco local colgado del techo: X a la derecha mirando hacia adelante, Y hacia adelante, Z hacia abajo."""
        e = 0.01
        tx = V(2 * e, 0, z_techo(x + e, y) - z_techo(x - e, y)).normalized()
        ty = V(0, 2 * e, z_techo(x, y + e) - z_techo(x, y - e)).normalized()
        nz = ty.cross(tx).normalized()
        return marco_xy(V(x, y, z_techo(x, y)) + nz * d, (0, 1, 0), nz)
    # luz de lectura delantera (9H): marco, dos lentes estriadas, teclas y conmutador
    M = bajo(0.285, 0.0)
    with p.en(M):
        c = redondear([(-0.092, -0.036), (0.092, -0.036), (0.084, 0.038), (-0.084, 0.038)], 0.012, 5)
        tapa(p, Matrix.Translation((0, 0, -0.002)), c, 0.0140, 'plastico_claro', 0.0055, anillos=2, comba=0.001)
        for s in (1, -1):
            q = Matrix.Translation((s * 0.052, -0.004, 0.0115))
            tapa(p, q, rect(0.060, 0.044, 0.007, 4), 0.0032, 'lente', 0.0012, anillos=1, nb=2)
            tapa(p, q @ Matrix.Translation((0, 0, -0.0004)), rect(0.055, 0.039, 0.005, 3), 0.0010, 'reflector', 0.0004, anillos=1, nb=1)
            p.cil(q @ V(-0.014, 0, 0.0016), q @ V(0.014, 0, 0.0016), 0.0014, 'filamento', segs=10)
            for k in range(8):
                p.caja(q @ V((k - 3.5) * 0.0068, 0, 0.0034), (0.0012, 0.038, 0.0008), 'lente', 0.0, seg=1)
            boton(p, Matrix.Translation((s * 0.052, 0.0265, 0.0115)), 0.022, 0.0090, 'plastico_gris', 0.0040, 0.0014, 0.003)
        boton(p, Matrix.Translation((0, 0.0, 0.0118)), 0.016, 0.026, 'plastico_gris', 0.0036, 0.0014, 0.003)
        p.caja((0, 0.006, 0.0156), (0.0040, 0.0040, 0.0006), 'impreso_blanco', 0.0, seg=1)
    # espejo interior con su pie y rótula, perilla antideslumbrante
    pie = V(0.448, 0, 1.3830)
    cen = V(0.418, 0, 1.3170)
    ne = V(-0.955, 0.180, -0.120).normalized()               # apuntado al conductor
    p.torno([(0, 0), (0.026, 0), (0.0265, 0.003), (0.021, 0.0075), (0.0130, 0.0110), (0.0095, 0.018), (0, 0.018)], 'plastico_liso', pie, (-0.35, 0, -0.94), segs=36)
    p.tubo([pie + V(-0.004, 0, -0.010), pie + V(-0.006, 0, -0.030), cen + V(0.024, 0.004, 0.014)], 0.0068, 'plastico_liso', segs=14)
    p.esfera(cen + V(0.024, 0.0045, 0.010), 0.0105, 'plastico_liso', segs=22)
    M = marco_xy(cen, (0, -1, 0), ne)
    c = redondear([(-0.112, -0.021), (-0.098, -0.029), (0.098, -0.029), (0.112, -0.021), (0.116, 0.010), (0.098, 0.030), (-0.098, 0.030), (-0.116, 0.010)], [0.012, 0.03, 0.03, 0.012, 0.02, 0.022, 0.022, 0.02], 5)
    with p.en(M):
        tapa(p, Matrix.Rotation(PI, 4, 'Y'), [(-x, y) for x, y in c[::-1]], 0.0140, 'plastico_liso', 0.0100, comba=0.006, anillos=3, nb=4)
        tapa(p, Matrix.Translation((0, 0, -0.001)), c, 0.0065, 'plastico_liso', 0.0025, anillos=1)
        tapa(p, Matrix.Translation((0, 0, 0.0045)), abrir(c, -0.0045), 0.0016, 'espejo', 0.0006, anillos=1, nb=1)
        p.loft([[(x * k, -0.030 - h, 0.001 + z * k) for x, z in rect(0.024, 0.009, 0.003, 3)] for h, k in ((-0.004, 1.0), (0.002, 1.0), (0.009, 0.92), (0.0115, 0.75))], 'plastico_liso')
    # parasoles acolchados
    for s in (1, -1):
        xa, xb = 0.268, 0.412                               # borde trasero y delantero
        za, zb = z_techo(xa, 0.30) - 0.012, z_techo(xb, 0.30) - 0.016
        ux = V(xb - xa, 0, zb - za).normalized()
        nz = V(0, 1, 0).cross(ux).normalized()               # hacia abajo
        nz = nz if nz.z < 0 else -nz
        M = marco_xy(V((xa + xb) / 2, s * 0.300, (za + zb) / 2), (0, s, 0), nz)
        k = 1 if (M.to_3x3() @ V(0, 1, 0)).x > 0 else -1     # Y local hacia adelante
        c = redondear([(-0.190, -0.070), (0.172, -0.070), (0.190, -0.045), (0.186, 0.066), (0.110, 0.072), (0.085, 0.060), (-0.190, 0.072)], [0.03, 0.03, 0.03, 0.022, 0.015, 0.02, 0.022], 5)
        c = c if k > 0 else [(x, -y) for x, y in c[::-1]]
        with p.en(M):
            for lado in (1, -1):
                L = Matrix.Identity(4) if lado > 0 else Matrix.Rotation(PI, 4, 'Y')
                cc = c if lado > 0 else [(-x, y) for x, y in c[::-1]]
                tapa(p, L, cc, 0.0085, 'techo_tela', 0.0070, comba=0.0025, anillos=4, nb=4)
            p.barrido(circulo(0.0011, 5), [(x, y, 0) for x, y in abrir(c, 0.0004)], 'plastico_claro', cerrado=True)
            # eje, codo y traba central
            y0 = k * 0.0600
            p.cil((-0.080 if False else 0.080, y0 * 1.12, 0.0), (0.205, y0 * 1.12, 0.0), 0.0045, 'plastico_claro', segs=14)
            p.tubo([(0.198, y0 * 1.12, 0.0), (0.208, y0 * 1.12, -0.002), (0.211, y0 * 1.12, -0.012), (0.211, y0 * 1.12, -0.020)], 0.0048, 'plastico_claro', segs=12)
            tapa(p, Matrix.Translation((0.211, y0 * 1.12, -0.022)), rect(0.036, 0.024, 0.010, 4), 0.0080, 'plastico_claro', 0.0030, anillos=1)
            p.cil((-0.200, y0 * 1.06, 0.0), (-0.170, y0 * 1.06, 0.0), 0.0040, 'plastico_claro', segs=14)
            p.caja((-0.196, y0 * 1.06, -0.008), (0.010, 0.013, 0.024), 'plastico_claro', 0.003)
            for t in (1, -1):
                p.tornillo((0.211 + t * 0.011, y0 * 1.12, -0.0140), (0, 0, 1), 5, 0.016, 'phillips', 'zincado', par=4, nombre='Tornillo del parasol')
            # etiqueta del airbag y, del lado del acompañante, espejo de cortesía
            if s < 0:
                q = Matrix.Translation((0.0, k * -0.012, 0.0095))
                tapa(p, q, rect(0.150, 0.072, 0.008, 4), 0.0030, 'plastico_claro', 0.0012, anillos=1)
                tapa(p, q @ Matrix.Translation((0.0, 0, 0.0022)), rect(0.118, 0.056, 0.004, 3), 0.0014, 'espejo', 0.0004, anillos=1, nb=1)
            else:
                p.barrido(rect(0.018, 0.0022, 0.0008, 1), [(x, 0, 0.0088 + 0.0025 * (1 - (x / 0.19) ** 2)) for x in np.linspace(-0.120, 0.120, 9)], 'plastico_claro', arriba=(0, 0, 1))
            q = Matrix.Translation((0.112, k * -0.020, 0.0100 + 0.0008))
            p.prisma(rect(0.050, 0.030, 0.002, 2), 0.0006, 'etiqueta_amarilla', q, bisel=0)
            t = [(-0.019, -0.005 * k), (-0.009, -0.005 * k), (-0.014, 0.005 * k)]
            p.prisma(t if k > 0 else t[::-1], 0.0006, 'sellador', q @ Matrix.Translation((0, 0, 0.0004)), bisel=0)
            for j in range(4):
                p.caja(q @ V(0.0075, k * (0.0090 - 0.0060 * j), 0.0005), (0.028 - 0.006 * (j == 3), 0.0020, 0.0006), 'sellador', 0.0, seg=1)
    # manijas de sujeción: acompañante adelante y las dos plazas de atrás
    for x, s in ((0.020, -1), (-0.640, 1), (-0.640, -1)):
        z = z_techo(x, 0.482)
        y = 0.482 * ancho_techo(x)
        d = V(0, -s * 0.62, -0.78).normalized()
        q = V(x, s * y, z)
        c = suavizar([q + V(-0.092, 0, 0) + d * 0.004, q + V(-0.084, 0, 0) + d * 0.022, q + V(-0.050, 0, 0) + d * 0.034, q + d * 0.037, q + V(0.050, 0, 0) + d * 0.034, q + V(0.084, 0, 0) + d * 0.022, q + V(0.092, 0, 0) + d * 0.004], 0.010)
        p.barrido([(a * 0.0100, b * 0.0062) for a, b in circulo(1, 14)], c, 'plastico_claro', arriba=tuple(d))
        for t in (1, -1):
            M = marco_xy(q + V(t * 0.092, 0, 0), (1, 0, 0), d)
            tapa(p, M @ Matrix.Translation((0, 0, -0.004)), rect(0.034, 0.026, 0.009, 4), 0.0125, 'plastico_claro', 0.0050, anillos=2)
            p.tornillo(M @ V(0, 0, 0.0080), d, 6, 0.020, 'phillips', 'zincado', nombre='Tornillo de la manija de sujeción')
    # guarniciones de los parantes A, B y C
    for s in (1, -1):
        E = Matrix.Identity(4) if s > 0 else ESPEJO_Y
        with p.en(E):
            _parante(p, [(0.768, 0.697, 1.026), (0.690, 0.657, 1.105), (0.560, 0.606, 1.212), (0.450, 0.558, 1.290), (0.335, 0.506, 1.356)], [0.070, 0.058, 0.054, 0.054, 0.060],
                     [(-0.35, -0.90, 0.10), (-0.45, -0.85, -0.10), (-0.50, -0.80, -0.20), (-0.50, -0.75, -0.35), (-0.45, -0.65, -0.55)], 0.016)
            tapon(p, V(0.425, 0.5335, 1.299), (-0.50, -0.75, -0.35), 0.0095)
            _parante(p, [(-0.210, 0.7000, 0.925), (-0.213, 0.6470, 1.050), (-0.214, 0.5880, 1.170), (-0.214, 0.5325, 1.280), (-0.214, 0.4880, 1.368)], [0.160, 0.142, 0.132, 0.128, 0.136],
                     [(0, -1, -0.25), (0, -0.90, -0.44), (0, -0.895, -0.445), (0, -0.895, -0.445), (0, -0.85, -0.50)], 0.022, n=14)
            # parte baja del parante B, con lugar para el retractor
            _parante(p, [(-0.213, 0.7450, 0.318), (-0.212, 0.7480, 0.440), (-0.212, 0.7480, 0.560), (-0.211, 0.7380, 0.740), (-0.210, 0.7020, 0.935)], [0.214, 0.206, 0.198, 0.186, 0.160],
                     [(0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, -0.1), (0, -1, -0.2)], [0.074, 0.074, 0.056, 0.028, 0.0225], mat='plastico_gris', n=14)
            _parante(p, [(-1.135, 0.7440, 0.690), (-1.143, 0.7400, 0.820), (-1.150, 0.7060, 0.945), (-1.160, 0.6370, 1.075), (-1.165, 0.5690, 1.200), (-1.160, 0.5140, 1.305), (-1.145, 0.4720, 1.378)], [0.118, 0.132, 0.140, 0.136, 0.130, 0.134, 0.150],
                     [(0.1, -1, 0), (0.1, -1, -0.1), (0.1, -1, -0.25), (0.1, -0.90, -0.42), (0.1, -0.88, -0.45), (0.1, -0.88, -0.45), (0.1, -0.80, -0.60)], 0.020, n=20)
            # costado del reposapiés, al pie del parante A
            _parante(p, [(0.832, 0.7560, 0.325), (0.832, 0.7560, 0.520), (0.832, 0.7500, 0.720)], [0.104, 0.104, 0.096], [(0, -1, 0)] * 3, 0.014, mat='plastico_negro', n=6)
            # umbral de la puerta sobre el zócalo
            for xa, xb in ((-0.085, 0.760), (-0.545, -0.335)):
                p.barrido([(-0.034, 0.0), (0.036, 0.0), (0.036, 0.0022), (0.030, 0.0040), (-0.026, 0.0040), (-0.034, 0.0020)], [(x, 0.7300, 0.3130) for x in np.linspace(xa, xb, 5)], 'plastico_negro', arriba=(0, 0, 1))
            tapon(p, V(-1.150, 0.5820, 1.143), (0.1, -0.88, -0.45), 0.0095)
            tapon(p, V(-1.150, 0.5025, 1.296), (0.1, -0.88, -0.45), 0.0095)


# ------------------------------------------------------------------ construir
PIDS = ('tablero consola asiento_der asiento_izq asiento_trasero tapizado_izq tapizado_der techo_interior pedalera volante columna_eps '
        'cuadro_instrumentos freno_mano palanca airbag_acompanante pretensores').split()


def construir():
    solo = [q for q in os.environ.get('SOLO', '').split(',') if q]
    for pid in PIDS:
        if (not solo or pid in solo) and pid in globals():
            p = Pieza(pid)
            globals()[pid](p)
            p.terminar()
