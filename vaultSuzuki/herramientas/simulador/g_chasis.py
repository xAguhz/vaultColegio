"""Chasis: freno trasero, mando del freno, ABS, eje trasero, dirección, escape, combustible, climatización,
batería, bocina y caja de fusibles.

Fuentes: manual de taller 2C (suspensión trasera), 4A, 4C, 4D y 4E (frenos), 6C (dirección con motor de
asistencia en la torre del piñón), 1G (combustible), 1B (canister), 1K (escape), 7A y 7B (climatización),
1J (batería), 9A (caja de fusibles n.° 1) y 9C (bocina). Las formas y la disposición siguen los dibujos;
el auto es la versión argentina, con el volante a la izquierda (los dibujos del manual son con volante a la
derecha: servofreno, piñón y climatizador van del otro lado); las medidas que el manual no da (casi todas las de forma) son aproximadas. Los pares son los del manual."""
import math
import os
from mathutils import Matrix, Vector
from comun import (Pieza, V, XF, XR, YF, YR, ZA, marco, marco_xy, circulo, redondear, rect, suavizar, espejar)

PI = math.pi
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)

# ------------------------------------------------------------------ puntos de unión entre piezas
Y_AP = YR + 0.040                                         # cara de apoyo de la rueda en el tambor
P_CIL = V(XR, 0.672, ZA + 0.082)                          # entrada de líquido del cilindro de rueda
P_TUB = V(-1.045, 0.541, 0.345)                           # clip del caño en el brazo: lo comparten tambor y cañerías
P_FLEX = V(XF - 0.071, 0.506, 0.666)                      # flexible delantero (g_rodado.mordaza)
P_DIR = V(XF - 0.115, 0.548, 0.335)                       # ojo del brazo de dirección (g_rodado.pivote)
C_RES = V(XR + 0.085, 0.495, 0.0)                         # eje vertical del resorte trasero
Z_RES = (0.334, 0.591)                                    # apoyos inferior y superior del resorte
A_INF = V(XR - 0.095, 0.553, 0.258)                       # ojo inferior del amortiguador
A_SUP = V(XR - 0.135, 0.556, 0.735)                       # espiga superior
X_VIGA, Z_VIGA = XR + 0.205, 0.288                        # centro de la viga de torsión
B_EJE = V(-0.595, 0.600, 0.312)                           # buje del brazo de arrastre
P_BOMBA = [V(1.150, 0.3730, 0.8272), V(1.205, 0.3730, 0.8300)]          # salidas de la bomba de freno
CLIP_ABS = [V(1.512, -0.358, 0.826 + 0.0080 * i) for i in range(6)]       # peine de los seis caños del ABS
P_FLEXT = [V(-0.990, 0.250, 0.3455), V(-0.990, 0.205, 0.3455)]            # unión flexible-caño sobre el eje (izq., der.)
P_VACIO = V(1.135, 0.270, 0.800)                          # unión con la manguera de vacío del múltiple (g_motor)
P_VALVULA = V(0.980, -0.205, 0.680)                        # válvula de expansión en el torpedo
P_CAPS = V(0.974, 0.1205, 0.455)                           # unión de la manguera del canister con el caño del piso


# ------------------------------------------------------------------ ayudas
def pol(r, a):
    a = math.radians(a)
    return r * math.cos(a), r * math.sin(a)


def girar(a, eje='Z'):
    return Matrix.Rotation(math.radians(a), 4, eje)


def ruta(pts, R=0.02, n=4):
    """Recorrido de caño doblado: tramos rectos unidos por arcos de radio R (pocos anillos en los rectos)."""
    P = [V(p) for p in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        u, v = (P[i - 1] - P[i]), (P[i + 1] - P[i])
        lu, lv = u.length, v.length
        u, v = u / lu, v / lv
        ang = u.angle(v)
        if ang > PI - 0.03:
            out.append(P[i])
            continue
        r = R[i] if isinstance(R, (list, tuple)) else R
        d = min(r / math.tan(ang / 2), lu * 0.47, lv * 0.47)
        r = d * math.tan(ang / 2)
        c = P[i] + (u + v).normalized() * (r / math.sin(ang / 2))
        a0, a1 = P[i] + u * d - c, P[i] + v * d - c
        m = max(2, int(math.ceil(n * (PI - ang) / (PI / 2))))
        for k in range(m + 1):
            t = k / m
            q = a0.normalized().slerp(a1.normalized(), t)
            out.append(c + q * r)
    out.append(P[-1])
    return out


def caneria(p, pts, r, mat, R=0.02, segs=10, n=3):
    """Caño doblado de radio exterior r."""
    p.barrido(circulo(r, segs), ruta(pts, R, n), mat)


def tuerca_caneria(p, q, d, r=0.0024, mat='zincado_amarillo', k=1.0):
    """Tuerca abocinada: hexágono y cuello roscado. q = asiento, d = hacia donde sale el caño."""
    q, d = V(q), V(d).normalized()
    p.cil(q, q + d * 0.004 * k, 0.0046 * k, mat, segs=12)
    p.cil(q + d * 0.004 * k, q + d * 0.0125 * k, 0.0060 * k, mat, bisel=0.0008, segs=6)
    p.cil(q + d * 0.0125 * k, q + d * 0.0150 * k, max(r + 0.0010, 0.0036 * k), mat, segs=10)


def clip_canos(p, c, d, arriba, n=2, paso=0.0125, mat='plastico_negro', r=0.0024):
    """Grampa plástica que toma n caños paralelos (dirección d) y se clava en la chapa."""
    F = marco_xy(c, V(arriba).cross(V(d)), V(d))
    with p.en(F):
        w = paso * n + 0.004
        p.caja((0, 0.0022, 0), (w, 0.0135, 0.011), mat, 0.0018, seg=1)
        for i in range(n):
            x = (i - (n - 1) / 2) * paso
            p.torno([(r + 0.0002, -0.0075), (r + 0.0026, -0.0075), (r + 0.0026, 0.0075), (r + 0.0002, 0.0075)], mat, (x, 0, 0), segs=12, cerrado=True)
        p.cil((0, 0.008, 0), (0, 0.0145, 0), 0.0042, mat, 0.0030, bisel=0, segs=10)


def cinta(p, c, d, r, ancho=0.009, mat='zincado', giro=0, tornillo=True):
    """Abrazadera de cinta con tornillo sin fin (o cinta lisa engarzada si tornillo=False)."""
    with p.en(marco(c, d, giro)):
        p.torno([(r - 0.0002, -ancho / 2), (r + 0.0010, -ancho / 2), (r + 0.0010, ancho / 2), (r - 0.0002, ancho / 2)], mat, cerrado=True, segs=28)
        if tornillo:
            p.caja((r + 0.0040, 0, 0), (0.0065, 0.013, ancho * 1.25), mat, 0.0015, seg=1)
            p.cil((r + 0.0045, -0.0125, 0), (r + 0.0045, 0.011, 0), 0.0031, mat, segs=10)
            p.cil((r + 0.0045, -0.0155, 0), (r + 0.0045, -0.0115, 0), 0.0042, mat, segs=6)
        else:
            p.caja((r + 0.0022, 0, 0), (0.0042, 0.0075, ancho * 0.9), mat, 0.0008, seg=1)


def pinza(p, c, d, r, mat='zincado', giro=0):
    """Abrazadera elástica de alambre plano con sus dos orejas."""
    with p.en(marco(c, d, giro)):
        p.torno([(r - 0.0002, -0.004), (r + 0.0010, -0.004), (r + 0.0010, 0.004), (r - 0.0002, 0.004)], mat, cerrado=True, segs=24)
        for s in (1, -1):
            p.caja((r + 0.0035, s * 0.0040, s * 0.0015), (0.0075, 0.0010, 0.0050), mat, 0.0003, girar(s * -16).to_3x3(), seg=1)


def corrugado(p, pts, r, mat='corrugado', paso=0.0032, segs=12):
    """Tubo corrugado: anillos alternados grandes y chicos."""
    c = suavizar(pts, paso / 2)
    n = len(c) - 1
    p.barrido(circulo(1.0, segs), c, mat, escala=lambda t: r * (1.0 if int(round(t * n)) % 4 < 2 else 0.86))


def soldadura(p, pts, r=0.0022, mat='acero_negro', paso=0.0065):
    """Cordón de soldadura: tubito con las ondas del depósito."""
    c = suavizar(pts, paso)
    n = len(c)
    p.barrido(circulo(1.0, 6), c, mat, escala=lambda t: r * (1 + 0.16 * math.sin(t * (n - 1) * 2.1)))


def conector(p, M, w=0.022, h=0.014, l=0.026, mat='plastico_negro', cables=2, cola=0.016, col=('cable_negro',)):
    """Ficha eléctrica: Z local = hacia donde salen los cables, con traba, nervios y cables con sellos."""
    with p.en(M):
        p.caja((0, 0, l * 0.31), (w, h, l * 0.62), mat, 0.0018)
        p.caja((0, 0, l * 0.72), (w * 0.90, h * 0.84, l * 0.44), mat, 0.0015)
        p.caja((0, h * 0.58, l * 0.38), (w * 0.42, h * 0.22, l * 0.62), mat, 0.0010, seg=1)
        p.caja((0, h * 0.66, l * 0.12), (w * 0.50, h * 0.20, l * 0.10), mat, 0.0008, seg=1)
        for s in (1, -1):
            p.caja((s * w * 0.36, h * 0.52, l * 0.34), (w * 0.05, h * 0.12, l * 0.50), mat, 0.0004, seg=1)
        for i in range(cables):
            x = (i - (cables - 1) / 2) * min(0.0046, w * 0.8 / cables)
            p.cil((x, 0, l * 0.92), (x, 0, l + 0.0015), 0.0021, 'plastico_verde', bisel=0, segs=8)
            p.cil((x, 0, l), (x, 0, l + cola), 0.0013, col[i % len(col)], bisel=0, segs=6)


def etiqueta(p, M, w, h, textos, mat='etiqueta_blanca', tinta='plastico_liso'):
    """Etiqueta adhesiva con renglones impresos: textos = [(texto, alto, x, y)]."""
    with p.en(M):
        p.prisma(rect(w, h, min(w, h) * 0.08), 0.0003, mat, bisel=0)
        for t, a, x, y in textos:
            p.texto(t, a, tinta, Matrix.Translation((x, y, 0.00022)), 0.00012)


def costillas(p, M, L, h, e, mat, r=0.0006):
    """Nervio recto: largo L en X local, alto h en Z, espesor e en Y."""
    with p.en(M):
        p.caja((0, 0, h / 2), (L, e, h), mat, r, seg=1)


def aflojar(poli, d):
    """Corre un polígono hacia adentro (d > 0) o hacia afuera (d < 0)."""
    from g_rodado import _encoger
    return _encoger(poli, d)


# ------------------------------------------------------------------ freno trasero a tambor (4C)
def tambor(p):
    F = marco_xy((XR, 0, ZA), (-1, 0, 0), (0, 1, 0))      # local: x hacia atrás, y arriba, z hacia afuera
    h = Y_AP
    with p.en(F):
        # tambor de hierro con la maza integrada, bandas de refrigeración y laberinto
        ext = [(0.0290, h), (0.0675, h), (0.0700, h - 0.0020), (0.0735, h - 0.0065), (0.0860, h - 0.0110), (0.0960, h - 0.0150), (0.1045, h - 0.0200), (0.1085, h - 0.0255)]
        z = h - 0.0290
        for k in range(4):                                # aletas perimetrales
            ext += [(0.1085, z), (0.1130, z - 0.0012), (0.1130, z - 0.0040), (0.1085, z - 0.0055)]
            z -= 0.0098
        ext += [(0.1090, 0.7075), (0.1140, 0.7045), (0.1222, 0.7035), (0.1228, 0.7025), (0.1228, 0.6905), (0.1220, 0.6895), (0.1200, 0.6895), (0.1194, 0.6905), (0.1194, 0.6975),
                (0.1075, 0.6985), (0.1015, 0.6995), (0.1000, 0.7010)]
        inte = [(0.1000, 0.7470), (0.0985, 0.7500), (0.0900, 0.7540), (0.0760, 0.7590), (0.0560, 0.7600), (0.0460, 0.7560), (0.0415, 0.7480), (0.0405, 0.7130), (0.0395, 0.7120), (0.0395, 0.7010),
                (0.0385, 0.7000), (0.0325, 0.7000), (0.0315, 0.7010), (0.0315, 0.7580), (0.0280, 0.7585), (0.0280, h - 0.0010)]
        a = Pieza().torno((ext + inte)[::-1], 'hierro_fundido', segs=60, cerrado=True)
        c = Pieza()
        for k in range(2):                                # roscas M8 para extraer el tambor
            c.cil((*pol(0.0560, 90 + 180 * k), h - 0.03), (*pol(0.0560, 90 + 180 * k), h + 0.02), 0.0036, 'acero', bisel=0, segs=16)
        c.cil((*pol(0.0800, 20), h - 0.04), (*pol(0.0800, 20), h + 0.02), 0.0060, 'acero', bisel=0, segs=20)      # inspección
        with p.parte('tambor'):
            p.booleana(a, c)
        # pista de fricción mecanizada
        with p.parte('tambor'):
            p.torno([(0.0999, 0.7030), (0.1004, 0.7030), (0.1004, 0.7450), (0.0999, 0.7450)], 'disco_freno', segs=60, cerrado=True)
            for k in range(4):                                # espárragos
                x, y = pol(0.050, 45 + 90 * k)
                pr = [(0, h - 0.004), (0.0060, h - 0.004), (0.0060, h + 0.0080)]
                for i in range(9):
                    pr += [(0.0061, h + 0.0095 + i * 0.0016), (0.0050, h + 0.0103 + i * 0.0016)]
                pr += [(0.0048, h + 0.0285), (0, h + 0.0290)]
                p.torno(pr, 'zincado', (x, y, 0), segs=12)
                p.cil((x, y, 0.7555), (x, y, 0.7605), 0.0085, 'acero_negro', segs=20)
        # tapa del huso, rodamiento, anillo elástico y huso
        with p.parte('tambor'):
            p.torno([(0, 0.7905), (0.0200, 0.7905), (0.0240, 0.7885), (0.0252, 0.7850), (0.0254, h + 0.0010), (0.0278, h + 0.0008), (0.0278, h - 0.0060), (0.0268, h - 0.0060), (0.0266, h - 0.0010),
                     (0.0240, 0.7840), (0.0195, 0.7893), (0, 0.7893)][::-1], 'zincado', segs=48)
        p.cano((0, 0, 0.7200), (0, 0, 0.7575), 0.0314, 0.0272, 'acero_pulido')
        p.cano((0, 0, 0.7200), (0, 0, 0.7575), 0.0208, 0.0151, 'acero_pulido')
        for z in (0.7300, 0.7475):
            for k in range(12):
                p.esfera((*pol(0.0240, 30 * k), z), 0.0046, 'acero_pulido', 8)
        for z in (0.7208, 0.7567):
            p.cano((0, 0, z - 0.0007), (0, 0, z + 0.0007), 0.0272, 0.0208, 'goma', bisel=0, segs=32)
        p.torno([(0.0280, 0.7176), (0.0318, 0.7176), (0.0318, 0.7194), (0.0280, 0.7194)], 'acero_negro', a0=20, a1=340, segs=40, cerrado=True)
        eje = [(0, 0.6680), (0.0300, 0.6680), (0.0255, 0.6720), (0.0225, 0.6780), (0.0215, 0.7150), (0.0205, 0.7190), (0.0150, 0.7196), (0.0150, 0.7590), (0.0095, 0.7600)]
        for i in range(7):
            eje += [(0.0095, 0.7615 + i * 0.0018), (0.0086, 0.7624 + i * 0.0018)]
        eje += [(0.0080, 0.7860), (0, 0.7865)]
        p.torno(eje, 'acero', segs=26)
        p.torno([(0.0098, 0.7585), (0.0190, 0.7585), (0.0190, 0.7612), (0.0098, 0.7612)], 'zincado', segs=32, cerrado=True)
        p.tornillo((0, 0, 0.7612), (0, 0, 1), 18, 0.02, 'tuerca_brida', par=175, nombre='Tuerca de la mangueta (se reemplaza)')
        # brida del huso: cuatro lóbulos y el pasaje del sensor del ABS
        con = []
        for k in range(48):
            t = 360 * k / 48
            r = 0.0490 + 0.0085 * math.cos(math.radians(4 * (t - 45)))
            if abs(t - 180) < 16:                         # escotadura para el sensor del ABS
                r = 0.0335
            con.append(pol(r, t))
        hu = [circulo(0.0052, 14, pol(0.046, 45 + 90 * k)) for k in range(4)]
        p.prisma(con, 0.0100, 'acero', marco((0, 0, 0.6632)), bisel=0.0014, huecos=hu)
        # plato portafreno embutido
        a = Pieza().torno([(0.0220, 0.6552), (0.0600, 0.6552), (0.0640, 0.6570), (0.0700, 0.6775), (0.0740, 0.6795), (0.1080, 0.6795), (0.1140, 0.6810), (0.1172, 0.6845), (0.1172, 0.6945),
                           (0.1158, 0.6945), (0.1158, 0.6855), (0.1130, 0.6826), (0.1075, 0.6811), (0.0735, 0.6811), (0.0686, 0.6785), (0.0628, 0.6582), (0.0595, 0.6568), (0.0220, 0.6568)][::-1],
                          'acero_negro', segs=60, cerrado=True)
        c = Pieza()
        c.cil((-0.0440, 0, 0.60), (-0.0440, 0, 0.70), 0.0090, 'acero_negro', bisel=0, segs=20)
        for k in range(4):
            c.cil((*pol(0.046, 45 + 90 * k), 0.60), (*pol(0.046, 45 + 90 * k), 0.70), 0.0055, 'acero_negro', bisel=0, segs=14)
        c.cil((0.030, 0.0905, 0.60), (0.030, 0.0905, 0.70), 0.0050, 'acero_negro', bisel=0, segs=14)
        c.prisma(rect(0.022, 0.009, 0.004), 0.1, 'acero_negro', marco((0.086, -0.040, 0.68), giro=-60), bisel=0)
        p.booleana(a, c)
        p.prisma(rect(0.026, 0.013, 0.005), 0.0040, 'goma', marco((0.086, -0.040, 0.6783), giro=-60), bisel=0.001)       # tapón de inspección
        for x, y, g in ((-0.092, 0.030, 0), (-0.092, -0.030, 0), (0.092, 0.036, 0), (0.092, -0.022, 0), (-0.055, 0.078, 50), (0.057, -0.076, 50)):
            p.torno([(0, 0.6832), (0.0045, 0.6830), (0.0068, 0.6812), (0, 0.6812)][::-1], 'acero_negro', (x, y, 0), segs=16)       # resaltes de apoyo de las zapatas
        # zapatas
        for s in (1, -1):
            with p.parte('zapata_2' if s > 0 else 'zapata_1'):                      # 1 = delantera, 2 = trasera
                _zapata(p, s)
        # cilindro de rueda
        b = Pieza()
        b.cil((-0.0265, 0.082, 0.7180), (0.0265, 0.082, 0.7180), 0.0148, 'hierro_fundido', bisel=0.002)
        b.caja((0, 0.0835, 0.6965), (0.040, 0.020, 0.030), 'hierro_fundido', 0.003)
        b.caja((0.004, 0.0850, 0.6855), (0.052, 0.022, 0.0075), 'hierro_fundido', 0.003)
        c = Pieza().cil((-0.05, 0.082, 0.7180), (0.05, 0.082, 0.7180), 0.0100, 'acero', bisel=0, segs=28)
        p.fundir(b, 'hierro_fundido', voxel=0.0011, suave=3, caras=1700, cortes=c)
        for s in (1, -1):
            p.cil((s * 0.0100, 0.082, 0.7180), (s * 0.0305, 0.082, 0.7180), 0.0096, 'aluminio', segs=24)
            p.torno([(0.0060, 0.0), (0.0155, 0.0), (0.0162, 0.0030), (0.0150, 0.0062), (0.0120, 0.0080), (0.0115, 0.0105), (0.0060, 0.0110)], 'goma', (s * 0.0225, 0.082, 0.7180), (s, 0, 0), segs=28, cerrado=True)
        p.resorte((-0.0100, 0.082, 0.7180), (0.0100, 0.082, 0.7180), 0.0060, 0.0006, 4, 'acero_pulido', segs=5, n=48)
        for x in (-0.0130, 0.0215):
            p.tornillo((x, 0.0885, 0.6795), (0, 0, -1), 6, 0.012, 'brida', par=12, nombre='Perno del cilindro de rueda')
        # purgador con capuchón, hacia adentro del auto
        q = V(0.0300, 0.0905, 0.6800)
        p.cil(q + V(0, 0, 0.004), q - V(0, 0, 0.006), 0.0045, 'zincado', segs=6)
        p.cil(q - V(0, 0, 0.006), q - V(0, 0, 0.014), 0.0027, 'zincado', segs=10)
        p.torno([(0, 0), (0.0048, 0), (0.0048, 0.009), (0.0036, 0.012), (0, 0.0125)], 'goma', q - V(0, 0, 0.008), (0, 0, -1), segs=14)
        # espaciador regulable: horquillas, vástago roscado y rueda dentada
        zz = 0.7185
        for s in (1, -1):
            for t in (1, -1):
                p.prisma(redondear([(0.0290, -0.005), (0.0700, -0.0065), (0.0700, 0.0065), (0.0290, 0.005)], 0.0025, 2), 0.0016, 'zincado',
                         Matrix.Translation((0, 0.0560, zz + t * 0.0030)) @ Matrix.Diagonal((s, 1, 1, 1)), bisel=0.0003, seg=1)
        p.cil((-0.0300, 0.0560, zz), (0.0300, 0.0560, zz), 0.0042, 'zincado', segs=14)
        p.cil((0.0020, 0.0560, zz), (0.0330, 0.0560, zz), 0.0056, 'zincado', segs=14)
        rueda = []
        for i in range(40):
            rueda.append(pol(0.0108 if i % 4 in (0, 1) else 0.0092, 9 * i))
        p.prisma(rueda, 0.0050, 'zincado', marco((-0.0035, 0.0560, zz), (1, 0, 0)), bisel=0.0004, seg=1)
        # resortes de retorno (superior e inferior), del espaciador y antivibración
        _resorte_gancho(p, V(-0.0610, 0.0690, 0.7225), V(0.0610, 0.0690, 0.7225), 0.0052, 0.0009, 0.036)
        _resorte_gancho(p, V(-0.0430, -0.0690, 0.7225), V(0.0430, -0.0690, 0.7225), 0.0052, 0.0009, 0.030)
        _resorte_gancho(p, V(0.0120, 0.0480, 0.7150), V(0.0600, 0.0440, 0.7150), 0.0040, 0.0008, 0.018)
        _resorte_gancho(p, V(-0.0720, 0.0560, 0.7160), V(-0.0330, 0.0590, 0.7160), 0.0040, 0.0008, 0.014)
        # anclaje inferior remachado
        b = Pieza().caja((0, -0.0835, 0.6990), (0.0370, 0.0190, 0.0350), 'acero_negro', 0.002)
        for s in (1, -1):
            b.caja((s * 0.0190, -0.0820, 0.6870), (0.0190, 0.0230, 0.0110), 'acero_negro', 0.002)
        p.sumar(b)
        p.prisma(redondear([(-0.027, -0.012), (0.027, -0.012), (0.024, 0.010), (-0.024, 0.010)], 0.003), 0.0020, 'acero_negro', marco((0, -0.0830, 0.7270)), bisel=0.0004)
        for s in (1, -1):
            p.torno([(0, 0.7312), (0.0045, 0.7306), (0.0070, 0.7282), (0, 0.7282)][::-1], 'acero', (s * 0.0095, -0.0830, 0), segs=18)
            p.torno([(0, -0.6758), (0.0045, -0.6764), (0.0070, -0.6793), (0, -0.6793)][::-1], 'acero', (s * 0.0095, -0.0830, 0), (0, 0, -1), segs=16)
        # palanca del freno de estacionamiento, sobre la zapata trasera
        with p.parte('zapata_2'):
            pal = redondear([(0.0580, 0.0740), (0.0740, 0.0700), (0.0730, 0.0450), (0.0640, 0.0000), (0.0600, -0.0350), (0.0560, -0.0560), (0.0600, -0.0650), (0.0500, -0.0690), (0.0430, -0.0600), (0.0450, -0.0350),
                             (0.0510, 0.0050), (0.0560, 0.0430)], 0.005, 3)
            p.prisma(pal, 0.0026, 'acero_negro', marco((0, 0, 0.7142)), bisel=0.0004, seg=1)
            p.torno([(0, 0.7256), (0.0040, 0.7252), (0.0058, 0.7236), (0.0058, 0.7120), (0, 0.7115)][::-1], 'acero', (0.0655, 0.0645, 0), segs=16)
        # cable del freno de estacionamiento dentro del freno: alma con resorte y terminal
        q0, q1 = V(-0.0585, -0.0620, 0.6900), V(0.0530, -0.0625, 0.7110)
        p.cil(q0, q1, 0.0013, 'acero', segs=6)
        p.resorte(q0 + (q1 - q0) * 0.10, q0 + (q1 - q0) * 0.90, 0.0042, 0.0008, 14, 'zincado', segs=5, n=120)
        p.cil(q1 - (q1 - q0).normalized() * 0.001, q1 + (q1 - q0).normalized() * 0.009, 0.0036, 'zincado', segs=12)
    # funda del cable: sale hacia adelante, pasa sobre el brazo y va por el piso hasta el igualador
    q0 = F @ V(-0.0585, -0.0620, 0.6900)
    e = V(0.80, -0.58, 0.05).normalized()
    p.cano(q0 - e * 0.014, q0 + e * 0.004, 0.0105, 0.0020, 'goma')
    p.prisma(redondear([(-0.017, -0.010), (0.017, -0.010), (0.017, 0.010), (-0.017, 0.010)], 0.006), 0.0022, 'zincado', marco(q0 + V(0.002, -0.0110, 0), (0, 1, 0)), bisel=0.0004)
    p.cil(q0, q0 + e * 0.030, 0.0070, 'zincado', 0.0060, segs=16)
    P = [q0 + e * 0.028, V(-1.078, 0.632, 0.246), V(-1.020, 0.637, 0.282), V(-0.950, 0.622, 0.345), V(-0.860, 0.560, 0.352), V(-0.760, 0.505, 0.290), V(-0.620, 0.490, 0.262), V(-0.520, 0.400, 0.262),
         V(-0.430, 0.200, 0.268), V(-0.360, 0.100, 0.288), V(-0.312, 0.080, 0.302)]
    c = suavizar(P, 0.018)
    p.barrido(circulo(0.0050, 10), c, 'cable_negro')
    f = V(*c[-1])
    e = (f - V(*c[-2])).normalized()
    p.cil(f - e * 0.026, f + e * 0.004, 0.0072, 'zincado', segs=14)
    p.cil(f + e * 0.004, f + e * 0.010, 0.0058, 'goma', 0.0030, segs=12)
    p.cil(f, f + e * 0.022, 0.0013, 'acero', segs=6)
    p.esfera(f + e * 0.022, 0.0032, 'zincado', 10)
    # abrazaderas del cable y pasachapas
    for k, up in ((0.28, V(0, 0, 1)), (0.50, V(0, 0, 1)), (0.76, V(0, 0, 1))):
        i = int(k * (len(c) - 1))
        q, d = V(*c[i]), (V(*c[i + 1]) - V(*c[i - 1])).normalized()
        with p.en(marco_xy(q, up.cross(d), d)):
            p.torno([(0.0050, -0.006), (0.0068, -0.006), (0.0068, 0.006), (0.0050, 0.006)], 'zincado', segs=16, cerrado=True)
            p.prisma(redondear([(0.004, -0.007), (0.026, -0.007), (0.026, 0.007), (0.004, 0.007)], 0.003), 0.0016, 'zincado', marco_xy((0, -0.0060, 0), (1, 0, 0), (0, 1, 0)), bisel=0.0003, seg=1)
            p.tornillo((0.0185, -0.0052, 0), (0, 1, 0), 6, 0.012, 'brida', par=11, nombre='Perno de la abrazadera del cable de estacionamiento')
    i = int(0.90 * (len(c) - 1))
    q, d = V(*c[i]), (V(*c[i + 1]) - V(*c[i - 1])).normalized()
    p.torno([(0.0050, -0.016), (0.0075, -0.016), (0.0110, -0.004), (0.0180, -0.003), (0.0180, 0.001), (0.0140, 0.002), (0.0140, 0.005), (0.0170, 0.006), (0.0080, 0.014), (0.0050, 0.014)], 'goma', q, d, segs=20, cerrado=True)
    # caño de freno desde el cilindro hasta el clip del brazo
    tuerca_caneria(p, P_CIL + V(0, -0.002, 0), -Y)
    caneria(p, [P_CIL, V(P_CIL.x, 0.582, P_CIL.z), V(-1.150, 0.578, 0.318), V(-1.080, 0.5410, 0.3180), P_TUB], 0.0024, 'zincado', 0.014)


def _zapata(p, s):
    """Zapata: alma, llanta y forro, con su sujetador. s = 1 trasera, -1 delantera (coordenadas del freno)."""
    S = Matrix.Diagonal((s, 1, 1, 1))
    with p.en(S):
        arc = [pol(0.0912, t) for t in range(-62, 63, 4)]
        con = arc + [(0.0350, 0.0900), (0.0320, 0.0890), (0.0315, 0.0750), (0.0400, 0.0720), (0.0560, 0.0620), (0.0690, 0.0380), (0.0730, 0.0080), (0.0710, -0.0250), (0.0560, -0.0540), (0.0400, -0.0660),
                     (0.0215, -0.0730), (0.0205, -0.0900), (0.0300, -0.0880)]
        hu = [circulo(0.0032, 10, (0.0610, 0.0690)), circulo(0.0030, 10, (0.0430, -0.0690 - 0.0)), circulo(0.0050, 14, (0.0800, 0.0)), circulo(0.0036, 10, (0.0800, -0.0290))]
        p.prisma(con, 0.0032, 'acero_negro', marco((0, 0, 0.7185)), bisel=0.0004, seg=1, huecos=hu)
        p.torno([(0.0906, 0.7010), (0.0934, 0.7010), (0.0934, 0.7360), (0.0906, 0.7360)], 'acero_negro', a0=-62, a1=62, segs=72, cerrado=True)
        for a0, a1 in ((-54, 54),):
            p.torno([(0.0932, 0.7020), (0.0986, 0.7020), (0.0986, 0.7350), (0.0932, 0.7350)], 'pastilla', a0=a0, a1=a1, segs=72, cerrado=True)
        # tapas de los sectores (llanta y forro)
        for a, r0, r1, z0, z1, m in ((62, 0.0906, 0.0934, 0.7010, 0.7360, 'acero_negro'), (54, 0.0932, 0.0986, 0.7020, 0.7350, 'pastilla')):
            for g in (a, -a):
                c0, s0 = math.cos(math.radians(g)), math.sin(math.radians(g))
                q = [(r0 * c0, r0 * s0, z0), (r1 * c0, r1 * s0, z0), (r1 * c0, r1 * s0, z1), (r0 * c0, r0 * s0, z1)]
                p.agregar(q, [(0, 1, 2, 3) if g > 0 else (3, 2, 1, 0)], m)
        # pasador y muelle de sujeción en U
        p.cil((0.0800, 0, 0.6775), (0.0800, 0, 0.7350), 0.0018, 'zincado', segs=8)
        p.torno([(0, 0.6762), (0.0045, 0.6765), (0.0050, 0.6793), (0, 0.6793)][::-1], 'zincado', (0.0800, 0, 0), segs=12)
        per = [(0.0085, 0.7202), (0.0085, 0.7212), (-0.0078, 0.7212), (-0.0095, 0.7228), (-0.0080, 0.7248), (0.0070, 0.7318), (0.0085, 0.7334), (0.0070, 0.7350), (-0.0085, 0.7350), (-0.0085, 0.7342),
               (0.0062, 0.7341), (0.0072, 0.7333), (0.0062, 0.7324), (-0.0088, 0.7256), (-0.0106, 0.7228), (-0.0086, 0.7202)]
        p.prisma(per, 0.0140, 'zincado', Matrix(((0, 0, 1, 0.0800), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), bisel=0.0002, seg=1)
        p.caja((0.0800, 0, 0.7356), (0.0065, 0.0022, 0.0014), 'zincado', 0.0004, seg=1)


def _resorte_gancho(p, a, b, R, r, largo, mat='zincado'):
    """Resorte de tracción con ganchos: espiras cerradas de 'largo' en el centro y alambre hasta a y b."""
    d = (b - a).normalized()
    m = (a + b) / 2
    c0, c1 = m - d * largo / 2, m + d * largo / 2
    v = max(4, int(largo / (r * 2.6)))
    p.resorte(c0, c1, R, r, v, mat, segs=5, n=v * 9, planas=0.01)
    k = V(0, 0, 1)
    for q, c in ((a, c0), (b, c1)):
        s = (c - q).normalized()
        p.tubo([c + k * R, c + k * R * 0.6 - s * 0.003, q + s * 0.006 + k * 0.001, q + s * 0.001, q - k * 0.003, q + s * 0.003 - k * 0.0055], r, mat, segs=5, paso=0.0035)


# ------------------------------------------------------------------ servofreno, bomba y depósito (4A)
def servofreno(p):
    F = marco((0.985, 0.400, 0.820), (1, 0, 0.05))        # local: x hacia la izquierda del auto, y arriba, z adelante
    with p.en(F):
        # carcasa trasera y delantera engarzadas
        p.torno([(0, -0.0060), (0.0260, -0.0060), (0.0290, -0.0040), (0.0300, 0.0000), (0.0520, 0.0010), (0.0560, 0.0050), (0.0900, 0.0070), (0.1040, 0.0120), (0.1110, 0.0220), (0.1130, 0.0360),
                 (0.1130, 0.0440), (0.1160, 0.0462), (0.1166, 0.0480), (0.1166, 0.0560), (0.1155, 0.0578), (0.1125, 0.0580), (0.1120, 0.0640), (0.1095, 0.0760), (0.1030, 0.0870), (0.0960, 0.0915),
                 (0.0900, 0.0922), (0.0860, 0.0945), (0.0790, 0.1010), (0.0700, 0.1040), (0.0520, 0.1050), (0.0480, 0.1035), (0.0440, 0.1035), (0.0, 0.1035)], 'negro_brillo', segs=56)
        for k in range(24):                               # uñas de engarce del borde
            with p.en(girar(15 * k + 3)):
                p.caja((0.1158, 0, 0.0592), (0.0042, 0.0130, 0.0040), 'negro_brillo', 0.0012, seg=1)
        # junta, espárragos de fijación al torpedo, varilla y horquilla
        p.prisma(rect(0.096, 0.096, 0.012), 0.0024, 'junta', marco((0, 0, -0.0065)), bisel=0.0004, huecos=[circulo(0.031, 32)] + [circulo(0.0048, 12, (sx * 0.038, sy * 0.038)) for sx in (1, -1) for sy in (1, -1)])
        for sx in (1, -1):
            for sy in (1, -1):
                q = V(sx * 0.038, sy * 0.038, 0)
                p.cil(q + V(0, 0, 0.004), q - V(0, 0, 0.026), 0.0040, 'zincado', segs=12)
                p.tornillo(q - V(0, 0, 0.0078), (0, 0, -1), 8, 0.02, 'tuerca_brida', par=13, nombre='Tuerca del servofreno')
        p.fuelle((0, 0, -0.034), (0, 0, -0.006), 0.0165, 0.0250, 3, 'goma', prof=0.16, segs=32)
        p.cil((0, 0, -0.070), (0, 0, -0.020), 0.0050, 'zincado', segs=14)
        p.cil((0, 0, -0.056), (0, 0, -0.050), 0.0082, 'zincado', segs=6)
        for s in (1, -1):
            p.prisma(redondear([(-0.0085, 0), (0.0085, 0), (0.0085, 0.030), (-0.0085, 0.030)], [0, 0, 0.0084, 0.0084], 6), 0.0030, 'zincado_amarillo',
                     marco_xy((s * 0.0085, 0, -0.063), (0, 1, 0), (1, 0, 0)) @ Matrix.Diagonal((1, -1, 1, 1)), bisel=0.0005, huecos=[circulo(0.0041, 14, (0, 0.0215))])
        p.caja((0, 0, -0.0640), (0.0200, 0.0170, 0.0040), 'zincado_amarillo', 0.0012)
        p.cil((-0.0125, 0, -0.0845), (0.0140, 0, -0.0845), 0.0040, 'acero', segs=16)
        p.cil((0.0140, 0, -0.0845), (0.0160, 0, -0.0845), 0.0062, 'acero', segs=16)
        p.tubo([(-0.0112, -0.006, -0.0845), (-0.0112, 0.006, -0.0845), (-0.0112, 0.012, -0.0815), (-0.0112, 0.006, -0.0790), (-0.0112, -0.004, -0.0815)], 0.0007, 'acero_pulido', segs=5, paso=0.003)
        etiqueta(p, marco_xy((-0.030, 0.067, 0.10435), (1, 0, 0), (0, 0, 1)), 0.030, 0.016, [('BRAKE', 0.0045, 0, 0.0030), ('12V  ABS', 0.0030, 0, -0.0040)])
        # bomba de freno de aluminio
        b = Pieza()
        b.cil((0, 0, 0.1060), (0, 0, 0.2380), 0.0172, 'aluminio_fundido', bisel=0.0025)
        b.cil((0, 0, 0.1060), (0, 0, 0.1300), 0.0225, 'aluminio_fundido', bisel=0.003)
        b.cil((0, 0, 0.2360), (0, 0, 0.2470), 0.0140, 'aluminio_fundido', bisel=0.002)
        b.prisma(redondear([(-0.048, -0.011), (-0.020, -0.024), (0.020, -0.024), (0.048, -0.011), (0.048, 0.011), (0.020, 0.024), (-0.020, 0.024), (-0.048, 0.011)], 0.010), 0.0110, 'aluminio_fundido', marco((0, 0, 0.1105)), bisel=0.002)
        for z in (0.1480, 0.2030):
            b.cil((0, 0.010, z), (0, 0.0300, z), 0.0142, 'aluminio_fundido', bisel=0.0015)
        b.caja((0, 0.0170, 0.1755), (0.0125, 0.0260, 0.0140), 'aluminio_fundido', 0.003)
        for z in (0.1650, 0.2200):
            b.cil((-0.010, 0.0, z), (-0.0250, 0.0, z), 0.0095, 'aluminio_fundido', bisel=0.0012)
        b.cil((0.010, -0.004, 0.1780), (0.0205, -0.008, 0.1780), 0.0080, 'aluminio_fundido', bisel=0.0012)
        b.caja((0, -0.0165, 0.170), (0.0065, 0.012, 0.110), 'aluminio_fundido', 0.002)
        c = Pieza()
        for z in (0.1650, 0.2200):
            c.cil((-0.0200, 0.0, z), (-0.0300, 0.0, z), 0.0052, 'aluminio', bisel=0, segs=16)
        for s in (1, -1):
            c.cil((s * 0.036, 0, 0.09), (s * 0.036, 0, 0.13), 0.0044, 'aluminio', bisel=0, segs=16)
            c.cil((s * 0.036, 0, 0.1158), (s * 0.036, 0, 0.14), 0.0098, 'aluminio', bisel=0, segs=24)
        for z in (0.1480, 0.2030):
            c.cil((0, 0.0200, z), (0, 0.0400, z), 0.0100, 'aluminio', bisel=0, segs=20)
        p.fundir(b, 'aluminio_fundido', voxel=0.0013, suave=4, caras=3900, cortes=c)
        for s in (1, -1):
            p.cil((s * 0.036, 0, 0.1000), (s * 0.036, 0, 0.1300), 0.0039, 'zincado', segs=12)
            p.tornillo((s * 0.036, 0, 0.1160), (0, 0, 1), 8, 0.02, 'tuerca_brida', par=15, nombre='Tuerca del cilindro maestro')
        for z in (0.1480, 0.2030):                        # ojales de goma del depósito
            p.torno([(0.0070, 0.0225), (0.0125, 0.0225), (0.0130, 0.0305), (0.0145, 0.0312), (0.0145, 0.0340), (0.0070, 0.0350)], 'goma', (0, 0, z), (0, 1, 0), segs=24, cerrado=True)
            p.cil((0, 0.030, z), (0, 0.044, z), 0.0085, 'plastico_natural', segs=20)
        # depósito translúcido: bañera angosta que sube hacia la boca de carga, adelante
        b = Pieza()
        b.caja((0, 0.0545, 0.1720), (0.042, 0.0230, 0.0980), 'plastico_natural', 0.006)
        b.caja((-0.002, 0.0640, 0.2060), (0.050, 0.0330, 0.0520), 'plastico_natural', 0.009)
        b.caja((0, 0.0660, 0.1500), (0.034, 0.0120, 0.0500), 'plastico_natural', 0.005)
        b.cil((-0.004, 0.0600, 0.2120), (-0.004, 0.0890, 0.2120), 0.0265, 'plastico_natural', bisel=0.002)
        b.caja((0, 0.0400, 0.1755), (0.0085, 0.0130, 0.0100), 'plastico_natural', 0.002)
        b.caja((0.021, 0.0560, 0.1750), (0.004, 0.004, 0.092), 'plastico_natural', 0.0015)
        b.caja((-0.021, 0.0560, 0.1750), (0.004, 0.004, 0.092), 'plastico_natural', 0.0015)
        p.fundir(b, 'plastico_natural', voxel=0.0014, suave=4, caras=3500)
        pr = [(0.0265, 0.0835), (0.0320, 0.0835), (0.0330, 0.0850), (0.0330, 0.0985), (0.0315, 0.1010), (0.0280, 0.1022), (0.0, 0.1028)]
        p.torno(pr, 'plastico_negro', (-0.004, 0, 0.2120), (0, 1, 0), segs=48)
        for k in range(36):                               # moleteado de la tapa
            a = 2 * PI * k / 36
            p.caja((-0.004 + 0.0332 * math.cos(a), 0.0915, 0.2120 + 0.0332 * math.sin(a)), (0.0014, 0.0110, 0.0022), 'plastico_negro', 0, Matrix.Rotation(-a, 3, 'Y'), seg=1)
        T = marco_xy((-0.004, 0.1027, 0.2120), (1, 0, 0), (0, 1, 0))
        for t, a, y in (('BRAKE FLUID', 0.0042, 0.0085), ('DOT 3', 0.0072, -0.0040)):
            p.texto(t, a, 'plastico_amarillo', T @ Matrix.Translation((0, y, 0)), 0.0006)
        for y, t in ((0.0715, 'MAX'), (0.0540, 'MIN')):   # niveles en relieve, del lado del motor
            p.caja((-0.0269, y, 0.2060), (0.0010, 0.0009, 0.030), 'plastico_liso', 0.0002, seg=1)
            p.texto(t, 0.0042, 'plastico_liso', marco_xy((-0.0270, y + 0.0036, 0.2060), (0, 0, 1), (-1, 0, 0)), 0.0008)
        p.tornillo((0.0088, 0.0400, 0.1755), (1, 0, 0), 5, 0.02, 'phillips', par=2.5, nombre='Perno del depósito')
        # válvula de retención, codo y manguera de vacío hacia el múltiple de admisión
        q = V(-0.060, 0.048, 0.1030)
        p.torno([(0.0050, -0.002), (0.0165, -0.002), (0.0175, 0.001), (0.0160, 0.0045), (0.0110, 0.0065), (0.0050, 0.0070)], 'goma', q, segs=24, cerrado=True)
        p.torno([(0, 0), (0.0100, 0), (0.0100, 0.012), (0.0135, 0.013), (0.0135, 0.019), (0.0100, 0.021), (0.0080, 0.024), (0, 0.024)], 'plastico_liso', q, segs=24)
        c1 = [q + V(0, 0, 0.018), q + V(0, 0, 0.030), q + V(-0.014, 0.004, 0.036)]
        p.tubo(c1, 0.0062, 'plastico_liso', segs=14)
        m0 = F @ (q + V(-0.008, 0.0025, 0.0350))
    # manguera de vacío, hasta la unión con la que viene del múltiple de admisión
    c = [V(*k) for k in suavizar([m0, V(1.1440, 0.3270, 0.8720), V(1.1470, 0.3130, 0.8350), V(1.1390, 0.2980, 0.8080), P_VACIO + V(0, 0.0120, 0.002), P_VACIO + V(0, 0.0045, 0.0007)], 0.0085)]
    p.tubo(c, 0.0088, 'goma_manguera', segs=16, suave=False)
    pinza(p, c[1], c[2] - c[0], 0.0088, giro=60)
    pinza(p, c[-3], c[-1] - c[-4], 0.0088, giro=20)


# ------------------------------------------------------------------ unidad de ABS (4E)
def abs_(p):
    x0, y0, z0 = 1.572, -0.452, 0.660                     # centro del bloque hidráulico
    b = Pieza().caja((x0, y0, z0), (0.040, 0.100, 0.096), 'aluminio', 0.0012, seg=1)
    c = Pieza()
    arriba = [V(x0 + dx, y0 + dy, z0 + 0.048) for dx, dy in ((-0.008, 0.036), (0.008, 0.013), (-0.008, -0.012), (0.008, -0.035))]
    frente = [V(x0 + 0.020, y0 + 0.030, z0 + 0.032), V(x0 + 0.020, y0 - 0.026, z0 + 0.034)]
    for q in arriba:
        c.cil(q - V(0, 0, 0.006), q + V(0, 0, 0.01), 0.0062, 'aluminio', bisel=0, segs=20)
    for q in frente:
        c.cil(q - V(0.006, 0, 0), q + V(0.01, 0, 0), 0.0062, 'aluminio', bisel=0, segs=20)
    for dy, dz, r in ((0.040, -0.034, 0.0070), (0.041, -0.010, 0.0035), (-0.041, -0.036, 0.0035), (-0.042, 0.006, 0.0028)):      # tapones y centrados
        c.cil((x0 + 0.0185, y0 + dy, z0 + dz), (x0 + 0.03, y0 + dy, z0 + dz), r, 'aluminio', bisel=0, segs=20)
    for dz, dx in ((0.022, 0.006), (-0.020, -0.006), (-0.020, 0.010)):
        c.cil((x0 + dx, y0 + 0.0480, z0 + dz), (x0 + dx, y0 + 0.06, z0 + dz), 0.0050, 'aluminio', bisel=0, segs=18)
        c.cil((x0 + dx, y0 - 0.0480, z0 + dz), (x0 + dx, y0 - 0.06, z0 + dz), 0.0050, 'aluminio', bisel=0, segs=18)
    p.booleana(b, c, bisel=0.0005, seg=1)
    for dz, dx in ((0.022, 0.006), (-0.020, -0.006), (-0.020, 0.010)):         # bolillas de cierre de las perforaciones
        for s in (1, -1):
            p.esfera((x0 + dx, y0 + s * 0.0465, z0 + dz), 0.0050, 'acero_pulido', 12)
    # motor de la bomba, hacia adelante
    with p.en(marco((x0 + 0.020, y0 - 0.002, z0 - 0.014), (1, 0, 0))):
        p.torno([(0, 0), (0.0375, 0), (0.0375, 0.0030), (0.0345, 0.0042), (0.0335, 0.0060), (0.0335, 0.0520), (0.0322, 0.0555), (0.0290, 0.0575), (0.0135, 0.0580), (0.0125, 0.0600), (0.0112, 0.0625), (0.0050, 0.0630),
                 (0.0045, 0.0618), (0, 0.0618)], 'zincado', segs=48)
        for k in range(3):
            q = pol(0.0372, 30 + 120 * k)
            p.cil((*q, 0), (*q, 0.0035), 0.0075, 'zincado', segs=18)
            p.tornillo((*q, 0.0035), (0, 0, 1), 5, 0.016, 'torx', nombre='Tornillo del motor de la bomba del ABS')
    etiqueta(p, marco_xy((x0 + 0.045, y0 - 0.002, z0 - 0.014 + 0.0334), (0, 1, 0), (0, 0, 1)), 0.016, 0.026, [('ABS', 0.0050, 0, 0.006), ('12V', 0.0042, 0, -0.004)])
    # módulo de control: caja de plástico con tapa soldada, nervios y ficha grande con palanca
    xb = x0 - 0.020
    p.caja((xb - 0.0050, y0 - 0.002, z0 - 0.002), (0.0100, 0.108, 0.104), 'plastico_negro', 0.003)
    p.caja((xb - 0.0230, y0 - 0.002, z0 - 0.002), (0.0290, 0.100, 0.098), 'plastico_negro', 0.005)
    p.caja((xb - 0.0385, y0 - 0.002, z0 - 0.002), (0.0040, 0.105, 0.102), 'plastico_negro', 0.0018)
    for i in range(5):
        p.caja((xb - 0.0410, y0 - 0.034 + i * 0.016, z0 - 0.002), (0.0030, 0.0022, 0.078), 'plastico_negro', 0.0007, seg=1)
    for dy, dz in ((0.048, 0.045), (-0.052, 0.045), (0.048, -0.049), (-0.052, -0.049)):
        p.cil((xb - 0.0010, y0 + dy, z0 + dz), (xb - 0.0385, y0 + dy, z0 + dz), 0.0048, 'plastico_negro', segs=14)
        p.tornillo((xb - 0.0405, y0 + dy, z0 + dz), (-1, 0, 0), 4, 0.04, 'torx', nombre='Tornillo del módulo del ABS')
    p.texto('ECU ABS', 0.0085, 'plastico_negro', marco_xy((xb - 0.0407, y0 - 0.002, z0 + 0.0415), (0, -1, 0), (-1, 0, 0)), 0.0012)
    # ficha de 26 vías, del lado del guardabarros, con palanca de traba y mazo
    q = V(xb - 0.022, y0 - 0.052, z0 + 0.004)
    p.caja(q + V(0, -0.006, 0), (0.030, 0.012, 0.074), 'plastico_negro', 0.003)
    p.caja(q + V(0, -0.0215, 0), (0.026, 0.021, 0.068), 'plastico_gris', 0.003)
    for s in (1, -1):
        p.prisma(redondear([(-0.018, 0.026), (-0.004, 0.031), (0.004, -0.024), (-0.006, -0.034), (-0.018, -0.030)], 0.004), 0.0024, 'plastico_negro',
                 marco_xy(q + V(s * 0.0145, -0.020, 0), (0, 1, 0), (s, 0, 0)) if s > 0 else marco_xy(q + V(s * 0.0145, -0.020, 0), (0, -1, 0), (s, 0, 0)) @ Matrix.Diagonal((-1, 1, 1, 1)), bisel=0.0006, seg=1)
        p.cil(q + V(s * 0.0125, -0.017, 0.008), q + V(s * 0.0172, -0.017, 0.008), 0.0045, 'plastico_negro', segs=14)
    p.caja(q + V(0, -0.0365, -0.030), (0.031, 0.006, 0.010), 'plastico_negro', 0.002)
    corrugado(p, [q + V(0, -0.021, -0.030), q + V(0, -0.022, -0.046), q + V(-0.012, -0.010, -0.075), q + V(-0.040, 0.010, -0.100)], 0.0085)
    # soporte de chapa doblada con apoyos de goma
    zb = z0 - 0.048 - 0.011
    base = redondear([(-0.030, -0.060), (0.034, -0.060), (0.034, 0.064), (-0.030, 0.064)], 0.010)
    p.prisma(base, 0.0026, 'acero_negro', marco((x0, y0, zb)), bisel=0.0007, huecos=[rect(0.026, 0.050, 0.008, c=(0.002, 0.0))])
    p.prisma(redondear([(-0.030, 0), (0.034, 0), (0.030, 0.062), (0.010, 0.078), (-0.012, 0.078), (-0.026, 0.062)], [0, 0, 0.010, 0.010, 0.010, 0.010]), 0.0026, 'acero_negro',
             marco_xy((x0, y0 + 0.0630, zb), (1, 0, 0), (0, -1, 0)), bisel=0.0007, huecos=[circulo(0.0085, 20, (0.004, 0.058))])
    p.prisma(redondear([(-0.026, -0.0015), (0.030, -0.0015), (0.024, -0.052), (-0.010, -0.066), (-0.026, -0.050)], [0, 0, 0.008, 0.008, 0.008]), 0.0026, 'acero_negro',
             marco_xy((x0, y0 - 0.0590, zb), (1, 0, 0), (0, -1, 0)), bisel=0.0007, huecos=[circulo(0.0050, 16, (0.0, -0.046))])
    p.cano((x0, y0 - 0.0603, zb - 0.046), (x0, y0 - 0.0780, zb - 0.046), 0.0085, 0.0046, 'zincado', segs=18)              # separador contra el guardabarros
    p.tornillo((x0, y0 - 0.0577, zb - 0.046), (0, 1, 0), 8, 0.035, 'brida', par=25, nombre='Perno del soporte de la unidad de ABS')
    for dy in (-0.036, 0.036):
        q = V(x0 + 0.004, y0 + dy, zb)
        p.torno([(0.0040, -0.0060), (0.0120, -0.0060), (0.0128, -0.0040), (0.0128, -0.0018), (0.0092, -0.0013), (0.0092, 0.0013), (0.0128, 0.0018), (0.0128, 0.0085), (0.0115, 0.0108), (0.0040, 0.0108)], 'goma', q, segs=28, cerrado=True)
        p.tornillo(q - V(0, 0, 0.0060), (0, 0, -1), 6, 0.018, 'brida', par=9, nombre='Perno de la unidad de ABS')
    q = V(x0 + 0.004, y0 + 0.0630, zb + 0.058)
    p.torno([(0.0040, -0.0125), (0.0128, -0.0125), (0.0128, -0.0018), (0.0085, -0.0013), (0.0085, 0.0013), (0.0128, 0.0018), (0.0128, 0.0050), (0.0115, 0.0062), (0.0040, 0.0062)], 'goma', q, (0, 1, 0), segs=28, cerrado=True)
    p.tornillo(q + V(0, 0.0062, 0), (0, 1, 0), 6, 0.018, 'brida', par=9, nombre='Perno de la unidad de ABS')
    # seis caños con sus tuercas hasta el peine
    for i, q in enumerate(arriba):
        c = CLIP_ABS[i + 2]
        tuerca_caneria(p, q - V(0, 0, 0.005), Z)
        caneria(p, [q, V(q.x, q.y, 0.816 + 0.0075 * i), V(q.x - 0.006, min(q.y + 0.060, c.y - 0.020), 0.816 + 0.0075 * i), V(c.x + 0.030, c.y, c.z), c], 0.0024, 'zincado', 0.010, n=3)
    for i, q in enumerate(frente):
        c = CLIP_ABS[1 - i]
        tuerca_caneria(p, q - V(0.005, 0, 0), X)
        caneria(p, [q, q + V(0.030 + 0.008 * i, 0, 0), V(q.x + 0.030 + 0.008 * i, y0 + 0.072 + 0.006 * i, c.z), V(c.x + 0.030, c.y, c.z), c], 0.0024, 'zincado', 0.010, n=3)
    m = (CLIP_ABS[0] + CLIP_ABS[5]) / 2
    p.caja(m, (0.010, 0.013, 0.058), 'plastico_negro', 0.003)
    p.caja(m + V(0, 0.0065, 0), (0.014, 0.0035, 0.051), 'plastico_negro', 0.0012, seg=1)


# ------------------------------------------------------------------ sensores de rueda y anillos (4E)
def _anillo(p, r0, r1, h, n, radial):
    """Anillo dentado de chapa: n dientes; radial = dientes hacia afuera, si no, axiales."""
    p.torno([(r0, 0), (r0 + 0.0022, 0), (r0 + 0.0022, h), (r0, h)], 'acero_negro', segs=n, cerrado=True)
    for k in range(n):
        with p.en(girar(360 * k / n)):
            w = PI * r1 / n
            p.caja(((r0 + r1) / 2 + 0.0008, 0, h / 2), (r1 - r0 - 0.0014, w, h * (0.92 if radial else 1.0)), 'acero_negro', 0, seg=1)


def _sensor(p, M, largo=0.030):
    """Captor: Z local hacia el dentado (punta), con patín de fijación y salida del cable hacia atrás."""
    with p.en(M):
        p.torno([(0, 0), (0.0050, 0), (0.0056, -0.0006), (0.0056, -0.006), (0.0078, -0.0068), (0.0082, -0.0100), (0.0082, -largo + 0.002), (0, -largo + 0.002)][::-1], 'plastico_liso', segs=24)
        p.torno([(0.0081, -0.0125), (0.0090, -0.0132), (0.0090, -0.0148), (0.0081, -0.0155)][::-1], 'goma', segs=24, cerrado=True)
        p.torno([(0, 0.0004), (0.0034, 0.0004), (0.0034, -0.001), (0, -0.001)][::-1], 'acero', segs=14)
        p.prisma(redondear([(-0.0100, -0.0110), (0.0100, -0.0110), (0.0100, 0.0180), (0.0060, 0.0260), (-0.0060, 0.0260), (-0.0100, 0.0180)], 0.0050), 0.0034, 'plastico_liso', marco((0, 0, -largo * 0.62)), bisel=0.0007, huecos=[circulo(0.0036, 12, (0, 0.0185))])
        p.caja((0, 0, -largo - 0.004), (0.0165, 0.0150, 0.0130), 'plastico_liso', 0.004)
        p.cil((0, -0.002, -largo - 0.004), (0, -0.018, -largo - 0.007), 0.0052, 'goma', 0.0034, segs=12)


def sensores_abs(p):
    for s in (1, -1):
        S = Matrix.Diagonal((1, s, 1, 1))
        with p.en(S):
            # --- delantero: anillo en la homocinética y captor radial en el pivote
            _d = marco_xy((XF, 0, ZA), (1, 0, 0), (0, 1, 0))
            with p.en(_d @ Matrix.Translation((0, 0, 0.6060))):
                _anillo(p, 0.0452, 0.0510, 0.0105, 44, True)
            u = V(math.cos(math.radians(48)), 0, math.sin(math.radians(48)))
            t = V(-u.z, 0, u.x)
            q = V(XF, 0.6115, ZA) + u * 0.0520
            M = marco_xy(q, t, -u)                        # punta hacia el centro de la rueda
            sg = 1 if (M.to_3x3() @ V(0, 1, 0)).y > 0 else -1
            if sg < 0:
                M = marco_xy(q, -t, -u)
            _sensor(p, M)
            b = q + u * 0.0203 + V(0, 0.0185, 0)
            p.cil(b - u * 0.018, b - u * 0.0036, 0.0085, 'hierro_fundido', segs=18)
            p.tornillo(b, u, 8, 0.02, 'brida', par=25, nombre='Perno del sensor de velocidad delantero')
            c0 = q + u * 0.037 + V(0, -0.017, 0)
            P = [c0, V(1.262, 0.560, 0.385), V(1.258, 0.535, 0.440), V(1.246, 0.538, 0.505), V(1.250, 0.500, 0.570), V(1.215, 0.455, 0.640), V(1.150, 0.462, 0.700), V(1.105, 0.480, 0.742)]
            _cable_sensor(p, P, [(0.40, V(-0.7, 0.6, 0)), (0.80, V(0, 1, 0))], 0.62, 11)
            # --- trasero: anillo en la maza del tambor y captor axial que atraviesa el plato
            F = marco_xy((XR, 0, ZA), (-1, 0, 0), (0, 1, 0))
            with p.en(F @ Matrix.Translation((0, 0, 0.7012))):
                _anillo(p, 0.0396, 0.0478, 0.0095, 40, False)
            q = V(XR + 0.0440, 0.7000, ZA)
            M = marco_xy(q, (-1, 0, 0), (0, 1, 0))        # y local hacia arriba: el patín queda arriba
            _sensor_tras(p, M)
            c0 = q + V(0.0, -0.066, 0.016)
            P = [c0, V(-1.146, 0.612, 0.352), V(-1.110, 0.598, 0.378), V(-1.030, 0.580, 0.374), V(-0.930, 0.566, 0.368), V(-0.840, 0.530, 0.374), V(-0.760, 0.525, 0.372), V(-0.700, 0.545, 0.395), V(-0.675, 0.550, 0.470)]
            _cable_sensor(p, P, [(0.36, V(0, 0, -1)), (0.62, V(0, 0, -1))], 0.84, 11)


def _sensor_tras(p, M):
    with p.en(M):
        p.torno([(0, 0), (0.0045, 0), (0.0052, -0.0006), (0.0052, -0.007), (0.0074, -0.0078), (0.0076, -0.0440), (0, -0.0440)][::-1], 'plastico_liso', segs=22)
        p.torno([(0, 0.0004), (0.0030, 0.0004), (0.0030, -0.001), (0, -0.001)][::-1], 'acero', segs=14)
        p.torno([(0.0075, -0.0300), (0.0084, -0.0306), (0.0084, -0.0320), (0.0075, -0.0326)][::-1], 'goma', segs=22, cerrado=True)
        p.prisma(redondear([(-0.0095, -0.0100), (0.0095, -0.0100), (0.0095, 0.0150), (0.0055, 0.0235), (-0.0055, 0.0235), (-0.0095, 0.0150)], 0.0045), 0.0032, 'plastico_liso', marco((0, 0, -0.0508)), bisel=0.0007, huecos=[circulo(0.0034, 12, (0, 0.0160))])
        p.caja((0, 0, -0.0600), (0.0160, 0.0150, 0.0150), 'plastico_liso', 0.004)
        p.cil((0, 0.002, -0.062), (0, 0.016, -0.066), 0.0050, 'goma', 0.0034, segs=12)
        p.tornillo((0, 0.0160, -0.0524), (0, 0, -1), 6, 0.016, 'brida', par=11, nombre='Perno del sensor de velocidad trasero')


def _cable_sensor(p, P, clips, ojal, par):
    """Cable con funda, dos abrazaderas atornilladas, pasachapas y ficha."""
    c = suavizar(P, 0.018)
    p.barrido(circulo(0.0031, 10), c, 'cable_negro')

    def en(k):
        i = max(1, min(len(c) - 2, int(k * (len(c) - 1))))
        return V(*c[i]), (V(*c[i + 1]) - V(*c[i - 1])).normalized()
    for k, up in clips:
        q, d = en(k)
        up = (V(up) - d * V(up).dot(d)).normalized()
        with p.en(marco_xy(q, up, d)):
            p.torno([(0.0030, -0.008), (0.0058, -0.008), (0.0058, 0.008), (0.0030, 0.008)], 'goma', segs=14, cerrado=True)
            p.torno([(0.0057, -0.0055), (0.0070, -0.0055), (0.0070, 0.0055), (0.0057, 0.0055)], 'zincado', segs=16, cerrado=True)
            p.prisma(redondear([(0.004, -0.0065), (0.026, -0.0065), (0.026, 0.0065), (0.004, 0.0065)], 0.004), 0.0016, 'zincado', marco_xy((0, 0.0062, 0), (1, 0, 0), (0, 1, 0)), bisel=0.0003, seg=1)
            p.tornillo((0.0190, 0.0070, 0), (0, 1, 0), 6, 0.012, 'brida', par=par, nombre='Perno de la abrazadera del cable del sensor')
    q, d = en(ojal)
    p.torno([(0.0030, -0.015), (0.0055, -0.015), (0.0085, -0.004), (0.0155, -0.003), (0.0155, 0.001), (0.0118, 0.002), (0.0118, 0.005), (0.0145, 0.006), (0.0060, 0.012), (0.0030, 0.012)], 'goma', q, d, segs=18, cerrado=True)
    e, d = V(*c[-1]), (V(*c[-1]) - V(*c[-2])).normalized()
    conector(p, marco(e + d * 0.022, -d), 0.018, 0.013, 0.024, 'plastico_gris', 2, 0.004)


# ------------------------------------------------------------------ cañerías de freno (4A)
def canerias_freno(p):
    r, m = 0.0024, 'zincado'
    # escalera sobre el torpedo: las dos de la bomba y la delantera izquierda arriba, las traseras abajo
    xt, yd = 0.978, -0.394                                # plano del torpedo y bajada del lado derecho
    esc = [0.822, 0.834, 0.846]
    # bomba (a la izquierda) -> ABS (a la derecha): dos primeros caños del peine
    for i, q in enumerate(P_BOMBA):
        c, z = CLIP_ABS[i], esc[i]
        tuerca_caneria(p, q + V(0, 0.004, 0), -Y)
        zb, ys = 0.763 + 0.012 * i, 0.262 + 0.012 * i     # pasan por debajo de la manguera de vacío
        sal = [V(q.x, 0.335, q.z), V(q.x, 0.335, zb)] if i == 0 else [V(q.x, 0.355, q.z), V(q.x, 0.355, zb), V(1.138, 0.355, zb), V(1.138, ys, zb)]
        if i == 0:
            sal.append(V(q.x, ys, zb))
        caneria(p, [q] + sal + [V(xt, ys, zb), V(xt, ys, z), V(xt, yd, z), V(1.2400, yd, c.z), c - V(0.030, 0, 0), c], r, m, 0.010)
    # delantero derecho
    c = CLIP_ABS[2]
    e = V(P_FLEX.x, -P_FLEX.y, P_FLEX.z)
    caneria(p, [c, c - V(0.030, 0, 0), V(1.2400, -0.4140, 0.829), V(1.2385, -0.4140, 0.775), V(1.135, -0.4150, 0.745), V(e.x + 0.0005, e.y + 0.012, 0.735), e], r, m, 0.014)
    tuerca_caneria(p, e, V(0, 0, 1))
    # delantero izquierdo: cruza el torpedo y pasa por debajo de la bomba
    c = CLIP_ABS[3]
    e = V(*P_FLEX)
    izq = [c, c - V(0.030, 0, 0), V(1.2400, yd, c.z), V(xt, yd, esc[2]), V(xt, 0.250, esc[2]), V(1.110, 0.250, esc[2]), V(1.110, 0.250, 0.745), V(1.135, 0.300, 0.745), V(1.135, 0.415, 0.745), V(e.x + 0.0005, e.y - 0.012, 0.735), e]
    caneria(p, izq, r, m, 0.014)
    tuerca_caneria(p, e, V(0, 0, 1))
    # traseros: bajan por el torpedo, siguen el piso a la izquierda del túnel, rodean el tanque y llegan a los flexibles
    for i in (0, 1):
        c = CLIP_ABS[4 + i]
        k = i * 0.0125
        fl = V(-0.918, 0.330 + 0.045 * i, 0.368)
        xb, zt = 1.223 - 0.014 * i, 0.800 - 0.012 * i
        pts = [c, c - V(0.050, 0, 0), V(xb, -0.4140, c.z), V(xb, -0.4140, zt), V(xt, -0.4140, zt), V(xt, 0.060 + k, zt), V(xt, 0.060 + k, 0.660), V(0.974, 0.076 + k, 0.625),
               V(0.974, 0.076 + k, 0.445), V(0.948, 0.076 + k, 0.405), V(0.948, 0.076 + k, 0.330), V(0.918, 0.076 + k, 0.280), V(0.862, 0.076 + k, 0.224), V(-0.405, 0.076 + k, 0.224), V(-0.445, 0.085 + k, 0.208), V(-0.535, 0.4280 + k * 0.9, 0.208), V(-0.615, 0.4280 + k * 0.9, 0.212),
               V(-0.628, 0.4280 + k * 0.9, 0.345), V(-0.665, fl.y, 0.3680), fl]
        caneria(p, pts, r, m, 0.022)
        # flexible trasero: soporte en la carrocería, manguera y soporte en el eje
        tuerca_caneria(p, fl + V(-0.004, 0, 0), X)
        b = P_FLEXT[i]
        s = 1 if i == 0 else -1
        p.cil(fl + V(-0.003, 0, 0), fl + V(-0.022, 0, 0), 0.0068, 'zincado', segs=16)
        a0 = fl + V(-0.020, 0, 0)
        a1 = b + V(0, s * -0.018, 0) if i == 0 else b + V(0, 0.018, 0)
        lado = -1 if i == 0 else 1
        p.tubo([a0, a0 + V(-0.040, 0, 0.004), V(-1.012, (a0.y + b.y) / 2 + lado * 0.010, 0.374), a1 + V(0, lado * 0.030, 0.012), a1], 0.0052, 'goma_manguera', segs=12, paso=0.009)
        p.cil(a1 + V(0, lado * 0.006, 0), a1 + V(0, -lado * 0.020, 0), 0.0068, 'zincado', segs=16)
        # soporte en L del eje y anillo en E
        p.prisma(redondear([(-0.013, -0.0215), (0.013, -0.0215), (0.013, 0.012), (-0.013, 0.012)], [0, 0, 0.008, 0.008]), 0.0024, 'acero_negro', marco_xy(b, (1, 0, 0), (0, 1, 0)) @ Matrix.Diagonal((1, -1, 1, 1)), bisel=0.0005, huecos=[circulo(0.0062, 16)])
        p.prisma(redondear([(-0.0105, -0.008), (0.0105, -0.008), (0.0105, 0.008), (-0.0105, 0.008)], 0.003), 0.0014, 'zincado', marco_xy(b + V(0, -lado * 0.0024, 0), (1, 0, 0), (0, 1, 0)), bisel=0.0003, seg=1, huecos=[circulo(0.0058, 12)])
        q = fl + V(-0.004, 0, 0)
        p.prisma(redondear([(-0.013, -0.012), (0.013, -0.012), (0.013, 0.018), (-0.013, 0.018)], [0.008, 0.008, 0, 0]), 0.0024, 'acero_negro', marco_xy(q - V(0.002, 0, 0), (0, 1, 0), (1, 0, 0)), bisel=0.0005, huecos=[circulo(0.0062, 16)])
        p.prisma(redondear([(-0.0105, -0.008), (0.0105, -0.008), (0.0105, 0.008), (-0.0105, 0.008)], 0.003), 0.0014, 'zincado', marco_xy(q + V(-0.0045, 0, 0), (0, 1, 0), (1, 0, 0)), bisel=0.0003, seg=1, huecos=[circulo(0.0058, 12)])
        # caño sobre el eje hasta el clip del brazo
        xv = X_VIGA + 0.0500
        t0 = b + V(0, -lado * 0.004, 0)
        tuerca_caneria(p, t0, V(0, -lado, 0))
        f = V(P_TUB.x, s * P_TUB.y, P_TUB.z)
        if i == 0:
            q = [t0, t0 + V(0, 0.030, 0), V(xv, 0.288, 0.306), V(xv, 0.470, 0.306), V(-0.975, 0.5400, 0.345), f]
        else:
            q = [t0, t0 + V(0, -0.022, 0), V(xv, 0.150, 0.300), V(xv, -0.470, 0.300), V(-0.975, -0.5400, 0.345), f]
        caneria(p, q, r, m, 0.014)
        clip_canos(p, f, V(1, 0, 0), V(0, 0, -1), 1)
        for y in ((0.390,) if i == 0 else (0.060, -0.200)):
            z = 0.306 if i == 0 else 0.300
            clip_canos(p, V(xv, y, z), V(0, 1, 0), V(-1, 0, 0), 1)
    # grampas del piso, del torpedo y del tanque
    for x in (0.700, 0.420, 0.140, -0.140, -0.400):
        clip_canos(p, V(x, 0.0822, 0.224), X, Z, 2)
    for y in (0.330, 0.375):
        clip_canos(p, V(-0.790, y, 0.3680), X, Z, 1)
    for y in (0.170, -0.120, -0.330):
        clip_canos(p, V(xt, y, esc[1]), Y, V(-1, 0, 0), 3, 0.012)
    for y in (-0.060, -0.260):
        clip_canos(p, V(xt, y, 0.794), Y, V(-1, 0, 0), 2, 0.012)
    # unión doble atornillada al pie del torpedo (pieza 9 del dibujo)
    q = V(0.790, 0.0822, 0.224)
    p.caja(q + V(0, 0, 0.002), (0.022, 0.034, 0.016), 'aluminio_fundido', 0.003)
    p.prisma(rect(0.020, 0.030, 0.005), 0.0022, 'zincado', marco(q + V(0, -0.028, 0.004)), bisel=0.0004, huecos=[circulo(0.0040, 12, (0, -0.004))])
    p.tornillo(q + V(0, -0.032, 0.0029), (0, 0, -1), 6, 0.016, 'brida', nombre='Perno de la grampa de las cañerías')
    for dy in (-0.0062, 0.0062):
        for s in (1, -1):
            tuerca_caneria(p, q + V(s * 0.009, dy, 0), V(s, 0, 0), k=0.85)


# ------------------------------------------------------------------ eje trasero de torsión (2C)
def eje_torsion(p):
    """Viga en U abierta hacia atrás y abajo, con barra interior, brazos de arrastre, asientos de resorte y soportes."""
    # sección de la viga: chapa de 5 mm (contorno cerrado en el plano X-Z)
    med = [(-0.034, -0.030), (0.004, -0.0365), (0.030, -0.026), (0.040, 0.000), (0.030, 0.026), (0.004, 0.0365), (-0.034, 0.030)]
    med = redondear(med, 0.016, 5, cerrado=False)
    e = 0.0026
    ext, inn = [], []
    for i, q in enumerate(med):
        a, b = V(*med[max(0, i - 1)]), V(*med[min(len(med) - 1, i + 1)])
        t = (b - a).normalized()
        n = V(t.y, -t.x)
        ext.append((q[0] + n.x * e, q[1] + n.y * e))
        inn.append((q[0] - n.x * e, q[1] - n.y * e))
    per = ext + inn[::-1]
    g = 16                                                # la U mira hacia atrás y un poco hacia abajo
    secs = []
    for y in (-0.572, -0.480, -0.400, 0.0, 0.400, 0.480, 0.572):
        k = 1.0 if abs(y) < 0.41 else (0.97 if abs(y) < 0.5 else 0.86)           # las puntas se aplastan para entrar en el brazo
        s = []
        for x, z in per:
            c, d = math.cos(math.radians(g)), math.sin(math.radians(g))
            s.append((X_VIGA + (x * c - z * d) * (1.0 if k == 1 else 1.04), y, Z_VIGA + (x * d + z * c) * k))
        secs.append(s)
    p.loft(secs, 'acero_negro')
    # barra estabilizadora interior soldada en las puntas
    p.cil((X_VIGA - 0.002, -0.545, Z_VIGA), (X_VIGA - 0.002, 0.545, Z_VIGA), 0.0105, 'acero_negro', segs=20)
    for s in (1, -1):
        # brazo de fundición/tubo con el alojamiento del buje
        b = Pieza()
        c = suavizar([(B_EJE.x - 0.010, s * 0.600, 0.311), (-0.720, s * 0.602, 0.309), (-0.860, s * 0.598, 0.304), (-0.985, s * 0.592, 0.290), (-1.090, s * 0.590, 0.264), (-1.190, s * 0.590, 0.248), (-1.288, s * 0.589, 0.247)], 0.012)
        b.barrido([(x * 0.92, y) for x, y in circulo(1, 24)], c, 'acero_negro', escala=lambda t: 0.0365 - 0.0035 * min(1, t * 1.6))
        b.cil((B_EJE.x, s * (0.600 - 0.0375), B_EJE.z), (B_EJE.x, s * (0.600 + 0.0375), B_EJE.z), 0.0420, 'acero_negro', bisel=0.002)
        for y in (-0.0355, 0.0355):
            b.cil((B_EJE.x, s * (0.600 + y - 0.003), B_EJE.z), (B_EJE.x, s * (0.600 + y + 0.003), B_EJE.z), 0.0445, 'acero_negro', bisel=0.002)
        cu = Pieza().cil((B_EJE.x, s * 0.5, B_EJE.z), (B_EJE.x, s * 0.7, B_EJE.z), 0.0365, 'acero_negro', bisel=0, segs=48)
        cu.cil((-1.30, s * 0.589, 0.247), (-1.262, s * 0.589, 0.247), 0.0275, 'acero_negro', bisel=0, segs=32)
        p.fundir(b, 'acero_negro', voxel=0.0030, suave=5, caras=2500, cortes=cu)
        # buje: goma con ventanas, camisa interior y bulón
        a = Pieza().torno([(0.0140, -0.034), (0.0300, -0.034), (0.0363, -0.030), (0.0363, 0.030), (0.0300, 0.034), (0.0140, 0.034)], 'goma', (B_EJE.x, s * 0.600, B_EJE.z), (0, 1, 0), segs=48, cerrado=True)
        v = Pieza()
        for t in (1, -1):
            arc = [(B_EJE.x + 0.0290 * math.cos(math.radians(a_)), B_EJE.z + 0.0290 * math.sin(math.radians(a_))) for a_ in range(90 * t - 48, 90 * t + 49, 12)]
            arc += [(B_EJE.x + 0.0210 * math.cos(math.radians(a_)), B_EJE.z + 0.0210 * math.sin(math.radians(a_))) for a_ in range(90 * t + 40, 90 * t - 41, -16)]
            v.prisma([(x, -z) for x, z in arc], 0.12, 'goma', Matrix.Translation((0, s * 0.600, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))), bisel=0)
        p.booleana(a, v)
        p.cano((B_EJE.x, s * 0.600 - 0.0400, B_EJE.z), (B_EJE.x, s * 0.600 + 0.0400, B_EJE.z), 0.0142, 0.0066, 'zincado', segs=24)
        p.torno([(0.0066, 0.0400), (0.0240, 0.0400), (0.0240, 0.0428), (0.0066, 0.0428)], 'zincado', (B_EJE.x, s * 0.600, B_EJE.z), (0, -s, 0), segs=32, cerrado=True)
        p.tornillo((B_EJE.x, s * (0.600 - 0.0428), B_EJE.z), (0, -s, 0), 12, 0.100, 'brida', par=75, nombre='Perno trasero del eje de salida (se reemplaza)')
        # bandeja del asiento del resorte, estampada entre la viga y el brazo
        z = 0.3190
        con = [(-0.985, 0.340), (-1.030, 0.392), (-1.075, 0.421), (-1.135, 0.424), (-1.185, 0.455), (-1.212, 0.510), (-1.224, 0.572), (-1.110, 0.574), (-0.990, 0.576)]
        con = redondear([(x, s * y) for x, y in con], [0.01, 0.05, 0.05, 0.05, 0.05, 0.05, 0.006, 0.002, 0.002], 5)
        a = Pieza().prisma(con, 0.0300, 'acero_negro', marco((0, 0, z - 0.0135)), bisel=0.005, seg=3)
        cu = Pieza().prisma(aflojar(con, 0.0034), 0.0300, 'acero_negro', marco((0, 0, z - 0.0170)), bisel=0.003, seg=1)
        cu.cil((C_RES.x, s * C_RES.y, 0.2), (C_RES.x, s * C_RES.y, 0.4), 0.0235, 'acero_negro', bisel=0, segs=36)
        cu.cil((-1.190, s * 0.500, 0.2), (-1.190, s * 0.500, 0.4), 0.0060, 'acero_negro', bisel=0, segs=16)
        cu.cil((-1.040, s * 0.437, 0.2), (-1.040, s * 0.437, 0.4), 0.0070, 'acero_negro', bisel=0, segs=16)
        p.booleana(a, cu)
        q = V(C_RES.x, s * C_RES.y, z + 0.0012)
        p.torno([(0.0232, -0.004), (0.0262, -0.004), (0.0275, 0.0000), (0.0262, 0.0016), (0.0232, 0.0085), (0.0212, 0.0085), (0.0212, 0.0060)], 'acero_negro', q, segs=40, cerrado=True)
        p.torno([(0.0660, -0.001), (0.0690, 0.0022), (0.0715, 0.0022), (0.0740, -0.001)], 'acero_negro', q, segs=56, cerrado=True)
        # soporte del huso: placa con aletas y taladros, soldada sobre la punta del brazo
        yp = 0.6530
        pl = redondear([(-0.060, -0.072), (0.060, -0.072), (0.064, -0.020), (0.056, 0.066), (-0.054, 0.066), (-0.062, -0.020)], [0.006, 0.006, 0.02, 0.010, 0.010, 0.02])
        hu = [circulo(0.0200, 32), circulo(0.0100, 20, (0.0440, 0))] + [circulo(0.0055, 14, pol(0.046, 45 + 90 * k)) for k in range(4)]
        M = Matrix.Translation((XR, s * yp, ZA)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        p.prisma(pl, 0.0044, 'acero_negro', M, bisel=0.0010, seg=1, huecos=hu)
        for x0, x1 in ((0.0610, 0.0560), (-0.0590, -0.0540)):
            # aletas laterales: bajan hasta el brazo
            al = redondear([(0.0, 0.066), (0.030, 0.052), (0.046, 0.010), (0.062, -0.030), (0.062, -0.052), (0.0, -0.072)], [0.004, 0.02, 0.03, 0.01, 0.01, 0.004])
            q = V(XR + x0, s * (yp + 0.0020), ZA)
            p.prisma([(a_, b_) for a_, b_ in al], 0.0040, 'acero_negro', Matrix.Translation(q) @ Matrix(((0, 0, 1, 0), (-s, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), bisel=0.0009, seg=1,
                     huecos=[circulo(0.0115, 18, (0.0180, 0.020))] if x0 > 0 else ())
        p.prisma(redondear([(-0.058, 0), (0.060, 0), (0.052, 0.024), (-0.050, 0.024)], [0.002, 0.002, 0.012, 0.012]), 0.0040, 'acero_negro', Matrix.Translation((XR, s * (yp + 0.002), ZA + 0.0640)) @ Matrix.Diagonal((1, -s, 1, 1)), bisel=0.0009, seg=1)
        for k in range(4):
            x, y = pol(0.046, 45 + 90 * k)
            p.tornillo((XR + x, s * (yp - 0.0022), ZA + y), (0, -s, 0), 10, 0.022, 'brida', par=75, nombre='Perno del huso trasero (se reemplaza)')
        # perno del amortiguador, soldado a la punta del brazo
        a0 = V(A_INF.x, s * 0.5760, A_INF.z)
        p.torno([(0.0, -0.020), (0.0215, -0.020), (0.0215, 0.0), (0.0190, 0.0030), (0.0120, 0.0035), (0, 0.0035)], 'acero_negro', a0, (0, -s, 0), segs=32)
        pr = [(0, 0.0), (0.0075, 0.0), (0.0075, 0.045)]
        for i in range(9):
            pr += [(0.0060, 0.0465 + i * 0.0017), (0.0051, 0.0473 + i * 0.0017)]
        pr += [(0.0048, 0.0630), (0, 0.0635)]
        p.torno(pr, 'zincado', a0, (0, -s, 0), segs=16)
        # cordones de soldadura: viga-brazo, bandeja-brazo, bandeja-viga y soporte del huso
        w = [(X_VIGA + (x * math.cos(math.radians(g)) - z * math.sin(math.radians(g))) * 1.04, s * 0.5600, Z_VIGA + (x * math.sin(math.radians(g)) + z * math.cos(math.radians(g))) * 0.87) for x, z in ext]
        soldadura(p, w, 0.0026, 'acero_estampado')
        soldadura(p, [(-1.010, s * 0.5735, 0.3160), (-1.060, s * 0.5715, 0.3060), (-1.085, s * 0.5700, 0.2960)], 0.0024, 'acero_estampado')
        soldadura(p, [(XR + 0.050, s * 0.6235, 0.2600), (XR + 0.000, s * 0.6235, 0.2570), (XR - 0.050, s * 0.6235, 0.2570)], 0.0024, 'acero_estampado')
        # grampas soldadas para el cable de estacionamiento y el sensor
        for x, z0 in ((-0.905, 0.338), (-1.040, 0.312)):
            p.prisma(redondear([(-0.012, 0), (0.012, 0), (0.012, 0.030), (-0.012, 0.030)], [0, 0, 0.006, 0.006]), 0.0022, 'acero_negro', marco_xy((x, s * 0.586, z0 - 0.006), (1, 0, 0), (0, 1, 0)) @ Matrix.Diagonal((1, -1, 1, 1)), bisel=0.0005, seg=1, huecos=[circulo(0.0036, 12, (0, 0.021))])
    # etiqueta de trazabilidad en el centro de la viga
    etiqueta(p, marco_xy((X_VIGA + 0.0425, 0.060, Z_VIGA + 0.010), (0, 1, 0), (1, 0, 0.10)), 0.050, 0.022, [('REAR AXLE 2WD', 0.0050, 0, 0.0045), ('ZC21S', 0.0045, 0, -0.0045)])


# ------------------------------------------------------------------ resorte y amortiguador traseros (2C)
def amortiguador_tra(p):
    """Partes: 'arriba' va con la carrocería, 'cuerpo' con el eje y 'resorte' se comprime entre los dos."""
    q = V(C_RES.x, C_RES.y, 0)
    qs = q + V(0, 0, Z_RES[1] - 0.600)
    # asiento inferior de goma, con el escalón para la punta del resorte
    with p.parte('cuerpo'):
        p.torno([(0.0240, 0.3205), (0.0690, 0.3205), (0.0700, 0.3225), (0.0690, 0.3275), (0.0610, 0.3290), (0.0600, 0.3335), (0.0420, 0.3335), (0.0400, 0.3370), (0.0370, 0.3480), (0.0330, 0.3500), (0.0240, 0.3500)], 'goma', q, segs=48, cerrado=True)
    # asiento superior: aro con ranuras radiales
    with p.parte('arriba'):
        p.torno([(0.0310, 0.6000), (0.0660, 0.6000), (0.0680, 0.6015), (0.0680, 0.6090), (0.0650, 0.6120), (0.0310, 0.6120), (0.0300, 0.6100), (0.0300, 0.6020)], 'goma', qs, segs=48, cerrado=True)
        for k in range(24):
            with p.en(Matrix.Translation(qs) @ girar(15 * k)):
                p.caja((0.0500, 0, 0.6128), (0.0240, 0.0060, 0.0040), 'goma', 0.0012, seg=1)
    with p.parte('resorte'):
        p.resorte((q.x, q.y, 0.3335), (q.x, q.y, Z_RES[1] + 0.0003), lambda t: 0.0520 - 0.0040 * max(0, (0.10 - t) / 0.10) - 0.0040 * max(0, (t - 0.90) / 0.10), 0.0056, 5.6, 'resorte_azul', segs=12, n=132)
    # amortiguador telescópico
    e = (A_SUP - A_INF).normalized()
    F = marco_xy(A_INF, (1, 0, 0), e)
    L = (A_SUP - A_INF).length
    with p.en(F):
        with p.parte('cuerpo'):
            p.torno([(0, 0.0200), (0.0180, 0.0200), (0.0215, 0.0230), (0.0222, 0.0260), (0.0222, 0.2380), (0.0215, 0.2405), (0.0190, 0.2420), (0.0065, 0.2420)], 'amortiguador', segs=36)
            p.torno([(0.0221, 0.0330), (0.0232, 0.0335), (0.0232, 0.0360), (0.0221, 0.0365)], 'amortiguador', segs=36, cerrado=True)
        with p.parte('arriba'):
            p.cil((0, 0, 0.2380), (0, 0, L - 0.020), 0.0062, 'acero_pulido', segs=20)
            # tubo guardapolvo con reborde
            p.torno([(0.0258, 0.2020), (0.0272, 0.2020), (0.0278, 0.2040), (0.0268, 0.2075), (0.0268, L - 0.0500), (0.0255, L - 0.0420), (0.0200, L - 0.0385), (0.0062, L - 0.0385), (0.0062, L - 0.0400), (0.0190, L - 0.0400), (0.0243, L - 0.0435),
                     (0.0254, L - 0.0510), (0.0254, 0.2060)], 'amortiguador', segs=36, cerrado=True)
        with p.parte('cuerpo'):
            def curva(x, y):
                a = PI / 2 - x / 0.0223
                return 0.0223 * math.cos(a), 0.0223 * math.sin(a), y
            T = Matrix.Translation((0, 0, 0.130))
            for t, a, y in (('NON-FREON GAS', 0.0040, 0.008), ('DO NOT OPEN', 0.0040, 0.000), ('REAR', 0.0055, -0.010)):
                p.texto(t, a, 'impreso_blanco', T, 0.0002, deforma=lambda x, yy, y=y: (lambda r: (r[0], r[1], r[2] + y))(curva(x, yy)))
        # copelas superiores: arandela, goma, chapa, goma, arandela y tuerca
        with p.parte('arriba'):
            z = L - 0.0385
            for za, m, r, h in ((z, 'zincado', 0.0225, 0.0022), (z + 0.0022, 'goma', 0.0205, 0.0130), (z + 0.0190, 'goma', 0.0205, 0.0130), (z + 0.0320, 'zincado', 0.0225, 0.0022)):
                if m == 'goma':
                    p.torno([(0.0052, za), (r - 0.003, za), (r, za + 0.0035), (r - 0.0008, za + h - 0.0030), (r - 0.0035, za + h), (0.0052, za + h)], m, segs=32, cerrado=True)
                else:
                    p.torno([(0.0052, za), (r - 0.002, za), (r, za + 0.0008), (r, za + h), (0.0052, za + h)], m, segs=32, cerrado=True)
            pr = [(0, L - 0.021), (0.0050, L - 0.021)]
            for i in range(9):
                pr += [(0.0050, z + 0.030 + i * 0.0016), (0.0042, z + 0.0308 + i * 0.0016)]
            pr += [(0.0040, z + 0.0450), (0, z + 0.0455)]
            p.torno(pr, 'zincado', segs=14)
            p.tornillo((0, 0, z + 0.0342), (0, 0, 1), 10, 0.02, 'tuerca', par=25, nombre='Tuerca superior del amortiguador trasero')
    # ojo inferior con buje de goma y camisa
    with p.parte('cuerpo'):
        b = Pieza()
        b.cano(A_INF - V(0, 0.0165, 0), A_INF + V(0, 0.0165, 0), 0.0212, 0.0165, 'amortiguador', segs=36)
        b.cil(A_INF + e * 0.0175, A_INF + e * 0.0245, 0.0150, 'amortiguador', segs=28)
        p.sumar(b)
        soldadura(p, [A_INF + e * 0.0205 + V(0.0148 * math.cos(t), 0.0148 * math.sin(t), 0) for t in [2 * PI * i / 12 for i in range(13)]], 0.0016, 'amortiguador')
        p.torno([(0.0110, -0.0190), (0.0140, -0.0190), (0.0166, -0.0165), (0.0166, 0.0165), (0.0140, 0.0190), (0.0110, 0.0190)], 'goma', A_INF, (0, 1, 0), segs=32, cerrado=True)
        p.cano(A_INF - V(0, 0.0205, 0), A_INF + V(0, 0.0190, 0), 0.0111, 0.0077, 'zincado', segs=22)
        p.torno([(0.0062, 0.0205), (0.0190, 0.0205), (0.0190, 0.0232), (0.0062, 0.0232)], 'zincado', A_INF, (0, -1, 0), segs=28, cerrado=True)
        p.tornillo(A_INF - V(0, 0.0232, 0), (0, -1, 0), 12, 0.02, 'tuerca_brida', par=90, nombre='Tuerca inferior del amortiguador trasero')


# ------------------------------------------------------------------ dirección (6C)
def cremallera(p):
    """Dirección con el volante a la izquierda: se dibuja como en el manual (piñón a la derecha) y se refleja."""
    p.sumar(_cremallera_der(Pieza()), Matrix.Diagonal((1, -1, 1, 1)))


def _cremallera_der(p):
    x, z = 1.003, 0.360                           # detrás del piñón: girar a la izquierda la corre hacia la derecha
    y_p = -0.205                                          # torre del piñón
    e = V(-0.27, -0.36, 1.0).normalized()                 # eje del piñón, hacia la columna
    base = V(1.0225, y_p, z)
    tope = V(1.035, -0.250, 0.500)                        # centro de la cruceta de la columna
    e = (tope - base).normalized()
    # carcasa de aluminio: tubo, caja del piñón, torre, tapa y orejas
    b = Pieza()
    b.cil((x, -0.272, z), (x, -0.120, z), 0.0245, 'aluminio_fundido', bisel=0.002)
    b.cil((x, -0.274, z), (x, -0.258, z), 0.0285, 'aluminio_fundido', bisel=0.002)
    b.cil((x, -0.125, z), (x, -0.108, z), 0.0275, 'aluminio_fundido', bisel=0.002)
    b.cil(base - e * 0.030, base + e * 0.062, 0.0265, 'aluminio_fundido', bisel=0.003)
    b.cil(base + e * 0.046, base + e * 0.058, 0.0380, 'aluminio_fundido', bisel=0.002)
    b.cil(base - e * 0.036, base - e * 0.028, 0.0180, 'aluminio_fundido', bisel=0.002)
    for k in range(3):                                    # orejas de la tapa de la torre
        F = marco(base + e * 0.052, e)
        q = F @ V(*pol(0.0385, 60 + 120 * k), 0)
        b.cil(q - e * 0.006, q + e * 0.006, 0.0085, 'aluminio_fundido', bisel=0.001)
    emb = V(-1.0, 0, 0.12).normalized()                   # (hacia atrás) alojamiento del émbolo de la cremallera
    b.cil(V(x, y_p + 0.004, z), V(x, y_p + 0.004, z) + emb * 0.043, 0.0215, 'aluminio_fundido', bisel=0.002)
    xb = x + 0.0420
    for yy in (-0.160, -0.250):                           # patas de fijación, delante del tubo
        b.cil((xb, yy, 0.3220), (xb, yy, 0.3420), 0.0150, 'aluminio_fundido', bisel=0.0015)
        b.caja((x + 0.022, yy, 0.3400), (0.036, 0.022, 0.016), 'aluminio_fundido', 0.004)
    for a_ in (35, 145, 215, 325):
        c_, s_ = math.cos(math.radians(a_)), math.sin(math.radians(a_))
        b.caja((x + 0.0245 * c_, -0.150, z + 0.0245 * s_), (0.0050, 0.070, 0.0050), 'aluminio_fundido', 0.001, Matrix.Rotation(-math.radians(a_), 3, 'Y'))
    cu = Pieza()
    cu.cil((x, -0.30, z), (x, -0.09, z), 0.0170, 'aluminio', bisel=0, segs=32)
    cu.cil(base + e * 0.058, base + e * 0.1, 0.0300, 'aluminio', bisel=0, segs=36)
    cu.cil(V(x, y_p + 0.004, z) + emb * 0.034, V(x, y_p + 0.004, z) + emb * 0.06, 0.0165, 'aluminio', bisel=0, segs=32)
    for yy in (-0.160, -0.250):
        cu.cil((xb, yy, 0.30), (xb, yy, 0.36), 0.0056, 'aluminio', bisel=0, segs=18)
        cu.cil((xb, yy, 0.3405), (xb, yy, 0.38), 0.0122, 'aluminio', bisel=0, segs=28)
    p.fundir(b, 'aluminio_fundido', voxel=0.0017, suave=4, caras=4600, cortes=cu)
    for yy in (-0.160, -0.250):
        p.cano((xb, yy, 0.3218), (xb, yy, 0.3412), 0.0085, 0.0054, 'zincado', segs=20)
        p.tornillo((xb, yy, 0.3412), (0, 0, 1), 10, 0.045, 'brida', par=55, nombre='Perno n.° 1 de la caja de dirección')
    # chapa que apoya en el poste del bastidor y recibe las dos patas
    p.prisma(redondear([(0.058, -0.062), (0.022, -0.062), (-0.010, -0.022), (-0.010, 0.022), (0.022, 0.062), (0.058, 0.062)], 0.010), 0.0036, 'acero_negro', marco((x, y_p, 0.3200)), bisel=0.0009, seg=1)
    # tornillo del émbolo y contratuerca
    q = V(x, y_p + 0.004, z) + emb * 0.036
    p.torno([(0.0090, 0), (0.0215, 0), (0.0230, 0.0012), (0.0230, 0.0050), (0.0215, 0.0062), (0.0090, 0.0062)], 'zincado', q + emb * 0.0070, emb, segs=6, cerrado=True)
    p.cil(q, q + emb * 0.0165, 0.0150, 'aluminio', segs=28)
    p.cil(q + emb * 0.0165, q + emb * 0.0172, 0.0060, 'plastico_liso', bisel=0, segs=6)
    # tubo de acero de la cremallera hacia la izquierda
    p.cano((x, -0.110, z), (x, 0.268, z), 0.0212, 0.0180, 'acero_negro', segs=32)
    p.torno([(0.0180, 0.0), (0.0245, 0.0), (0.0252, 0.004), (0.0252, 0.022), (0.0230, 0.026), (0.0180, 0.026)], 'aluminio_fundido', (x, 0.246, z), (0, 1, 0), segs=32, cerrado=True)
    # apoyo izquierdo: goma, abrazadera y soporte de chapa
    ym = 0.226
    p.torno([(0.0211, -0.022), (0.0262, -0.022), (0.0272, -0.018), (0.0272, 0.018), (0.0262, 0.022), (0.0211, 0.022)], 'goma', (x, ym, z), (0, 1, 0), segs=36, cerrado=True)
    om = redondear([(-0.050, -0.0330), (-0.0300, -0.0330), (-0.0275, 0.004), (-0.0190, 0.0225), (0, 0.0300), (0.0190, 0.0225), (0.0275, 0.004), (0.0300, -0.0330), (0.044, -0.0330)], [0, 0.004, 0.02, 0.012, 0.02, 0.012, 0.02, 0.004, 0], 4, cerrado=False)
    _omega(p, om, 0.0032, 0.030, Matrix.Translation((x, ym, z)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), 'zincado')
    p.prisma(redondear([(0.058, -0.046), (-0.018, -0.046), (-0.022, -0.016), (-0.052, -0.012), (-0.052, 0.018), (0.058, 0.018)], 0.008), 0.0036, 'acero_negro', marco((x, ym, z - 0.0370)), bisel=0.0009, huecos=[circulo(0.0055, 16, (0.005, -0.032))])
    p.caja((x, ym, z - 0.0305), (0.040, 0.030, 0.0100), 'acero_negro', 0.003)
    p.tornillo((x - 0.0400, ym, z - 0.0314), (0, 0, 1), 10, 0.030, 'brida', par=55, nombre='Perno n.° 2 de la caja de dirección')
    p.tornillo((x + 0.0370, ym, z - 0.0314), (0, 0, 1), 8, 0.020, 'brida', par=55, nombre='Perno n.° 3 de la caja de dirección')
    # torre: tapa del sensor de par, motor de asistencia y eje estriado
    F = marco_xy(base, V(1, 0, 0), e)
    with p.en(F):
        p.torno([(0, 0.0560), (0.0370, 0.0560), (0.0380, 0.0575), (0.0375, 0.0660), (0.0330, 0.0750), (0.0280, 0.0810), (0.0190, 0.0825), (0.0190, 0.0860), (0.0120, 0.0865), (0, 0.0865)], 'aluminio_fundido', segs=44)
        for k in range(3):
            q = pol(0.0385, 60 + 120 * k)
            p.cil((*q, 0.0560), (*q, 0.0640), 0.0080, 'aluminio_fundido', segs=18)
            p.tornillo((*q, 0.0640), (0, 0, 1), 6, 0.02, 'brida', nombre='Perno de la carcasa del sensor de par')
        p.torno([(0.0100, 0.0860), (0.0190, 0.0860), (0.0200, 0.0870), (0.0170, 0.0900), (0.0100, 0.0910)], 'goma', segs=32, cerrado=True)
        est = [pol(0.0088 if i % 2 else 0.0079, 7.5 * i) for i in range(48)]
        with p.parte('pinon'):
            p.cil((0, 0, 0.0720), (0, 0, 0.0930), 0.0090, 'acero', segs=24)
            p.prisma(est, 0.0300, 'acero', marco((0, 0, 0.1075)), bisel=0.0005, seg=1)
        # sensor de par: tapa plástica plana y ficha
        p.caja((0.0300, 0, 0.0690), (0.0180, 0.0360, 0.0200), 'plastico_negro', 0.004)
        p.prisma(rect(0.024, 0.014, 0.003), 0.0008, 'etiqueta_blanca', marco((0.0392, 0, 0.0690), (1, 0, 0), 90), bisel=0.0002, seg=1)
    # motor de asistencia, horizontal hacia el centro del auto
    m0 = base + e * 0.042
    mo = V(0.22, 1, 0.12).normalized()
    p.torno([(0, 0.010), (0.0290, 0.010), (0.0300, 0.022), (0.0385, 0.026), (0.0395, 0.0285), (0.0395, 0.0330), (0.0360, 0.0350), (0.0350, 0.0370), (0.0350, 0.0890), (0.0335, 0.0935), (0.0290, 0.0960), (0.0130, 0.0965), (0.0120, 0.0990),
             (0, 0.0995)], 'acero_negro', m0, mo, segs=44)
    M = marco(m0, mo)
    for k in range(2):
        q = pol(0.0440, 90 + 180 * k)
        p.cil(M @ V(*q, 0.0255), M @ V(*q, 0.0330), 0.0085, 'acero_negro', segs=18)
        p.caja(M @ V(q[0] * 0.88, q[1] * 0.88, 0.0293), (0.0130, 0.0130, 0.0072), 'acero_negro', 0.001, M.to_3x3(), seg=1)
        p.tornillo(M @ V(*q, 0.0330), mo, 6, 0.022, 'brida', nombre='Perno del motor de asistencia')
    q = M @ V(0, 0, 0.060)
    up = (V(0.4, 0, 1) - mo * V(0.4, 0, 1).dot(mo)).normalized()
    p.caja(q + up * 0.0360, (0.022, 0.018, 0.010), 'plastico_negro', 0.002, marco_xy(q, mo, up).to_3x3())
    conector(p, marco_xy(q + up * 0.0400, mo, up), 0.022, 0.015, 0.024, 'plastico_negro', 2, 0.014, ('cable_negro', 'cable_rojo'))
    # engranajes interiores: cremallera dentada y piñón helicoidal
    with p.parte('cremallera'):
        p.cil((x, -0.286, z), (x, 0.286, z), 0.0125, 'acero_pulido', segs=20)
        for i in range(38):
            p.caja((x + 0.0098, y_p - 0.074 + i * 0.0040, z), (0.0050, 0.0019, 0.0190), 'acero_pulido', 0.0004, Matrix.Rotation(math.radians(18), 3, 'X'), seg=1)
    with p.parte('pinon'):
        with p.en(marco(base - e * 0.018, e)):
            for k in range(8):
                c = [(0.0062 * math.cos(2 * PI * k / 8 + t * 1.0), 0.0062 * math.sin(2 * PI * k / 8 + t * 1.0), t * 0.036) for t in [i / 6 for i in range(7)]]
                p.barrido(circulo(0.0019, 6), c, 'acero')
            p.cil((0, 0, -0.012), (0, 0, 0.070), 0.0058, 'acero', segs=16)
    for s in (1, -1):
        # rótula interior, barra, fuelle, contratuerca y extremo
        r0, r1 = V(x, s * 0.286, z), V(P_DIR.x, s * (P_DIR.y - 0.030), 0.3740)
        d = (r1 - r0).normalized()
        with p.parte('cremallera'):
            p.torno([(0, -0.012), (0.0135, -0.012), (0.0148, -0.008), (0.0148, 0.010), (0.0115, 0.017), (0.0085, 0.019), (0, 0.019)], 'acero_negro', r0, (0, s, 0), segs=24)
        f0, f1 = V(x, s * 0.2660, z), r0 + d * 0.1440
        with p.parte('fuelle_der' if s > 0 else 'fuelle_izq'):
            _fuelle_direccion(p, f0, f1)
        cinta(p, f0 + V(0, s * 0.006, 0), Y, 0.0272, 0.0065, 'zincado', giro=70, tornillo=False)
        pinza(p, f1 - d * 0.004, d, 0.0103, giro=100)
        with p.parte('extremo_der' if s > 0 else 'extremo_izq'):    # nombres del auto ya reflejado
            p.cil(r0 + d * 0.010, r1 - d * 0.052, 0.0072, 'zincado', segs=20)
            p.torno([(0.0072, 0), (0.0088, 0), (0.0088, 0.006), (0.0072, 0.006)], 'zincado', r0 + d * 0.142, d, segs=20, cerrado=True)
            pr = [(0, 0)]
            for i in range(14):
                pr += [(0.0070, 0.0004 + i * 0.0018), (0.0061, 0.0013 + i * 0.0018)]
            pr += [(0.0060, 0.0440), (0, 0.0440)]
            p.torno(pr, 'zincado', r1 - d * 0.070, d, segs=16)
            n = r1 - d * 0.0385
            p.cil(n - d * 0.0110, n, 0.0112, 'zincado', bisel=0.001, segs=6)
            # extremo de dirección: cuerpo forjado, tapa y perno hacia abajo (la contratuerca lleva 45 N·m)
            q = V(P_DIR.x, s * P_DIR.y, 0.3740)
            b = Pieza()
            b.torno([(0, -0.0125), (0.0140, -0.0125), (0.0168, -0.0070), (0.0172, 0.0040), (0.0162, 0.0110), (0, 0.0115)], 'acero_negro', q, segs=32)
            b.cil(n, r1 + d * 0.016, 0.0100, 'acero_negro', 0.0108, segs=20)
            b.caja((r1 + n) / 2, (0.0170, 0.0250, 0.0180), 'acero_negro', 0.003)
            p.fundir(b, 'acero_negro', voxel=0.0011, suave=4, caras=1500)
            p.torno([(0, 0.0134), (0.0110, 0.0132), (0.0135, 0.0118), (0.0140, 0.0100), (0, 0.0100)][::-1], 'zincado', q, segs=28)
            p.torno([(0.0060, -0.0095), (0.0135, -0.0110), (0.0146, -0.0140), (0.0138, -0.0180), (0.0105, -0.0230), (0.0085, -0.0245), (0.0060, -0.0245)], 'goma', q, segs=28, cerrado=True)
            p.torno([(0.0132, -0.0118), (0.0150, -0.0122), (0.0150, -0.0140), (0.0132, -0.0140)], 'zincado', q, segs=28, cerrado=True)
            p.cil(q - V(0, 0, 0.004), V(q.x, q.y, 0.3230), 0.0070, 'zincado', 0.0058, segs=18)
            pr = [(0, 0)]
            for i in range(8):
                pr += [(0.0050, 0.0006 + i * 0.0015), (0.0043, 0.0013 + i * 0.0015)]
            pr += [(0.0042, 0.0128), (0, 0.0130)]
            p.torno(pr, 'zincado', V(q.x, q.y, 0.3232), (0, 0, -1), segs=14)
            p.tornillo((q.x, q.y, 0.3229), (0, 0, -1), 10, 0.02, 'tuerca', par=45, nombre='Tuerca del extremo de la barra de acoplamiento')
    return p


def _fuelle_direccion(p, a, b):
    """Fuelle cónico de la cremallera: collarín grande, once pliegues que se achican y cuello chico."""
    L = (b - a).length
    pr = [(0.0225, 0.0), (0.0268, 0.0), (0.0275, 0.002), (0.0268, 0.012), (0.0250, 0.014)]
    n = 10
    z0, z1 = 0.0150, L - 0.0120
    for i in range(n * 4 + 1):
        t = i / (n * 4)
        r = 0.0290 - 0.0120 * t
        am = 0.0062 - 0.0022 * t
        pr.append((r + am * math.cos(2 * PI * n * t + PI), z0 + (z1 - z0) * t))
    pr += [(0.0100, L - 0.0090), (0.0098, L), (0.0078, L)]
    dentro = [(max(r - 0.0016, 0.0075), h) for r, h in pr[3:-2]][::-1]
    p.torno(pr + dentro[::6], 'goma', a, b - a, segs=24, cerrado=True)


def _omega(p, linea, e, ancho, M, mat):
    """Chapa doblada: línea media abierta con espesor e, extruida 'ancho'."""
    A, B = [], []
    for i, q in enumerate(linea):
        a, b = V(*linea[max(0, i - 1)]), V(*linea[min(len(linea) - 1, i + 1)])
        t = (b - a).normalized()
        n = V(-t.y, t.x)
        A.append((q[0] + n.x * e / 2, q[1] + n.y * e / 2))
        B.append((q[0] - n.x * e / 2, q[1] - n.y * e / 2))
    p.prisma(A + B[::-1], ancho, mat, M, bisel=min(0.0006, e * 0.3), seg=1)


# ------------------------------------------------------------------ línea de escape (1K)
def _brida(p, c, d, x, r, ri, mat, d_bul=0.036, e=0.0085):
    """Brida ovalada de dos agujeros, perpendicular a d, con los agujeros a lo largo de x."""
    con = []
    for k in range(36):
        a = 2 * PI * k / 36
        w = abs(math.cos(a)) ** 3
        con.append(((r * (1 - w) + (d_bul + 0.0115) * w) * math.cos(a), r * 1.02 * math.sin(a) * (1 - 0.35 * w)))
    p.prisma(con, e, mat, marco_xy(c, x, d), bisel=0.0012, seg=1, huecos=[circulo(ri, 28), circulo(0.0056, 10, (d_bul, 0)), circulo(0.0056, 10, (-d_bul, 0))])


def escape(p):
    mt = 'escape_aluminizado'
    # caño n.° 1: brida del catalizador, codo y brida esférica
    br = V(1.600, -0.200, 0.2745)
    con = redondear([(-0.052, -0.050), (0.050, -0.054), (0.054, 0.046), (-0.048, 0.054)], 0.014, 5)
    hq = [(-0.040, -0.039), (0.039, -0.041), (0.042, 0.035), (-0.037, 0.041)]
    p.prisma(con, 0.0095, 'escape_caliente', marco(br), bisel=0.0016, huecos=[circulo(0.0285, 36)] + [circulo(0.0056, 14, q) for q in hq])
    p.torno([(0.0295, 0.0048), (0.0385, 0.0048), (0.0385, 0.0066), (0.0295, 0.0066)], 'junta', br, segs=44, cerrado=True)
    for q in hq:
        p.tornillo(br + V(q[0], q[1], -0.0048), (0, 0, -1), 10, 0.024, 'brida', par=50, nombre='Perno del tubo de escape n.° 1')
    j1 = V(1.445, -0.118, 0.1605)
    dj = V(-0.905, 0.420, -0.03).normalized()
    c1 = [br + V(0, 0, 0.003), br - V(0, 0, 0.030), V(1.588, -0.1900, 0.1950), V(1.540, -0.1620, 0.1625), j1]
    p.tubo(c1, lambda t: 0.0290 - 0.0055 * min(1, t * 2.2), 'escape_caliente', segs=28, paso=0.008)
    soldadura(p, [br + V(0.0290 * math.cos(t), 0.0290 * math.sin(t), -0.0050) for t in [2 * PI * i / 16 for i in range(17)]], 0.0024, 'acero_negro')
    lat = V(0, 0, 1).cross(dj).normalized()
    # el soporte del refuerzo, junto a la brida
    _junta_esferica(p, j1, dj, lat, 'Perno del tubo de escape n.° 2', 43)
    # caño n.° 2: baja por debajo del cárter y del bastidor
    j2 = V(0.815, -0.050, 0.1700)
    dk = V(-1, 0, 0.12).normalized()
    c2 = ruta([j1 + dj * 0.012, V(1.330, -0.0640, 0.1560), V(1.180, -0.0500, 0.1560), V(0.870, -0.0500, 0.1560), j2], 0.09, 8)
    p.barrido(circulo(0.0235, 24), c2, mt)
    for q in (V(1.225, -0.0535, 0.156), V(0.905, -0.050, 0.156)):       # uniones expandidas y soldadas
        p.torno([(0.0232, -0.016), (0.0250, -0.015), (0.0255, -0.012), (0.0255, 0.012), (0.0250, 0.015), (0.0232, 0.016)], mt, q, (1, 0.02, 0), segs=28, cerrado=True)
        soldadura(p, [q + V(-0.0165, 0.0240 * math.cos(t), 0.0240 * math.sin(t)) for t in [2 * PI * i / 14 for i in range(15)]], 0.0019, 'escape_caliente')
    _junta_esferica(p, j2, dk, V(0, 1, 0), 'Perno del tubo central de escape', 43)
    # tubo central con resonador
    r0, r1 = V(0.200, -0.050, 0.2050), V(-0.250, -0.050, 0.2050)
    p.barrido(circulo(0.0220, 24), ruta([j2 + dk * 0.012, V(0.700, -0.0500, 0.1900), V(0.620, -0.0500, 0.2050), r0 - V(0.02, 0, 0)], 0.20, 5), mt)
    pr = [(0.0215, 0.0), (0.0228, 0.0), (0.0240, 0.012), (0.0300, 0.026), (0.0480, 0.048), (0.0540, 0.058), (0.0552, 0.064), (0.0552, 0.386), (0.0540, 0.392), (0.0480, 0.402), (0.0300, 0.424), (0.0240, 0.438), (0.0228, 0.450), (0.0215, 0.450)]
    p.torno(pr, mt, r0, (-1, 0, 0), segs=44)
    for h in (0.060, 0.390):                              # engarce de las tapas
        p.torno([(0.0545, -0.003), (0.0568, -0.002), (0.0568, 0.002), (0.0545, 0.003)], mt, r0 - V(h, 0, 0), (1, 0, 0), segs=44, cerrado=True)
    p.caja(r0 + V(-0.225, 0, -0.0550), (0.300, 0.0070, 0.0022), mt, 0.0008, seg=1)        # costura longitudinal
    for q, d in ((r0 + V(0.001, 0, 0), 1), (r1 - V(0.001, 0, 0), -1)):
        soldadura(p, [q + V(0, 0.0226 * math.cos(t), 0.0226 * math.sin(t)) for t in [2 * PI * i / 14 for i in range(15)]], 0.0019, 'escape_caliente')
    # tramo hacia el lado derecho, junto al tanque, y por encima de la viga
    j3 = V(-1.2620, -0.3740, 0.3000)
    c3 = ruta([r1 + V(0.02, 0, 0), V(-0.360, -0.0500, 0.1980), V(-0.545, -0.4280, 0.1950), V(-0.800, -0.4320, 0.1980), V(-0.935, -0.4180, 0.3540), V(-1.080, -0.3680, 0.3540), V(-1.190, -0.3740, 0.3000), j3], 0.110, 6)
    p.barrido(circulo(0.0210, 24), c3, mt)
    _brida(p, j3, X, Y, 0.0300, 0.0205, 'escape_caliente', 0.0360, 0.0080)
    _brida(p, j3 - V(0.0105, 0, 0), X, Y, 0.0300, 0.0205, 'escape_caliente', 0.0360, 0.0080)
    p.torno([(0.0205, -0.0065), (0.0275, -0.0065), (0.0275, -0.0040), (0.0205, -0.0040)], 'junta', j3, (1, 0, 0), segs=32, cerrado=True)
    for s in (1, -1):
        p.tornillo(j3 + V(0.0040, s * 0.036, 0), X, 10, 0.03, 'brida', par=60, nombre='Unión del silenciador')
        p.tornillo(j3 + V(-0.0145, s * 0.036, 0), -X, 10, 0.01, 'tuerca_brida', par=60, nombre='Tuerca del silenciador')
    # silenciador trasero ovalado, a lo largo del auto: entre el pozo del auxilio y el larguero derecho
    ce = V(-1.505, -0.3880, 0.2680)
    a_, b_ = 0.0700, 0.0650                               # semiejes en Y y en Z
    L = 0.1750                                            # semilargo

    def oval(f, dx, n=44):
        s = []
        for i in range(n):
            t = 2 * PI * i / n
            c, d = math.cos(t), math.sin(t)
            k = (abs(c) ** 2.5 + abs(d) ** 2.5) ** (-1 / 2.5)
            s.append((ce.x + dx, ce.y + (a_ + f) * k * c, ce.z + (b_ + f) * k * d))
        return s
    punta = [(-0.030, L - 0.0065), (-0.012, L - 0.0040), (-0.004, L), (0.0010, L + 0.0050), (0.0040, L + 0.0050), (0.0040, L - 0.0040), (0.0, L - 0.0060), (0.0, L - 0.060)]
    p.loft([oval(f, dx) for f, dx in punta] + [oval(f, -dx) for f, dx in punta[::-1]], mt)
    for dx in (-0.085, 0.0, 0.085):                       # cordones embutidos del cuerpo
        p.loft([oval(-0.001, dx - 0.007), oval(0.0022, dx - 0.003), oval(0.0022, dx + 0.003), oval(-0.001, dx + 0.007)], mt, tapas=False)
    fr, at = ce.x + L - 0.0065, ce.x - L + 0.0065         # planos de las dos tapas
    p.barrido(circulo(0.0210, 24), ruta([j3 - V(0.012, 0, 0), j3 - V(0.030, 0, 0.004), V(fr - 0.012, -0.3820, 0.2860)], 0.05, 4), mt)
    p.barrido(circulo(0.0170, 24), [V(at + 0.012, -0.3830, 0.2690), V(-1.735, -0.3830, 0.2690), V(-1.790, -0.3830, 0.2690)], mt)
    for q, x, r in ((V(0, -0.3820, 0.2865), fr, 0.0222), (V(0, -0.3830, 0.2690), at, 0.0182)):
        soldadura(p, [V(x, q.y + r * math.cos(t), q.z + r * math.sin(t)) for t in [2 * PI * i / 14 for i in range(15)]], 0.0022, 'escape_caliente')
    # puntera cromada: sale por el rebaje del paragolpes (y = -0.383)
    p.torno([(0.0172, 0.0), (0.0188, 0.0), (0.0205, 0.008), (0.0212, 0.016), (0.0212, 0.078), (0.0222, 0.0810), (0.0222, 0.0832), (0.0210, 0.0838), (0.0196, 0.0800), (0.0196, 0.014), (0.0172, 0.005)], 'cromo',
            V(-1.752, -0.3830, 0.2690), (-1, 0, 0), segs=36, cerrado=True)
    # colgadores: varillas soldadas y soportes de goma
    var = [([V(0.795, -0.0600, 0.186), V(0.795, -0.070, 0.200), V(0.795, -0.070, 0.222), V(0.772, -0.070, 0.222)], V(0.772, -0.070, 0.222), X),
           ([V(-0.360, -0.075, 0.212), V(-0.360, -0.060, 0.235), V(-0.385, -0.050, 0.240)], V(-0.385, -0.050, 0.240), X),
           ([V(-1.215, -0.365, 0.316), V(-1.215, -0.335, 0.340), V(-1.240, -0.335, 0.348)], V(-1.240, -0.335, 0.348), X),
           ([V(fr - 0.004, -0.4200, 0.290), V(-1.305, -0.4150, 0.320), V(-1.305, -0.395, 0.352), V(-1.325, -0.395, 0.352)], V(-1.325, -0.395, 0.352), X),
           ([V(at + 0.004, -0.3720, 0.324), V(-1.690, -0.3720, 0.345), V(-1.675, -0.3720, 0.352), V(-1.650, -0.3720, 0.352)], V(-1.650, -0.3720, 0.352), X)]
    for pts, q, d in var:
        p.barrido(circulo(0.0048, 10), ruta(pts, 0.014, 3), 'acero_negro')
        q = V(*q)
        p.esfera(q, 0.0068, 'acero_negro', 10)
        cq = q + Z * 0.0150 + (V(*pts[-2]) - q).normalized() * 0.0110
        p.prisma(redondear([(-0.018, -0.027), (0.018, -0.027), (0.015, 0.027), (-0.015, 0.027)], 0.013, 4), 0.0165, 'goma', marco_xy(cq, (0, 1, 0), (1, 0, 0)), bisel=0.0020, seg=1,
                 huecos=[circulo(0.0050, 12, (0, -0.0150)), circulo(0.0056, 12, (0, 0.0150)), rect(0.017, 0.0050, 0.0022)])
        # gancho de la carrocería: varilla que atraviesa la goma y chapita soldada al piso
        p.cil(cq + V(-0.0140, 0, 0.0150), cq + V(0.0170, 0, 0.0150), 0.0054, 'acero_negro', segs=12)
        p.barrido(circulo(0.0050, 10), ruta([cq + V(0.0160, 0, 0.0150), cq + V(0.0230, 0, 0.0150), cq + V(0.0230, 0, 0.0400)], 0.006, 3), 'acero_negro')
        p.prisma(rect(0.030, 0.024, 0.006), 0.0025, 'acero_negro', marco(cq + V(0.0230, 0, 0.0400)), bisel=0.0006, seg=1)
    # aislador térmico del piso (pieza 25), sobre el resonador: chapa con estampados en X
    _aislador(p, V(-0.025, -0.0400, 0.2650), 0.420, 0.150)


def _junta_esferica(p, c, d, lat, nombre, par):
    """Unión articulada: dos bridas, anillo de estanqueidad cónico y dos pernos con resorte."""
    _brida(p, c, d, lat, 0.0310, 0.0235, 'escape_caliente', 0.0400, 0.0080)
    _brida(p, c + d * 0.0200, d, lat, 0.0340, 0.0290, 'escape_caliente', 0.0400, 0.0070)
    p.torno([(0.0236, 0.0030), (0.0330, 0.0050), (0.0325, 0.0100), (0.0290, 0.0165), (0.0236, 0.0180)], 'junta', c, d, segs=36, cerrado=True)
    p.torno([(0.0235, 0.0110), (0.0265, 0.0130), (0.0300, 0.0180), (0.0330, 0.0205), (0.0310, 0.0225), (0.0280, 0.0205), (0.0235, 0.0165)], 'escape_caliente', c, d, segs=36, cerrado=True)
    for s in (1, -1):
        q = c + lat * (s * 0.040)
        p.cil(q - d * 0.034, q + d * 0.028, 0.0043, 'zincado', segs=12)
        p.resorte(q - d * 0.0040, q - d * 0.0310, 0.0078, 0.0014, 4.6, 'zincado', segs=6, n=44)
        p.torno([(0.0043, 0), (0.0100, 0), (0.0100, 0.0018), (0.0043, 0.0018)], 'zincado', q - d * 0.0328, d, segs=18, cerrado=True)
        p.tornillo(q - d * 0.0328, -d, 8, 0.02, 'brida', par=par, nombre=nombre)


def _aislador(p, c, L, W):
    """Pantalla térmica: chapa ondulada en malla, con nervios en X, bordes plegados y cuatro ojales."""
    nx, ny = 32, 16
    v = []
    for cara in (0, 1):
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = L * (i / nx - 0.5), W * (j / ny - 0.5)
                u, w = abs(x) / (L / 2), abs(y) / (W / 2)
                z = 0.030 * (1 - w ** 2.6) - 0.006
                nervio = 0.0
                if u < 0.86 and w < 0.82:
                    for s in (1, -1):
                        k = abs(x / L - s * y / W * 0.98)
                        nervio = max(nervio, 1 - (k / 0.050) ** 2)
                z += 0.0042 * max(0, nervio) ** 0.6 if nervio > 0 else 0
                if u > 0.955 or w > 0.93:
                    z -= 0.0022
                v.append((x, y, z - cara * 0.0010))
    f = []
    m = (nx + 1) * (ny + 1)

    def ix(i, j, k):
        return k * m + i * (ny + 1) + j
    for i in range(nx):
        for j in range(ny):
            f.append((ix(i, j, 0), ix(i + 1, j, 0), ix(i + 1, j + 1, 0), ix(i, j + 1, 0)))
            f.append((ix(i, j, 1), ix(i, j + 1, 1), ix(i + 1, j + 1, 1), ix(i + 1, j, 1)))
    for i in range(nx):
        f.append((ix(i, 0, 0), ix(i, 0, 1), ix(i + 1, 0, 1), ix(i + 1, 0, 0)))
        f.append((ix(i, ny, 0), ix(i + 1, ny, 0), ix(i + 1, ny, 1), ix(i, ny, 1)))
    for j in range(ny):
        f.append((ix(0, j, 0), ix(0, j + 1, 0), ix(0, j + 1, 1), ix(0, j, 1)))
        f.append((ix(nx, j, 0), ix(nx, j, 1), ix(nx, j + 1, 1), ix(nx, j + 1, 0)))
    with p.en(Matrix.Translation(c)):
        p.agregar(v, f, 'aluminio')
        for sx in (1, -1):
            for sy in (1, -1):
                q = V(sx * (L / 2 - 0.014), sy * (W / 2 - 0.012), -0.006)
                p.torno([(0.0040, -0.0016), (0.0110, -0.0016), (0.0110, 0.0040), (0.0040, 0.0040)], 'zincado', q, segs=20, cerrado=True)
                p.tornillo(q - V(0, 0, 0.0016), (0, 0, -1), 6, 0.014, 'tuerca_brida', par=10, nombre='Tuerca del aislador térmico')


# ------------------------------------------------------------------ tanque de combustible (1G)
TX, TY = -0.757, 0.020                                    # centro del tanque


def tanque(p):
    # dos medias cáscaras embutidas, con escalones, nervios y fondo inclinado
    b = Pieza()
    b.caja((TX, TY, 0.2360), (0.300, 0.786, 0.150), 'acero_negro', 0.034, seg=4)
    b.caja((TX, TY, 0.3150), (0.258, 0.700, 0.030), 'acero_negro', 0.012, seg=3)
    b.caja((TX, TY - 0.010, 0.1580), (0.240, 0.640, 0.020), 'acero_negro', 0.008, seg=3)
    for y in (-0.300, -0.225, 0.300):                     # nervios de arriba y de abajo
        b.caja((TX, TY + y, 0.3300), (0.230, 0.024, 0.022), 'acero_negro', 0.007)
    for y in (-0.180, 0.0, 0.180):
        b.caja((TX, TY + y, 0.1480), (0.200, 0.026, 0.022), 'acero_negro', 0.007)
    c = Pieza()
    c.caja((TX, TY + 0.130, 0.3370), (0.200, 0.200, 0.026), 'acero_negro', 0.010)           # rebaje de la bomba
    c.caja((TX - 0.010, TY - 0.262, 0.3330), (0.130, 0.034, 0.012), 'acero_negro', 0.004)
    b2 = Pieza().fundir(b, 'acero_negro', voxel=0.0050, suave=1, caras=8000)
    p.fundir(Pieza().booleana(b2, c), 'acero_negro', voxel=0.0040, suave=3, caras=4700)
    # pestaña soldada del contorno con sus orejas
    con = rect(0.330, 0.816, 0.050, 6, c=(TX, TY))
    p.prisma(con, 0.0030, 'acero_negro', marco((0, 0, 0.2360)), bisel=0.0008, seg=1, huecos=[rect(0.284, 0.770, 0.036, 6, c=(TX, TY))])
    lz = [V(*q, 0.2378) for q in rect(0.310, 0.796, 0.044, 6, c=(TX, TY))]
    soldadura(p, lz + [lz[0]], 0.0012, 'acero_estampado', 0.018)
    # módulo de la bomba
    q = V(TX, TY + 0.130, 0.3245)
    p.torno([(0.0, 0.0), (0.0640, 0.0), (0.0650, 0.0010), (0.0650, 0.0032), (0.0, 0.0032)], 'junta', q, segs=48)
    a = Pieza().torno([(0.0, 0.0032), (0.0635, 0.0032), (0.0640, 0.0040), (0.0640, 0.0068), (0.0625, 0.0080), (0.0470, 0.0080), (0.0455, 0.0098), (0.0, 0.0098)], 'plastico_negro', q, segs=56)
    p.sumar(a)
    p.torno([(0.0490, 0.0080), (0.0620, 0.0080), (0.0620, 0.0096), (0.0490, 0.0096)], 'zincado', q, segs=56, cerrado=True)
    for k in range(8):
        p.tornillo(q + V(*pol(0.0556, 22.5 + 45 * k), 0.0096), (0, 0, 1), 5, 0.012, 'brida', par=11, nombre='Perno de la bomba de combustible')
    p.torno([(0, 0.0098), (0.0125, 0.0098), (0.0125, 0.0150), (0.0060, 0.0160), (0.0052, 0.0190), (0.0052, 0.0300), (0, 0.0300)], 'plastico_negro', q + V(0.018, -0.018, 0), segs=20)
    p.torno([(0, 0.0098), (0.0140, 0.0098), (0.0140, 0.0160), (0.0125, 0.0190), (0, 0.0195)], 'plastico_blanco', q + V(-0.022, 0.012, 0), segs=24)          # válvula de alivio
    conector(p, marco_xy(q + V(0.010, 0.026, 0.0100), (1, 0.4, 0), (0, 0, 1)), 0.024, 0.014, 0.022, 'plastico_blanco', 4, 0.010, ('cable_rojo', 'cable_negro', 'cable_amarillo', 'cable_azul'))
    # adentro: vaso, motor de la bomba, filtro, varillas con resorte y aforador
    p.torno([(0, 0), (0.0480, 0), (0.0490, 0.002), (0.0490, 0.100), (0.0465, 0.100), (0.0465, 0.004), (0, 0.004)], 'plastico_natural', q - V(0, 0, 0.1660), segs=40)
    p.cil(q + V(0.008, 0.006, -0.155), q + V(0.008, 0.006, -0.045), 0.0190, 'acero_pulido', segs=28)
    p.cil(q + V(0.008, 0.006, -0.045), q + V(0.008, 0.006, -0.028), 0.0165, 'plastico_negro', segs=24)
    for s in (1, -1):
        p.cil(q + V(-0.030, s * 0.026, -0.120), q + V(-0.030, s * 0.026, 0), 0.0036, 'acero_pulido', segs=12)
        p.resorte(q + V(-0.030, s * 0.026, -0.064), q + V(-0.030, s * 0.026, -0.002), 0.0062, 0.0007, 9, 'acero_pulido', segs=5, n=70)
    corrugado(p, [q + V(0.008, 0.006, -0.028), q + V(0.016, -0.006, -0.014), q + V(0.018, -0.018, 0.0)], 0.0055, segs=10)
    p.caja(q + V(0.0, -0.0535, -0.100), (0.026, 0.008, 0.040), 'plastico_blanco', 0.002)
    p.caja(q + V(0.0, -0.0580, -0.095), (0.018, 0.0016, 0.022), 'placa_circuito', 0.0004, seg=1)
    p.tubo([q + V(0, -0.060, -0.100), q + V(-0.004, -0.064, -0.096), q + V(-0.050, -0.130, -0.085), q + V(-0.060, -0.165, -0.080), q + V(-0.060, -0.185, -0.080)], 0.0013, 'acero_pulido', segs=8, paso=0.006)
    p.caja(q + V(-0.060, -0.190, -0.080), (0.022, 0.044, 0.016), 'plastico_negro', 0.004)
    # flejes: por debajo, con las puntas dobladas y atornilladas a la carrocería
    for y in (-0.235, 0.262):
        z = 0.1500
        lin = [(0.212, 0.334), (0.188, 0.334), (0.1795, 0.300), (0.1770, 0.190), (0.150, z - 0.0020), (0.0, z - 0.0100), (-0.150, z - 0.0020), (-0.1770, 0.190), (-0.1795, 0.300), (-0.188, 0.334), (-0.212, 0.334)]
        lin = [(a_ * 0.870, b_) for a_, b_ in lin]
        lin = redondear(lin, [0, 0.006, 0.02, 0.030, 0.045, 0, 0.045, 0.030, 0.02, 0.006, 0], 5, cerrado=False)
        _omega(p, lin, 0.0024, 0.034, Matrix.Translation((TX, TY + y, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), 'acero_negro')
        for s in (1, -1):
            p.tornillo((TX + s * 0.1755, TY + y, 0.3328), (0, 0, -1), 10, 0.025, 'brida', par=50, nombre='Perno del tanque de combustible')
    # protector del lado del escape
    lin = redondear([(-0.402, 0.318), (-0.396, 0.238), (-0.394, 0.180), (-0.352, 0.1440), (-0.262, 0.1385)], [0, 0.03, 0.03, 0.03, 0], 5, cerrado=False)
    _omega(p, lin, 0.0012, 0.210, Matrix.Translation((TX + 0.030, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), 'aluminio')
    for dx in (-0.075, 0.0, 0.075):
        p.tubo([(TX + 0.030 + dx, -0.3990, 0.290), (TX + 0.030 + dx, -0.3965, 0.235), (TX + 0.030 + dx, -0.3930, 0.190)], 0.0030, 'aluminio', segs=8, paso=0.012)
    for dx in (-0.085, 0.085):
        p.tornillo((TX + 0.030 + dx, -0.3010, 0.1385), (0, 0, -1), 6, 0.012, 'brida', nombre='Tornillo del protector del tanque')
    # boca de carga: válvula, manguera, tubo de acero, respiradero y tapa con cordón
    q0 = V(-0.862, 0.4120, 0.2800)
    p.cil(V(-0.852, 0.385, 0.2780), q0, 0.0235, 'acero_negro', segs=28)
    n = [q0, V(-0.900, 0.4600, 0.3050), V(-0.950, 0.4900, 0.3750), V(-0.978, 0.4950, 0.4500)]
    corr = suavizar([q0 - V(-0.012, 0.016, 0.002)] + n[:3], 0.010)
    p.barrido(circulo(0.0262, 28), corr, 'goma_manguera')
    cinta(p, V(*corr[2]), V(*corr[3]) - V(*corr[1]), 0.0262, 0.011, 'zincado', giro=30)
    cinta(p, V(*corr[-3]), V(*corr[-1]) - V(*corr[-4]), 0.0262, 0.011, 'zincado', giro=30)
    # concéntrica con el alojamiento de la tapa de combustible (estructura.tapa_hueco): el caño pasa por el manguito y el aro asoma en el fondo
    db = V(-0.1590, 0.9778, 0.1362).normalized()
    boca = V(-1.3480, 0.8003, 0.8510) - db * 0.0238
    cu = ruta([V(*corr[-5]), V(-0.978, 0.4950, 0.4300), V(-0.985, 0.5050, 0.6600), V(-1.185, 0.5600, 0.7350), boca - db * 0.150, boca - db * 0.0190], 0.075, 6)
    p.barrido(circulo(0.0200, 36), cu, 'acero_negro')
    # respiradero paralelo
    vt = ruta([V(-0.800, 0.380, 0.3150), V(-0.810, 0.4300, 0.3300), V(-0.930, 0.4500, 0.3850), V(-0.950, 0.4680, 0.4500), V(-0.955, 0.4850, 0.6900), V(-1.195, 0.5480, 0.7650), boca - db * 0.150 + V(0.028, -0.004, 0.020), boca - db * 0.085 + V(0.012, 0, 0.009)], 0.045, 5)
    p.barrido(circulo(0.0075, 14), vt[:12], 'goma_manguera')
    p.barrido(circulo(0.0062, 14), vt[10:], 'acero_negro')
    pinza(p, vt[1], vt[2] - vt[1], 0.0075)
    pinza(p, vt[10], vt[11] - vt[9], 0.0076)
    with p.en(marco(boca, db)):
        p.torno([(0.0185, -0.020), (0.0202, -0.020), (0.0202, -0.0045), (0.0275, -0.0035), (0.0285, -0.0020), (0.0275, -0.0005), (0.0200, -0.0005), (0.0185, -0.0020)], 'zincado', segs=36, cerrado=True)
        con = []
        for i in range(48):
            t = 2 * PI * i / 48
            con.append(((0.0400 + 0.0075 * math.cos(3 * t)) * math.cos(t), (0.0400 + 0.0075 * math.cos(3 * t)) * math.sin(t)))
        p.prisma(con, 0.0024, 'zincado', marco((0, 0, -0.0520)), bisel=0.0005, huecos=[circulo(0.0207, 32)] + [circulo(0.0030, 10, pol(0.0415, 120 * i)) for i in range(3)])
        p.prisma(con, 0.0028, 'goma', marco((0, 0, -0.0495)), bisel=0.0005, huecos=[circulo(0.0207, 32)])
        for i in range(3):
            p.tornillo((*pol(0.0415, 120 * i), -0.0465), (0, 0, 1), 5, 0.012, 'phillips', nombre='Tornillo de la boca de carga')
        # tapa a rosca con agarre y texto
        p.torno([(0, -0.018), (0.0165, -0.018), (0.0180, -0.016), (0.0180, 0.0008), (0.0280, 0.0008), (0.0292, 0.0020), (0.0292, 0.0085), (0.0278, 0.0100), (0, 0.0106)], 'plastico_negro', segs=44)
        for i in range(20):
            with p.en(girar(18 * i)):
                p.caja((0.0293, 0, 0.0052), (0.0014, 0.0032, 0.0062), 'plastico_negro', 0.0005, seg=1)
        p.caja((0, 0, 0.0106), (0.0480, 0.0100, 0.0040), 'plastico_negro', 0.0022)
        p.torno([(0.0190, -0.0004), (0.0260, -0.0004), (0.0260, 0.0009), (0.0190, 0.0009)], 'goma', segs=36, cerrado=True)
        p.texto('FUEL', 0.0060, 'impreso_naranja', marco((0, 0.0160, 0.0106)), 0.0006)
        p.texto('UNLEADED ONLY', 0.0032, 'impreso_blanco', marco((0, -0.0140, 0.0106)), 0.0006)
        # cordón de la tapa, recogido sobre el fondo cónico del alojamiento
        p.tubo([(0.0288, 0, 0.0050), (0.0370, 0.0060, 0.0085), (0.0420, -0.0080, 0.0095), (0.0380, -0.0230, 0.0095), (0.0320, -0.0310, 0.0095)], 0.0014, 'plastico_negro', segs=8, paso=0.006)
    # líneas del piso: alimentación y vapor, con acople rápido, grampas y subida al motor
    s0 = V(TX + 0.018, TY + 0.112, 0.3545)
    ali = [s0, s0 + V(0, 0, 0.0145), V(-0.665, 0.1320, 0.3690), V(-0.620, 0.1080, 0.3480), V(-0.545, 0.1080, 0.2700), V(-0.470, 0.1080, 0.2300), V(-0.420, 0.1080, 0.2240), V(0.862, 0.1080, 0.2240), V(0.918, 0.1080, 0.2800), V(0.948, 0.1080, 0.3300), V(0.948, 0.1080, 0.4050), V(0.974, 0.1080, 0.4400), V(0.974, 0.1080, 0.5350), V(0.990, 0.0980, 0.5640), V(0.990, 0.0440, 0.5800), V(0.973, 0.0360, 0.6100), V(0.973, 0.0360, 0.6800), V(1.007, 0.0420, 0.7150), V(1.010, 0.0880, 0.7480), V(0.997, 0.0830, 0.7900),
           V(1.010, 0.0700, 0.7900)]
    caneria(p, ali[2:], 0.0040, 'zincado', 0.035, 12, 5)
    corrugado(p, [ali[0] - V(0, 0, 0.006), ali[0] + V(0.004, 0.001, 0.010), V(-0.715, 0.1325, 0.3690), V(-0.698, 0.1320, 0.3690)], 0.0062, 'plastico_negro', 0.0042, 10)
    p.caja((-0.678, 0.1320, 0.3690), (0.040, 0.016, 0.0150), 'plastico_verde', 0.0035)
    p.cil((-0.702, 0.1320, 0.3690), (-0.652, 0.1320, 0.3690), 0.0066, 'plastico_negro', segs=16)
    vap = [V(TX - 0.022, TY + 0.142, 0.3420), V(TX - 0.022, TY + 0.142, 0.3650), V(TX + 0.050, 0.1700, 0.3690), V(-0.665, 0.1500, 0.3690), V(-0.618, 0.1205, 0.3480), V(-0.543, 0.1205, 0.2700), V(-0.468, 0.1205, 0.2300), V(-0.420, 0.1205, 0.2240), V(0.862, 0.1205, 0.2240), V(0.918, 0.1205, 0.2800), V(0.948, 0.1205, 0.3300), V(0.948, 0.1205, 0.3950), V(0.974, 0.1205, 0.4300), P_CAPS]
    caneria(p, vap[3:], 0.0036, 'zincado', 0.035, 12, 5)
    p.tubo(vap[:4], 0.0062, 'goma_manguera', segs=12, paso=0.009)
    pinza(p, V(-0.676, 0.1545, 0.3690), X, 0.0063)
    p.cil(ali[-1], ali[-1] + V(0.022, -0.016, 0), 0.0064, 'plastico_negro', segs=16)
    p.caja(ali[-1] + V(0.012, -0.0088, 0), (0.018, 0.015, 0.0150), 'plastico_verde', 0.003, girar(-36).to_3x3())
    for x in (0.640, 0.360, 0.080, -0.200, -0.390):
        clip_canos(p, V(x, 0.11425, 0.2240), X, Z, 2, 0.0125, r=0.0040)
    clip_canos(p, V(0.9480, 0.1140, 0.365), Z, V(-1, 0, 0), 2, 0.0125, r=0.0040)
    clip_canos(p, V(0.9730, 0.0360, 0.650), Z, V(-1, 0, 0), 1, 0.0125, r=0.0040)


# ------------------------------------------------------------------ canister de vapores (1B)
def canister(p):
    c = V(1.1500, 0.3780, 0.600)                          # delante del servofreno, debajo de la bomba
    # cuerpo ovalado de plástico: D con cara plana, reborde de la tapa inferior y ganchos
    def seccion(f, z):
        s = []
        for i in range(48):
            t = 2 * PI * i / 48
            a, b = math.cos(t), math.sin(t)
            k = (abs(a) ** 3 + abs(b) ** 3) ** (-1 / 3)
            s.append((c.x + (0.0520 + f) * k * a, c.y + (0.0400 + f) * k * b, z))
        return s
    z0 = 0.5150
    p.loft([seccion(-0.004, z0), seccion(0.0015, z0 + 0.003), seccion(0.0030, z0 + 0.006), seccion(0.0030, z0 + 0.018), seccion(0.0012, z0 + 0.0205), seccion(0.0, z0 + 0.0215), seccion(-0.0010, z0 + 0.140), seccion(0.0016, z0 + 0.1410),
            seccion(0.0016, z0 + 0.1470), seccion(-0.0020, z0 + 0.1500), seccion(-0.0100, z0 + 0.1515)], 'plastico_negro')
    for k in range(5):                                    # nervios verticales de la cara delantera
        costillas(p, marco_xy((c.x + 0.0510, c.y - 0.016 + k * 0.008, z0 + 0.080), (0, 0, 1), (1, 0, 0)), 0.100, 0.0030, 0.0022, 'plastico_negro')
    etiqueta(p, marco_xy((c.x, c.y - 0.0397, z0 + 0.092), (1, 0, 0), (0, -1, 0)), 0.052, 0.034, [('EVAP', 0.0085, 0, 0.0070), ('CHARCOAL CANISTER', 0.0036, 0, -0.0030), ('DO NOT DISCARD', 0.0028, 0, -0.0095)])
    zt = z0 + 0.1512
    # tapa con cámara y tres picos: tanque, purga y aire
    p.torno([(0, 0), (0.0250, 0), (0.0250, 0.006), (0.0235, 0.0080), (0.0150, 0.0085), (0.0140, 0.0150), (0.0120, 0.0175), (0, 0.0180)], 'plastico_negro', (c.x + 0.004, c.y, zt), segs=32)
    pic = [(V(c.x - 0.034, c.y + 0.006, zt), 'tanque'), (V(c.x + 0.036, c.y - 0.012, zt), 'purga'), (V(c.x + 0.032, c.y + 0.020, zt), 'aire')]
    for q, _ in pic:
        p.torno([(0, 0), (0.0100, 0), (0.0095, 0.0030), (0.0052, 0.0045), (0.0052, 0.0190), (0.0062, 0.0205), (0.0062, 0.0225), (0.0045, 0.0250), (0, 0.0250)], 'plastico_negro', q, segs=20)
    # soporte de chapa y perno
    lin = []
    for s in seccion(0.0016, 0):
        lin.append((s[0], s[1]))
    p.prisma(lin, 0.0160, 'zincado', marco((0, 0, z0 + 0.055)), bisel=0.0004, seg=1, huecos=[[(s[0], s[1]) for s in seccion(-0.0002, 0)]])
    yb = c.y + 0.0428                                     # pata de chapa: baja de la banda y apoya en el larguero
    _omega(p, redondear([(yb, z0 + 0.062), (yb, 0.5025), (yb + 0.044, 0.5025)], [0, 0.005, 0], 4, cerrado=False), 0.0022, 0.030, Matrix.Translation((c.x, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), 'zincado')
    p.tornillo((c.x, yb + 0.028, 0.5036), (0, 0, 1), 6, 0.016, 'brida', nombre='Perno del soporte del canister')
    # mangueras: al tanque (baja al piso) y a la válvula de purga
    a = pic[0][0] + V(0, 0, 0.012)
    t = [a, a + V(0, 0, 0.018), a + V(-0.014, -0.012, 0.030), V(1.0750, 0.3350, 0.6700), V(1.0250, 0.2250, 0.5900), V(0.9950, 0.1650, 0.5350), V(0.9780, 0.1280, 0.4950), P_CAPS + V(0.0010, 0, 0.006)]
    p.tubo(t, 0.0064, 'goma_manguera', segs=12, paso=0.011)
    pinza(p, a + V(0, 0, 0.005), Z, 0.0065, giro=200)
    pinza(p, P_CAPS + V(0.0010, 0.0, 0.016), V(0.05, 0.10, 1), 0.0065, giro=90)
    a = pic[1][0] + V(0, 0, 0.012)
    t = [a, a + V(0, 0, 0.016), a + V(0.004, -0.016, 0.028), V(1.150, 0.310, 0.708), V(1.080, 0.240, 0.714), V(1.030, 0.165, 0.778), V(1.020, 0.120, 0.812), V(1.022, 0.040, 0.818), V(1.030, -0.020, 0.810), V(1.075, -0.085, 0.780), V(1.112, -0.100, 0.735), V(1.115, -0.101, 0.712)]
    p.tubo(t, 0.0058, 'goma_manguera', segs=12, paso=0.011)
    pinza(p, a + V(0, 0, 0.005), Z, 0.0059, giro=-60)
    pinza(p, t[-1] + V(0, 0, 0.008), Z, 0.0059, giro=-60)
    p.torno([(0, 0), (0.0062, 0), (0.0080, 0.006), (0.0080, 0.016), (0.0045, 0.020), (0, 0.020)], 'goma', pic[2][0] + V(0, 0, 0.014), segs=16)       # filtro de aire del pico libre



# ------------------------------------------------------------------ aire acondicionado y calefacción (7A y 7B)
P_COND_ALTA = V(1.7740, -0.3800, 0.6000)                  # entrada del condensador (descarga del compresor)
P_COND_LIQ = V(1.7740, 0.3750, 0.3560)                    # salida de líquido
P_COMP_ALTA = V(1.5850, -0.2700, 0.4130)                  # bocas del compresor: descarga y succión
P_COMP_BAJA = V(1.5850, -0.3300, 0.4130)


def condensador(p):
    x = 1.7880                                            # entre el radiador y el refuerzo del paragolpes
    # núcleo: tubos planos y aletas onduladas entre dos colectores verticales
    y0, y1, z0, z1 = -0.3360, 0.3360, 0.3240, 0.6400
    n = 30
    paso = (z1 - z0) / n
    p.caja((x, 0, (z0 + z1) / 2), (0.0120, y1 - y0, z1 - z0 - 0.004), 'radiador_aleta', 0, seg=1)
    for i in range(n + 1):
        z = z0 + i * paso
        p.prisma([(-0.0080, -0.0009), (0.0080, -0.0009), (0.0086, 0), (0.0080, 0.0009), (-0.0080, 0.0009), (-0.0086, 0)], y1 - y0, 'aluminio',
                 Matrix.Translation((x, 0, z)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), bisel=0)
    for z in (z0 - 0.0050, z1 + 0.0050):                  # placas laterales plegadas
        p.caja((x, 0, z), (0.0190, y1 - y0 + 0.004, 0.0022), 'aluminio', 0.0006, seg=1)
        for s in (1, -1):
            p.caja((x + s * 0.0090, 0, z + (0.0025 if z < 0.4 else -0.0025)), (0.0014, y1 - y0, 0.0060), 'aluminio', 0.0004, seg=1)
    for s in (1, -1):
        y = s * 0.3450
        p.torno([(0, 0.309), (0.0100, 0.309), (0.0114, 0.312), (0.0114, 0.652), (0.0100, 0.655), (0, 0.655)], 'aluminio', (x, y, 0), segs=26)
        for z in (0.318, 0.420, 0.646):
            p.torno([(0.0113, -0.003), (0.0124, -0.002), (0.0124, 0.002), (0.0113, 0.003)], 'aluminio', (x, y, z), segs=26, cerrado=True)
        for z, d in ((z1 + 0.006, 1), (z0 - 0.006, -1)):  # espigas y ménsulas de montaje con goma
            q = V(x, s * 0.2300, z)
            p.prisma(redondear([(-0.016, 0), (0.016, 0), (0.012, 0.024), (-0.012, 0.024)], [0, 0, 0.006, 0.006]), 0.0022, 'aluminio', marco_xy(q, (0, 1, 0), (1, 0, 0)) @ Matrix.Diagonal((1, d, 1, 1)), bisel=0.0004, seg=1)
            p.torno([(0, 0), (0.0105, 0), (0.0115, 0.003), (0.0115, 0.012), (0.0095, 0.015), (0, 0.015)], 'goma', q + V(0, 0, d * 0.014), (0, 0, d), segs=20)
    # filtro secador adosado al colector izquierdo
    q = V(x - 0.0020, 0.3800, 0)
    p.torno([(0, 0.350), (0.0110, 0.350), (0.0130, 0.3525), (0.0130, 0.3580), (0.0165, 0.3600), (0.0178, 0.3640), (0.0178, 0.5960), (0.0160, 0.6020), (0.0100, 0.6060), (0, 0.6070)], 'aluminio', q, segs=36)
    p.torno([(0, 0), (0.0095, 0), (0.0110, 0.0015), (0.0110, 0.0080), (0, 0.0080)], 'acero_negro', q + V(0, 0, 0.350), (0, 0, -1), segs=6)
    for z in (0.392, 0.560):
        p.prisma(redondear([(-0.013, -0.0165), (0.013, -0.0165), (0.013, 0.0165), (-0.013, 0.0165)], 0.004), 0.0120, 'aluminio', marco((x, 0.3600, z)), bisel=0.0012, seg=1)
        p.torno([(0.0177, -0.007), (0.0190, -0.006), (0.0190, 0.006), (0.0177, 0.007)], 'aluminio', q + V(0, 0, z), segs=32, cerrado=True)
    etiqueta(p, marco_xy(q + V(0.0181, 0, 0.480), (0, 0, 1), (1, 0, 0)), 0.060, 0.012, [('R134a', 0.0065, 0, 0)])
    # bloques de conexión con espárrago y tuerca
    for c, s in ((P_COND_ALTA, -1), (P_COND_LIQ, 1)):
        yb = -0.3640 if s < 0 else c.y
        b = Pieza().caja((x - 0.0040, yb, c.z - 0.006), (0.0220, 0.0220 if s < 0 else 0.0260, 0.0340), 'aluminio', 0.003)
        if s > 0:
            b = Pieza().caja((x - 0.0040, 0.3620, c.z - 0.0050), (0.0200, 0.0400, 0.0300), 'aluminio', 0.003)
        p.sumar(b)
        if s < 0:
            p.cil((x - 0.0060, yb, c.z), (P_COND_ALTA.x, c.y - 0.002, c.z), 0.0085, 'aluminio', segs=20)


def _placa_ac(p, c, d, lado, r):
    """Bloque de unión de una cañería de A/C: placa con el caño y el perno. d = hacia donde sale el caño."""
    M = marco_xy(c, lado, d)
    p.prisma(redondear([(-0.0120, -0.0105), (0.0250, -0.0085), (0.0250, 0.0085), (-0.0120, 0.0105)], 0.0070), 0.0120, 'aluminio', M @ Matrix.Translation((0, 0, 0.0060)), bisel=0.0012, seg=1, huecos=[circulo(0.0036, 12, (0.0170, 0))])
    p.tornillo(M @ V(0.0170, 0, 0.0120), d, 6, 0.022, 'brida', nombre='Perno de unión de la cañería del A/C')
    p.torno([(r, 0.0118), (r + 0.0030, 0.0118), (r + 0.0012, 0.0165), (r, 0.0170)], 'aluminio', c, d, segs=20, cerrado=True)


def _engarce(p, c, d, r):
    """Terminal prensado de manguera: casquillo de aluminio con tres anillos de engarce."""
    pr = [(r * 0.62, -0.0010), (r + 0.0018, 0.0)]
    for i in range(3):
        z = 0.003 + i * 0.0085
        pr += [(r + 0.0024, z), (r + 0.0024, z + 0.0035), (r + 0.0010, z + 0.0050), (r + 0.0010, z + 0.0070)]
    pr += [(r + 0.0024, 0.0290), (r + 0.0018, 0.0310), (r * 0.62, 0.0310)]
    p.torno(pr, 'aluminio', c, d, segs=24, cerrado=True)


def _carga(p, c, d, alta):
    """Válvula de servicio con tapa roscada: roja (alta) o azul (baja)."""
    p.cil(c, V(c) + V(d) * 0.016, 0.0062, 'aluminio', segs=18)
    p.torno([(0.0062, 0.0100), (0.0082, 0.0110), (0.0082, 0.0145), (0.0062, 0.0155)], 'aluminio', c, d, segs=18, cerrado=True)
    m = 'plastico_rojo' if alta else 'plastico_azul'
    p.torno([(0, 0.0155), (0.0088, 0.0155), (0.0092, 0.0165), (0.0092, 0.0270), (0.0078, 0.0290), (0, 0.0293)], m, c, d, segs=22)
    M = marco(c, d)
    for i in range(10):
        q = pol(0.0093, 36 * i)
        p.caja(M @ V(*q, 0.0215), (0.0014, 0.0022, 0.0090), m, 0, (M @ girar(36 * i)).to_3x3(), seg=1)
    p.texto('H' if alta else 'L', 0.0085, 'impreso_blanco', M @ Matrix.Translation((0, 0, 0.0294)), 0.0004)


def canerias_ac(p):
    a = 'aluminio'
    # descarga (alta): compresor -> manguera -> condensador
    q0, q1 = P_COMP_ALTA, P_COND_ALTA
    _placa_ac(p, q0, Z, (-1, 0.15, 0), 0.0060)
    c = ruta([q0, q0 + V(0, 0, 0.040), V(1.6050, -0.2950, 0.4700), V(1.6350, -0.3250, 0.4850)], 0.018)
    p.barrido(circulo(0.0062, 16), c, a)
    e = (c[-1] - c[-2]).normalized()
    f0 = c[-1]
    _engarce(p, f0 - e * 0.004, e, 0.0088)
    g1 = V(1.7180, -0.3900, 0.6000)
    p.tubo([f0 + e * 0.006, f0 + e * 0.036, V(1.6620, -0.3450, 0.5450), V(1.6700, -0.3780, 0.5950), g1 - V(0.028, 0, 0), g1], 0.0092, 'goma_manguera', segs=16, paso=0.010)
    d = X
    _engarce(p, g1 + d * 0.004, -d, 0.0088)
    c = ruta([g1, V(1.7450, -0.3900, 0.6000), V(1.7600, -0.3840, 0.6000), q1], 0.012)
    p.barrido(circulo(0.0062, 16), c, a)
    p.prisma(redondear([(-0.0110, -0.0110), (0.0110, -0.0110), (0.0110, 0.0110), (-0.0110, 0.0110)], 0.004), 0.0100, a, marco_xy(q1 + V(0.0, 0.006, -0.0040), (0, 0, 1), (0, 1, 0)), bisel=0.0012, seg=1)
    _carga(p, V(1.7340, -0.3900, 0.6050), Z, True)
    # succión (baja): válvula de expansión -> por detrás y a la derecha del motor -> compresor
    v0 = P_VALVULA + V(0.0, 0, 0.0130)
    c = ruta([v0, v0 + V(0.030, 0, 0), V(1.0200, -0.2150, 0.7650), V(1.0600, -0.2700, 0.7900), V(1.1450, -0.3100, 0.7850)], 0.022)
    p.barrido(circulo(0.0080, 18), c, a)
    e = (c[-1] - c[-2]).normalized()
    f0 = c[-1]
    _engarce(p, f0 - e * 0.004, e, 0.0108)
    d0 = e
    b0 = V(1.6450, -0.4050, 0.5100)
    c = ruta([b0, V(1.6250, -0.3900, 0.4680), V(1.5950, -0.3450, 0.4620), P_COMP_BAJA], 0.016)
    e = (c[1] - c[0]).normalized()                        # la manguera llega alineada con el caño
    p.tubo([f0 + d0 * 0.006, f0 + d0 * 0.030, V(1.2050, -0.3450, 0.7850), V(1.2500, -0.3720, 0.8600), V(1.3000, -0.3800, 0.8850), V(1.4400, -0.3650, 0.8850), V(1.5300, -0.3220, 0.8650), V(1.6250, -0.3220, 0.8050), V(1.6620, -0.3380, 0.7150), V(1.6640, -0.4120, 0.6100),
            b0 - e * 0.034, b0], 0.0112, 'goma_manguera', segs=16, paso=0.014)
    _engarce(p, b0 + e * 0.004, -e, 0.0108)
    p.barrido(circulo(0.0080, 18), c, a)
    _placa_ac(p, P_COMP_BAJA, Z, (-0.6, -1, 0), 0.0080)
    _carga(p, V(1.0950, -0.2870, 0.7940), Z, False)
    # líquido: condensador -> guardabarros izquierdo -> torpedo, hacia la derecha -> válvula, con la boca del sensor de presión
    li = [P_COND_LIQ, P_COND_LIQ - V(0.026, 0, 0), V(1.7350, 0.4000, 0.3560), V(1.7180, 0.4030, 0.4300), V(1.6850, 0.4050, 0.4950), V(1.6800, 0.4080, 0.5380), V(1.6700, 0.4850, 0.5400), V(1.5450, 0.4850, 0.5400), V(1.4700, 0.4850, 0.5780), V(1.3000, 0.4850, 0.5780), V(1.2850, 0.4300, 0.5850), V(1.2600, 0.3850, 0.5950), V(1.2350, 0.3120, 0.6250), V(1.1000, 0.3000, 0.6450), V(1.0400, 0.2450, 0.6650), V(0.9920, 0.2150, 0.7000),
          V(0.9920, 0.2150, 0.7650), V(0.9920, -0.1500, 0.7650), V(1.0120, -0.1750, 0.7000), P_VALVULA + V(0.026, 0, -0.0130), P_VALVULA - V(0, 0, 0.0130)]
    p.barrido(circulo(0.0048, 14), ruta(li, 0.024, 4), a)
    q = P_COND_LIQ
    p.prisma(redondear([(-0.0100, -0.0100), (0.0100, -0.0100), (0.0100, 0.0220), (-0.0100, 0.0220)], 0.004), 0.0110, a, marco_xy(q - V(0.0060, 0, 0), (0, 1, 0), (1, 0, 0)), bisel=0.0012, seg=1)
    p.tornillo(q + V(-0.0115, 0, 0.0150), -X, 6, 0.02, 'brida', nombre='Perno de unión de la cañería del A/C')
    b = V(1.6060, 0.4850, 0.5405)                         # boca roscada del sensor de presión
    p.cil(b - V(0.014, 0, -0.0005), b + V(0.014, 0, -0.0005), 0.0078, a, segs=18)
    p.cil(b, b + V(0, 0, 0.018), 0.0075, a, segs=18)
    p.cil(b + V(0, 0, 0.014), b + V(0, 0, 0.021), 0.0092, a, segs=6)
    # placa común en la válvula de expansión
    p.prisma(redondear([(-0.0140, -0.0250), (0.0140, -0.0250), (0.0140, 0.0250), (-0.0140, 0.0250)], 0.006), 0.0120, a, marco_xy(P_VALVULA + V(0.0060, 0, 0), (0, 1, 0), (1, 0, 0)), bisel=0.0012, seg=2)
    p.tornillo(P_VALVULA + V(0.0120, 0, 0), X, 6, 0.030, 'brida', par=3.5, nombre='Perno de montaje de la válvula de expansión')
    # grampas con goma
    for c, d, r, up in ((V(1.6420, 0.4850, 0.5400), X, 0.0048, V(0, 0, -1)), (V(0.9920, 0.0300, 0.7650), Y, 0.0048, V(0, 0, -1))):
        with p.en(marco_xy(c, up, d)):
            p.torno([(r - 0.0001, -0.008), (r + 0.0028, -0.008), (r + 0.0028, 0.008), (r - 0.0001, 0.008)], 'goma', segs=18, cerrado=True)
            p.torno([(r + 0.0027, -0.006), (r + 0.0040, -0.006), (r + 0.0040, 0.006), (r + 0.0027, 0.006)], 'zincado', segs=20, cerrado=True)
            p.prisma(redondear([(0.002, -0.006), (r + 0.022, -0.006), (r + 0.022, 0.006), (0.002, 0.006)], 0.004), 0.0016, 'zincado', marco_xy((0, r + 0.0036, 0), (1, 0, 0), (0, 1, 0)), bisel=0.0003, seg=1)
            p.tornillo((r + 0.0150, r + 0.0044, 0), (0, 1, 0), 6, 0.014, 'brida', nombre='Perno de la grampa de la cañería del A/C')


def _ducto(p, pts, w, h, w1=None, h1=None, mat='plastico_negro', arriba=(0, 0, 1), boca=True):
    """Conducto de aire rectangular redondeado, hueco en la salida, con reborde de encastre."""
    c = suavizar(pts, 0.032)
    N = len(c)
    S, I = [], []
    for i in range(N):
        t = i / (N - 1)
        d = V(*(c[min(N - 1, i + 1)] - c[max(0, i - 1)])).normalized()
        u = V(arriba)
        u = (u - d * u.dot(d)).normalized()
        l = d.cross(u)
        ww, hh = w + ((w1 or w) - w) * t, h + ((h1 or h) - h) * t
        for lst, k in ((S, 0.0), (I, 0.0022)):
            lst.append([V(*c[i]) + l * x + u * y for x, y in rect(ww - 2 * k, hh - 2 * k, min(ww, hh) * 0.26, 2)])
    p.loft(S + I[::-1], mat, tapas=False, anillo=True)
    if boca:
        d = V(*(c[-1] - c[-2])).normalized()
        u = (V(arriba) - d * V(arriba).dot(d)).normalized()
        ww, hh = w1 or w, h1 or h
        r = min(ww, hh) * 0.26
        p.prisma(rect(ww + 0.007, hh + 0.007, r, 4), 0.0040, mat, marco_xy(V(*c[-1]) - d * 0.0025, d.cross(u), d), bisel=0.0008, seg=1, huecos=[rect(ww - 0.004, hh - 0.004, r, 4)])


def unidad_hvac(p):
    """Climatizador con el volante a la izquierda: el soplador va del lado del acompañante (derecha). Se dibuja
    como en el manual (volante a la derecha) y se refleja; los textos se agregan después, al derecho."""
    p.sumar(_hvac_der(Pieza()), Matrix.Diagonal((1, -1, 1, 1)))
    etiqueta(p, marco_xy((0.848, 0.0941, 0.588), (-1, 0, 0), (0, 1, 0)), 0.020, 0.012, [('12V', 0.0050, 0, 0)])
    etiqueta(p, marco_xy((0.8888, -0.225, 0.720), (0, 1, 0), (1, 0, 0)), 0.060, 0.036, [('HVAC UNIT', 0.0060, 0, 0.0080), ('R134a', 0.0052, 0, -0.0010), ('12V', 0.0046, 0, -0.0100)])


def _hvac_der(p):
    m = 'plastico_negro'
    # caja de calefacción: dos mitades encastradas, hueca por dentro
    per = redondear([(0.700, 0.588), (0.738, 0.560), (0.856, 0.560), (0.886, 0.602), (0.886, 0.786), (0.850, 0.836), (0.734, 0.850), (0.692, 0.800), (0.682, 0.690)], 0.018, 4)
    L = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # polígono x-z extruido en y
    a = Pieza().prisma(per, 0.360, m, Matrix.Translation((0, 0.120, 0)) @ L, bisel=0.006, seg=2)
    c = Pieza().prisma(aflojar(per, 0.0030), 0.354, m, Matrix.Translation((0, 0.120, 0)) @ L, bisel=0.004, seg=1)
    c.prisma(rect(0.044, 0.230, 0.010, 3), 0.10, m, marco((0.826, 0.120, 0.850)), bisel=0)           # salida al desempañador
    c.prisma(rect(0.052, 0.058, 0.008, 3), 0.10, m, marco_xy((0.690, 0.225, 0.745), (0, 1, 0), (1, 0, 0)), bisel=0)
    c.prisma(rect(0.052, 0.058, 0.008, 3), 0.10, m, marco_xy((0.690, 0.015, 0.745), (0, 1, 0), (1, 0, 0)), bisel=0)
    c.prisma(rect(0.070, 0.074, 0.010, 3), 0.06, m, marco_xy((0.838, 0.300, 0.616), (1, 0, 0), (0, 1, 0)), bisel=0)              # entrada del soplador
    p.booleana(a, c)
    for y, w in ((0.120, 0.006),):                        # junta central de las dos mitades
        p.prisma(aflojar(per, -0.0045), w, m, Matrix.Translation((0, y, 0)) @ L, bisel=0.0012, seg=1, huecos=[aflojar(per, 0.0005)])
    p.caja((0.7850, 0.120, 0.6420), (0.2110, 0.3680, 0.0060), m, 0.0015, seg=1)                     # junta horizontal con la bandeja inferior
    for x, z, nx in ((0.8875, 0.690, 1), (0.8875, 0.750, 1), (0.6845, 0.725, -1)):
        for y in (-0.030, 0.060, 0.180, 0.270):           # nervios verticales de las caras
            p.caja((x, y, z), (0.0050, 0.0026, 0.056 if nx > 0 else 0.080), m, 0.0008, seg=1)
    for y in (-0.040, 0.040, 0.200, 0.285):               # grampas metálicas y torres de tornillo
        p.prisma([(0, -0.009), (0.0030, -0.010), (0.0042, 0), (0.0030, 0.010), (0, 0.009), (0.0022, 0)], 0.0120, 'zincado', Matrix.Translation((0.8895, y, 0.6420)) @ L, bisel=0.0002, seg=1)
    for x, z in ((0.710, 0.838), (0.875, 0.816), (0.714, 0.570), (0.876, 0.574)):
        p.cil((x, 0.103, z), (x, 0.137, z), 0.0060, m, segs=14)
        p.tornillo((x, 0.103, z), (0, -1, 0), 5, 0.020, 'phillips', nombre='Tornillo de la carcasa HVAC')
    for x, y, z in ((0.872, -0.052, 0.846), (0.872, 0.292, 0.846)):         # orejas de fijación al torpedo
        p.prisma(redondear([(-0.014, -0.026), (0.014, -0.026), (0.014, 0.018), (-0.014, 0.018)], [0, 0, 0.012, 0.012]), 0.0050, m, marco_xy((x + 0.008, y, z), (0, 1, 0), (1, 0, 0)), bisel=0.001, seg=1, huecos=[circulo(0.0042, 14, (0, 0.004))])
        p.tornillo((x + 0.0055, y, z + 0.004), (-1, 0, 0), 6, 0.03, 'tuerca_brida', nombre='Tuerca de la unidad HVAC')
    # evaporador y válvula de expansión
    ev = V(0.838, 0.150, 0.690)
    p.caja(ev, (0.052, 0.226, 0.186), 'radiador_aleta', 0.002, seg=1)
    for i in range(15):
        p.caja(ev + V(0, -0.105 + i * 0.015, 0), (0.0535, 0.0022, 0.190), 'aluminio', 0.0006, seg=1)
    for z in (-0.099, 0.099):
        p.caja(ev + V(0, 0, z), (0.056, 0.230, 0.016), 'aluminio', 0.006)
    vx = V(P_VALVULA.x - 0.0170, -P_VALVULA.y, P_VALVULA.z)
    p.caja(vx, (0.034, 0.030, 0.060), 'aluminio', 0.0025)
    p.torno([(0, 0), (0.0110, 0), (0.0110, 0.004), (0.0170, 0.006), (0.0175, 0.0085), (0.0150, 0.0115), (0, 0.0130)], 'acero_pulido', vx + V(0, 0, 0.030), segs=24)
    for dz, r in ((0.0130, 0.0075), (-0.0130, 0.0050)):
        p.barrido(circulo(r, 14), ruta([vx + V(-0.014, 0, dz), V(0.902, 0.205, 0.680 + dz), V(0.880, 0.205, 0.680 + dz), V(0.862, 0.205, 0.680 + dz)], 0.01), 'aluminio')
    p.prisma(redondear([(-0.040, -0.048), (0.040, -0.048), (0.040, 0.048), (-0.040, 0.048)], 0.016), 0.0120, 'goma', marco_xy((0.930, 0.205, 0.680), (0, 1, 0), (1, 0, 0)), bisel=0.003, seg=2, huecos=[rect(0.032, 0.062, 0.003)])
    # radiador de calefacción con sus dos caños y brida
    rc = V(0.758, 0.110, 0.700)
    R = Matrix.Rotation(math.radians(-28), 3, 'Y')
    p.caja(rc, (0.026, 0.200, 0.140), 'radiador_aleta', 0.001, R, seg=1)
    for s in (1, -1):
        p.caja(rc + R @ V(0, 0, s * 0.077), (0.030, 0.206, 0.016), 'aluminio', 0.006, R)
    for i in range(13):
        p.caja(rc + V(0, -0.090 + i * 0.015, 0), (0.0272, 0.0020, 0.140), 'aluminio', 0, R, seg=1)
    for s, y, z in ((1, -0.100, 0.720), (-1, -0.160, 0.700)):
        q = rc + R @ V(0, 0, s * 0.077)
        c = [q + V(0, -0.095, 0), V(q.x, -0.085 if s > 0 else -0.110, q.z), V(0.830, y, z), V(0.880, y, z), V(0.955, y, z)]
        p.barrido(circulo(0.0085, 16), ruta(c, 0.026, 4), 'aluminio')
        p.torno([(0.0084, -0.014), (0.0098, -0.012), (0.0084, -0.009)], 'aluminio', c[-1], X, segs=18, cerrado=True)
    p.prisma(redondear([(-0.052, -0.026), (0.052, -0.026), (0.052, 0.026), (-0.052, 0.026)], 0.020), 0.0120, 'goma', marco_xy((0.918, -0.130, 0.710), (0, 1, 0), (1, 0, 0)), bisel=0.003, seg=2, huecos=[circulo(0.0083, 16, (0.030, 0.010)), circulo(0.0083, 16, (-0.030, -0.010))])
    p.prisma(redondear([(-0.046, -0.012), (0.046, -0.012), (0.046, 0.012), (-0.046, 0.012)], 0.010), 0.0060, m, marco_xy((0.862, -0.130, 0.710), (0, 1, 0.33), (1, 0, 0)), bisel=0.0012, seg=1, huecos=[circulo(0.0087, 16, (0.0316, 0)), circulo(0.0087, 16, (-0.0316, 0))])
    # puertas de mezcla y de caudal con sus ejes
    for x, z, a_, w in ((0.772, 0.800, 62, 0.066), (0.722, 0.790, 15, 0.060), (0.728, 0.640, -40, 0.062)):
        T = Matrix.Translation((x, 0.120, z)) @ girar(a_, 'Y')
        with p.en(T):
            p.cil((0, -0.186, 0), (0, 0.182, 0), 0.0045, 'plastico_gris', segs=12)
            p.caja((w / 2, 0, 0), (w, 0.330, 0.0026), 'plastico_gris', 0.0008, seg=1)
            p.caja((w + 0.001, 0, 0), (0.006, 0.334, 0.0055), 'goma', 0.0015, seg=1)
    # palancas, leva y actuadores del lado derecho
    y = -0.0640
    for x, z in ((0.772, 0.800), (0.722, 0.790), (0.728, 0.640)):
        p.cil((x, -0.0590, z), (x, y - 0.0060, z), 0.0085, 'plastico_blanco', segs=16)
    E = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    cam = [pol(0.0340 if k < 26 else 0.0240, 9 * k) for k in range(40)]
    p.prisma(redondear(cam, 0.002, 1), 0.0044, 'plastico_blanco', Matrix.Translation((0.802, y - 0.0040, 0.7420)) @ E, bisel=0.0008, seg=1, huecos=[circulo(0.0060, 14)] + [redondear([pol(0.020, a_) for a_ in range(20, 171, 15)] + [pol(0.0275, a_) for a_ in range(170, 19, -15)], 0.002, 1)])
    p.cil((0.802, -0.0590, 0.7420), (0.802, y - 0.0085, 0.7420), 0.0058, m, segs=14)
    for a_, b_ in (((0.772, 0.800), (0.790, 0.7640)), ((0.722, 0.790), (0.7790, 0.7460)), ((0.728, 0.640), (0.762, 0.676))):
        u = V(b_[0] - a_[0], b_[1] - a_[1])
        g = math.degrees(math.atan2(u.y, u.x))
        p.prisma(redondear([(-0.009, -0.008), (u.length + 0.006, -0.0055), (u.length + 0.006, 0.0055), (-0.009, 0.008)], 0.0053), 0.0036, 'plastico_blanco', Matrix.Translation((a_[0], y - 0.0080, a_[1])) @ E @ girar(g), bisel=0.0007, seg=1, huecos=[circulo(0.0022, 10, (u.length, 0))])
    act = V(0.838, -0.0760, 0.6000)
    p.barrido(circulo(0.0014, 8), ruta([V(0.762, y - 0.012, 0.676), V(0.790, y - 0.012, 0.660), V(act.x - 0.012, y - 0.012, act.z + 0.022)], 0.01), 'acero')
    p.caja(act, (0.052, 0.030, 0.062), m, 0.004)
    p.caja(act + V(0, -0.0160, 0), (0.044, 0.004, 0.054), m, 0.0015, seg=1)
    p.cil(act + V(-0.012, -0.0175, 0.014), act + V(-0.012, -0.0215, 0.014), 0.0100, 'plastico_blanco', segs=20)
    conector(p, marco_xy(act + V(0.006, 0, -0.0300), (1, 0, 0), (0, 0, -1)), 0.024, 0.013, 0.020, 'plastico_blanco', 5, 0.016, ('cable_verde', 'cable_rojo', 'cable_negro', 'cable_amarillo', 'cable_azul'))
    # soplador: caracol, turbina, motor y caja de admisión
    cx, cy = 0.776, 0.468
    esp = []
    for i in range(40):
        t = -48 - (312 * i / 39)
        r = 0.0880 + 0.0240 * i / 39
        esp.append((cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))))
    esp += [(cx + 0.1120, 0.298), (cx + 0.0400, 0.298), (cx + 0.0440, 0.372)]
    a = Pieza().prisma(esp, 0.082, m, marco((0, 0, 0.6150)), bisel=0.004, seg=2)
    c = Pieza().prisma(aflojar(esp, 0.0028), 0.0764, m, marco((0, 0, 0.6150)), bisel=0.002, seg=1)
    c.cil((cx, cy, 0.62), (cx, cy, 0.70), 0.0640, m, bisel=0, segs=40)
    c.cil((cx, cy, 0.55), (cx, cy, 0.60), 0.0480, m, bisel=0, segs=40)
    c.caja((cx + 0.0760, 0.296, 0.6150), (0.066, 0.02, 0.0764), m, 0)
    p.booleana(a, c)
    p.prisma(aflojar(esp, -0.0050), 0.0050, m, marco((0, 0, 0.6230)), bisel=0.001, seg=1, huecos=[aflojar(esp, 0.0010)])
    for i in range(7):                                    # nervios y grampas del caracol
        q = esp[2 + i * 5]
        d = V(q[0] - cx, q[1] - cy, 0).normalized()
        p.caja((q[0] + d.x * 0.001, q[1] + d.y * 0.001, 0.600), (0.005, 0.0026, 0.036), m, 0.0008, marco_xy((0, 0, 0), d, Z).to_3x3(), seg=1)
        p.caja((q[0] + d.x * 0.0058, q[1] + d.y * 0.0058, 0.6230), (0.0022, 0.010, 0.016), 'zincado', 0.0006, marco_xy((0, 0, 0), d, Z).to_3x3(), seg=1)
    for k in range(40):                                   # turbina de paletas curvas
        with p.en(marco((cx, cy, 0.6165), giro=9 * k)):
            pts = [(0.0560 + 0.0130 * t, 0.0045 * math.sin(PI * t) + 0.004 * t) for t in (0, 0.33, 0.67, 1)]
            v = [(x_, y_, z_) for z_ in (-0.0290, 0.0290) for x_, y_ in pts] + [(x_ + 0.0002, y_ - 0.0010, z_) for z_ in (-0.0290, 0.0290) for x_, y_ in pts]
            f = []
            for i in range(3):
                f += [(i, i + 1, i + 5, i + 4), (8 + i, 12 + i, 13 + i, 9 + i), (i, 8 + i, 9 + i, i + 1), (4 + i, 5 + i, 13 + i, 12 + i)]
            f += [(0, 4, 12, 8), (3, 11, 15, 7)]
            p.agregar(v, f, 'plastico_liso')
    for z in (0.5880, 0.6455):
        p.torno([(0.0555, -0.0010), (0.0698, -0.0010), (0.0698, 0.0010), (0.0555, 0.0010)], 'plastico_liso', (cx, cy, z), segs=40, cerrado=True)
    p.torno([(0, 0.6260), (0.0120, 0.6260), (0.0180, 0.6200), (0.0420, 0.5960), (0.0560, 0.5890), (0.0560, 0.5870), (0.0400, 0.5920), (0.0140, 0.6150), (0, 0.6150)][::-1], 'plastico_liso', (cx, cy, 0), segs=32)
    p.torno([(0, 0.5420), (0.0110, 0.5420), (0.0160, 0.5440), (0.0290, 0.5455), (0.0320, 0.5490), (0.0320, 0.5720), (0.0480, 0.5725), (0.0600, 0.5730), (0.0610, 0.5750), (0.0600, 0.5770), (0, 0.5770)], 'plastico_negro', (cx, cy, 0), segs=36)
    p.torno([(0, 0.5445), (0.0275, 0.5445), (0.0275, 0.5400), (0.0260, 0.5380), (0, 0.5375)][::-1], 'zincado', (cx, cy, 0), segs=32)
    for k in range(3):
        q = pol(0.0660, 20 + 120 * k)
        p.cil((cx + q[0], cy + q[1], 0.5725), (cx + q[0], cy + q[1], 0.5765), 0.0085, m, segs=16)
        p.tornillo((cx + q[0], cy + q[1], 0.5725), (0, 0, -1), 5, 0.016, 'phillips', nombre='Tornillo del motor del soplador')
    p.tubo([(cx - 0.024, cy - 0.020, 0.5480), (cx - 0.045, cy - 0.030, 0.5480), (cx - 0.066, cy - 0.040, 0.5580)], 0.0042, 'goma', segs=10)      # respiradero del motor
    conector(p, marco_xy((cx - 0.030, cy + 0.012, 0.5560), (0, 1, 0), (-1, 0, 0)), 0.018, 0.012, 0.022, 'plastico_blanco', 2, 0.018, ('cable_azul', 'cable_negro'))
    # caja de admisión: entrada desde el torpedo, rejilla de recirculación, filtro y actuador
    a = Pieza()
    ad = redondear([(0.690, 0.6620), (0.872, 0.6620), (0.880, 0.7450), (0.880, 0.8300), (0.812, 0.8620), (0.735, 0.8150), (0.690, 0.7450)], 0.010, 3)
    a.prisma(ad, 0.176, m, Matrix.Translation((0, cy, 0)) @ L, bisel=0.005, seg=2)
    c = Pieza().prisma(aflojar(ad, 0.0028), 0.1704, m, Matrix.Translation((0, cy, 0)) @ L, bisel=0.003, seg=1)
    c.cil((cx, cy, 0.655), (cx, cy, 0.675), 0.0640, m, bisel=0, segs=40)
    c.caja((0.880, cy, 0.7900), (0.040, 0.136, 0.062), m, 0)
    n = V(-0.0700, 0, 0.0450).normalized()                # cara inclinada hacia la cabina
    for i in range(5):
        c.caja(V(0.712, cy, 0.780) + V(0.0450, 0, 0.0700).normalized() * (-0.0300 + i * 0.0150), (0.030, 0.140, 0.0105), m, 0, marco_xy((0, 0, 0), n, V(0.0450, 0, 0.0700)).to_3x3())
    p.booleana(a, c)
    p.prisma(rect(0.196, 0.186, 0.010, 3), 0.0060, m, marco((0.781, cy, 0.6595)), bisel=0.0012, seg=1, huecos=[circulo(0.0660, 36, (cx - 0.781, 0))])
    p.caja((0.782, cy, 0.7050), (0.172, 0.164, 0.022), 'plastico_blanco', 0.001, seg=1)         # filtro plisado
    p.caja((0.6885, cy, 0.7050), (0.0060, 0.150, 0.0300), m, 0.002, seg=1)
    for y in (cy - 0.050, cy + 0.050):
        p.caja((0.6850, y, 0.7050), (0.0050, 0.018, 0.012), m, 0.0015, seg=1)
    with p.en(Matrix.Translation((0.868, cy, 0.748)) @ girar(-40, 'Y')):
        p.caja((-0.040, 0, 0), (0.082, 0.160, 0.0030), 'plastico_gris', 0.001, seg=1)
        p.cil((0, -0.092, 0), (0, 0.092, 0), 0.0048, 'plastico_gris', segs=12)
    act = V(0.856, cy + 0.1040, 0.7480)
    p.caja(act, (0.054, 0.028, 0.048), m, 0.004)
    conector(p, marco_xy(act + V(0, 0, -0.0230), (1, 0, 0), (0, 0, -1)), 0.020, 0.012, 0.018, 'plastico_blanco', 4, 0.014, ('cable_verde', 'cable_rojo', 'cable_negro', 'cable_azul'))
    # conducto de aire limpio hacia el torpedo
    _ducto(p, [V(0.868, cy, 0.790), V(0.884, cy, 0.795), V(0.905, cy, 0.812), V(0.912, cy, 0.846)], 0.144, 0.050, 0.170, 0.034, arriba=(-0.6, 0, 1))
    # difusor del desempañador y conductos a las toberas
    s0 = [V(0.826 + x, 0.120 + y, 0.841) for x, y in rect(0.050, 0.242, 0.012, 3)]    # sube por delante del travesaño del tablero
    s1 = [V(0.823 + x, 0.060 + y, 0.904) for x, y in rect(0.040, 0.420, 0.010, 3)]
    s2 = [V(0.812 + x, 0.030 + y, 0.950) for x, y in rect(0.030, 0.560, 0.008, 3)]
    enc = lambda s, k: [q + (sum(s, V(0, 0, 0)) / len(s) - q) * k for q in s]
    p.loft([s0, s1, s2, enc(s2, 0.02), enc(s1, 0.02), enc(s0, 0.02)], m, tapas=False, anillo=True)
    p.prisma(rect(0.058, 0.254, 0.012, 3), 0.0060, m, marco((0.826, 0.120, 0.843)), bisel=0.0012, seg=1, huecos=[rect(0.045, 0.236, 0.010, 3)])
    p.prisma(rect(0.057, 0.250, 0.012, 3), 0.0040, 'junta', marco((0.826, 0.120, 0.848)), bisel=0.0008, seg=1, huecos=[rect(0.050, 0.243, 0.010, 3)])
    for s, y0 in ((-1, 0.015), (1, 0.225)):
        _ducto(p, [V(0.692, y0, 0.752), V(0.668, y0, 0.768), V(0.670, y0 * 0.7 + s * 0.020, 0.835), V(0.696, s * 0.065, 0.890), V(0.690, s * 0.065, 0.928), V(0.655, s * 0.065, 0.934)], 0.054, 0.034, 0.070, 0.030, arriba=(1, 0, 0.2))      # por detrás de la radio
        if s > 0:                                         # por debajo del airbag del acompañante
            c = [V(0.688, 0.250, 0.770), V(0.657, 0.290, 0.816), V(0.657, 0.360, 0.830), V(0.657, 0.460, 0.830), V(0.662, 0.520, 0.836), V(0.678, 0.548, 0.866)]
        else:
            c = [V(0.688, -0.010, 0.770), V(0.670, -0.060, 0.840), V(0.690, -0.200, 0.905), V(0.698, -0.360, 0.918), V(0.696, -0.450, 0.918), V(0.692, -0.506, 0.914)]
        _ducto(p, c, 0.044, 0.044, 0.056, 0.054, arriba=(0.35, -s * 0.25, 1))
        # salida a los pies
        _ducto(p, [V(0.715, 0.120 + s * 0.168, 0.615), V(0.712, 0.120 + s * 0.196, 0.605), V(0.700, 0.120 + s * 0.212, 0.575), V(0.680, 0.120 + s * 0.214, 0.540)], 0.052, 0.036, 0.074, 0.030, arriba=(0.1, s, 0.3))
    # resistencia del soplador, etiqueta y desagüe
    p.caja((0.860, 0.336, 0.6580), (0.040, 0.034, 0.0060), m, 0.002, seg=1)
    conector(p, marco_xy((0.860, 0.336, 0.6610), (1, 0, 0), (0, 0, 1)), 0.026, 0.014, 0.020, 'plastico_blanco', 4, 0.014, ('cable_azul', 'cable_amarillo', 'cable_rojo', 'cable_negro'))
    p.tubo([(0.846, 0.060, 0.566), (0.880, 0.060, 0.545), (0.925, 0.060, 0.5400)], 0.0095, 'goma_manguera', segs=14)
    return p


# ------------------------------------------------------------------ batería (1J)
def bateria(p):
    x0, y0, z0 = 1.4530, 0.4450, 0.6100
    a, b, h = 0.236, 0.127, 0.188
    # vaso de polipropileno con nervios, líneas de nivel y tapa soldada con seis tapones
    p.caja((x0, y0, z0 + h / 2), (a, b, h), 'plastico_natural', 0.005, seg=2)
    for s in (1, -1):
        for i in range(5):                                # tabiques de las seis celdas
            p.caja((x0 - a / 2 + a * (i + 1) / 6, y0 + s * b / 2, z0 + h * 0.47), (0.0030, 0.0022, h * 0.86), 'plastico_natural', 0.0008, seg=1)
        for z, t in ((0.158, 'UPPER LEVEL'), (0.110, 'LOWER LEVEL')):
            p.caja((x0, y0 + s * (b / 2 + 0.0002), z0 + z), (a * 0.96, 0.0010, 0.0010), 'plastico_liso', 0, seg=1)
            p.texto(t, 0.0038, 'plastico_liso', marco_xy((x0 + s * 0.0590, y0 + s * (b / 2 + 0.0004), z0 + z + 0.0045), (-s, 0, 0), (0, s, 0)), 0.0005)
    p.caja((x0, y0, z0 + h - 0.006), (a + 0.0036, b + 0.0036, 0.0100), 'plastico_natural', 0.0025)
    zt = z0 + h + 0.0080
    p.caja((x0, y0, z0 + h + 0.0030), (a + 0.0010, b + 0.0010, 0.0130), 'plastico_blanco', 0.003)
    p.caja((x0, y0 + 0.018, zt + 0.0030), (a - 0.020, 0.070, 0.0080), 'plastico_blanco', 0.0025)
    for i in range(6):
        q = V(x0 - a / 2 + a * (i + 0.5) / 6, y0 + 0.018, zt + 0.0065)
        p.torno([(0, 0), (0.0125, 0), (0.0130, 0.0010), (0.0130, 0.0045), (0.0118, 0.0058), (0, 0.0058)], 'plastico_azul', q, segs=24)
        p.caja(q + V(0, 0, 0.0063), (0.0180, 0.0030, 0.0022), 'plastico_azul', 0.0006, girar(20 * i).to_3x3(), seg=1)
        p.cil(q + V(0.0070, 0.0065, 0.0050), q + V(0.0070, 0.0065, 0.0060), 0.0010, 'plastico_liso', bisel=0, segs=8)
    # bornes: positivo más grueso (rojo) y negativo, con sus terminales
    for s, r, mat, t in ((-1, 0.0074, 'plastico_rojo', '+'), (1, 0.0064, 'plastico_liso', '-')):
        q = V(x0 + s * 0.089, y0 - 0.0400, zt)
        p.torno([(0, 0), (0.0165, 0), (0.0165, 0.0018), (0.0120, 0.0045), (0.0110, 0.0060), (0, 0.0060)], mat, q, segs=28)
        p.cil(q + V(0, 0, 0.004), q + V(0, 0, 0.0230), r + 0.0006, 'aluminio_fundido', r, bisel=0.0010, segs=24)
        p.texto(t, 0.0130, mat, marco(q + V(-s * 0.0240, 0, -0.0012)), 0.0012)
        # terminal: abrazadera partida de latón estañado con perno pasante y lengüeta
        cl = Pieza().torno([(r + 0.0002, 0.0085), (r + 0.0045, 0.0085), (r + 0.0050, 0.0095), (r + 0.0050, 0.0190), (r + 0.0045, 0.0200), (r + 0.0002, 0.0200)], 'zincado', q, a0=16, a1=344, segs=32, cerrado=True, giro=0 if s > 0 else 180)
        p.sumar(cl)
        for k in (1, -1):
            p.caja(q + V(s * (r + 0.0100), k * 0.0046, 0.0142), (0.0150, 0.0028, 0.0112), 'zincado', 0.0010, seg=1)
        p.cil(q + V(s * (r + 0.0120), -0.0170, 0.0142), q + V(s * (r + 0.0120), 0.0085, 0.0142), 0.0028, 'zincado', segs=12)
        p.tornillo(q + V(s * (r + 0.0120), 0.0060, 0.0142), (0, 1, 0), 6, 0.022, 'tuerca', nombre=f"Tuerca del terminal {'negativo' if s > 0 else 'positivo'}")
        p.prisma(redondear([(-0.009, 0), (0.009, 0), (0.009, 0.026), (-0.009, 0.026)], [0, 0, 0.006, 0.006]), 0.0030, 'zincado', marco(q + V(0, -0.0100 - r * 0.2, 0.0110)) @ Matrix.Diagonal((1, -1, 1, 1)), bisel=0.0007, seg=1)
        p.cil(q + V(0, -0.0290, 0.0100), q + V(0, -0.0290, 0.0215), 0.0030, 'zincado', segs=12)
    # visor de carga
    p.torno([(0, 0), (0.0062, 0), (0.0062, 0.0020), (0.0050, 0.0026), (0, 0.0026)], 'negro_brillo', (x0, y0 - 0.0430, zt - 0.0005), segs=20)
    p.cil((x0, y0 - 0.0430, zt + 0.0018), (x0, y0 - 0.0430, zt + 0.0024), 0.0024, 'plastico_verde', bisel=0, segs=14)
    # etiquetas
    etiqueta(p, marco_xy((x0 + 0.020, y0 - b / 2 - 0.0014, z0 + 0.058), (1, 0, 0), (0, -1, 0)), 0.130, 0.074, [('46B24R', 0.0200, 0, 0.0170), ('12V  36Ah', 0.0120, 0, -0.0060), ('SULFURIC ACID - NO SPARKS', 0.0045, 0, -0.0240)], 'etiqueta_amarilla')
    etiqueta(p, marco_xy((x0 - 0.020, y0 + b / 2 + 0.0014, z0 + 0.058), (-1, 0, 0), (0, 1, 0)), 0.100, 0.050, [('46B24R', 0.0150, 0, 0.0070), ('12V', 0.0100, 0, -0.0120)], 'etiqueta_amarilla')
    # sujeción: barra de chapa en omega con dos varillas en J
    zb = zt + 0.0155
    for k in (1, -1):
        y = y0 + k * 0.0790
        p.barrido(circulo(0.0032, 12), ruta([V(x0, y, zb + 0.020), V(x0, y, z0 - 0.004), V(x0, y - k * 0.012, z0 - 0.012), V(x0, y - k * 0.012, z0 + 0.002)], 0.005, 4), 'zincado')
        p.tornillo((x0, y, zb + 0.0012), (0, 0, 1), 6, 0.02, 'tuerca_brida', nombre='Tuerca de la sujeción de la batería')
    lin = redondear([(-0.092, 0.0), (-0.066, 0.0), (-0.060, 0.0032), (0.060, 0.0032), (0.066, 0.0), (0.092, 0.0)], [0, 0.004, 0.004, 0.004, 0.004, 0], 3, cerrado=False)
    _omega(p, lin, 0.0022, 0.0220, Matrix.Translation((x0, y0, zb)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), 'acero_negro')
    for dx in (-0.0105, 0.0105):
        p.caja((x0 + dx, y0, zb + 0.0056), (0.0020, 0.118, 0.0060), 'acero_negro', 0.0007, seg=1)
    # bandeja plástica con bordes, nervios y drenaje, sobre un soporte de chapa
    t = Pieza().caja((x0, y0, z0 - 0.0010), (a + 0.016, b + 0.016, 0.0240), 'plastico_negro', 0.004)
    c = Pieza().caja((x0, y0, z0 + 0.0130), (a + 0.010, b + 0.010, 0.0290), 'plastico_negro', 0.002, seg=1)
    c.cil((x0 - 0.090, y0 + 0.040, z0 - 0.03), (x0 - 0.090, y0 + 0.040, z0 + 0.01), 0.0060, 'plastico_negro', bisel=0, segs=16)
    p.booleana(t, c)
    for i in range(6):
        for s in (1, -1):
            p.caja((x0 - 0.100 + 0.040 * i, y0 + s * (b / 2 + 0.0090), z0), (0.0024, 0.0040, 0.0200), 'plastico_negro', 0.0007, seg=1)
    p.prisma(redondear([(-0.110, -0.050), (0.110, -0.050), (0.110, 0.050), (-0.110, 0.050)], 0.015), 0.0030, 'acero_negro', marco((x0, y0, z0 - 0.0150)), bisel=0.0008, seg=1, huecos=[rect(0.120, 0.045, 0.012), circulo(0.0055, 14, (0.092, 0)), circulo(0.0055, 14, (-0.092, 0))])
    for s in (1,):                                        # adelante; atrás apoya sobre el soporte de la caja de cambios
        p.prisma(redondear([(-0.028, 0), (0.028, 0), (0.018, 0.048), (-0.018, 0.048)], [0, 0, 0.008, 0.008]), 0.0030, 'acero_negro', marco_xy((x0 + s * 0.108, y0, z0 - 0.0150), (0, 1, 0), (1, 0, 0)) @ Matrix.Diagonal((1, -1, 1, 1)), bisel=0.0008, seg=1, huecos=[circulo(0.0045, 14, (0, 0.034))])
        p.tornillo((x0 + s * 0.1096, y0, z0 - 0.0490), (s, 0, 0), 8, 0.02, 'brida', nombre='Perno del soporte de la bandeja de la batería')


# ------------------------------------------------------------------ bocina (9C)
def bocina(p):
    c = V(1.7350, -0.5550, 0.3350)
    with p.en(Matrix.Translation(c) @ girar(-30, 'X') @ Matrix.Translation(-c)):          # inclinada: el soporte llega al larguero
        _bocina(p, c)


def _bocina(p, c):
    with p.en(marco(c, (1, 0, 0))):
        # campana trasera, disco resonador y diafragma engarzado
        p.torno([(0, -0.0240), (0.0120, -0.0240), (0.0135, -0.0225), (0.0140, -0.0130), (0.0180, -0.0110), (0.0320, -0.0095), (0.0370, -0.0060), (0.0385, -0.0020), (0.0420, -0.0010), (0.0428, 0.0005), (0.0428, 0.0040), (0.0420, 0.0052),
                 (0.0380, 0.0058), (0.0365, 0.0048), (0.0300, 0.0052), (0.0220, 0.0070), (0.0120, 0.0075), (0, 0.0075)], 'negro_brillo', segs=56)
        p.torno([(0, 0.0120), (0.0080, 0.0118), (0.0100, 0.0128), (0.0180, 0.0128), (0.0200, 0.0112), (0.0290, 0.0110), (0.0335, 0.0132), (0.0372, 0.0136), (0.0384, 0.0126), (0.0376, 0.0118), (0.0338, 0.0120), (0.0292, 0.0098), (0.0190, 0.0100), (0.0172, 0.0114), (0.0100, 0.0114), (0, 0.0104)][::-1],
                'zincado', segs=56)
        p.cil((0, 0, 0.0070), (0, 0, 0.0150), 0.0042, 'zincado', segs=16)
        p.tornillo((0, 0, 0.0122), (0, 0, 1), 6, 0.012, 'tuerca', nombre='Tuerca central de la bocina')
        for k in range(12):                               # muescas del engarce
            with p.en(girar(30 * k)):
                p.caja((0.0424, 0, 0.0020), (0.0026, 0.0075, 0.0068), 'negro_brillo', 0.0008, seg=1)
        for k in range(4):                                # remaches
            q = pol(0.0270, 45 + 90 * k)
            p.torno([(0, 0), (0.0030, 0.0002), (0.0024, 0.0014), (0, 0.0018)], 'zincado', (*q, -0.0101), (0, 0, -1), segs=12)
        p.texto('12V', 0.0060, 'zincado', marco_xy((0, 0.0245, 0.0118), (1, 0, 0), (0, 0, 1)), 0.0010)
        # tornillo de ajuste sellado y ficha de dos patas
        p.cil((-0.0200, 0.0080, -0.0100), (-0.0200, 0.0080, -0.0150), 0.0036, 'zincado', segs=12)
        p.cil((-0.0200, 0.0080, -0.0150), (-0.0200, 0.0080, -0.0165), 0.0026, 'plastico_rojo', segs=10)
    p.caja(c + V(-0.0150, 0.0060, -0.0310), (0.0120, 0.0240, 0.0170), 'plastico_liso', 0.0025)
    conector(p, marco_xy(c + V(-0.0150, 0.0060, -0.0350), (0, 1, 0), (0, 0, -1)), 0.0200, 0.0105, 0.0230, 'plastico_gris', 2, 0.018, ('cable_verde', 'cable_negro'))
    # soporte de chapa en láminas, doblado en Z, hasta el larguero del radiador
    lin = redondear([(-0.0250, 0.000), (-0.0250, 0.030), (-0.0250, 0.052), (-0.0380, 0.064), (-0.0380, 0.094)], [0, 0, 0.006, 0.006, 0], 4, cerrado=False)
    for k in (0, 1):
        _omega(p, [(a - 0.0011 * k * 1.2, b) for a, b in lin], 0.0011, 0.0200, Matrix.Translation((c.x, c.y, c.z)) @ L_XZ, 'zincado')
    p.torno([(0, 0), (0.0110, 0), (0.0110, 0.0016), (0, 0.0016)], 'zincado', c + V(-0.0262, 0, 0), (-1, 0, 0), segs=20)
    p.tornillo(c + V(-0.0278, 0, 0), (-1, 0, 0), 6, 0.01, 'tuerca_brida', nombre='Tuerca del soporte de la bocina')
    p.tornillo(c + V(-0.0374, 0, 0.0830), (1, 0, 0), 8, 0.02, 'brida', nombre='Perno de la bocina')


L_XZ = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))        # polígono (x, z) extruido a lo largo de Y


# ------------------------------------------------------------------ caja de fusibles y relés n.° 1 (9A)
FUS_COLOR = {10: 'plastico_rojo', 15: 'plastico_azul', 30: 'plastico_verde', 50: 'plastico_naranja'}
FUSIBLES = [[30, 15, 10, 15, 15, 30, 30, 50, 50], [30, 30, 0, 30, 0, 15, 15, 15, 15]]      # números 4 a 12 y 13 a 21


def fusibles(p):
    c = V(1.2500, 0.2720, 0.8300)                         # entre la bomba de freno y la batería
    # planta: rectángulo con la esquina cortada y el resalte del relé n.° 1, como en la cubierta
    crudo = [(-0.064, -0.066), (0.064, -0.066), (0.064, 0.044), (0.050, 0.060), (-0.064, 0.060)]
    pl = redondear(crudo, 0.007, 4)
    m = 'plastico_negro'

    def en(z):
        return marco((c.x, c.y, z))
    # base hueca por arriba, con reborde
    a = Pieza().prisma(aflojar(pl, 0.0015), 0.0560, m, en(0.8100), bisel=0.0015, seg=1)
    k = Pieza().prisma(aflojar(pl, 0.0040), 0.0300, m, en(0.8405), bisel=0, seg=1)
    p.booleana(a, k)
    p.prisma(aflojar(pl, -0.0012), 0.0050, m, en(0.8310), bisel=0.0012, seg=1, huecos=[aflojar(pl, 0.0025)])
    # relés: diez cubos con zócalo
    zp = 0.8256
    for x, y in ((-0.0485, 0.044), (-0.0485, 0.021), (-0.0485, -0.002), (-0.0200, 0.030), (0.0010, 0.030), (0.0220, 0.030), (0.0430, 0.030), (0.0010, 0.006), (0.0220, 0.006), (0.0430, 0.006)):
        w = 0.0230 if x < -0.04 else 0.0185
        p.caja((c.x + x, c.y + y, zp + 0.0150), (w, 0.0200, 0.0260), 'plastico_liso', 0.0014, seg=1)
        p.caja((c.x + x, c.y + y, zp + 0.0020), (w + 0.0014, 0.0214, 0.0050), 'plastico_gris', 0.0006, seg=1)
    # fusibles de cuchilla
    for f, fila in enumerate(FUSIBLES):
        for i, amp in enumerate(fila):
            q = V(c.x - 0.0480 + i * 0.0125, c.y - 0.0220 - f * 0.0230, zp)
            p.caja(q + V(0, 0, 0.0030), (0.0110, 0.0200, 0.0080), 'plastico_gris', 0.0006, seg=1)
            if not amp:
                continue
            col = FUS_COLOR[amp]
            gr = amp >= 30
            p.caja(q + V(0, 0, 0.0115), (0.0072 if gr else 0.0046, 0.0165 if gr else 0.0150, 0.0110), col, 0.0010, seg=1)
            p.caja(q + V(0, 0, 0.0180), (0.0082 if gr else 0.0056, 0.0178 if gr else 0.0165, 0.0030), col, 0.0008, seg=1)
            p.texto(str(amp), 0.0050, 'impreso_blanco', marco_xy(q + V(0, 0, 0.0196), (0, 1, 0), (0, 0, 1)), 0.0002)
    # cubierta cerrada, hueca, con escalón, trabas y leyenda en relieve
    a = Pieza().prisma(pl, 0.0470, m, en(0.8570), bisel=0.0035, seg=3)
    k = Pieza().prisma(aflojar(pl, 0.0022), 0.0470, m, en(0.8548), bisel=0.002, seg=1)
    p.booleana(a, k)
    p.prisma(redondear(aflojar(crudo, 0.0095), 0.004, 3), 0.0016, m, en(0.8808), bisel=0.0007, seg=1)
    T = en(0.8817)
    # plano de la distribución: casillas de los relés y los fusibles, como la calcomanía del manual
    et = redondear([(-0.050, -0.052), (0.050, -0.052), (0.050, 0.034), (0.040, 0.046), (-0.050, 0.046)], 0.003, 2)
    p.prisma(et, 0.0003, 'etiqueta_blanca', T, bisel=0)

    def marcoq(x, y, w, h):
        p.prisma(rect(w, h), 0.0003, 'plastico_liso', T @ Matrix.Translation((x, y, 0.00022)), bisel=0, huecos=[rect(w - 0.0010, h - 0.0010)])
    for i, (x, y, t) in enumerate(((-0.0410, 0.038, 'FAN 1'), (-0.0410, 0.026, 'FAN 2'), (-0.0410, 0.014, 'FAN 3'), (-0.0215, 0.026, 'ST'), (-0.0050, 0.026, 'MAIN'), (0.0115, 0.026, 'FP'), (0.0280, 0.026, 'FOG'), (-0.0050, 0.014, 'A/C'), (0.0115, 0.014, 'A/T'))):
        marcoq(x, y, 0.0150, 0.0100)
        p.texto(t, 0.0026, 'plastico_liso', T @ Matrix.Translation((x, y, 0.0002)), 0.0002)
    for f in range(2):
        for i in range(9):
            x, y = -0.0420 + i * 0.0105, -0.0040 - f * 0.0135
            marcoq(x, y, 0.0098, 0.0120)
            p.texto(str(4 + i + 9 * f), 0.0038, 'plastico_liso', T @ Matrix.Translation((x, y + 0.0018, 0.0002)), 0.0002)
            if FUSIBLES[f][i]:
                p.texto(str(FUSIBLES[f][i]), 0.0026, 'plastico_liso', T @ Matrix.Translation((x, y - 0.0032, 0.0002)), 0.0002)
    p.texto('USE THE DESIGNATED FUSES', 0.0036, 'plastico_liso', T @ Matrix.Translation((0, -0.0315, 0.0002)), 0.0002)
    p.texto('AND RELAYS ONLY', 0.0036, 'plastico_liso', T @ Matrix.Translation((0, -0.0385, 0.0002)), 0.0002)
    for x, y, d in ((0.0, -0.066, (0, -1, 0)), (0.0645, -0.010, (1, 0, 0)), (-0.0645, -0.010, (-1, 0, 0))):      # trabas laterales
        M = marco_xy((c.x + x, c.y + y, 0.8340), Z, d)
        with p.en(M):
            p.caja((0.004, 0, 0.0030), (0.0280, 0.0140, 0.0030), m, 0.0010, seg=1)
            p.caja((0.0160, 0, 0.0052), (0.0040, 0.0120, 0.0040), m, 0.0010, seg=1)
            for s in (1, -1):
                p.caja((-0.002, s * 0.0100, 0.0025), (0.0160, 0.0030, 0.0050), m, 0.0008, seg=1)
    for i in range(6):                                    # nervios de la base
        p.caja((c.x - 0.050 + i * 0.020, c.y - 0.0655, 0.8070), (0.0022, 0.0030, 0.0420), m, 0.0008, seg=1)
    # mitad inferior: fichas del mazo principal
    for x, y, w, h, mat in ((-0.040, -0.034, 0.034, 0.022, 'plastico_gris'), (0.002, -0.034, 0.036, 0.022, 'plastico_blanco'), (0.040, -0.034, 0.024, 0.022, 'plastico_gris'), (-0.034, 0.020, 0.030, 0.024, 'plastico_blanco'), (0.018, 0.022, 0.040, 0.022, 'plastico_marron')):
        q = V(c.x + x, c.y + y, 0.7830)
        conector(p, marco_xy(q, (1, 0, 0), (0, 0, -1)), w, h * 0.72, 0.0200, mat, 5, 0.012, ('cable_rojo', 'cable_negro', 'cable_verde', 'cable_amarillo', 'cable_azul'))
    p.cil((c.x + 0.052, c.y + 0.030, 0.7950), (c.x + 0.052, c.y + 0.030, 0.7720), 0.0040, 'zincado', segs=14)
    p.torno([(0.0042, 0), (0.0095, 0), (0.0095, 0.0020), (0.0042, 0.0020)], 'cobre', (c.x + 0.052, c.y + 0.030, 0.7800), (0, 0, -1), segs=20, cerrado=True)
    p.tornillo((c.x + 0.052, c.y + 0.030, 0.7780), (0, 0, -1), 6, 0.01, 'tuerca_brida', nombre='Tuerca de la alimentación principal')
    # patas de fijación
    for x, y, d in ((-0.030, 0.0590, 1), (0.036, -0.0660, -1)):
        p.prisma(redondear([(-0.013, 0), (0.013, 0), (0.011, 0.022), (-0.011, 0.022)], [0, 0, 0.009, 0.009]), 0.0045, m, marco((c.x + x, c.y + y, 0.7940)) @ Matrix.Diagonal((1, d, 1, 1)), bisel=0.001, seg=1, huecos=[circulo(0.0038, 14, (0, 0.0115))])
        p.tornillo((c.x + x, c.y + y + d * 0.0115, 0.79625), (0, 0, 1), 6, 0.016, 'brida', nombre='Perno de la caja de fusibles')


# ------------------------------------------------------------------ armado
def construir():
    solo = set(filter(None, os.environ.get('SOLO', '').split(',')))
    lista = [('tambor_izq', tambor), ('servofreno', servofreno), ('abs', abs_), ('sensores_abs', sensores_abs), ('canerias_freno', canerias_freno), ('eje_torsion', 'eje_torsion'),
             ('amortiguador_tra_izq', 'amortiguador_tra'), ('cremallera', 'cremallera'), ('escape', 'escape'), ('tanque', 'tanque'), ('canister', 'canister'), ('condensador', 'condensador'),
             ('canerias_ac', 'canerias_ac'), ('unidad_hvac', 'unidad_hvac'), ('bateria', 'bateria'), ('bocina', 'bocina'), ('fusibles', 'fusibles')]
    for pid, f in lista:
        f = globals().get(f) if isinstance(f, str) else f
        if (solo and pid not in solo) or f is None:
            continue
        p = Pieza(pid)
        f(p)
        ob = p.terminar()
        if pid.endswith('_izq'):
            espejar(ob, pid[:-3] + 'der')
