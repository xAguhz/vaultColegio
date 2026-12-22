"""Tren alternativo, distribución, embrague, caja manual de 5 marchas por dentro y por fuera, y semiejes.

Fuentes: manual de taller 1D (cigüeñal, pistones, levas, válvulas, cadena), 1E (bomba de aceite), 1F (bomba de
agua), 5B (transeje del motor M15: corte y despieces), 5C (embrague, bomba y cilindro receptor) y 3A (semiejes).
Medidas del manual: muñones de 52 mm, muñequillas de 42, perno de pistón de 20, vástagos de válvula de 5,5, altura
de leva de 45,0 (admisión) y 44,5 (escape), cilindros de 78 × 78. El resto de las medidas es aproximado.
Engranajes: cantidad de dientes aproximada (el manual no la da), por eso no se escriben relaciones en ningún lado.

Las cotas que comparten el bloque y la culata (g_motor) están abajo, en "cotas del motor".

Marco de trabajo de casi todo: ejey(x, z) = eje Z local a lo largo de +Y del auto (z local = y del auto),
X local = X del auto, Y local = hacia abajo. pun(r, ángulo) mide desde ARRIBA hacia ADELANTE, en el sentido en que
gira el motor visto desde la cadena.  SOLO=pid1,pid2 en el entorno arma solo esas piezas."""
import math
import os
from contextlib import contextmanager
import bpy
import numpy as np
from mathutils import Matrix, Vector
from comun import (Pieza, V, XF, YF, ZA, CIG_X, CIG_Z, CIL_Y, CARRERA, BIELA, marco, marco_xy,
                   circulo, redondear, rect, suavizar)

PI = math.pi
# ------------------------------------------------------------------ cotas del motor (iguales a las de g_motor)
MAN = CARRERA / 2                                          # radio de manivela
ANG = (0, 180, 180, 0)                                     # ángulo de cada muñequilla (1 y 4 arriba)
MUN_Y = [-0.380 + 0.090 * k for k in range(5)]             # centros de las bancadas
Y_CAD = -0.402                                             # plano medio de la cadena
XI, XE, ZL = 1.327, 1.423, 0.735                           # árboles de levas: admisión atrás, escape adelante
Z_BLOQUE = 0.6065                                          # plano de junta del bloque
H_COMP = 0.0360                                            # del perno a la cabeza del pistón
DYV = 0.0175                                               # media separación de las válvulas gemelas
DX_VAL, Z_VAL = 0.019, 0.614                               # centro de la cabeza de la válvula cerrada
WX, WZ = 1.274, 0.535                                      # bomba de agua


def pol(r, a, c=(0, 0)):
    a = math.radians(a)
    return c[0] + r * math.cos(a), c[1] + r * math.sin(a)


def ejey(x, z, y=0.0):
    return marco_xy((x, y, z), (1, 0, 0), (0, 1, 0))


def pun(r, th, y=0.0):
    """Punto en el marco ejey: th en grados desde arriba hacia adelante."""
    t = math.radians(th)
    return r * math.sin(t), -r * math.cos(t), y


@contextmanager
def movil(p, nombre):
    """Como p.parte(nombre), pero además anota en cada tornillo la parte con la que se mueve (clave 'parte')."""
    n = len(p.torn)
    with p.parte(nombre):
        yield p
    for t in p.torn[n:]:
        t['parte'] = nombre


def aro(p, p0, p1, r, ri, mat, segs=32):
    """Aro de sección rectangular viva: para piezas chicas o casi tapadas."""
    p0, p1 = V(*p0), V(*p1)
    L = (p1 - p0).length
    p.torno([(ri, 0), (r, 0), (r, L), (ri, L)], mat, p0, p1 - p0, segs, cerrado=True)


def mover(poli, dx=0.0, dy=0.0):
    return [(x + dx, y + dy) for x, y in poli]


def casco(circulos, n=20):
    """Envolvente convexa de círculos (x, y, r): lista de puntos antihoraria."""
    P = sorted({(round(x, 6), round(y, 6)) for a, b, r in circulos for x, y in circulo(r, n, (a, b))})

    def media(pts):
        h = []
        for p in pts:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return media(P) + media(P[::-1])


# plano XY de un prisma puesto en el plano XZ del auto, extruido a lo largo de Y
XZ = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


# ------------------------------------------------------------------ dientes, estriados y rodamientos
def dientes(p, n, perfil, capas, mat, r_tapa, interior=False):
    """Corona de n dientes. perfil: puntos (radio, ángulo relativo al centro del diente) de un diente, en orden
    antihorario. capas: (z, giro en rad, función que corrige el radio). r_tapa: radio hasta donde llegan las caras
    laterales (la llanta del engranaje)."""
    k, m = len(perfil), n * len(perfil)
    v, f = [], []
    for z, giro, fr in capas:
        for i in range(n):
            c = 2 * PI * i / n + giro
            for r, a in perfil:
                r = fr(r) if fr else r
                v.append((r * math.cos(c + a), r * math.sin(c + a), z))
    for c in range(len(capas) - 1):
        for j in range(m):
            l = (j + 1) % m
            f.append((c * m + j, c * m + l, (c + 1) * m + l, (c + 1) * m + j))
    base = len(v)
    for c in (0, len(capas) - 1):                          # aro que cierra cada cara contra la llanta
        for i in range(n):
            for q in (0, k - 1):
                a = 2 * PI * i / n + capas[c][1] + perfil[q][1]
                v.append((r_tapa * math.cos(a), r_tapa * math.sin(a), capas[c][0]))
    for s, c in ((0, 0), (1, len(capas) - 1)):
        for i in range(n):
            j = (i + 1) % n
            b, bj = base + s * 2 * n + 2 * i, base + s * 2 * n + 2 * j
            o, oj = c * m + i * k, c * m + j * k
            cs = [tuple(o + q for q in range(k)), (o, o + k - 1, b + 1, b), (o + k - 1, oj, bj, b + 1)]
            f += [q if s else q[::-1] for q in cs]
    for i in range(2 * n):                                 # pared de la llanta
        j = (i + 1) % (2 * n)
        f.append((base + j, base + i, base + 2 * n + i, base + 2 * n + j))
    p.agregar(v, [q[::-1] for q in f] if interior else f, mat)


def evolvente(z, m, ha=1.0, hf=1.25, alfa=21.0, juego=0.03):
    """Perfil de un diente de evolvente: 3 radios por flanco."""
    r = z * m / 2
    al = math.radians(alfa)
    rb, ra, rf = r * math.cos(al), r + ha * m, r - hf * m

    def inv(t):
        return math.tan(t) - t

    def psi(q):
        q = max(q, rb)
        return PI / (2 * z) * (1 - juego) + inv(al) - inv(math.acos(min(1, rb / q)))
    rs = [rf, r - 0.25 * m, ra]
    an = [psi(rs[1]) * 1.16 if rf < rb else psi(rf)] + [psi(q) for q in rs[1:]]
    an[0] = min(an[0], PI / z * 0.80)
    return [(q, -a) for q, a in zip(rs, an)] + [(q, a) for q, a in zip(rs[::-1], an[::-1])]


def engranaje(p, z, m, b, helice, mat, y=0.0, fase=0.0, agujero=0.0, alma=None, cubo=None, mano=1):
    """Engranaje centrado en z local = y. alma: espesor del disco (más fino que la llanta); cubo: (radio, largo).
    fase en radianes: ángulo del centro de un diente en el plano medio. mano: sentido de la hélice."""
    r = z * m / 2
    tw = math.tan(math.radians(helice)) * mano / r
    ra, ch, rf = r + m, 0.28 * m, r - 1.25 * m

    def borde(q):
        return min(q, ra - ch) if q > r else q
    capas = [(-b / 2, borde), (-b / 2 + ch, None)] + [(b / 2 - ch, None), (b / 2, borde)]
    capas = [(y + h, fase + tw * h, f) for h, f in capas]
    llanta = rf - 1.1 * m
    if not agujero or llanta < agujero + 0.002:
        dientes(p, z, evolvente(z, m), capas, mat, max(agujero, rf * 0.45))
        return
    dientes(p, z, evolvente(z, m), capas, mat, llanta)
    w = alma or b
    rc, lc = cubo or (agujero + (llanta - agujero) * 0.45, b)
    pr = [(agujero, -lc / 2), (rc, -lc / 2), (rc + 0.0008, -w / 2), (llanta - 0.0008, -w / 2), (llanta + 0.0002, -b / 2 + 0.0002),
          (llanta + 0.0002, b / 2 - 0.0002), (llanta - 0.0008, w / 2), (rc + 0.0008, w / 2), (rc, lc / 2), (agujero, lc / 2)]
    p.torno([(q, h + y) for q, h in pr], mat, segs=min(48, max(28, z)), cerrado=True)


def estrias(p, n, re, ri, y0, y1, mat, interior=False, r_tapa=None, punta=0.0, lado=0):
    """Estriado recto entre los radios re y ri. interior=True: dientes hacia adentro de un aro que llega a r_tapa.
    punta: largo del chaflán de entrada de los dientes; lado: en qué extremo va (0 = en los dos)."""
    a = PI / n
    if interior:
        pf = [(re, -a * 0.62), (ri, -a * 0.40), (ri, a * 0.40), (re, a * 0.62)]
        t = r_tapa or re * 1.1
    else:
        pf = [(ri, -a * 0.62), (re, -a * 0.40), (re, a * 0.40), (ri, a * 0.62)]
        t = r_tapa or ri * 0.6

    def corto(q):
        return re - (re - q) * 0.2 if interior else ri + (q - ri) * 0.2
    capas = [(y0, 0, None), (y1, 0, None)]
    if punta and lado:
        capas = [(y0, 0, corto), (y0 + punta, 0, None), (y1, 0, None)] if lado < 0 else [(y0, 0, None), (y1 - punta, 0, None), (y1, 0, corto)]
    elif punta:
        capas = [(y0, 0, corto), (y0 + punta, 0, None), (y1 - punta, 0, None), (y1, 0, corto)]
    dientes(p, n, pf, capas, mat, t, interior=interior)


def rod_bolas(p, ri, re, b, y, n=9, jaula='bronce', sello=None):
    """Rodamiento de bolas centrado en z = y: pistas con garganta, bolas y jaula a la vista (o tapas de goma)."""
    rm, d, e = (ri + re) / 2, (re - ri) * 0.29, (re - ri) * 0.27
    g = d * 0.55
    c = 0.0006                                               # chaflán de las pistas
    n1 = 34 if re > 0.02 else 26
    p.torno([(ri, y - b / 2 + c), (ri + c, y - b / 2), (ri + e, y - b / 2), (ri + e, y - g), (rm - d * 0.93, y), (ri + e, y + g), (ri + e, y + b / 2), (ri + c, y + b / 2), (ri, y + b / 2 - c)],
            'acero_pulido', segs=n1, cerrado=True)
    p.torno([(re - c, y - b / 2), (re, y - b / 2 + c), (re, y + b / 2 - c), (re - c, y + b / 2), (re - e, y + b / 2), (re - e, y + g), (rm + d * 0.93, y), (re - e, y - g), (re - e, y - b / 2)],
            'acero_pulido', segs=n1, cerrado=True)
    if sello:
        for s in (1, -1):
            aro(p, (0, 0, y + s * (b / 2 - 0.0018)), (0, 0, y + s * (b / 2 - 0.0006)), re - e, ri + e, sello, segs=n1)
        return
    for i in range(n):
        p.esfera((*pol(rm, 360 * i / n), y), d, 'acero_pulido', 10)
    for s in (1, -1):
        aro(p, (0, 0, y + s * d * 0.62), (0, 0, y + s * d * 0.90), rm + d * 0.42, rm - d * 0.42, jaula, segs=28)


def rod_conico(p, ri, re, b, y, s=1, n=16):
    """Rodamiento de rodillos cónicos. s = +1: el diámetro mayor de los rodillos queda hacia +z."""
    e = (re - ri)
    z0, z1 = y - s * b / 2, y + s * b / 2
    p.torno([(ri, z0), (ri + e * 0.20, z0), (ri + e * 0.20, z0 + s * b * 0.10), (ri + e * 0.42, z1 - s * b * 0.12), (ri + e * 0.52, z1 - s * b * 0.12),
             (ri + e * 0.52, z1), (ri, z1)], 'acero_pulido', segs=40, cerrado=True)
    p.torno([(re, z0 - s * b * 0.02), (re, z1 - s * b * 0.16), (ri + e * 0.86, z1 - s * b * 0.16), (ri + e * 0.62, z0 - s * b * 0.02)],
            'acero', segs=48, cerrado=True)
    for i in range(n):
        a = 360 * i / n
        q0 = V(*pol(ri + e * 0.40, a), z0 + s * b * 0.12)
        q1 = V(*pol(ri + e * 0.63, a), z1 - s * b * 0.15)
        p.cil(q0, q1, e * 0.165, 'acero_pulido', e * 0.20, bisel=0, segs=9)
    p.torno([(ri + e * 0.36, z0 - s * b * 0.02), (ri + e * 0.44, z0 - s * b * 0.02), (ri + e * 0.44, z0 + s * b * 0.13), (ri + e * 0.36, z0 + s * b * 0.13)],
            'acero_estampado', segs=36, cerrado=True)
    p.torno([(ri + e * 0.60, z1 - s * b * 0.17), (ri + e * 0.76, z1 - s * b * 0.12), (ri + e * 0.74, z1 - s * b * 0.02), (ri + e * 0.58, z1 - s * b * 0.08)],
            'acero_estampado', segs=36, cerrado=True)


def seguro(p, r, y, esp=0.0015, ancho=0.0025, a0=20, mat='acero_negro'):
    """Anillo elástico abierto, más ancho en el medio."""
    n, secs = 28, []
    for i in range(n + 1):
        t = 332 * i / n
        a = math.radians(a0 + 14 + t)
        w = ancho * (0.62 + 0.38 * math.sin(math.radians(t / 2 * 180 / 166)))
        secs.append([(q * math.cos(a), q * math.sin(a), h) for q, h in ((r, y - esp / 2), (r + w, y - esp / 2), (r + w, y + esp / 2), (r, y + esp / 2))])
    p.loft(secs, mat)


def reten(p, re, ri, b, y, s=1):
    """Retén de aceite: caja, labio y canal. s = lado por donde se ve el labio."""
    e = re - ri
    p.torno([(re, y - s * b / 2), (re, y + s * b / 2), (ri + e * 0.45, y + s * b / 2), (ri + e * 0.30, y + s * b * 0.22), (ri, y + s * b * 0.10), (ri + e * 0.08, y - s * b * 0.2),
             (ri + e * 0.50, y - s * b * 0.30), (ri + e * 0.50, y - s * b / 2)], 'goma', segs=48, cerrado=True)
    p.torno([(re + 0.0001, y + s * b * 0.36), (re + 0.0001, y + s * b * 0.52), (re - e * 0.35, y + s * b * 0.52), (re - e * 0.35, y + s * b * 0.36)], 'acero_estampado', segs=48, cerrado=True)


# ================================================================ MOTOR POR DENTRO
def ciguenal(p):
    """Cigüeñal de 5 bancadas con 8 contrapesos, piñón de distribución, placa del sensor CKP y volante con corona."""
    with p.en(ejey(CIG_X, CIG_Z)):
        b = Pieza()
        for y in MUN_Y:
            b.cil((0, 0, y - 0.0165), (0, 0, y + 0.0165), 0.0257, 'hierro_fundido', bisel=0)
        for i, y in enumerate(CIL_Y):
            x, yy, _ = pun(MAN, ANG[i])
            b.cil((x, yy, y - 0.018), (x, yy, y + 0.018), 0.0207, 'hierro_fundido', bisel=0)
            sg = -1 if ANG[i] == 0 else 1                   # hacia dónde queda la muñequilla en el Y local
            for s in (1, -1):
                y0, e = y + s * 0.02275, 0.0185
                if i == 0 and s < 0:                         # el primer brazo es más fino: deja lugar a la placa del CKP
                    y0, e = y - 0.0213, 0.0150
                arco = [(0.0615 * math.sin(t), -0.0615 * math.cos(t)) for t in [math.radians(-72 + 144 * j / 22) for j in range(23)]]
                punta = [(0.0290 * math.cos(t), MAN + 0.0290 * math.sin(t)) for t in [math.radians(15 + 150 * j / 12) for j in range(13)]]
                cont = arco + [(0.0420, -0.0060), (0.0330, 0.0150)] + punta + [(-0.0330, 0.0150), (-0.0420, -0.0060)]
                cont = [(a, c * sg) for a, c in redondear(cont, 0.006, 3)]
                b.prisma(cont, e, 'hierro_fundido', marco((0, 0, y0)), bisel=0.0028, seg=2)
        b.cil((0, 0, 0.0045), (0, 0, 0.0262), 0.0398, 'hierro_fundido', bisel=0.0015)
        c = Pieza()
        for i, y in enumerate(CIL_Y):
            sg = -1 if ANG[i] == 0 else 1
            for s in (1, -1):                                # taladros de equilibrado en el contrapeso
                for dx in ((-0.020, 0.018) if (i + s) % 2 else (0.004,)):
                    q = V(dx, -sg * 0.0520, y + s * 0.0225)
                    c.cil(q, q + V(0, -sg * 0.02, 0), 0.0045, 'acero_negro', bisel=0, segs=16)
        p.fundir(b, 'hierro_fundido', voxel=0.0016, suave=3, caras=7400, cortes=c)
        # muñones y muñequillas rectificados, con los orificios de aceite
        for y in MUN_Y:
            a = Pieza().cano((0, 0, y - 0.0108), (0, 0, y + 0.0108), 0.0260, 0.0240, 'acero_pulido', bisel=0, segs=56)
            c = Pieza()
            for s in (1, -1):
                c.cil((0, s * 0.02, y), (0, s * 0.03, y), 0.0032, 'acero_negro', bisel=0, segs=16)
            p.booleana(a, c)
        for i, y in enumerate(CIL_Y):
            x, yy, _ = pun(MAN, ANG[i])
            sg = -1 if ANG[i] == 0 else 1
            a = Pieza().cano((x, yy, y - 0.0122), (x, yy, y + 0.0122), 0.0210, 0.0192, 'acero_pulido', bisel=0, segs=48)
            c = Pieza().cil((x + 0.010, yy + sg * 0.010, y), (x + 0.03, yy + sg * 0.03, y), 0.0032, 'acero_negro', bisel=0, segs=16)
            p.booleana(a, c)
        p.cano((0, 0, 0.0050), (0, 0, 0.0170), 0.0400, 0.0385, 'acero_pulido', segs=72)          # pista del retén trasero
        # punta delantera con chaveta y rosca del perno de la polea
        a = Pieza().torno([(0, -0.3890), (0.0228, -0.3890), (0.0228, -0.3925), (0.0162, -0.3940), (0.0162, -0.4350), (0.0144, -0.4362), (0.0144, -0.4790), (0.0132, -0.4802), (0, -0.4802)][::-1], 'acero', segs=48)
        c = Pieza().cil((0, 0, -0.49), (0, 0, -0.440), 0.0062, 'acero_negro', bisel=0, segs=24)
        c.caja((0, -0.0150, -0.460), (0.0050, 0.0065, 0.030), 'acero', 0.0)
        p.booleana(a, c)
        p.caja((0, -0.0148, -0.460), (0.0049, 0.0070, 0.028), 'acero_negro', 0.0008)
        # piñón de distribución (18 dientes) con su cubo de dos planos, que mueve la bomba de aceite
        pinon_cadena(p, 18, FASE_C, 0.0192)
        a = Pieza().cano((0, 0, -0.4335), (0, 0, Y_CAD + 0.0045), 0.0196, 0.0161, 'acero', segs=48)
        c = Pieza()
        for s in (1, -1):
            c.caja((s * 0.0228, 0, -0.4240), (0.010, 0.05, 0.025), 'acero', 0.0)
        p.booleana(a, c)
        p.cil(pun(0.0178, 180, -0.4060), pun(0.0178, 180, -0.4038), 0.0012, 'impreso_blanco', bisel=0, segs=10)
        # placa del sensor CKP (corona con faltantes) atornillada al primer brazo
        n, faltan, pl = 36, {3, 4, 15, 16, 27, 28}, []
        for k in range(n):
            for t, r in ((0.0, 0.0655), (0.02, 0.0695), (0.48, 0.0695), (0.50, 0.0655)):
                a = 2 * PI * (k + t) / n
                r = 0.0655 if k in faltan else r
                pl.append((r * math.cos(a), r * math.sin(a)))
        hu = [circulo(0.0325, 48)] + [circulo(0.0068, 18, pol(0.0505, 60 * k + 30)) for k in range(6)]
        p.prisma(pl, 0.0018, 'acero_estampado', marco((0, 0, -0.3649)), bisel=0, seg=1, huecos=hu)
        for a in (48, 72, 108, 132):                     # los tornillos toman el contrapeso (abajo)
            p.tornillo((*pol(0.0420, a), -0.3658), (0, 0, -1), 5, 0.010, 'phillips', par=11, nombre='Perno de la placa de sensor')
        volante(p)


def volante(p):
    """Volante de inercia de hierro con pista de fricción, corona de arranque y rodamiento piloto."""
    pr = [(0.0190, 0.0270), (0.0500, 0.0270), (0.0540, 0.0320), (0.1000, 0.0330), (0.1080, 0.0275), (0.1330, 0.0275), (0.1345, 0.0290), (0.1345, 0.0520),
          (0.1335, 0.0530), (0.1140, 0.0530), (0.1130, 0.0520), (0.0700, 0.0520), (0.0680, 0.0480), (0.0620, 0.0430), (0.0480, 0.0400), (0.0460, 0.0370), (0.0190, 0.0370)]
    a = Pieza().torno(pr, 'hierro_fundido', segs=80, cerrado=True)
    c = Pieza()
    for k in range(6):
        c.cil((*pol(0.0580, 60 * k + 30), 0.02), (*pol(0.0580, 60 * k + 30), 0.05), 0.0050, 'hierro_fundido', bisel=0, segs=16)
        c.cil((*pol(0.1255, 60 * k), 0.040), (*pol(0.1255, 60 * k), 0.06), 0.0033, 'acero_negro', bisel=0, segs=14)
    c.cil((*pol(0.1285, 78), 0.043), (*pol(0.1285, 78), 0.06), 0.0040, 'hierro_fundido', bisel=0, segs=14)     # taladro de equilibrado
    p.booleana(a, c)
    p.torno([(0.0702, 0.0515), (0.1128, 0.0515), (0.1128, 0.0523), (0.0702, 0.0523)], 'disco_freno', segs=96, cerrado=True)      # pista rectificada
    p.cano((0, 0, 0.0365), (0, 0, 0.0385), 0.0420, 0.0192, 'acero', segs=56)                                          # platillo bajo los pernos
    for k in range(6):
        p.tornillo((*pol(0.0310, 60 * k), 0.0385), (0, 0, 1), 10, 0.022, 'brida', 'acero_negro', par=70, nombre='Perno del volante de inercia')
    rod_bolas(p, 0.0072, 0.0188, 0.0100, 0.0320, 8, sello='goma')
    n = 104                                                 # corona del arranque, montada en caliente
    ap = 2 * PI / n
    capas = [(0.0300, 0, lambda r: min(r, 0.1395)), (0.0325, 0, None), (0.0405, 0, None), (0.0415, 0, lambda r: min(r, 0.1410))]
    dientes(p, n, [(0.1378, -ap * 0.36), (0.1420, -ap * 0.17), (0.1420, ap * 0.17), (0.1378, ap * 0.36)], capas, 'acero', 0.1340)
    for k in range(3):                                      # espigas de centrado de la placa de presión
        q = pol(0.1255, 120 * k + 30)
        p.cil((*q, 0.050), (*q, 0.0575), 0.0035, 'acero', segs=14)


def piston():
    """Un pistón con sus aros y su perno (centro del perno en el origen, Z hacia arriba)."""
    R, z = 0.03888, H_COMP
    p = Pieza()
    G = [(z - 0.0062, 0.0013), (z - 0.0112, 0.0013), (z - 0.0168, 0.0022)]          # ranuras de los aros: centro y ancho
    per = [(0, z), (R - 0.0012, z), (R - 0.0004, z - 0.0008)]
    for c, w in G:
        per += [(R - 0.0002, c + w / 2), (R - 0.0036, c + w / 2), (R - 0.0036, c - w / 2), (R - 0.0002, c - w / 2)]
    per += [(R, z - 0.0190), (R, -0.0230), (R - 0.0006, -0.0240), (R - 0.0032, -0.0240), (R - 0.0034, z - 0.0200), (R - 0.0062, z - 0.0110),
            (R - 0.0100, z - 0.0070), (0, z - 0.0062)]
    a = Pieza().torno(per[::-1], 'aluminio', segs=44)
    c = Pieza()
    for s in (1, -1):
        c.caja((0, s * 0.0390, -0.0150), (0.0480, 0.0270, 0.0500), 'aluminio', 0.004)                # la falda queda en los lados de empuje
        e = V(s * 0.334, 0, 1).normalized()                                                       # rebajes para las válvulas
        for t in (1, -1):
            q = V(s * 0.0190, t * DYV, z + 0.0008)
            c.cil(q, q + e * 0.01, 0.0152 if s < 0 else 0.0132, 'aluminio', bisel=0, segs=36)
    p.booleana(a, c)
    b = Pieza()
    for s in (1, -1):                                       # cubos del perno, unidos a la cabeza y a la falda
        b.cil((0, s * 0.0135, 0), (0, s * 0.0315, 0), 0.0155, 'aluminio', bisel=0.0015, segs=36)
        b.caja((0, s * 0.0230, 0.0140), (0.0300, 0.0130, 0.0230), 'aluminio', 0.003)
        b.caja((0, s * 0.0250, 0.0020), (0.0700, 0.0045, 0.0270), 'aluminio', 0.002)
    c = Pieza().cil((0, -0.05, 0), (0, 0.05, 0), 0.0101, 'aluminio', bisel=0, segs=36)
    c.torno([(R - 0.002, -0.03), (0.06, -0.03), (0.06, 0.04), (R - 0.002, 0.04)], 'aluminio', segs=60, cerrado=True)
    p.fundir(b, 'aluminio', voxel=0.0013, suave=3, caras=600, cortes=c)
    for s in (0, 180):                                      # revestimiento oscuro de la falda
        p.torno([(R + 0.00012, -0.0215), (R + 0.00012, z - 0.0205), (R - 0.0010, z - 0.0205), (R - 0.0010, -0.0215)], 'acero_negro', segs=96, a0=s - 33, a1=s + 33, cerrado=True)
    p.prisma([(-0.0022, -0.030), (0.0022, -0.030), (0, -0.0345)], 0.0004, 'acero_negro', marco((0, 0, z + 0.0001)), bisel=0)       # flecha hacia la polea

    def segmento(zc, h, inn, mat, luz):
        g = 0.6
        pf = [(inn, zc - h / 2), (0.03893, zc - h / 2), (0.03893, zc + h / 2), (inn, zc + h / 2)]
        with p.en(Matrix.Rotation(math.radians(luz), 4, 'Z')):
            p.torno(pf, mat, segs=44, a0=g, a1=360 - g, cerrado=True)
    segmento(G[0][0], 0.0011, 0.0358, 'acero_pulido', 45)
    segmento(G[1][0], 0.0011, 0.0358, 'acero_negro', 225)
    for s, luz in ((1, 10), (-1, 190)):                     # aro de aceite: dos rieles y el expansor ondulado
        segmento(G[2][0] + s * 0.00085, 0.0004, 0.0362, 'acero_pulido', luz)
    n = 64
    onda = [((0.0378 + 0.0006 * (k % 2)) * math.cos(2 * PI * k / n), (0.0378 + 0.0006 * (k % 2)) * math.sin(2 * PI * k / n), G[2][0]) for k in range(n)]
    p.barrido(rect(0.0008, 0.0010), onda, 'acero', cerrado=True, arriba=(0, 0, 1))
    p.cano((0, -0.0272, 0), (0, 0.0272, 0), 0.0100, 0.0058, 'acero_pulido', bisel=0.0004, segs=24)
    for s in (1, -1):
        with p.en(marco((0, s * 0.0287, 0), (0, 1, 0))):
            seguro(p, 0.0088, 0, 0.0012, 0.0014, 90)
    return p


def biela():
    """Biela de perfil doble T con sombrerete; pie en el origen y cabeza en z = -BIELA."""
    L = BIELA
    b = Pieza()
    b.cil((0, -0.0110, 0), (0, 0.0110, 0), 0.0145, 'hierro_fundido', bisel=0.0015, segs=40)
    b.cil((0, -0.0118, -L), (0, 0.0118, -L), 0.0275, 'hierro_fundido', bisel=0.0015, segs=56)
    b.prisma([(-0.0230, -L + 0.012), (0.0230, -L + 0.012), (0.0125, -L + 0.034), (0.0085, -0.006), (-0.0085, -0.006), (-0.0125, -L + 0.034)], 0.0145, 'hierro_fundido', XZ, bisel=0.0015)
    for s in (1, -1):                                       # apoyos de los pernos
        b.caja((s * 0.0265, 0, -L), (0.0130, 0.0200, 0.0400), 'hierro_fundido', 0.003)
    b.caja((0, 0, -L - 0.0270), (0.018, 0.0120, 0.0070), 'hierro_fundido', 0.002)     # nervio del sombrerete
    c, c2 = Pieza(), Pieza()
    c.cil((0, -0.03, 0), (0, 0.03, 0), 0.0101, 'acero', bisel=0, segs=40)
    c.cil((0, -0.03, -L), (0, 0.03, -L), 0.0225, 'acero', bisel=0, segs=56)
    hueco = redondear([(-0.0060, -L + 0.0330), (0.0060, -L + 0.0330), (0.0085, -L + 0.0420), (0.0050, -0.0180), (-0.0050, -0.0180), (-0.0085, -L + 0.0420)], 0.0035, 4)
    for s in (1, -1):
        c2.prisma(hueco, 0.0100, 'hierro_fundido', Matrix.Translation((0, s * 0.0077, 0)) @ XZ, bisel=0.0008)
        c2.caja((s * 0.0320, 0, -L), (0.0230, 0.04, 0.0005), 'acero_negro', 0)         # plano de unión del sombrerete
    p = Pieza()
    p.booleana(Pieza().fundir(b, 'hierro_fundido', voxel=0.0013, suave=3, caras=950), c, c2)
    aro(p, (0, -0.0115, 0), (0, 0.0115, 0), 0.0106, 0.0101, 'bronce', segs=28)
    for a0 in (2, 182):                                     # semicojinetes
        p.torno([(0.0211, -0.0098), (0.0226, -0.0098), (0.0226, 0.0098), (0.0211, 0.0098)], 'aluminio', (0, 0, -L), (0, 1, 0), segs=56, a0=a0, a1=a0 + 176, cerrado=True)
    for s in (1, -1):
        q = V(s * 0.0268, 0, -L)
        p.cil(q + V(0, 0, 0.0185), q + V(0, 0, 0.0240), 0.0058, 'acero_negro', bisel=0.0008, segs=16)
        p.cil(q + V(0, 0, -0.0320), q + V(0, 0, -0.0190), 0.0038, 'acero', segs=14)
        p.tornillo(q + V(0, 0, -0.0200), (0, 0, -1), 8, 0.045, 'tuerca_brida', 'acero_negro', nombre='Tuerca del sombrerete de biela (15 N·m y dos giros de 45°)')
    return p


def pistones(p):
    a, b = piston(), biela()
    for i, y in enumerate(CIL_Y):
        M = Matrix.Translation((CIG_X, y, CIG_Z + (MAN if ANG[i] == 0 else -MAN) + BIELA))
        for q, n in ((a, 'piston'), (b, 'biela')):
            with movil(p, f'{n}_{i + 1}'):
                p.sumar(q, M)


# ------------------------------------------------------------------ cadena: recorrido y fases
R_TEN, Z_TEN = 0.200, 0.530                                # arco del tensor: la cadena apoya por delante, a x = 1,379


def _recorrido():
    """Eslabones de la cadena: puntos (x, z) de los pernos, paso y fase de cada piñón. Recorrido horario visto desde
    la cadena: cigüeñal → ramal flojo sobre el arco del tensor (atrás) → admisión → escape → ramal tirante."""
    C, E, I = np.array((CIG_X, CIG_Z)), np.array((XE, ZL)), np.array((XI, ZL))

    def tangente(a, ra, b, rb):
        """Recta que sale de un círculo a y llega al b; radio positivo = giro horario, negativo = antihorario."""
        d = b - a
        L = np.linalg.norm(d)
        u = d / L
        n = np.array((-u[1], u[0]))
        s = (ra - rb) / L
        m = n * math.sqrt(1 - s * s) + u * s
        return a + m * ra, b + m * rb

    def arco(c, r, p0, p1, n=70):
        a0, a1 = math.atan2(*(p0 - c)[::-1]), math.atan2(*(p1 - c)[::-1])
        if r > 0 and a1 > a0:
            a1 -= 2 * PI
        if r < 0 and a1 < a0:
            a1 += 2 * PI
        return [c + abs(r) * np.array((math.cos(a0 + (a1 - a0) * i / n), math.sin(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

    def camino(paso, xt):
        rc, rl = 18 * paso / 2 / PI, 36 * paso / 2 / PI
        T = np.array((xt - R_TEN, Z_TEN))
        c1, t0 = tangente(C, rc, T, -R_TEN)
        t1, i0 = tangente(T, -R_TEN, I, rl)
        i1, e0 = tangente(I, rl, E, rl)
        e1, c0 = tangente(E, rl, C, rc)
        ram = arco(T, -R_TEN, t0, t1)
        P = np.array(arco(C, rc, c0, c1) + ram + arco(I, rl, i0, i1) + arco(E, rl, e0, e1) + [c0])
        return P, np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))], ram, (e1, c0)
    mejor = min((abs(camino(q, 1.379)[1][-1] / q / 2 % 1 - 0.0), q) for q in np.linspace(0.00765, 0.00782, 60))
    paso = mejor[1]
    n = int(round(camino(paso, 1.379)[1][-1] / paso / 2)) * 2
    a, b = 1.360, 1.392
    for _ in range(40):                                    # ajuste fino con el tensor: la cadena cierra justa
        x = (a + b) / 2
        largo = camino(paso, x)[1][-1]
        if (largo < n * paso) == (camino(paso, b)[1][-1] > camino(paso, a)[1][-1]):
            a = x
        else:
            b = x
    P, s, ram, tenso = camino(paso, x)
    q = np.linspace(0, s[-1], n, endpoint=False)
    pts = np.stack([np.interp(q, s, P[:, k]) for k in (0, 1)], 1)
    fases = []
    for c, z in ((C, 18), (I, 36), (E, 36)):
        k = int(np.argmin(np.abs(np.linalg.norm(pts - c, axis=1) - z * paso / 2 / PI)))
        fases.append(math.atan2(-(pts[k] - c)[1], (pts[k] - c)[0]) + PI / z)           # el diente va entre dos rodillos
    return pts, paso, fases, ram, tenso


ESL, PASO, (FASE_C, FASE_I, FASE_E), RAMAL, TENSO = _recorrido()


def pinon_cadena(p, z, fase, r_tapa, y=Y_CAD, mat='acero'):
    """Corona de un piñón de cadena: valles redondos donde asientan los rodillos y dientes afinados en los costados."""
    R, rr, a, w = z * PASO / 2 / PI, 0.0024, PI / z, 0.0042
    pf = [(R - rr, -a), (R - 0.72 * rr, -a + 0.70 * rr / R), (R - 0.10 * rr, -a + 1.0 * rr / R), (R + 0.0012, -a * 0.36), (R + 0.0026, -a * 0.14)]
    pf += [(r, -q) for r, q in pf[::-1][:-1]]

    def fino(q):
        return q if q < R else R + (q - R) * 0.55
    dientes(p, z, pf, [(y - w / 2, fase, fino), (y - w / 2 + 0.0009, fase, None), (y + w / 2 - 0.0009, fase, None), (y + w / 2, fase, fino)], mat, r_tapa)


def _guia(p, pts, afuera, mat_z, mat_c, alto, celdas, ancho=0.0150):
    """Guía de cadena: patín de plástico con pestañas sobre un cuerpo en doble T con celdas. pts (x, z) sobre la cara
    que toca la cadena; afuera = vector (x, z) hacia el lado contrario a la cadena."""
    c = suavizar([(x, Y_CAD, z) for x, z in pts], n=26)
    T = np.gradient(c, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    Y = np.array((0, 1.0, 0))
    N = np.cross(T, Y)
    if N[13] @ np.array((afuera[0], 0, afuera[1])) < 0:
        N = -N
    w, n = ancho / 2, len(c)
    hs = [alto * (0.55 + 0.45 * math.sin(PI * i / (n - 1))) for i in range(n)]

    def tira(perfil, mat):
        p.loft([[c[i] + Y * a + N[i] * h for a, h in perfil(hs[i])] for i in range(n)], mat)
    tira(lambda h: [(-w, -0.0016), (-w + 0.0012, -0.0016), (-w + 0.0016, 0.0), (w - 0.0016, 0.0), (w - 0.0012, -0.0016), (w, -0.0016), (w, 0.0030), (-w, 0.0030)], mat_z)
    tira(lambda h: [(-w + 0.001, 0.0029), (-w + 0.001, 0.0047), (w - 0.001, 0.0047), (w - 0.001, 0.0029)], mat_c)
    tira(lambda h: [(-0.0014, 0.0045), (-0.0014, 0.0030 + h), (0.0014, 0.0030 + h), (0.0014, 0.0045)], mat_c)
    tira(lambda h: [(-0.0050, 0.0030 + h), (-0.0050, 0.0050 + h), (0.0050, 0.0050 + h), (0.0050, 0.0030 + h)], mat_c)
    for k in range(celdas):
        i = int((k + 0.5) / celdas * (n - 1))
        M = Matrix((Vector(T[i]), Vector((0, 1, 0)), Vector(N[i]))).transposed()
        p.caja(c[i] + N[i] * (0.0037 + hs[i] / 2), (0.0016, 0.0100, hs[i]), mat_c, 0.0004, M, seg=1)
    return c, N, hs, T


def cadena(p):
    """Cadena de rodillos con todos sus eslabones, guía fija (adelante), tensor articulado (atrás) y tensor hidráulico."""
    n = len(ESL)
    ocho = []                                               # placa en forma de ocho
    for c, s in ((PASO, 0), (0, 180)):
        ocho += [(c + 0.0032 * math.cos(math.radians(s + t)), 0.0032 * math.sin(math.radians(s + t))) for t in (-66, -22, 22, 66)]
        ocho.append((PASO / 2, 0.0023 if s == 0 else -0.0023))
    k = len(ocho)
    caras = [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)]
    marcas = (n // 2 - 4, n // 2 + 6)
    with movil(p, 'eslabones'):
        for i in range(n):
            a, b = ESL[i], ESL[(i + 1) % n]
            ext = i % 2
            mat = 'zincado_amarillo' if i in marcas or i == 1 else 'acero_negro' if ext else 'acero'
            with p.en(marco_xy((a[0], Y_CAD, a[1]), (b[0] - a[0], 0, b[1] - a[1]), (0, 1, 0))):
                for s in (1, -1):
                    y = s * (0.0052 if ext else 0.0037)
                    p.agregar([(x, z, y + e) for e in (-0.00065, 0.00065) for x, z in ocho], caras, mat)
                    if ext:                                     # cabezas remachadas de los pernos
                        for q in (0, PASO):
                            x6 = [(q + 0.0013 * math.cos(PI * j / 3), 0.0013 * math.sin(PI * j / 3)) for j in range(6)]
                            cr = [tuple(range(6, 12))] + [(j, (j + 1) % 6, 6 + (j + 1) % 6, 6 + j) for j in range(6)]
                            p.agregar([(x, z, y + s * e) for e in (0.0002, 0.0010) for x, z in x6], cr if s > 0 else [t[::-1] for t in cr], 'acero_pulido')
                p.cil((0, 0, -0.0031), (0, 0, 0.0031), 0.0024, 'acero_pulido', bisel=0, segs=8)
    # guía n.º 1, fija, del lado tirante (adelante)
    a, b = TENSO
    u = (b - a) / np.linalg.norm(b - a)
    fuera = np.array((u[1], -u[0])) * (1 if u[1] > 0 else -1)
    med = [a + u * L + fuera * (0.0034 + e) for L, e in ((0.030, 0.003), (0.080, 0.0), (0.150, 0.0), (0.215, 0.0), (0.262, 0.003))]
    c, N, hs, T = _guia(p, med, fuera, 'plastico_marron', 'plastico_liso', 0.0060, 11)
    for i in (3, 21):
        o = V(*(c[i] + N[i] * 0.0140))
        M = Matrix((Vector(T[i]), Vector((0, 1, 0)), Vector(N[i]))).transposed()
        p.caja(V(*(c[i] + N[i] * 0.0085)), (0.0175, 0.0100, 0.0090), 'plastico_liso', 0.002, M)
        p.cano(o - V(0, 0.0060, 0), o + V(0, 0.0105, 0), 0.0085, 0.0034, 'plastico_liso', segs=28)
        p.tornillo(o - V(0, 0.0060, 0), (0, -1, 0), 6, 0.024, 'brida', par=11, nombre='Perno de la guía n.º 1 de la cadena')
    # tensor articulado, del lado flojo (atrás): brazo curvo que empuja la cadena hacia adelante
    x0, x1, x2 = (np.array(RAMAL[i]) for i in (0, 35, 70))
    ax, bx = x1 - x0, x2 - x0                                # centro del arco por tres puntos
    D = 2 * (ax[0] * bx[1] - ax[1] * bx[0])
    cen = x0 + np.array((bx[1] * (ax @ ax) - ax[1] * (bx @ bx), ax[0] * (bx @ bx) - bx[0] * (ax @ ax))) / D
    a0, a1 = (math.atan2(*(q - cen)[::-1]) for q in (x0, x2))
    r = R_TEN - 0.0034
    pts = [cen + r * np.array((math.cos(t), math.sin(t))) for t in np.linspace(a0 - 0.16, a1, 11)]
    c, N, hs, T = _guia(p, pts, (-1, 0), 'plastico_marron', 'aluminio_fundido', 0.0085, 11, 0.0160)
    o = V(*(c[-1] + N[-1] * 0.0060)) + V(*T[-1]) * 0.008       # pivote arriba
    p.cano(o - V(0, 0.0080, 0), o + V(0, 0.0080, 0), 0.0105, 0.0060, 'aluminio_fundido', segs=32)
    p.cano(o - V(0, 0.0092, 0), o + V(0, 0.0110, 0), 0.0058, 0.0042, 'zincado', segs=24)
    p.tornillo(o - V(0, 0.0092, 0), (0, -1, 0), 8, 0.032, 'brida', par=25, nombre='Perno del tensor de la cadena')
    # tensor hidráulico: cuerpo de aluminio con dos orejas, émbolo con cremallera y resorte
    i = 1
    o = V(*(c[i] + N[i] * (hs[i] + 0.0050)))
    e = V(*N[i]).normalized()
    with p.en(marco_xy(o, (0, 1, 0), e)):
        p.cil((0, 0, 0), (0, 0, 0.022), 0.0052, 'acero_pulido', segs=24)
        for k in range(5):
            aro(p, (0, 0, 0.0018 + k * 0.0021), (0, 0, 0.0028 + k * 0.0021), 0.0056, 0.0046, 'acero', segs=20)
        OR = ((0.0205, 0.0290), (-0.0185, 0.0190))
        b = Pieza()
        b.cil((0, 0, 0.0125), (0, 0, 0.0410), 0.0112, 'aluminio_fundido', bisel=0.002)
        b.caja((0.0030, 0, 0.0270), (0.0150, 0.0230, 0.0250), 'aluminio_fundido', 0.003)
        for y, zz in OR:
            b.cil((0.0000, y, zz), (0.0110, y, zz), 0.0085, 'aluminio_fundido', bisel=0.001)
            b.caja((0.0055, y * 0.6, zz), (0.0100, 0.0200, 0.0130), 'aluminio_fundido', 0.002)
        q = Pieza().cil((0, 0, 0.005), (0, 0, 0.026), 0.0054, 'acero_negro', bisel=0, segs=24)
        for y, zz in OR:
            q.cil((-0.02, y, zz), (0.03, y, zz), 0.0033, 'aluminio', bisel=0, segs=16)
        q.caja((0.0205, 0, 0.027), (0.0200, 0.0700, 0.0600), 'aluminio', 0)
        p.fundir(b, 'aluminio_fundido', voxel=0.0012, suave=2, caras=1500, cortes=q)
        p.caja((-0.0120, 0, 0.0190), (0.0030, 0.0060, 0.0100), 'acero_negro', 0.001)       # traba del émbolo
        p.cil((-0.0135, 0, 0.0220), (-0.0100, 0, 0.0220), 0.0020, 'acero', segs=12)
        for y, zz in OR:
            p.tornillo((0.0000, y, zz), (-1, 0, 0), 6, 0.022, 'brida', par=11, nombre='Perno del tensor hidráulico de la cadena')


# ------------------------------------------------------------------ levas y válvulas
ALZA = {'adm': 0.0090, 'esc': 0.0085}
R_BASE = 0.0180                                            # 2 × 18 + alzada = altura de leva del manual
X_LEVA = {'adm': XI, 'esc': XE}
SEMI = 76.0                                                # medio ángulo de la leva (con rampas)
DESFASE = (0, 540, 180, 360)                               # orden de encendido 1-3-4-2


def alza(lado, beta):
    beta = (beta + 180) % 360 - 180
    return 0.0 if abs(beta) >= SEMI else ALZA[lado] / 2 * (1 + math.cos(PI * beta / SEMI))


def eje_valvula(lado):
    s = -1 if lado == 'adm' else 1
    d = V(CIG_X + s * DX_VAL, 0, Z_VAL) - V(X_LEVA[lado], 0, ZL)
    return d.normalized(), d.length


def nariz(lado, i):
    """Ángulo de la punta de la leva del cilindro i con el 1 en PMS de compresión (apertura máxima de admisión 110°
    después del PMS de cruce y de escape 110° antes: valores típicos, no del manual)."""
    d, _ = eje_valvula(lado)
    return math.degrees(math.atan2(d.x, d.z)) - ((470 if lado == 'adm' else 250) + DESFASE[i]) / 2


def perfil_leva(lado, th, n=42):
    """Contorno de la leva para seguidor plano (función soporte: base + alzada)."""
    out = []
    for k in range(n):
        b = -180 + 360 * k / n
        h = R_BASE + alza(lado, b)
        dh = (alza(lado, b + 0.05) - alza(lado, b - 0.05)) / math.radians(0.1)
        a = math.radians(th + b)
        out.append((h * math.sin(a) + dh * math.cos(a), -(h * math.cos(a) - dh * math.sin(a))))
    return out


def arboles_levas(p):
    """Dos árboles huecos con 8 levas cada uno, sus piñones y el actuador del VVT en el de admisión (atrás)."""
    for lado in ('adm', 'esc'):
        with p.en(ejey(X_LEVA[lado], ZL)), movil(p, f'leva_{lado}'):
            yf = 0.0000
            pr = [(0.0055, -0.3885), (0.0116, -0.3885), (0.0118, -0.3877), (0.0118, -0.3690), (0.0098, -0.3675)]
            for y in CIL_Y:                                 # muñones entre las dos levas de cada cilindro
                pr += [(0.0098, y - 0.0085), (0.0114, y - 0.0077), (0.0114, y + 0.0077), (0.0098, y + 0.0085)]
            pr += [(0.0098, yf - 0.020), (0.0112, yf - 0.0195), (0.0112, yf - 0.002), (0.0104, yf), (0.0055, yf)]
            p.torno(pr, 'acero_pulido', segs=32, cerrado=True)
            p.cil((0, 0, yf - 0.006), (0, 0, yf - 0.003), 0.0056, 'acero', segs=24)
            for i, y in enumerate(CIL_Y):
                for s in (1, -1):
                    p.prisma(perfil_leva(lado, nariz(lado, i)), 0.0130, 'acero', marco((0, 0, y + s * DYV)), bisel=0.0007, seg=1)
                p.cil(pun(0.008, nariz(lado, i) + 180, y), pun(0.01155, nariz(lado, i) + 180, y), 0.0016, 'acero_negro', bisel=0, segs=12)      # orificio de aceite
            if lado == 'adm':
                for y in (-0.3835, -0.3735):                 # anillos de aceite del primer muñón
                    aro(p, (0, 0, y - 0.0008), (0, 0, y + 0.0008), 0.01185, 0.0110, 'acero_negro', segs=32)
                # leva dentada del sensor de fase (CMP), en la punta trasera
                p.prisma([(r * math.cos(t), r * math.sin(t)) for r, t in [((0.0160 if (k // 2) % 2 == 0 else 0.0122), 2 * PI * k / 12) for k in range(12)]],
                         0.0060, 'acero', marco((0, 0, yf - 0.006)), bisel=0.0005, seg=1)
                vvt(p)
            else:
                pinon_escape(p)


def pinon_escape(p):
    y = Y_CAD
    pinon_cadena(p, 36, FASE_E, 0.0390)
    a = Pieza().torno([(0.0050, y - 0.0040), (0.0175, y - 0.0040), (0.0185, y - 0.0016), (0.0360, y - 0.0016), (0.0370, y - 0.0021), (0.0392, y - 0.0021), (0.0392, y + 0.0021),
                       (0.0370, y + 0.0021), (0.0360, y + 0.0016), (0.0170, y + 0.0016), (0.0165, y + 0.0134), (0.0050, y + 0.0134)], 'acero', segs=72, cerrado=True)
    c = Pieza().cil((*pol(0.0265, 60), y - 0.02), (*pol(0.0265, 60), y + 0.02), 0.0035, 'acero', bisel=0, segs=16)
    for k in range(5):
        c.caja((*pol(0.0315, 72 * k + 20), y - 0.0022), (0.0070, 0.0024, 0.0040), 'acero', 0, Matrix.Rotation(math.radians(72 * k + 20), 3, 'Z'))
    p.booleana(a, c)
    p.cil((0, 0, y - 0.0080), (0, 0, y - 0.0030), 0.0125, 'acero', bisel=0.001, segs=36)
    p.cil((0, 0, y - 0.0083), (0, 0, y - 0.0070), 0.0050, 'acero_negro', bisel=0, segs=20)
    x, yy, _ = pun(0.0400, 60)                              # marca de puesta a punto
    p.cil((x, yy, y - 0.0024), (x, yy, y - 0.0019), 0.0013, 'impreso_blanco', bisel=0, segs=10)


def vvt(p):
    """Actuador del VVT: piñón, carcasa de paletas con tapa atornillada y perno central (60 N·m)."""
    y = Y_CAD
    pinon_cadena(p, 36, FASE_I, 0.0390)
    p.cano((0, 0, y - 0.0028), (0, 0, y + 0.0030), 0.0392, 0.0120, 'acero', segs=48)
    p.cano((0, 0, y + 0.0028), (0, 0, y + 0.0134), 0.0170, 0.0120, 'acero', segs=28)
    con = []                                                # carcasa lobulada: tres cámaras salientes y tres valles con los tornillos
    for k in range(96):
        t = 2 * PI * k / 96
        r = 0.0355 + 0.0041 * math.tanh(2.6 * math.cos(3 * t))
        con.append((r * math.cos(t), r * math.sin(t)))
    c = Pieza()
    c.cil((0, 0, y - 0.05), (0, 0, y - 0.0125), 0.0165, 'aluminio', bisel=0, segs=40)
    c.cil((0, 0, y - 0.05), (0, 0, y + 0.0040), 0.0056, 'acero_negro', bisel=0, segs=24)
    for k in range(3):                                       # rebajes de la tapa, con forma de gajo
        g = [pol(0.0210, 120 * k + t) for t in range(-32, 33, 8)] + [pol(0.0320, 120 * k + t) for t in range(32, -33, -8)]
        c.prisma(redondear(g, 0.002, 3), 0.0060, 'aluminio', marco((0, 0, y - 0.0195)), bisel=0)
    p.booleana(Pieza().prisma(con, 0.0150, 'aluminio', marco((0, 0, y - 0.0100)), bisel=0.0016, seg=2), c)
    p.torno([(0.0060, y - 0.0128), (0.0163, y - 0.0128), (0.0163, y - 0.0118), (0.0060, y - 0.0118)], 'acero', segs=40, cerrado=True)
    for k in range(3):
        x, yy = pol(0.0338, 120 * k + 60)
        p.cil((x, yy, y - 0.0150), (x, yy, y - 0.0030), 0.0052, 'aluminio', bisel=0.0008, segs=20)
        p.tornillo((x, yy, y - 0.0150), (0, 0, -1), 6, 0.020, 'brida', nombre='Tornillo de la carcasa del VVT')
    p.tornillo((0, 0, y - 0.0128), (0, 0, -1), 10, 0.036, 'brida', 'acero_negro', par=60, nombre='Perno del piñón del árbol de levas de admisión')
    x, yy, _ = pun(0.0400, -30)
    p.cil((x, yy, y - 0.0032), (x, yy, y - 0.0025), 0.0013, 'impreso_blanco', bisel=0, segs=10)


def valvulas(p):
    """16 válvulas con resorte, platillo, chavetas, retén, asiento del resorte y botador con su calce. Las de los
    cilindros en cruce, admisión o escape aparecen abiertas lo que manda la leva."""
    TIP = R_BASE + 0.0035                                    # punta del vástago: bajo el calce y la cara del botador
    for lado, rc in (('adm', 0.0140), ('esc', 0.0120)):
        d, L = eje_valvula(lado)
        LV = L - TIP
        for i, yc in enumerate(CIL_Y):
            h = alza(lado, -nariz(lado, i) + math.degrees(math.atan2(d.x, d.z)))
            for s in (-1, 1):                               # 1 a 8 desde la cadena
                nv = f'{lado}_{2 * i + (1 if s < 0 else 2)}'
                base = V(X_LEVA[lado], yc + s * DYV, ZL)
                with p.en(marco_xy(base + d * (TIP + h), (0, 1, 0), d)), movil(p, 'val_' + nv):               # partes móviles: Z local hacia la cabeza
                    pr = [(0, 0), (0.00273, 0.0006), (0.00273, LV - 0.0230)]
                    for k in range(1, 6):                     # tulipa
                        t = (k / 5) ** 0.8
                        pr.append((0.00273 + (rc - 0.0014 - 0.00273) * (1 - math.sqrt(max(0, 1 - t ** 2.6))), LV - 0.0230 + 0.0200 * t))
                    pr += [(rc, LV - 0.0020), (rc, LV - 0.0008), (rc - 0.0005, LV), (0, LV)]
                    p.torno(pr, 'acero' if lado == 'adm' else 'escape_caliente', segs=16)
                    p.torno([(0.0036, 0.0028), (0.0036, 0.0085), (0.0072, 0.0085), (0.0078, 0.0062), (0.0112, 0.0062), (0.0110, 0.0040), (0.0062, 0.0038)],
                            'acero_negro', segs=16, cerrado=True)                                       # platillo
                    for a0 in (4, 184):                      # chavetas
                        p.torno([(0.0023, 0.0020), (0.0044, 0.0020), (0.0030, 0.0078)], 'acero', segs=12, a0=a0, a1=a0 + 172, cerrado=True)
                    p.torno([(0, -0.0035), (0.0134, -0.0035), (0.0137, -0.0031), (0.0137, -0.0013)], 'acero_pulido', segs=22)        # calce
                    p.torno([(0, -0.0010), (0.0138, -0.0010), (0.0139, -0.0028), (0.0145, -0.0028), (0.0150, -0.0022), (0.0150, 0.0215),
                             (0.0145, 0.0220), (0.0137, 0.0220), (0.0135, 0.0008), (0, 0.0008)], 'acero', segs=22)                               # botador
                with p.en(marco_xy(base + d * TIP, (0, 1, 0), d)):                     # partes fijas a la culata
                    with movil(p, 'res_' + nv):
                        p.resorte((0, 0, 0.0064 + h), (0, 0, 0.0412), 0.0090, 0.0014, 5.4, 'acero_negro', planas=0.9, n=62, segs=5)
                    aro(p, (0, 0, 0.0411), (0, 0, 0.0424), 0.0115, 0.0058, 'acero_estampado', segs=16)
                    p.torno([(0.0029, 0.0300), (0.0048, 0.0300), (0.0060, 0.0345), (0.0060, 0.0400), (0.0029, 0.0400)], 'goma', segs=10, cerrado=True)


# ------------------------------------------------------------------ bombas
def lobulos(n, r, e, m):
    return [pol(r + e * math.cos(n * t), math.degrees(t)) for t in [2 * PI * k / m for k in range(m)]]


COL = V(CIG_X + 0.030, -0.3775, 0.3390)                    # toma del colador, contra la cara de abajo del bloque


def bombas(p):
    """Bomba de aceite (rotores y válvula de seguridad, con el colador) y bomba de agua."""
    with p.en(ejey(CIG_X, CIG_Z)):
        y0, y1, ex = -0.4332, -0.4238, 0.0022
        ag = [(max(-0.0180, min(0.0180, x)), y) for x, y in circulo(0.0199, 48)]    # dos planos que toma el piñón del cigüeñal
        M = marco((0, 0, (y0 + y1) / 2))
        with movil(p, 'rotor_int'):
            p.prisma(lobulos(9, 0.0300, ex, 90), y1 - y0, 'acero', M, bisel=0.0004, seg=1, huecos=[ag])
        with movil(p, 'rotor_ext'):
            p.prisma(circulo(0.0415, 64, (0, ex)), y1 - y0, 'acero_negro', M, bisel=0.0005, seg=1, huecos=[mover(lobulos(10, 0.0322, ex, 100), 0, ex)])
        # válvula de seguridad, dentro del resalto que tiene la tapa de distribución (la placa del rotor es de esa pieza)
        q, e = V(-0.0500, 0.0275, -0.4340), V(-1, 0, 0)
        p.torno([(0, 0), (0.0040, 0), (0.0040, 0.003), (0.0060, 0.004), (0.0060, 0.012), (0.0045, 0.0125), (0, 0.0125)], 'acero_pulido', q, e, segs=24)
        p.resorte(q + e * 0.0125, q + e * 0.0270, 0.0042, 0.0008, 6, 'acero', segs=5, n=66)
        p.cil(q + e * 0.0270, q + e * 0.0285, 0.0060, 'acero', segs=24)
        with p.en(marco(q + e * 0.0295, e)):
            seguro(p, 0.0045, 0, 0.0009, 0.0015)
    colador(p)
    bomba_agua(p)


def colador(p):
    """Colador de aceite: brida al bloque, caño y campana con malla cerca del fondo del cárter."""
    a, F = COL, marco(COL - V(0, 0, 0.0032), (0, 0, -1))
    p.prisma(casco([(0, 0, 0.0105), (0.019, 0.003, 0.0065), (-0.019, 0.003, 0.0065)]), 0.0032, 'acero_estampado', F @ Matrix.Translation((0, 0, -0.0016)), bisel=0.0006)
    for s in (1, -1):
        p.tornillo(F @ V(s * 0.019, 0.003, 0), (0, 0, -1), 6, 0.016, 'brida', par=11, nombre='Perno del colador de la bomba de aceite')
    c = V(CIG_X, -0.262, 0.2130)
    ruta = [a, a - V(0, 0, 0.012), V(CIG_X + 0.026, -0.360, 0.3150), V(CIG_X + 0.010, -0.312, 0.2930), V(CIG_X + 0.002, -0.272, 0.2760), V(CIG_X, -0.262, 0.2550), c + V(0, 0, 0.012)]
    p.tubo(ruta, 0.0078, 'acero_estampado', segs=16, paso=0.006)
    p.torno([(0.0075, 0.0170), (0.0095, 0.0135), (0.0150, 0.0115), (0.0290, 0.0085), (0.0330, 0.0040), (0.0335, 0.0000), (0.0350, -0.0004), (0.0350, -0.0014), (0.0322, -0.0014), (0.0318, 0.0040),
             (0.0282, 0.0074), (0.0075, 0.0100)], 'acero_estampado', c, segs=48, cerrado=True)
    for k in range(-6, 7):                                   # malla
        w = math.sqrt(0.0318 ** 2 - (k * 0.0048) ** 2)
        p.cil(c + V(k * 0.0048, -w, 0), c + V(k * 0.0048, w, 0), 0.00055, 'acero', bisel=0, segs=5)
        p.cil(c + V(-w, k * 0.0048, 0.0008), c + V(w, k * 0.0048, 0.0008), 0.00055, 'acero', bisel=0, segs=5)


def bomba_agua(p):
    """Bomba de agua: cuerpo atornillado al bloque, rodamiento integrado, brida de la polea y turbina."""
    with p.en(ejey(WX, WZ)):
        y0 = -0.3912                                         # apoyo en el bloque; hacia -y sale el eje
        PO = [pol(0.0585, -a) for a in (18, 75, 140, 200, 262, 318)]      # mismos agujeros que el bloque
        b = Pieza()
        b.torno([(0, y0), (0.0560, y0), (0.0560, y0 - 0.0060), (0.0480, y0 - 0.0085), (0.0300, y0 - 0.0170), (0.0210, y0 - 0.0260), (0.0190, y0 - 0.0440), (0, y0 - 0.0440)], 'aluminio_fundido', segs=56)
        for x, y in PO:
            b.cil((x, y, y0), (x, y, y0 - 0.0085), 0.0080, 'aluminio_fundido', bisel=0.001)
            b.prisma([(0.014, -0.040), (0.050, -0.008), (0.050, -0.003), (0.014, -0.003)], 0.0040, 'aluminio_fundido',
                     Matrix.Translation((0, 0, y0)) @ Matrix.Rotation(math.atan2(y, x), 4, 'Z') @ XZ, bisel=0.001)          # nervios
        c = Pieza().caja((0, 0, y0 + 0.01), (0.2, 0.2, 0.02), 'aluminio', 0)
        for x, y in PO:
            c.cil((x, y, y0 - 0.03), (x, y, y0 + 0.03), 0.0034, 'aluminio', bisel=0, segs=16)
        c.torno([(0, y0 - 0.0040), (0.0440, y0 - 0.0040), (0.0450, y0 + 0.01), (0, y0 + 0.01)], 'aluminio_fundido', segs=48)
        c.cil((0, 0, -0.46), (0, 0, y0 - 0.0150), 0.0135, 'aluminio', bisel=0, segs=36)
        c.cil(pun(0.012, 180, y0 - 0.0200), pun(0.040, 180, y0 - 0.0200), 0.0022, 'acero_negro', bisel=0, segs=12)     # testigo de fugas
        p.fundir(b, 'aluminio_fundido', voxel=0.0014, suave=2, caras=2400, cortes=c)
        for k, (x, y) in enumerate(PO):
            p.tornillo((x, y, y0 - 0.0085), (0, 0, -1), 6, 0.026, 'tuerca_brida' if k == 5 else 'brida', par=25, nombre='Perno y tuerca de la bomba de agua')
        p.cano((0, 0, y0 - 0.0445), (0, 0, y0 - 0.0160), 0.0134, 0.0112, 'acero_pulido', segs=36)
        p.cano((0, 0, y0 - 0.0438), (0, 0, y0 - 0.0425), 0.0112, 0.0062, 'goma', segs=32)
        with movil(p, 'impulsor'):
            p.cil((0, 0, y0 - 0.0510), (0, 0, y0 + 0.0150), 0.0062, 'acero_pulido', segs=24)
            a = Pieza().torno([(0, -0.4380), (0.0120, -0.4380), (0.0125, -0.4412), (0.0355, -0.4412), (0.0360, -0.4417), (0.0360, -0.4445), (0.0355, -0.4450), (0.0130, -0.4450), (0.0125, -0.4482), (0, -0.4482)], 'acero', segs=56)
            c = Pieza()
            for k in range(4):
                c.cil((*pol(0.0280, 90 * k + 45), -0.46), (*pol(0.0280, 90 * k + 45), -0.43), 0.0033, 'acero_negro', bisel=0, segs=14)
            p.booleana(a, c)
        # sello mecánico y turbina de paletas curvas
        with movil(p, 'impulsor'):
            p.torno([(0.0062, y0 - 0.0040), (0.0160, y0 - 0.0040), (0.0160, y0 - 0.0015), (0.0125, y0 + 0.0010), (0.0062, y0 + 0.0010)], 'acero_negro', segs=32, cerrado=True)
            p.torno([(0.0060, y0 + 0.0012), (0.0370, y0 + 0.0012), (0.0370, y0 + 0.0027), (0.0110, y0 + 0.0034), (0.0100, y0 + 0.0140), (0.0060, y0 + 0.0150)], 'acero_estampado', segs=48, cerrado=True)
            for k in range(7):
                lin = [V(*pol(r, 360 * k / 7 + 62 * ((r - 0.0095) / 0.0272) ** 0.9), 0) for r in np.linspace(0.0095, 0.0367, 8)]
                secs = []
                for j, o in enumerate(lin):
                    d = (lin[min(j + 1, 7)] - lin[max(j - 1, 0)]).normalized()
                    n, h = V(-d.y, d.x, 0) * 0.0007, y0 + 0.0130 - 0.0050 * j / 7
                    secs.append([o - n + V(0, 0, y0 + 0.0022), o + n + V(0, 0, y0 + 0.0022), o + n + V(0, 0, h), o - n + V(0, 0, h)])
                p.loft(secs, 'acero_estampado')


# ================================================================ TRANSMISIÓN
# Cotas según el corte del transeje del manual (5B), a escala. y crece hacia la izquierda del auto.
EI = V(1.375, 0, 0.400)                                    # eje de entrada (coaxial con el cigüeñal)
EC = V(1.318, 0, 0.344)                                    # contraeje
ED = V(1.200, 0, 0.300)                                    # diferencial
Y_BRIDA, Y_JUNTA, Y_TAPA = 0.036, 0.180, 0.3765            # cara al motor, unión de las dos cajas, tapa lateral
A_IC, A_CD = (EI - EC).length, (EC - ED).length
# marcha: dientes del eje de entrada, dientes del contraeje, centro y ancho (cantidades aproximadas)
PARES = {1: (11, 39, 0.1890, 0.0190), 2: (19, 36, 0.2580, 0.0165), 3: (25, 32, 0.2760, 0.0140), 4: (29, 28, 0.3430, 0.0155), 5: (33, 25, 0.3897, 0.0155)}
Z_PF, Z_CF, Y_FIN = 17, 70, 0.1612                         # piñón de ataque y corona
M_FIN = 2 * A_CD / (Z_PF + Z_CF)
M_R, Z_RI, Z_RL, Z_RC, Y_LOCO = 0.0025, 15, 32, 43, 0.2075 # marcha atrás: módulo y dientes de entrada, loco y manguito; loco en neutro


def _eje_loco():
    d1, d2 = M_R * (Z_RI + Z_RL) / 2, M_R * (Z_RL + Z_RC) / 2
    u = (EC - EI) / A_IC
    a = (d1 ** 2 - d2 ** 2 + A_IC ** 2) / (2 * A_IC)
    return EI + u * a + V(-u.z, 0, u.x) * math.sqrt(d1 ** 2 - a ** 2)       # la solución de adelante y abajo: atrás van los rieles


EG = _eje_loco()                                           # eje de marcha atrás
RIEL = {'baja': V(1.290, 0, 0.448), 'alta': V(1.318, 0, 0.463), 'quinta': V(1.290, 0, 0.476)}
TORRE = V(1.255, 0.262, 0)                                 # eje (vertical) de cambio y selección


def angulo(a, b):
    """Ángulo de la línea a → b en el marco ejey."""
    return math.atan2(-(b.z - a.z), b.x - a.x)


def mecanizar(p, b, mat, cortes, voxel=None, suave=3, caras=None, masa=None, exacto=True):
    """Fundición con cortes que se pueden superponer entre sí. b: borrador (se funde por vóxeles) o masa: Masa."""
    a = masa.objeto(mat, caras) if masa else Pieza().fundir(b, mat, voxel=voxel, suave=suave, caras=caras)._objeto()
    aux = []
    for c in cortes if isinstance(cortes, (list, tuple)) else [cortes]:
        o = c._objeto()
        aux.append(o)
        md = a.modifiers.new('b', 'BOOLEAN')
        md.object, md.operation, md.solver, md.use_self, md.material_mode = o, 'DIFFERENCE', 'EXACT', True, 'TRANSFER'
    p._evaluar(a)
    for o in aux:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    return p


# ------------------------------------------------------------------ embrague
def embrague(p):
    """Disco, placa de presión con diafragma, rodamiento de empuje, eje de desembrague y su brazo exterior."""
    with p.en(ejey(EI.x, EI.z)):
        # --- disco: dos forros ranurados sobre una chapa, amortiguador con 4 resortes y cubo estriado
        with movil(p, 'disco'):
            for y0, y1 in ((0.0533, 0.0565), (0.0581, 0.0613)):
                a = Pieza().torno([(0.0660, y0), (0.1070, y0), (0.1070, y1), (0.0660, y1)], 'pastilla', segs=60, cerrado=True)
                c = Pieza()
                ye = y0 if y0 < 0.056 else y1
                for k in range(18):
                    with c.en(Matrix.Rotation(2 * PI * k / 18, 4, 'Z')):
                        c.caja((0.0870, 0, ye), (0.0600, 0.0016, 0.0020), 'pastilla', 0)
                        for r in (0.0740, 0.0990):
                            c.cil((*pol(r, 10), ye - 0.0016), (*pol(r, 10), ye + 0.0016), 0.0032, 'pastilla', bisel=0, segs=8)
                p.booleana(a, c)
                for k in range(18):
                    for r in (0.0740, 0.0990):
                        q = pol(r, 20 * k + 10)
                        s = 1 if ye == y1 else -1
                        p.cil((*q, ye - s * 0.0017), (*q, ye - s * 0.0010), 0.0022, 'bronce', bisel=0, segs=6)
            p.cano((0, 0, 0.0566), (0, 0, 0.0580), 0.1020, 0.0300, 'acero_estampado', bisel=0.0002, segs=64)
            vent = [redondear([(0.0265, -0.0125), (0.0420, -0.0125), (0.0420, 0.0125), (0.0265, 0.0125)], 0.003, 3)]
            for s, y in ((-1, 0.0520), (1, 0.0626)):             # chapas del amortiguador, con ventanas
                hu = [circulo(0.0170, 32)]
                for k in range(4):
                    hu.append([(x * math.cos(k * PI / 2) - w * math.sin(k * PI / 2), x * math.sin(k * PI / 2) + w * math.cos(k * PI / 2)) for x, w in vent[0]])
                p.prisma(circulo(0.0520, 44), 0.0018, 'acero_estampado', marco((0, 0, y)), bisel=0.0005, seg=1, huecos=hu)
            for k in range(4):
                with p.en(Matrix.Rotation(k * PI / 2, 4, 'Z')):
                    p.resorte((0.0342, -0.0118, 0.0573), (0.0342, 0.0118, 0.0573), 0.0062, 0.0015, 5.5, 'resorte_azul', segs=6, n=46)
                    x, y = pol(0.0455, 45)
                    p.cil((x, y, 0.0505), (x, y, 0.0641), 0.0036, 'acero', bisel=0.0008, segs=12)
            for k in range(12):
                x, y = pol(0.0585, 30 * k)
                p.cil((x, y, 0.0556), (x, y, 0.0590), 0.0028, 'acero', bisel=0.0005, segs=10)
            estrias(p, 20, 0.0127, 0.0113, 0.0465, 0.0770, 'acero', interior=True, r_tapa=0.0160)
            p.torno([(0.0158, 0.0465), (0.0168, 0.0470), (0.0168, 0.0765), (0.0158, 0.0770)], 'acero', segs=40, cerrado=True)
            p.cano((0, 0, 0.0552), (0, 0, 0.0594), 0.0270, 0.0160, 'acero', segs=40)
        # --- plato de presión de hierro, con orejas
        with movil(p, 'placa'):
            a = Pieza().torno([(0.0640, 0.0616), (0.1085, 0.0616), (0.1090, 0.0620), (0.1090, 0.0700), (0.1040, 0.0720), (0.0990, 0.0720), (0.0975, 0.0755), (0.0935, 0.0755), (0.0915, 0.0715), (0.0660, 0.0715), (0.0640, 0.0700)],
                              'hierro_fundido', segs=56, cerrado=True)
            p.sumar(a)
        with movil(p, 'placa'):
            for k in range(3):
                with p.en(Matrix.Rotation(math.radians(120 * k + 30), 4, 'Z')):
                    p.caja((0.1110, 0.000, 0.0670), (0.0120, 0.0170, 0.0070), 'hierro_fundido', 0.002)
                    for j in range(3):                           # láminas elásticas tangenciales
                        p.caja((0.1085, 0.0130, 0.0715 + j * 0.0007), (0.0070, 0.0350, 0.0005), 'acero_pulido', 0)
                    for yy, z0, z1 in ((0.0, 0.0700, 0.0750), (0.0260, 0.0705, 0.0750)):
                        p.cil((0.1085, yy, z0), (0.1085, yy, z1), 0.0029, 'acero', bisel=0.0006, segs=12)
        # --- tapa estampada: pestaña atornillada al volante, ventanas y borde interior vuelto
        with movil(p, 'tapa'):
            t = 0.0024
            pr = [(0.1160, 0.0532), (0.1333, 0.0532), (0.1333, 0.0556), (0.1185, 0.0560), (0.1165, 0.0585), (0.1155, 0.0775), (0.1125, 0.0815), (0.0960, 0.0870), (0.0800, 0.0880), (0.0760, 0.0860),
                  (0.0745, 0.0840), (0.0765, 0.0830), (0.0800, 0.0855), (0.0955, 0.0846), (0.1105, 0.0795), (0.1130, 0.0770), (0.1140, 0.0575)]
            a = Pieza().torno(pr, 'acero_estampado', segs=66, cerrado=True)
            c = Pieza()
            for k in range(6):
                c.cil((*pol(0.1255, 60 * k), 0.04), (*pol(0.1255, 60 * k), 0.07), 0.0042, 'acero', bisel=0, segs=14)
                with c.en(Matrix.Rotation(math.radians(60 * k + 30), 4, 'Z')):
                    c.caja((0.1420, 0, 0.055), (0.0220, 0.0640, 0.0100), 'acero', 0.004)
                with c.en(Matrix.Rotation(math.radians(120 * (k // 2) + 30 + (0 if k % 2 else 21)), 4, 'Z')):
                    c.caja((0.1180, 0, 0.0690), (0.0180, 0.0230, 0.0120), 'acero', 0.002)
            p.booleana(a, c)
            for k in range(6):
                p.tornillo((*pol(0.1255, 60 * k), 0.0556), (0, 0, 1), 8, 0.018, 'brida', par=23, nombre='Perno de la tapa del embrague')
            # --- diafragma: 18 dedos, con agujeros redondos en el fondo de las ranuras
            nd, con = 18, []
            for k in range(nd):
                a0, w = 360 * k / nd, 360 / nd
                con += [pol(0.0330, a0 + w * 0.05), pol(0.0330, a0 + w * 0.5), pol(0.0330, a0 + w * 0.95), pol(0.0480, a0 + w * 0.955), pol(0.0720, a0 + w * 0.962)]
                con += [(pol(0.0760, a0 + w)[0] + 0.0036 * math.cos(math.radians(a0 + w + g)), pol(0.0760, a0 + w)[1] + 0.0036 * math.sin(math.radians(a0 + w + g))) for g in (-150, -90, -30, 30, 90, 150)]
                con += [pol(0.0720, a0 + w * 1.038), pol(0.0480, a0 + w * 1.045)]
            d = Pieza()
            d.agregar(*_anillo_plano(con, [pol(0.1010, 360 * k / 90) for k in range(90)], 0.0022), 'acero')
            for v in d.v:
                r = np.hypot(v[:, 0], v[:, 1])
                v[:, 2] += 0.0962 - (r - 0.033) * 0.255 + 0.0022 * np.clip((0.045 - r) / 0.012, 0, 1) ** 2
            p.sumar(d)
            for r, y in ((0.0868, 0.0850), (0.0868, 0.0800)):    # aros de apoyo y remaches con resalto
                p.torno([(r + 0.0016 * math.cos(t), y + 0.0016 * math.sin(t)) for t in [2 * PI * k / 6 for k in range(6)]], 'acero_pulido', segs=54, cerrado=True)
            for k in range(9):
                q = pol(0.0800, 40 * k + 10)
                p.cil((*q, 0.0780), (*q, 0.0888), 0.0030, 'acero', bisel=0.0007, segs=12)
        # --- rodamiento de empuje con su porta de plástico
        with movil(p, 'rodamiento'):
            p.torno([(0.0190, 0.0975), (0.0325, 0.0975), (0.0345, 0.0990), (0.0345, 0.1010), (0.0240, 0.1015), (0.0240, 0.1070), (0.0190, 0.1070)], 'acero_pulido', segs=36, cerrado=True)
            p.torno([(0.0262, 0.1016), (0.0350, 0.1016), (0.0360, 0.1030), (0.0360, 0.1120), (0.0345, 0.1132), (0.0262, 0.1132)], 'acero', segs=36, cerrado=True)
            p.cano((0, 0, 0.1075), (0, 0, 0.1230), 0.0255, 0.0188, 'plastico_marron', segs=40)
            for s in (1, -1):                                    # orejas donde empuja el eje de desembrague
                p.caja((0.0030, s * 0.0330, 0.1165), (0.0260, 0.0170, 0.0050), 'plastico_marron', 0.0015)
                p.tubo([(-0.008, s * 0.0330, 0.1195), (0.004, s * 0.0400, 0.1215), (0.015, s * 0.0330, 0.1195)], 0.0009, 'acero_pulido', segs=6, paso=0.004)
    # --- eje de desembrague vertical, con dos brazos; el brazo exterior lo mueve el cilindro receptor
    with movil(p, 'horquilla'):
        ex, ey = E_DES.x, E_DES.y
        p.torno([(0, 0.330), (0.0075, 0.330), (0.0080, 0.332), (0.0080, 0.520), (0.0072, 0.522), (0.0072, 0.550), (0.0064, 0.552), (0, 0.552)], 'acero', (ex, ey, 0), segs=28)
        for s in (1, -1):
            zc = EI.z + s * 0.0400
            b = Pieza().cil((ex, ey, zc - 0.0070), (ex, ey, zc + 0.0070), 0.0135, 'acero', bisel=0.001)
            b.prisma(casco([(ex - 0.004, ey, 0.0095), (EI.x + 0.004, ey + 0.0060, 0.0060)]), 0.0075, 'acero', marco((0, 0, zc)), bisel=0.001)
            b.cil((EI.x + 0.003, ey + 0.0050, zc - s * 0.0005), (EI.x + 0.003, ey + 0.0050, zc - s * 0.0120), 0.0050, 'acero', bisel=0.001)
            mecanizar(p, b, 'acero', Pieza().cil((ex, ey, 0.30), (ex, ey, 0.55), 0.0079, 'acero', bisel=0, segs=24), 0.0014, 3, 700)
            p.cil((ex, ey - 0.0145, zc), (ex, ey + 0.0145, zc), 0.0022, 'acero_negro', segs=10)             # pasador elástico
        za = Z_REC
        b = Pieza().cil((ex, ey, za - 0.0095), (ex, ey, za + 0.0095), 0.0135, 'acero', bisel=0.001)
        b.prisma(casco([(ex, ey, 0.0085), (ex + 0.002, ey + 0.030, 0.0065), (ex + 0.003, Y_REC, 0.0070)]), 0.0070, 'acero', marco((0, 0, za)), bisel=0.0015)
        b.prisma(casco([(ex, ey, 0.0040), (ex + 0.003, Y_REC, 0.0030)]), 0.0150, 'acero', marco((0, 0, za)), bisel=0.002)
        b.cil((ex - 0.004, Y_REC, za), (ex + 0.0115, Y_REC, za), 0.0100, 'acero', bisel=0.002)
        b.caja((ex, ey - 0.0145, za), (0.0190, 0.0170, 0.0165), 'acero', 0.003)                     # orejas de la mordaza
        c = Pieza().cil((ex, ey, 0.50), (ex, ey, 0.58), 0.0073, 'acero', bisel=0, segs=28).caja((ex, ey - 0.020, za), (0.0022, 0.030, 0.04), 'acero_negro', 0)
        c.esfera((ex + 0.0140, Y_REC, za), 0.0068, 'acero', 20)
        mecanizar(p, b, 'acero', c, 0.0014, 3, 1700)
        p.tornillo((ex + 0.0095, ey - 0.0165, za), (1, 0, 0), 8, 0.026, 'brida', par=23, nombre='Perno del brazo de desembrague')
    p.torno([(0.0082, 0.5195), (0.0135, 0.5195), (0.0135, 0.5250), (0.0082, 0.5250)], 'goma', (ex, ey, 0), segs=28, cerrado=True)       # sello superior
    for z in (0.346, 0.511):
        p.cano((ex, ey, z - 0.007), (ex, ey, z + 0.007), 0.0104, 0.0081, 'bronce', segs=28)


def _anillo_plano(ext_int, circ, e):
    """Chapa plana entre un contorno interior cualquiera (estrellado) y un círculo exterior, por triangulación polar."""
    a = [(x, y) for x, y in ext_int]
    na, nb = len(a), len(circ)
    ang = lambda q: math.atan2(q[1], q[0]) % (2 * PI)
    # interior: cada dedo se arma con un abanico hacia el aro r = 0,0825
    med = [pol(0.0825, 360 * k / nb) for k in range(nb)]
    v = [(*q, -e / 2) for q in a + med + list(circ)] + [(*q, e / 2) for q in a + med + list(circ)]
    n = na + 2 * nb
    f = []

    def cara(q):
        f.append(tuple(q[::-1]))
        f.append(tuple(i + n for i in q))
    por = na // 18
    pd = nb // 18
    for k in range(18):
        i0 = k * por
        dedo = [i0 + j for j in range(por)]                  # punta (0-2), flanco derecho (3-4), agujero (5-10), flanco del dedo siguiente (11-12)
        ant = [((k - 1) % 18) * por + j for j in range(por)]
        iz = [ant[12], ant[11], ant[10], ant[9], ant[8]]     # flanco izquierdo del dedo, de la punta al fondo
        de = [dedo[3], dedo[4], dedo[5], dedo[6], dedo[7]]
        cara([dedo[0], dedo[1], dedo[2], de[0], iz[0]])
        for j in range(4):
            cara([iz[j], de[j], de[j + 1], iz[j + 1]])
        arco = [na + (k * pd + j) % nb for j in range(pd + 1)]
        cara([iz[4], de[4]] + arco[::-1])
    for j in range(nb):
        l = (j + 1) % nb
        cara([na + j, na + nb + j, na + nb + l, na + l])
        f.append((na + nb + j, na + nb + j + n, na + nb + l + n, na + nb + l))
    for i in range(na):
        l = (i + 1) % na
        f.append((i, l, l + n, i + n))
    return v, f


E_DES = V(1.420, 0.118, 0)                                 # eje de desembrague (vertical)
Y_REC, Z_REC = 0.168, 0.538                                # eje del cilindro receptor (paralelo a X)


# ------------------------------------------------------------------ sincronizadores
def cono_y_garras(p, R, y, s, alma_r):
    """Garras y cono de un engranaje loco. y: cara del engranaje; s: lado hacia el sincronizador."""
    n = int(round(R * 1000 * 1.0))
    a, b = sorted((y - s * 0.0005, y + s * 0.0040))
    estrias(p, n, R, R - 0.0020, a, b, 'acero', r_tapa=alma_r, punta=0.0011, lado=s)
    p.torno([(alma_r, y + s * 0.0035), (R - 0.0035, y + s * 0.0035), (R - 0.0052, y + s * 0.0108), (alma_r, y + s * 0.0108)], 'acero_pulido', segs=48, cerrado=True)


def anillo_sinc(p, R, y, s, doble=False):
    """Anillo sincronizador de bronce con dientes y tres muescas para las chavetas. y: cara del engranaje."""
    n = int(round(R * 1000 * 1.0))
    a, b = sorted((y + s * 0.0062, y + s * 0.0093))
    estrias(p, n, R, R - 0.0020, a, b, 'bronce', r_tapa=R - 0.0032, punta=0.0010, lado=s)
    p.torno([(R - 0.0046, y + s * 0.0062), (R - 0.0021, y + s * 0.0062), (R - 0.0021, y + s * 0.0135), (R - 0.0064, y + s * 0.0135)], 'bronce', segs=48, cerrado=True)
    if doble:                                               # segunda: cono intermedio de acero y anillo interior
        p.torno([(R - 0.0062, y + s * 0.0045), (R - 0.0047, y + s * 0.0045), (R - 0.0066, y + s * 0.0140), (R - 0.0081, y + s * 0.0140)], 'acero_pulido', segs=48, cerrado=True)
        p.torno([(R - 0.0086, y + s * 0.0045), (R - 0.0064, y + s * 0.0045), (R - 0.0083, y + s * 0.0128), (R - 0.0100, y + s * 0.0128)], 'bronce', segs=48, cerrado=True)


def cubo_y_manguito(p, nombre, R, r_eje, y0, y1, ranura, re, dientes_r=None):
    """Cubo estriado con chavetas y resortes, y manguito deslizante con garganta para la horquilla. y0..y1: manguito;
    ranura: (y0, y1) de la garganta; re: radio exterior; dientes_r: (y0, y1) de los dientes rectos de marcha atrás."""
    n = int(round(R * 1000 * 1.0))
    ym, h = (y0 + y1) / 2, min(0.0135, (y1 - y0) * 0.70)
    estrias(p, n, R - 0.0002, R - 0.0022, ym - h / 2, ym + h / 2, 'acero', r_tapa=R - 0.0058)
    p.torno([(r_eje, ym - h / 2), (r_eje + 0.0050, ym - h / 2), (r_eje + 0.0056, ym - 0.0030), (R - 0.0062, ym - 0.0030), (R - 0.0056, ym - h / 2), (R - 0.0056, ym + h / 2), (R - 0.0062, ym + 0.0030),
             (r_eje + 0.0056, ym + 0.0030), (r_eje + 0.0050, ym + h / 2), (r_eje, ym + h / 2)], 'acero', segs=40, cerrado=True)
    for k in range(3):                                       # chavetas del sincronizador
        with p.en(Matrix.Rotation(2 * PI * k / 3 + 0.3, 4, 'Z')):
            p.caja((R - 0.0022, 0, ym), (0.0036, 0.0058, (y1 - y0) * 0.86), 'acero_pulido', 0.0010, seg=1)
    for s in (1, -1):
        seguro(p, R - 0.0088, ym + s * (h / 2 - 0.0012), 0.0012, 0.0014, 40 * s)
    with movil(p, nombre):
        estrias(p, n, R + 0.0012, R - 0.0012, y0, y1, 'acero', interior=True, r_tapa=R + 0.0030)
        ri, rf = R + 0.0028, R + 0.0060
        pr = [(ri, y0), (re - 0.0008, y0), (re, y0 + 0.0008), (re, ranura[0]), (rf, ranura[0]), (rf, ranura[1]), (re, ranura[1])]
        if dientes_r:
            pr += [(re, dientes_r[0] - 0.0004), (rf, dientes_r[0]), (rf, dientes_r[1]), (ri, dientes_r[1])]
            r = Z_RC * M_R / 2
            ym2, b = (dientes_r[0] + dientes_r[1]) / 2, dientes_r[1] - dientes_r[0]
            engranaje(p, Z_RC, M_R, b, 0, 'acero', ym2, angulo(EC, EG), agujero=rf - 0.0002)
        else:
            pr += [(re, y1 - 0.0008), (re - 0.0008, y1), (ri, y1)]
        p.torno(pr, 'acero_pulido', segs=46, cerrado=True)


def jaula_agujas(p, r, re, y0, y1):
    """Rodamiento de agujas con jaula de resina."""
    for a, b in ((y0, y0 + 0.0016), (y1 - 0.0016, y1)):
        aro(p, (0, 0, a), (0, 0, b), re - 0.0002, r + 0.0002, 'plastico_natural', segs=22)
    n = 16
    rm = (r + re) / 2
    for k in range(n):
        p.cil((*pol(rm, 360 * k / n), y0 + 0.0014), (*pol(rm, 360 * k / n), y1 - 0.0014), (re - r) * 0.42, 'acero_pulido', bisel=0, segs=6)


R_ALTA, R_BAJA = 0.0290, 0.0425                            # radio del estriado de los sincronizadores
F_IC = angulo(EI, EC)


def _fase_marcha_atras():
    """Fase del piñón recto de entrada para que, con el loco corrido, sus dientes caigan en los huecos del loco."""
    th, paso = angulo(EG, EI), 2 * PI / Z_RL
    hueco = (angulo(EG, EC) + PI / Z_RL - th) % paso - paso / 2
    return th + PI - hueco * Z_RL / Z_RI


def eje_entrada(p):
    """Eje de entrada: piñones tallados de 1ª, marcha atrás (recto) y 2ª; 3ª y 4ª locos con el sincronizador de alta, y
    5ª loca con el suyo en la punta, detrás del rodamiento izquierdo."""
    with p.en(ejey(EI.x, EI.z)):
        m = {k: 2 * A_IC / (a + b) for k, (a, b, _, _) in PARES.items()}
        pr = [(0, 0.0420), (0.0062, 0.0420), (0.0071, 0.0430), (0.0071, 0.0525), (0.0096, 0.0540), (0.0096, 0.0920), (0.0122, 0.0940), (0.0122, 0.1590), (0.0125, 0.1592), (0.0125, 0.1765), (0.0140, 0.1770),
              (0.0140, 0.2170), (0.0150, 0.2180), (0.0150, 0.2480), (0.0160, 0.2490), (0.0160, 0.2905), (0.0150, 0.2910), (0.0150, 0.3530), (0.0145, 0.3535), (0.0145, 0.4030), (0.0135, 0.4035), (0.0135, 0.4310),
              (0.0120, 0.4315), (0.0120, 0.4325), (0.0135, 0.4330), (0.0135, 0.4380), (0.0125, 0.4390), (0, 0.4390)]
        p.torno(pr, 'acero_pulido', segs=36)
        estrias(p, 20, 0.0112, 0.0098, 0.0550, 0.0900, 'acero', punta=0.0025)
        a, _, y, b = PARES[1]
        engranaje(p, a, m[1], b, 27, 'acero', y, F_IC, agujero=0.0122)
        engranaje(p, Z_RI, M_R, 0.0240, 0, 'acero', 0.2310, _fase_marcha_atras(), agujero=0.0130)
        a, _, y, b = PARES[2]
        engranaje(p, a, m[2], b, 30, 'acero', y, F_IC, agujero=0.0145)
        # 3ª y 4ª locas sobre agujas, con el sincronizador de alta entre las dos
        for k, s in ((3, 1), (4, -1)):
            a, _, y, b = PARES[k]
            jaula_agujas(p, 0.0150, 0.0186, y - b / 2, y + b / 2)
            with movil(p, f'libre_{k}a'):
                engranaje(p, a, m[k], b, 32, 'acero', y, F_IC, agujero=0.0186, alma=b * 0.62, cubo=(0.0235, b))
                cono_y_garras(p, R_ALTA, y + s * b / 2, s, 0.0186)
            anillo_sinc(p, R_ALTA, y + s * b / 2, s)
        cubo_y_manguito(p, 'desplazable_34', R_ALTA, 0.0150, 0.2960, 0.3230, (0.3062, 0.3128), 0.0405)
        seguro(p, 0.0143, 0.3190, 0.0014, 0.0022)
        # rodamientos
        reten(p, 0.0245, 0.0122, 0.0070, 0.1535, -1)
        rod_bolas(p, 0.0125, 0.0260, 0.0150, 0.1685, 9)
        rod_bolas(p, 0.0145, 0.0310, 0.0190, 0.3635, 9)
        seguro(p, 0.0302, 0.3715, 0.0016, 0.0032, 100)
        p.cano((0, 0, 0.3732), (0, 0, 0.3818), 0.0186, 0.0145, 'acero', segs=32)
        # 5ª y su sincronizador
        a, _, y, b = PARES[5]
        with movil(p, 'libre_5a'):
            engranaje(p, a, m[5], b, 32, 'acero', y, F_IC, agujero=0.0186, alma=b * 0.55, cubo=(0.0235, b))
            cono_y_garras(p, R_ALTA, y + b / 2, 1, 0.0186)
        anillo_sinc(p, R_ALTA, y + b / 2, 1)
        cubo_y_manguito(p, 'desplazable_5', R_ALTA, 0.0135, 0.4090, 0.4280, (0.4155, 0.4220), 0.0405)
        seguro(p, 0.0120, 0.4320, 0.0011, 0.0035, 200)


def contraeje(p):
    """Contraeje: piñón de ataque tallado, 1ª y 2ª locas con el sincronizador de baja (su manguito lleva los dientes
    rectos de la marcha atrás), 3ª, 4ª y 5ª estriadas al eje, y rodamientos de rodillos cónicos."""
    with p.en(ejey(EC.x, EC.z)):
        m = {k: 2 * A_IC / (a + b) for k, (a, b, _, _) in PARES.items()}

        def fase(z):
            return F_IC + PI + PI / z
        pr = [(0, 0.1240), (0.0110, 0.1240), (0.0125, 0.1252), (0.0125, 0.1430), (0.0160, 0.1440), (0.0160, 0.1790), (0.0170, 0.1795), (0.0170, 0.2660), (0.0160, 0.2670), (0.0160, 0.3510), (0.0128, 0.3520), (0.0128, 0.3720),
              (0.0120, 0.3725), (0.0120, 0.3990), (0.0100, 0.4000), (0.0100, 0.4180), (0.0090, 0.4190), (0, 0.4190)]
        p.torno(pr, 'acero_pulido', segs=36)
        engranaje(p, Z_PF, M_FIN, 0.0340, 24, 'acero', Y_FIN, angulo(EC, ED), agujero=0.0140)
        for k, s in ((1, 1), (2, -1)):
            _, z, y, b = PARES[k]
            jaula_agujas(p, 0.0170, 0.0205, y - b / 2, y + b / 2)
            with movil(p, f'libre_{k}a'):
                engranaje(p, z, m[k], b, 27 if k == 1 else 30, 'acero', y, fase(z), agujero=0.0205, alma=b * 0.5, cubo=(0.0290, b), mano=-1)
                cono_y_garras(p, R_BAJA, y + s * b / 2, s, 0.0290)
            anillo_sinc(p, R_BAJA, y + s * b / 2, s, doble=k == 2)
        cubo_y_manguito(p, 'desplazable_12', R_BAJA, 0.0170, 0.2115, 0.2380, (0.2155, 0.2215), 0.0505, (0.2250, 0.2380))
        for k in (3, 4, 5):
            _, z, y, b = PARES[k]
            engranaje(p, z, m[k], b, 32, 'acero', y, fase(z), agujero=0.0158 if k < 5 else 0.0118, alma=b * 0.60, cubo=(0.0225 if k < 5 else 0.0185, b), mano=-1)
        p.cano((0, 0, 0.2832), (0, 0, 0.3350), 0.0205, 0.0159, 'acero', segs=36)                 # espaciador de 3ª y 4ª
        rod_conico(p, 0.0125, 0.0260, 0.0165, 0.1340, 1)
        rod_conico(p, 0.0128, 0.0280, 0.0170, 0.3625, -1)
        p.cano((0, 0, 0.3722), (0, 0, 0.3818), 0.0170, 0.0119, 'acero', segs=32)
        p.tornillo((0, 0, 0.3978), (0, 0, 1), 18, 0.02, 'tuerca_brida', par=100, nombre='Tuerca del contraeje (se reemplaza y se calafatea)')


def eje_marcha_atras(p):
    """Eje fijo de marcha atrás y piñón loco de dientes rectos, en neutro (corrido hacia el motor)."""
    with p.en(ejey(EG.x, EG.z)):
        p.torno([(0, 0.1660), (0.0078, 0.1660), (0.0085, 0.1670), (0.0085, 0.2750), (0.0120, 0.2756), (0.0120, 0.2960), (0.0112, 0.2970), (0, 0.2970)], 'acero_pulido', segs=32)
        with movil(p, 'loco_r'):
            z = Z_RL
            engranaje(p, z, M_R, 0.0150, 0, 'acero', Y_LOCO, angulo(EG, EC) + PI / z, agujero=0.0112, alma=0.0075, cubo=(0.0185, 0.0150))
            p.torno([(0.0110, Y_LOCO + 0.0070), (0.0185, Y_LOCO + 0.0070), (0.0185, Y_LOCO + 0.0095), (0.0145, Y_LOCO + 0.0100), (0.0145, Y_LOCO + 0.0165), (0.0185, Y_LOCO + 0.0170), (0.0185, Y_LOCO + 0.0195), (0.0110, Y_LOCO + 0.0200)],
                    'acero', segs=36, cerrado=True)                                           # garganta para la palanca
            p.cano((0, 0, Y_LOCO - 0.0076), (0, 0, Y_LOCO + 0.0201), 0.0112, 0.0086, 'bronce', segs=32)
        p.cano((0, 0, 0.2735), (0, 0, 0.2752), 0.0150, 0.0086, 'zincado', segs=32)
    q = EG + V(0, 0.2860, 0)
    e = V(1, 0, 0)
    p.cano(q + e * 0.0385, q + e * 0.0400, 0.0085, 0.0045, 'aluminio', segs=24)
    p.tornillo(q + e * 0.0400, e, 8, 0.040, 'brida', par=23, nombre='Perno del eje de marcha atrás')


# ------------------------------------------------------------------ horquillas
def _horquilla(p, eje, riel, y, rg, e=0.0060, g=0.0125):
    """Horquilla de acero: arco que abraza la garganta del manguito, brazo y cubo sobre el riel. rg: radio de la garganta."""
    with p.en(ejey(eje.x, eje.z)):
        d = (riel.x - eje.x, -(riel.z - eje.z))
        a, n = math.degrees(math.atan2(d[1], d[0])), 0.9 if g > 0.01 else 0.55
        b = Pieza()
        b.torno([(rg + 0.0006, y - e / 2), (rg + g, y - e / 2), (rg + g, y + e / 2), (rg + 0.0006, y + e / 2)], 'acero', segs=72, a0=a - 88, a1=a + 88, cerrado=True)
        b.torno([(rg + g - 0.0040, y - e * n), (rg + g + 0.0005, y - e * n), (rg + g + 0.0005, y + e * n), (rg + g - 0.0040, y + e * n)], 'acero', segs=72, a0=a - 70, a1=a + 70, cerrado=True)     # nervio
        L = math.hypot(*d)
        with b.en(Matrix.Rotation(math.radians(a), 4, 'Z')):
            b.prisma([(rg + 0.006, -0.020), (L, -0.0090), (L, 0.0090), (rg + 0.006, 0.020)], e, 'acero', marco((0, 0, y)), bisel=0.001)
            b.prisma([(rg + 0.006, -0.004), (L, -0.004), (L, 0.004), (rg + 0.006, 0.004)], e * 2.2, 'acero', marco((0, 0, y)), bisel=0.001)
        b.cil((*d, y - 0.0115), (*d, y + 0.0115), 0.0112, 'acero', bisel=0.001)
        c = Pieza().cil((*d, y - 0.03), (*d, y + 0.03), 0.0066, 'acero', bisel=0, segs=24)
        c.torno([(0, y - 0.03), (rg + 0.0005, y - 0.03), (rg + 0.0005, y + 0.03), (0, y + 0.03)], 'acero', segs=64)
        mecanizar(p, b, 'acero_negro', c, 0.0014, 3, 1500)
        for t in (-76, 76):                                  # patines de las puntas
            with p.en(Matrix.Rotation(math.radians(a + t), 4, 'Z')):
                p.caja((rg + 0.0050, 0, y), (0.0086, 0.0130, e + 0.0004), 'bronce', 0.0010)
        # perno o pasador que fija la horquilla al riel
        q, u = V(*d, y + 0.0060), V(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
    return a


def horquillas(p):
    """Rieles y horquillas de baja, de alta y de 5ª-marcha atrás, brazo del piñón loco y eje de cambio y selección con
    su dedo, la placa de interbloqueo y los resortes."""
    Yr = {'baja': (0.1660, 0.3680), 'alta': (0.1660, 0.3680), 'quinta': (0.1720, 0.4310)}
    PARTE = {'baja': 'horquilla_12', 'alta': 'horquilla_34', 'quinta': 'horquilla_5'}
    for k, q in RIEL.items():
        y0, y1 = Yr[k]
        with movil(p, PARTE[k]):
            pr = [(0, y0), (0.0056, y0), (0.0065, y0 + 0.0010)]
            for i in range(3):                                   # muescas del enclavamiento
                y = y0 + 0.020 + i * 0.0085
                pr += [(0.0065, y - 0.0022), (0.0050, y), (0.0065, y + 0.0022)]
            pr += [(0.0065, y1 - 0.0010), (0.0056, y1), (0, y1)]
            p.torno(pr, 'acero_pulido', (q.x, 0, q.z), (0, 1, 0), segs=16)
            # uña donde entra el dedo del eje de cambio
            with p.en(marco_xy((q.x, TORRE.y, q.z), (0, 1, 0), (0, 0, 1))):
                p.cil((-0.0140, 0, 0), (0.0140, 0, 0), 0.0098, 'acero', bisel=0.001, segs=24)
                w = q.x - TORRE.x - 0.0125
                p.prisma([(-0.0110, 0.0), (-0.0110, w), (-0.0045, w), (-0.0045, 0.0110), (0.0045, 0.0110), (0.0045, w), (0.0110, w), (0.0110, 0.0)], 0.0062, 'acero', bisel=0.0008)
    with movil(p, PARTE['baja']):
        _horquilla(p, EC, RIEL['baja'], 0.2185, R_BAJA + 0.0060, 0.0056, 0.0088)
    with movil(p, PARTE['alta']):
        _horquilla(p, EI, RIEL['alta'], 0.3095, R_ALTA + 0.0060)
    with movil(p, PARTE['quinta']):
        _horquilla(p, EI, RIEL['quinta'], 0.41875, R_ALTA + 0.0060)
        p.tornillo(RIEL['quinta'] + V(-0.0112, 0.41875, 0.0), (-1, 0, 0), 6, 0.018, 'brida', par=10, nombre='Perno de la horquilla de 5ª')
    for k, y, q in (('baja', 0.2185, RIEL['baja']), ('alta', 0.3095, RIEL['alta'])):
        with movil(p, PARTE[k]):
            p.cil(q + V(-0.0118, y + 0.0060, 0), q + V(0.0118, y + 0.0060, 0), 0.0020, 'acero_pulido', segs=10)
    # brazo de marcha atrás: palanca de chapa gruesa con pivote en la caja y patín en la garganta del loco
    a, b = EG + V(0.0100, Y_LOCO + 0.0133, 0.0135), V(1.3850, 0.2220, 0.4440)
    ruta = [b, V(1.4090, 0.2225, 0.4330), V(1.4205, 0.2215, 0.4050), a]
    with movil(p, 'palanca_r'):
        p.barrido(redondear([(-0.0070, -0.0020), (0.0070, -0.0020), (0.0070, 0.0020), (-0.0070, 0.0020)], 0.001, 2), suavizar(ruta, 0.007), 'acero', arriba=(0, 1, 0))
        p.cil(b - V(0, 0.0045, 0), b + V(0, 0.0120, 0), 0.0090, 'acero', bisel=0.001, segs=24)
    p.caja(b + V(0, -0.0125, 0.0040), (0.0170, 0.0150, 0.0230), 'aluminio_fundido', 0.003)                    # apoyo de la palanca, contra el techo de la caja
    p.tornillo(b + V(0, 0.0120, 0), (0, 1, 0), 8, 0.030, 'brida', par=23, nombre='Perno de la palanca de marcha atrás')
    with movil(p, 'palanca_r'):
        p.cil(a - V(0, 0.0032, 0), a + V(0, 0.0032, 0), 0.0060, 'bronce', bisel=0.0008, segs=20)
    # eje vertical de cambio y selección
    x, y = TORRE.x, TORRE.y
    with movil(p, 'eje_mando'):
        p.torno([(0, 0.4180), (0.0062, 0.4180), (0.0070, 0.4190), (0.0070, 0.5960), (0.0062, 0.5970), (0, 0.5970)], 'acero_pulido', (x, y, 0), segs=28)
        b = Pieza().cil((x, y, 0.4540), (x, y, 0.4720), 0.0118, 'acero', bisel=0.001)
        b.prisma(casco([(x, y, 0.0060), (x + 0.0225, y, 0.0036)]), 0.0058, 'acero', marco((0, 0, 0.4630)), bisel=0.001)
        mecanizar(p, b, 'acero', Pieza().cil((x, y, 0.44), (x, y, 0.49), 0.0069, 'acero', bisel=0, segs=20), 0.0011, 2, 900)
        p.cil((x, y - 0.0128, 0.4675), (x, y + 0.0128, 0.4675), 0.0021, 'acero_negro', segs=10)
        for z in (0.4490, 0.4770):                               # placa de interbloqueo: dos alas unidas por el lomo
            p.prisma(casco([(x, y, 0.0120), (x + 0.0170, y, 0.0100)]), 0.0032, 'acero_estampado', marco((0, 0, z)), bisel=0.0006, huecos=[circulo(0.0075, 20, (x, y))])
        p.caja((x - 0.0118, y, 0.4630), (0.0032, 0.0180, 0.0300), 'acero_estampado', 0.0006)
    for z0, z1 in ((0.4240, 0.4470), (0.4800, 0.5060)):      # resortes de selección con sus arandelas
        p.resorte((x, y, z0), (x, y, z1), 0.0098, 0.0013, 5, 'acero', segs=6, n=55)
        for z in (z0 - 0.0010, z1 + 0.0010):
            aro(p, (x, y, z - 0.0007), (x, y, z + 0.0007), 0.0125, 0.0072, 'zincado', segs=24)
    with p.en(marco((x, y, 0))):
        seguro(p, 0.0062, 0.4215, 0.0010, 0.0035)


# ------------------------------------------------------------------ diferencial
def _bisel_engr(p, z, m, delta, ancho, mat, eje, agujero, fase=0.0):
    """Engranaje cónico recto con el vértice en el origen local y el eje 'eje'. delta: semiángulo del cono primitivo."""
    r = z * m / 2
    H = r / math.tan(delta)                                  # del vértice al borde grande
    k = 1 - ancho / math.hypot(r, H)
    pf = evolvente(z, m, 0.9, 1.1, 24.0)
    ha = math.sin(delta) * m * 0.9
    with p.en(marco((0, 0, 0), eje)):
        def capa(h, f):
            return (h, fase, lambda q, f=f: q * f)
        dientes(p, z, pf, [capa(H * k - ha * k, k), capa(H - ha, 1.0), capa(H - ha + m * 0.35, 0.97)], mat, agujero + 0.0008)
    return H


def caja_diferencial(p):
    """Diferencial: corona atornillada, caja con ventanas, dos satélites con su eje, dos planetarios estriados, corona
    del sensor de velocidad y rodamientos de rodillos cónicos."""
    yc = 0.1280
    F = ejey(ED.x, ED.z)
    with p.en(F):
        # corona
        with movil(p, 'corona'):
            engranaje(p, Z_CF, M_FIN, 0.0310, 24, 'acero', Y_FIN, angulo(ED, EC) + PI / Z_CF, agujero=0.0560, alma=0.0120, cubo=(0.0720, 0.0120), mano=-1)
            for k in range(8):
                p.tornillo((*pol(0.0640, 45 * k + 12), Y_FIN + 0.0060), (0, 0, 1), 10, 0.022, 'brida', 'acero_negro', par=90, nombre='Perno del engranaje de mando final')
            # caja: cuerpo esférico, plato para la corona y dos muñones huecos
            b = Pieza()
            b.torno([(0.0138, 0.0560), (0.0190, 0.0560), (0.0190, 0.0760), (0.0245, 0.0770), (0.0270, 0.0800), (0.0360, 0.0840), (0.0460, 0.0980), (0.0515, 0.1150), (0.0540, 0.1300), (0.0560, 0.1430), (0.0720, 0.1450), (0.0725, 0.1548), (0.0555, 0.1549),
                     (0.0555, 0.1670), (0.0480, 0.1720), (0.0300, 0.1810), (0.0250, 0.1845), (0.0190, 0.1850), (0.0190, 0.2030), (0.0138, 0.2030), (0.0138, 0.1700), (0.0290, 0.1690), (0.0400, 0.1560), (0.0445, 0.1400), (0.0455, 0.1280), (0.0430, 0.1120), (0.0360, 0.0960), (0.0280, 0.0870), (0.0138, 0.0860)],
                    'hierro_fundido', segs=64, cerrado=True)
            for s in (1, -1):                                    # refuerzos donde calza el eje de los satélites
                b.cil(pol(0.042, 90 * s) + (yc,), pol(0.0580, 90 * s) + (yc,), 0.0165, 'hierro_fundido', bisel=0.002)
            c = Pieza()
            for s in (1, -1):
                c.prisma(casco([(0, -0.0150, 0.0130), (0, 0.0150, 0.0130), (0.0, 0.0, 0.0220)]), 0.050, 'hierro_fundido', marco_xy((s * 0.0550, 0, yc - 0.0060), (0, 0, 1), (1, 0, 0)), bisel=0)
            c.cil((0, -0.07, yc), (0, 0.07, yc), 0.0091, 'acero', bisel=0, segs=24)
            c.torno([(0, 0.05), (0.0139, 0.05), (0.0139, 0.21), (0, 0.21)], 'acero', segs=36)
            mecanizar(p, b, 'hierro_fundido', c, 0.0017, 2, 3000)
            p.torno([(0.0190, 0.0561), (0.0192, 0.0561), (0.0192, 0.0755), (0.0190, 0.0755)], 'acero', segs=32, cerrado=True)
        rod_conico(p, 0.0192, 0.0330, 0.0165, 0.0665, 1)
        rod_conico(p, 0.0192, 0.0330, 0.0165, 0.1940, -1)
        with movil(p, 'corona'):
            ap = 2 * PI / 28                                     # corona del sensor de velocidad (VSS)
            dientes(p, 28, [(0.0335, -ap * 0.30), (0.0385, -ap * 0.22), (0.0385, ap * 0.22), (0.0335, ap * 0.30)], [(0.0800, 0, None), (0.0880, 0, None)], 'acero', 0.0275)
            # eje de los satélites con su pasador
            p.torno([(0, -0.0555), (0.0080, -0.0555), (0.0090, -0.0545), (0.0090, 0.0545), (0.0080, 0.0555), (0, 0.0555)], 'acero_pulido', (0, 0, yc), (0, 1, 0), segs=28)
            p.cil((0.0, 0.0500, yc - 0.0200), (0.0, 0.0500, yc + 0.0235), 0.0022, 'acero_negro', segs=10)
        with p.en(marco((0, 0, yc))):
            zs, zp, m = 16, 10, 0.0032
            dl = math.atan(zp / zs)                           # semiángulo de los satélites
            for s in (1, -1):
                with movil(p, 'satelite_1' if s > 0 else 'satelite_2'):
                    _bisel_engr(p, zp, m, dl, 0.0125, 'acero', (0, s, 0), 0.0092, 0.0)
                    r = zp * m / 2 * 0.95
                    H = zp * m / 2 / math.tan(dl)
                    p.torno([(0.0092, H - 0.0030), (r * 0.98, H - 0.0010), (r * 0.98, H + 0.0012), (0.0135, H + 0.0085), (0.0092, H + 0.0095)], 'acero', (0, 0, 0), (0, s, 0), segs=32, cerrado=True)
                with movil(p, 'corona'):
                    p.torno([(0.0092, H + 0.0100), (0.0140, H + 0.0090), (0.0140, H + 0.0100), (0.0092, H + 0.0110)], 'bronce', (0, 0, 0), (0, s, 0), segs=32, cerrado=True)
                with movil(p, 'planetario_izq' if s > 0 else 'planetario_der'):
                    _bisel_engr(p, zs, m, PI / 2 - dl, 0.0125, 'acero', (0, 0, s), 0.0150, PI / zs)
                    h = zs * m / 2 / math.tan(PI / 2 - dl)
                    r2 = zs * m / 2
                    p.torno([(0.0138, h - 0.0060), (r2 * 0.90, h - 0.0025), (r2 * 0.96, h + 0.0005), (0.0215, h + 0.0085), (0.0170, h + 0.0110), (0.0170, h + 0.0230), (0.0138, h + 0.0230)], 'acero', (0, 0, 0), (0, 0, s), segs=48, cerrado=True)
                    a, b2 = sorted((s * (h - 0.0050), s * (h + 0.0228)))
                    estrias(p, 24, 0.0139, 0.0126, a, b2, 'acero', interior=True, r_tapa=0.0150)
                    aro(p, (0, 0, s * (h + 0.0112)), (0, 0, s * (h + 0.0124)), 0.0260, 0.0172, 'zincado', segs=36)


# ------------------------------------------------------------------ carcasa del transeje
def _flecha(M, base, d, poli, e, k=0.004):
    """Nervio: polígono (radial, y) de espesor e en el plano radial de dirección d (unitaria en XZ) por 'base'."""
    r = V(d.x, 0, d.z).normalized()
    t = r.cross(V(0, 1, 0))
    M.placa(poli, e, Matrix.Translation(base) @ Matrix((r, V(0, 1, 0), t)).transposed().to_4x4(), red=0.0012, k=k)


def _contorno(circ, d=0.0):
    return casco([(x, z, r + d) for x, z, r in circ], 28)


# secciones (x, z, r) de la caja: zona de baja y diferencial, y zona de alta
_RI = [(RIEL[k].x, RIEL[k].z, 0.0215) for k in RIEL]
SEC_J = [(EI.x, EI.z, 0.0620), (EC.x, EC.z, 0.0780), (ED.x, ED.z, 0.1165), (EG.x, EG.z, 0.0515)] + _RI
SEC_A = [(EI.x, EI.z, 0.0620), (EC.x, EC.z, 0.0725), (EG.x, EG.z, 0.0515)] + _RI
SEC_B = [(EI.x, EI.z, 0.0600), (EC.x, EC.z, 0.0620), (EG.x - 0.010, EG.z + 0.006, 0.0440)] + _RI
SEC_T = [(EI.x, EI.z, 0.0600), (EC.x, EC.z, 0.0480), (RIEL['quinta'].x, RIEL['quinta'].z, 0.0215)]


def _puntos(cont, paso, d=0.0):
    """Reparte tornillos cada ~paso sobre un contorno cerrado."""
    P = np.array(cont + [cont[0]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = int(round(s[-1] / paso))
    return [(float(np.interp((k + d) * s[-1] / n, s, P[:, 0])), float(np.interp((k + d) * s[-1] / n, s, P[:, 1]))) for k in range(n)]


BRIDA_J = _contorno(SEC_J, 0.0045)
PJ = _puntos(BRIDA_J, 0.066, 0.35)
PT = _puntos(_contorno(SEC_T, 0.0030), 0.054, 0.5)
P_MONTAJE = [(1.300, 0.330, 0.5080), (1.362, 0.330, 0.5080), (1.362, 0.222, 0.5080)]      # apoyos del soporte izquierdo del motor (cara superior)
P_TRASERO = [(1.0800, 0.110, 0.268), (1.0800, 0.160, 0.268)]                              # apoyos del soporte trasero (cara hacia atrás)
AR = (1.222, 0.447)                                                                       # eje del motor de arranque


def caja_5mt(p):
    """Transeje: campana (caja derecha), caja izquierda, tapa lateral y mecanismo de mando con sus dos palancas."""
    from g_motor import Masa                                 # volúmenes con uniones redondeadas
    AF, AM = 'aluminio_fundido', 'aluminio'
    OI, OC, OD = V(EI.x, 0, EI.z), V(EC.x, 0, EC.z), V(ED.x, 0, ED.z)
    Y = (0, 1, 0)
    k0 = dict(k=0.005)

    def pt(o, r, a, y):
        x, z = pol(r, a)
        return o + V(x, y, z)
    # ---------------- caja derecha: campana del embrague y medio alojamiento del diferencial
    m = Masa((1.076, 0.030, 0.178), (1.548, 0.186, 0.572), 0.0021)
    m.torno([(0, 0.036), (0.1660, 0.036), (0.1660, 0.0455), (0.1535, 0.0490), (0.1500, 0.0850), (0.0920, 0.1290), (0.0860, 0.1560), (0, 0.1560)], OI, Y, k=0, red=0.0005)
    m.torno([(0, 0.0400), (0.0440, 0.0400), (0.0470, 0.0700), (0.0660, 0.0930), (0.0680, 0.1150), (0.1165, 0.1370), (0.1165, 0.1780), (0, 0.1780)], OD, Y, k=0.010)
    m.prisma(_contorno([(EI.x, EI.z, 0.120), (ED.x, ED.z, 0.040)]), 0.0370, 0.0450, 'y', k=0.006)
    m.prisma(_contorno(SEC_J), 0.1480, 0.1800, 'y', k=0.008)
    m.prisma(_contorno(SEC_J, 0.0055), 0.1700, 0.1850, 'y', red=0.001, k=0.003)
    m.cil((AR[0], 0.036, AR[1]), (AR[0], 0.0830, AR[1]), 0.0340, k=0.008)
    for x, z in PJ:
        m.cil((x, 0.1560, z), (x, 0.1850, z), 0.0095, k=0.004)
    ANB = (0, 40, 80, 120)                                    # pernos al motor: agujeros de la brida del bloque (el de 160° queda dentro de la boca del arranque)
    for a in ANB:
        m.cil(pt(OI, 0.1610, a, 0.036), pt(OI, 0.1610, a, 0.0540), 0.0120, k=0.005)
    for a in range(-150, 181, 15):                           # nervios radiales de la campana
        d = V(math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
        if a not in (-150, -165):
            _flecha(m, OI, d, [(0.085, 0.120), (0.150, 0.080), (0.1625, 0.045), (0.1625, 0.050), (0.158, 0.075), (0.100, 0.128), (0.094, 0.156), (0.085, 0.156)], 0.0044)
    for a in range(100, 301, 25):                            # nervios del alojamiento del diferencial
        d = V(math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
        _flecha(m, OD, d, [(0.040, 0.043), (0.050, 0.043), (0.074, 0.092), (0.115, 0.132), (0.115, 0.150), (0.060, 0.120)], 0.0044)
    # plataforma del cilindro receptor
    m.caja((1.4850, 0.1400, 0.5145), (0.0640, 0.0840, 0.0075), 0.003, k=0.006)
    for x in (1.4600, 1.4850, 1.5080):
        m.placa([(0.078, 0.5140), (0.180, 0.5140), (0.150, 0.4980), (0.080, 0.4450)], 0.0045, Matrix((V(0, 1, 0), V(0, 0, 1), V(1, 0, 0))).transposed().to_4x4() @ Matrix.Translation((0, 0, x)), red=0.001, k=0.005)
    for x, y in P_REC:
        m.cil((x, y, 0.5080), (x, y, 0.5240), 0.0095, k=0.005)
    m.prisma(_contorno([(EI.x, EI.z, 0.0700), (ED.x, ED.z, 0.0450)]), 0.0400, 0.1500, 'y', k=0.006)                    # macizo entre la campana y el diferencial
    # apoyos del soporte trasero, del VSS y del respiradero
    for x, y, z in P_TRASERO:
        m.cil((x, y, z), (1.1150, y, z + 0.004), 0.0130, 0.0150, k=0.008)
    e = V(-0.5, 0, 0.866)
    m.cil(OD + V(0, 0.0840, 0) + e * 0.030, OD + V(0, 0.0840, 0) + e * 0.0720, 0.0150, k=0.006)
    m.cil((ED.x + 0.012, 0.1600, 0.2000), (ED.x + 0.012, 0.1600, 0.1790), 0.0170, k=0.006)                           # tapón de vaciado
    # huecos: embrague, piñón de arranque, diferencial y engranajes
    m.torno([(0, 0.020), (0.1475, 0.020), (0.1475, 0.0500), (0.1430, 0.0850), (0.0850, 0.1240), (0.0780, 0.1500), (0, 0.1500)], OI, Y, op='-', k=0.003)
    m.cil((AR[0], 0.020, AR[1]), (AR[0], 0.0770, AR[1]), 0.0275, op='-', k=0.002)
    m.torno([(0.0330, 0.1190), (0, 0.1190), (0, 0.1600), (0.0330, 0.1600)], OC, Y, k=0.006)                          # alojamiento del rodamiento del contraeje
    m.cil((E_DES.x, E_DES.y, 0.309), (E_DES.x, E_DES.y, 0.3560), 0.0140, k=0.008)                                    # apoyos del eje de desembrague
    m.cil((E_DES.x, E_DES.y, 0.4780), (E_DES.x, E_DES.y, 0.5200), 0.0165, k=0.008)
    m.torno([(0, 0.0560), (0.0360, 0.0700), (0.0420, 0.0780), (0.0585, 0.0985), (0.0600, 0.1180), (0.1090, 0.1405), (0.1090, 0.2000), (0, 0.2000)], OD, Y, op='-', k=0.003)
    m.prisma(_contorno(SEC_J, -0.0055), 0.1560, 0.2000, 'y', op='-', k=0.003)
    # cuello del retén y tubo guía del rodamiento de empuje
    m.torno([(0, 0.1440), (0.0300, 0.1440), (0.0300, 0.1610), (0, 0.1610)], OI, Y, k=0.004)
    m.torno([(0, 0.1600), (0.0335, 0.1600), (0.0335, 0.1780), (0, 0.1780)], OI, Y, k=0.002)                          # aro del rodamiento derecho
    c1 = Pieza().caja((1.30, 0.0160, 0.40), (0.8, 0.0400, 0.8), AM, 0)
    c1.caja((1.30, 0.2000, 0.40), (0.8, 0.0400, 0.8), AM, 0)
    h = Pieza()
    for a in ANB:
        h.cil(pt(OI, 0.1610, a, 0.02), pt(OI, 0.1610, a, 0.10), 0.0063, AM, bisel=0, segs=16)
        h.cil(pt(OI, 0.1610, a, 0.0525), pt(OI, 0.1610, a, 0.0800), 0.0118, AM, bisel=0, segs=24)
    for x, z in PJ:
        h.cil((x, 0.1620, z), (x, 0.19, z), 0.0036, AM, bisel=0, segs=12)
    h2 = Pieza()
    h2.torno([(0, 0.03), (0.0290, 0.03), (0.0290, 0.0520), (0.0245, 0.0525), (0.0245, 0.0575), (0.0331, 0.0580), (0.0331, 0.0900), (0, 0.0900)], AM, OD, Y, segs=48)
    h2.torno([(0, 0.1250), (0.0261, 0.1250), (0.0261, 0.1700), (0, 0.1700)], AM, OC, Y, segs=48)
    h2.torno([(0, 0.10), (0.0142, 0.10), (0.0142, 0.1495), (0.0246, 0.1500), (0.0246, 0.1600), (0.0261, 0.1605), (0.0261, 0.19), (0, 0.19)], AM, OI, Y, segs=48)
    h2.cil((E_DES.x, E_DES.y, 0.3290), (E_DES.x, E_DES.y, 0.57), 0.0106, AM, bisel=0, segs=24)
    h2.cil((E_DES.x, E_DES.y, 0.5190), (E_DES.x, E_DES.y, 0.58), 0.0172, AM, bisel=0, segs=24)
    for x, y in P_REC:
        h2.cil((x, y, 0.49), (x, y, 0.57), 0.0034, AM, bisel=0, segs=12)
        h2.cil((x, y, 0.5230), (x, y, 0.57), 0.0120, AM, bisel=0, segs=20)
    for x, y, z in P_TRASERO:
        h2.cil((x - 0.02, y, z), (x + 0.030, y, z), 0.0042, AM, bisel=0, segs=14)
        h2.caja((x - 0.0140, y, z), (0.0300, 0.0400, 0.0400), AM, 0)
    h2.cil(OD + V(0, 0.0840, 0) + e * 0.0420, OD + V(0, 0.0840, 0) + e * 0.0900, 0.0088, AM, bisel=0, segs=24)
    h2.cil((ED.x + 0.012, 0.1600, 0.2300), (ED.x + 0.012, 0.1600, 0.1700), 0.0085, 'acero_negro', bisel=0, segs=24)
    h2.cil((ED.x + 0.012, 0.1600, 0.1800), (ED.x + 0.012, 0.1600, 0.1700), 0.0300, AM, bisel=0, segs=24)
    mecanizar(p, None, AF, [c1, h, h2], caras=10000, masa=m)
    # tubo guía de acero, reten derecho del diferencial
    p.cano((EI.x, 0.0960, EI.z), (EI.x, 0.1530, EI.z), 0.0186, 0.0160, 'acero', segs=40)
    with p.en(ejey(ED.x, ED.z)):
        reten(p, 0.0290, 0.0170, 0.0080, 0.0470, -1)
        reten(p, 0.0290, 0.0170, 0.0080, 0.2180, 1)
    # ---------------- caja izquierda
    m = Masa((1.076, 0.174, 0.178), (1.500, 0.382, 0.516), 0.0021)
    m.prisma(_contorno(SEC_A), 0.1750, 0.2640, 'y', red=0.004, k=0)
    m.prisma(_contorno(SEC_B), 0.2500, 0.3765, 'y', red=0.004, k=0.016)
    m.torno([(0, 0.1750), (0.1165, 0.1750), (0.1165, 0.1880), (0.0980, 0.1980), (0.0560, 0.2030), (0.0500, 0.2225), (0, 0.2225)], OD, Y, k=0.012)
    m.prisma(_contorno(SEC_J, 0.0055), 0.1750, 0.1900, 'y', red=0.001, k=0.003)
    m.prisma(_contorno(SEC_T, 0.0050), 0.3670, 0.3840, 'y', red=0.001, k=0.004)
    for x, z in PJ:
        m.cil((x, 0.1750, z), (x, 0.1960, z), 0.0095, 0.0090, k=0.004)
    for x, z in PT:
        m.cil((x, 0.3560, z), (x, 0.3840, z), 0.0068, k=0.004)
    m.cil((TORRE.x, TORRE.y, 0.4100), (TORRE.x, TORRE.y, 0.5090), 0.0385, 0.0400, k=0.012)
    for a in (45, 135, 225, 315):                            # torre del mando, con cuatro orejas
        x, y = pol(0.0450, a)
        m.cil((TORRE.x + x, TORRE.y + y, 0.4820), (TORRE.x + x, TORRE.y + y, 0.5090), 0.0082, k=0.006)
    for y in (0.2120, 0.2380, 0.2900, 0.3150, 0.3400):       # nervios que rodean la caja
        sec = SEC_A if y < 0.262 else SEC_B
        m.prisma(_contorno(sec, 0.0055), y - 0.0020, y + 0.0020, 'y', red=0.001, k=0.004)
    for a in range(95, 316, 22):                             # nervios de la tapa del diferencial
        d = V(math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
        _flecha(m, OD, d, [(0.044, 0.200), (0.114, 0.188), (0.116, 0.193), (0.058, 0.2110), (0.054, 0.2215), (0.044, 0.2215)], 0.0044)
    m.cil((*P_FLEX, 0.4400), (*P_FLEX, 0.4680), 0.0100, k=0.006)                                               # apoyo del soporte de la manguera del embrague
    for x, y, z in P_MONTAJE:
        m.cil((x, y, 0.4500), (x, y, z), 0.0150, 0.0135, k=0.008)
    m.cil((1.4400, 0.2350, 0.3700), (1.4745, 0.2350, 0.3700), 0.0150, k=0.006)                                 # tapón de llenado y nivel
    m.cil(EG + V(0.030, 0.2860, 0), EG + V(0.0560, 0.2860, 0), 0.0130, k=0.008)                                # perno del eje de marcha atrás
    m.cil((1.3320, 0.2050, 0.4600), (1.3320, 0.2050, 0.4980), 0.0130, k=0.006)                                 # interruptor de marcha atrás
    # huecos
    m.prisma(_contorno(SEC_A, -0.0055), 0.1500, 0.2580, 'y', red=0.004, op='-', k=0.003)
    m.prisma(_contorno(SEC_B, -0.0055), 0.2500, 0.3525, 'y', red=0.004, op='-', k=0.002)
    m.torno([(0, 0.1500), (0.1100, 0.1500), (0.1100, 0.1840), (0.0760, 0.1905), (0.0420, 0.1920), (0, 0.1920)], OD, Y, op='-', k=0.004)
    m.cil((TORRE.x, TORRE.y, 0.4180), (TORRE.x, TORRE.y, 0.5300), 0.0300, op='-', k=0.004)
    # apoyos interiores: eje de marcha atrás y rieles
    m.cil(EG + V(0, 0.2765, 0), EG + V(0, 0.3150, 0), 0.0165, k=0.004)
    m.cil(EG + V(0.010, 0.2860, 0), EG + V(0.0560, 0.2860, 0), 0.0110, k=0.004)
    c1 = Pieza().caja((1.30, 0.1600, 0.40), (0.8, 0.0400, 0.8), AM, 0)
    c1.caja((1.30, 0.3965, 0.40), (0.8, 0.0400, 0.8), AM, 0)
    h = Pieza()
    for x, z in PJ:
        h.cil((x, 0.17, z), (x, 0.21, z), 0.0043, AM, bisel=0, segs=12)
        h.cil((x, 0.1950, z), (x, 0.2100, z), 0.0092, AM, bisel=0, segs=20)
    for x, z in PT:
        h.cil((x, 0.3640, z), (x, 0.39, z), 0.0027, AM, bisel=0, segs=10)
    h.cil(OI + V(0, 0.345, 0), OI + V(0, 0.39, 0), 0.0311, AM, bisel=0, segs=48)
    h.cil(OC + V(0, 0.345, 0), OC + V(0, 0.39, 0), 0.0281, AM, bisel=0, segs=48)
    q = RIEL['quinta']
    h.cil(q + V(0, 0.34, 0), q + V(0, 0.39, 0), 0.0068, AM, bisel=0, segs=20)
    h2 = Pieza()
    h2.torno([(0, 0.18), (0.0331, 0.18), (0.0331, 0.2030), (0.0275, 0.2035), (0.0275, 0.2110), (0.0291, 0.2112), (0.0291, 0.24), (0, 0.24)], AM, OD, Y, segs=48)
    h2.torno([(0.020, 0.2218), (0.0530, 0.2218), (0.0530, 0.2400), (0.020, 0.2400)], AM, OD, Y, segs=48, cerrado=True)
    h2.caja((TORRE.x, TORRE.y, 0.5180), (0.1500, 0.1500, 0.0200), AM, 0)
    for x, y, z in P_MONTAJE:
        h2.cil((x, y, z - 0.030), (x, y, z + 0.02), 0.0043, AM, bisel=0, segs=14)
        h2.cil((x, y, z - 0.0010), (x, y, z + 0.02), 0.0170, AM, bisel=0, segs=24)
    for a in (45, 135, 225, 315):
        x, y = pol(0.0450, a)
        h2.cil((TORRE.x + x, TORRE.y + y, 0.4870), (TORRE.x + x, TORRE.y + y, 0.52), 0.0034, AM, bisel=0, segs=12)
    h2.cil((*P_FLEX, 0.4560), (*P_FLEX, 0.48), 0.0026, AM, bisel=0, segs=10)
    h2.cil((*P_FLEX, 0.4670), (*P_FLEX, 0.48), 0.0150, AM, bisel=0, segs=20)
    h2.cil((1.43, 0.2350, 0.3700), (1.49, 0.2350, 0.3700), 0.0085, 'acero_negro', bisel=0, segs=24)
    h2.cil((1.4735, 0.2350, 0.3700), (1.49, 0.2350, 0.3700), 0.0200, AM, bisel=0, segs=24)
    h2.cil(EG + V(0.02, 0.2860, 0), EG + V(0.08, 0.2860, 0), 0.0042, AM, bisel=0, segs=14)
    h2.cil(EG + V(0.0385, 0.2860, 0), EG + V(0.08, 0.2860, 0), 0.0200, AM, bisel=0, segs=24)
    h2.cil((1.3320, 0.2050, 0.45), (1.3320, 0.2050, 0.52), 0.0070, 'acero_negro', bisel=0, segs=20)
    h2.cil((1.3320, 0.2050, 0.4970), (1.3320, 0.2050, 0.52), 0.0200, AM, bisel=0, segs=20)
    h3 = Pieza().cil(EG + V(0, 0.26, 0), EG + V(0, 0.2975, 0), 0.0121, AM, bisel=0, segs=24)
    mecanizar(p, None, AF, [c1, h, h2, h3], caras=10000, masa=m)
    for x, z in PJ:
        p.tornillo((x, 0.1950, z), Y, 8, 0.034, 'brida', par=23, nombre='Perno de la caja del transeje')
    for a in ANB:
        p.tornillo(pt(OI, 0.1610, a, 0.0525), Y, 12, 0.045, 'brida', par=85, nombre='Perno del transeje al motor')
    # retén lateral izquierdo con su tapa de tres orejas
    with p.en(ejey(ED.x, ED.z)):
        ore = [(0, 0, 0.0400)]
        a = Pieza().prisma(circulo(0.0405, 48), 0.0060, AF, marco((0, 0, 0.2250)), bisel=0.001, huecos=[circulo(0.0292, 40)])
        p.sumar(a)
        for g in (30, 150, 270):
            x, y = pol(0.0440, g)
            p.cil((x, y, 0.2190), (x, y, 0.2280), 0.0085, AF, bisel=0.001, segs=24)
            p.tornillo((x, y, 0.2280), (0, 0, 1), 8, 0.022, 'brida', par=23, nombre='Perno del retén del cojinete lateral')
    # ---------------- tapa lateral
    m = Masa((1.225, 0.372, 0.270), (1.460, 0.456, 0.512), 0.0018)
    m.prisma(_contorno(SEC_T, 0.0050), 0.3700, 0.3835, 'y', red=0.0015, k=0)
    m.prisma(_contorno(SEC_T, -0.0010), 0.3700, 0.4250, 'y', red=0.006, k=0.004)
    m.prisma(_contorno([(EI.x, EI.z, 0.0545), (EC.x + 0.006, EC.z + 0.006, 0.0360), (RIEL['quinta'].x, RIEL['quinta'].z, 0.0170)]), 0.4100, 0.4440, 'y', red=0.010, k=0.010)
    m.cil(OI + V(0, 0.43, 0), OI + V(0, 0.4520, 0), 0.0320, red=0.005, k=0.008)
    for x, z in PT:
        m.cil((x, 0.3700, z), (x, 0.3870, z), 0.0068, k=0.004)
    for a in range(-20, 341, 40):                            # nervios de la tapa
        d = V(math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
        if a != 220:
            _flecha(m, OI, d, [(0.020, 0.4400), (0.050, 0.4300), (0.053, 0.4350), (0.049, 0.4460), (0.030, 0.4500), (0.020, 0.4500)], 0.0036)
    m.prisma(_contorno(SEC_T, -0.0050), 0.3600, 0.4210, 'y', red=0.004, op='-', k=0.002)
    m.prisma(_contorno([(EI.x, EI.z, 0.0505), (EC.x + 0.006, EC.z + 0.006, 0.0320), (RIEL['quinta'].x, RIEL['quinta'].z, 0.0130)]), 0.4000, 0.4400, 'y', red=0.008, op='-', k=0.006)
    m.cil(OI + V(0, 0.42, 0), OI + V(0, 0.4460, 0), 0.0240, op='-', k=0.004)
    c1 = Pieza().caja((1.34, 0.3565, 0.40), (0.5, 0.0400, 0.5), AM, 0)
    h = Pieza()
    for x, z in PT:
        h.cil((x, 0.36, z), (x, 0.40, z), 0.0034, AM, bisel=0, segs=12)
        h.cil((x, 0.3862, z), (x, 0.40, z), 0.0068, AM, bisel=0, segs=18)
    mecanizar(p, None, AF, [c1, h], caras=4300, masa=m)
    for x, z in PT:
        p.tornillo((x, 0.3862, z), Y, 6, 0.022, 'brida', par=10, nombre='Perno de la tapa lateral del transeje')
    p.texto('5 M/T', 0.0130, AF, Matrix.Translation((EI.x, 0.4522, EI.z)) @ Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), 0.0012)
    # cordón de sellador de las dos uniones
    for con, y in ((BRIDA_J, Y_JUNTA), (_contorno(SEC_T, 0.0052), Y_TAPA)):
        cc = [(x, y, z) for x, z in (con if y == Y_TAPA else _contorno(SEC_J, 0.0056))]
        p.barrido(circulo(0.0006, 6), cc, 'sellador' if 'sellador' in _claves() else 'goma', cerrado=True)
    _accesorios_caja(p)
    _mando(p)


P_FLEX = (1.4051, 0.2819)                                  # apoyo, sobre la caja, del soporte de la manguera del embrague
P_REC = ((1.4640, 0.1530), (1.4960, 0.1530))               # tornillos del cilindro receptor


def _claves():
    from comun import MATERIALES
    return MATERIALES


def _accesorios_caja(p):
    """Tapones, interruptor de marcha atrás, sensor de velocidad y respiradero."""
    q = V(ED.x + 0.012, 0.1600, 0.1800)
    p.cano(q - V(0, 0, 0.0016), q, 0.0125, 0.0088, 'cobre', segs=32)
    p.tornillo(q - V(0, 0, 0.0016), (0, 0, -1), 16, 0.016, 'hex', par=21, nombre='Tapón de vaciado de aceite del transeje')
    q = V(1.4735, 0.2350, 0.3700)
    p.cano(q, q + V(0.0016, 0, 0), 0.0125, 0.0088, 'cobre', segs=32)
    p.tornillo(q + V(0.0016, 0, 0), (1, 0, 0), 16, 0.016, 'hex', par=21, nombre='Tapón de llenado y nivel de aceite del transeje')
    # el interruptor de marcha atrás y el VSS los arma g_sensores
    # respiradero: caño, manguera y capuchón
    q = V(1.2480, 0.1730, 0.4540)
    p.cil(q - V(0, 0, 0.0180), q + V(0, 0, 0.0120), 0.0045, 'zincado', segs=16)
    p.tubo([q + V(0, 0, 0.0030), q + V(0, 0, 0.0300), q + V(-0.0060, 0.0, 0.0520), q + V(-0.0340, 0.004, 0.0640), q + V(-0.0430, 0.005, 0.0800), q + V(-0.0430, 0.005, 0.0960)], 0.0065, 'goma_manguera', segs=14, paso=0.006)
    p.torno([(0.0052, -0.0120), (0.0098, -0.0120), (0.0105, -0.0100), (0.0105, 0.0060), (0.0085, 0.0095), (0, 0.0100)], 'plastico_liso', q + V(-0.0430, 0.005, 0.1000), segs=28)


def _conector(p, q, e, dim, largo, mat):
    """Boca de conector con pestaña de traba, tabique y dos pines."""
    F = marco(q, e)
    w, h = dim
    a = Pieza().prisma(rect(w, h, 0.0022), largo, mat, marco((0, 0, largo / 2)), bisel=0.0006, seg=1)
    c = Pieza().prisma(rect(w - 0.0026, h - 0.0026, 0.0012), largo, mat, marco((0, 0, largo / 2 + 0.0035)), bisel=0)
    with p.en(F):
        p.booleana(a, c)
        p.caja((0, h / 2 + 0.0008, largo * 0.62), (0.0050, 0.0022, 0.0050), mat, 0.0005, seg=1)
        for s in (1, -1):
            p.caja((s * w * 0.2, 0, largo * 0.5), (0.0010, 0.0022, largo * 0.75), 'zincado', 0.0002, seg=1)


# mando: puntos donde llegan los cables de la palanca (los usa el grupo de la palanca)
P_CAMBIO = V(1.2500, 0.2130, 0.5905)                       # rótula del cable de cambio
P_SELEC = V(1.2100, 0.2960, 0.5960)                        # rótula del cable de selección
X_SOPORTE = 1.1450                                         # chapa que sujeta las fundas de los dos cables


def _mando(p):
    """Caja de guía del mando, fuelle, palanca de cambio con contrapeso, palanca acodada de selección y soporte de cables."""
    AF = 'aluminio_fundido'
    x, y, z = TORRE.x, TORRE.y, 0.5080
    p.prisma(casco([(x + a, y + b, 0.0088) for a, b in [pol(0.0450, g) for g in (45, 135, 225, 315)]]), 0.0008, 'acero_negro', marco((0, 0, z + 0.0004)), bisel=0.0001, seg=1, huecos=[circulo(0.0305, 40, (x, y))])     # junta
    b = Pieza()
    b.torno([(0, 0.0008), (0.0400, 0.0008), (0.0400, 0.0070), (0.0340, 0.0110), (0.0240, 0.0200), (0.0170, 0.0270), (0.0160, 0.0420), (0, 0.0420)], AF, (x, y, z), segs=56)
    for g in (45, 135, 225, 315):
        q = pol(0.0450, g)
        b.cil((x + q[0], y + q[1], z + 0.0008), (x + q[0], y + q[1], z + 0.0100), 0.0086, AF, bisel=0.001)
        b.prisma([(0.012, 0.001), (0.044, 0.001), (0.044, 0.009), (0.018, 0.027), (0.012, 0.027)], 0.0045, AF, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(g + 45), 4, 'Z') @ XZ, bisel=0.001)
    b.cil((x - 0.030, y + 0.010, z + 0.004), (x - 0.030, y + 0.010, z + 0.0220), 0.0080, AF, bisel=0.001)       # apoyo del soporte de la palanca de selección
    b.cil((x - 0.030, y - 0.012, z + 0.004), (x - 0.030, y - 0.012, z + 0.0220), 0.0080, AF, bisel=0.001)
    c = Pieza().cil((x, y, z - 0.01), (x, y, z + 0.06), 0.0072, 'aluminio', bisel=0, segs=24)
    c.torno([(0, -0.01), (0.0300, -0.01), (0.0300, 0.0060), (0.0150, 0.0200), (0, 0.0200)], AF, (x, y, z), segs=40)
    for g in (45, 135, 225, 315):
        q = pol(0.0450, g)
        c.cil((x + q[0], y + q[1], z - 0.01), (x + q[0], y + q[1], z + 0.03), 0.0043, 'aluminio', bisel=0, segs=12)
    c.caja((x, y, z - 0.0092), (0.2, 0.2, 0.0200), 'aluminio', 0)
    mecanizar(p, b, AF, c, 0.0016, 3, 2200)
    for g in (45, 135, 225, 315):
        q = pol(0.0450, g)
        p.tornillo((x + q[0], y + q[1], z + 0.0100), (0, 0, 1), 8, 0.030, 'brida', par=23, nombre='Perno de la caja de guía de la palanca de cambios')
    p.fuelle((x, y, z + 0.0370), (x, y, z + 0.0640), 0.0155, 0.0110, 3, 'goma', prof=0.22, segs=24)
    # palanca de cambio: cubo sobre el eje, brazo de chapa hacia la rótula y contrapeso
    with movil(p, 'palanca_cambio'):
        zc = P_CAMBIO.z - 0.0085
        p.cano((x, y, zc - 0.0090), (x, y, zc + 0.0095), 0.0120, 0.0070, 'acero', segs=32)
        p.cil((x - 0.0138, y, zc + 0.0055), (x + 0.0138, y, zc + 0.0055), 0.0020, 'acero_negro', segs=10)
        p.prisma(casco([(x, y, 0.0160), (P_CAMBIO.x, P_CAMBIO.y, 0.0080)]), 0.0040, 'zincado_amarillo', marco((0, 0, zc)), bisel=0.0008, huecos=[circulo(0.0119, 24, (x, y))])
        p.prisma(casco([(x, y, 0.0130), (x + 0.012, y + 0.052, 0.0120)]), 0.0040, 'zincado_amarillo', marco((0, 0, zc - 0.0041)), bisel=0.0008, huecos=[circulo(0.0119, 24, (x, y))])
        p.torno([(0, 0), (0.0165, 0), (0.0180, 0.0015), (0.0180, 0.0205), (0.0165, 0.0220), (0, 0.0220)], 'acero_negro', (x + 0.012, y + 0.056, zc - 0.0150), segs=40)
        for q, e in ((P_CAMBIO, V(0, 0, 1)),):                   # espiga con rótula
            p.cil(q - e * 0.0105, q + e * 0.0060, 0.0040, 'acero_pulido', segs=16)
            p.esfera(q + e * 0.0060, 0.0056, 'acero_pulido', 16)
    # palanca acodada de selección, en su soporte: un brazo toma el collarín del eje y el otro el cable
    pv = V(x - 0.0300, y + 0.0, z + 0.0480)
    p.prisma(redondear([(-0.020, -0.009), (0.022, -0.009), (0.022, 0.009), (-0.020, 0.009)], 0.007), 0.0030, 'acero_estampado', marco_xy(pv + V(0, 0, -0.0245), (0, 1, 0), (0, 0, 1)), bisel=0.0006)
    for dy in (0.010, -0.012):
        p.tornillo(V(x - 0.030, y + dy, pv.z - 0.0230), (0, 0, 1), 6, 0.018, 'brida', par=23, nombre='Perno del soporte de la palanca de selección')
    with movil(p, 'palanca_selec'):
        p.prisma(casco([(0, 0, 0.0085), (0, -0.0240, 0.0100)]), 0.0030, 'acero_estampado', marco_xy(pv + V(0, -0.0010, 0), (1, 0, 0), (0, -1, 0)) @ Matrix.Diagonal((1, 1, 1, 1)), bisel=0.0006)
        p.cil(pv + V(0, -0.0040, 0), pv + V(0, P_SELEC.y - pv.y - 0.0090, 0), 0.0050, 'acero', segs=18)
        p.cano(pv + V(0, 0.0030, 0), pv + V(0, 0.0180, 0), 0.0090, 0.0052, 'acero', segs=28)
        b = Pieza().barrido(rect(0.0070, 0.0090, 0.002, 2), suavizar([pv + V(0, 0.0105, 0), pv + V(0.0120, 0.0120, 0.0030), V(x - 0.0060, y + 0.0165, pv.z + 0.0050), V(x + 0.002, y + 0.0145, pv.z + 0.0050)], 0.005), 'acero', arriba=(0, 0, 1))
        p.sumar(b)
        p.torno([(0.0072, -0.0055), (0.0140, -0.0055), (0.0140, -0.0030), (0.0105, -0.0025), (0.0105, 0.0025), (0.0140, 0.0030), (0.0140, 0.0055), (0.0072, 0.0055)], 'acero', (x, y, pv.z + 0.0050), segs=32, cerrado=True)
        q0 = V(pv.x, P_SELEC.y - 0.0110, pv.z)
        F = Matrix.Translation(q0) @ XZ
        p.prisma(casco([(0, 0, 0.0090), (P_SELEC.x - q0.x, P_SELEC.z - q0.z, 0.0075)]), 0.0050, 'acero', F, bisel=0.0010)
        p.cil(P_SELEC - V(0, 0.0135, 0), P_SELEC, 0.0040, 'acero_pulido', segs=16)
        p.esfera(P_SELEC + V(0, 0.0010, 0), 0.0056, 'acero_pulido', 16)
    # soporte de las fundas de los cables, atornillado a la caja (55 N·m)
    zb = 0.5060
    B = ((1.2230, 0.2060), (1.2230, 0.3180))
    pl = casco([(q[0], q[1], 0.0120) for q in B] + [(X_SOPORTE + 0.0050, 0.2060, 0.0050), (X_SOPORTE + 0.0050, 0.3080, 0.0050)])
    p.prisma(pl, 0.0040, 'zincado', marco((0, 0, zb - 0.0020)), bisel=0.0008, huecos=[circulo(0.0420, 40, (x, y))])
    al = redondear([(0.196, zb - 0.004), (0.196, 0.6060), (0.232, 0.6060), (0.240, 0.5700), (0.268, 0.5700), (0.276, 0.6120), (0.314, 0.6120), (0.314, zb - 0.004)], 0.005, 4)
    Myz = Matrix(((0, 0, 1, X_SOPORTE), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    p.prisma(al, 0.0040, 'zincado', Myz, bisel=0.0008, huecos=[circulo(0.0105, 24, (P_CAMBIO.y, P_CAMBIO.z + 0.0060)), circulo(0.0105, 24, (P_SELEC.y, P_SELEC.z))])
    for yy in (0.2010, 0.3090):                              # nervios doblados del soporte
        p.prisma([(X_SOPORTE, zb), (X_SOPORTE + 0.045, zb), (X_SOPORTE, zb + 0.060)], 0.0030, 'zincado', Matrix.Translation((0, yy, 0)) @ XZ, bisel=0.0006)
    for q in B:
        p.cil((q[0], q[1], 0.4700), (q[0], q[1], zb - 0.0040), 0.0110, AF, bisel=0.001, segs=24)
        p.tornillo((q[0], q[1], zb), (0, 0, 1), 10, 0.025, 'brida', par=55, nombre='Perno del soporte del cable')


# ------------------------------------------------------------------ semiejes
def _junta_rueda(p):
    """Junta homocinética de la rueda, en el marco ejey(XF, ZA) del lado izquierdo (z local = y del auto)."""
    y = YF
    pr = [(0, y - 0.1000), (0.0200, y - 0.1000), (0.0270, y - 0.1020), (0.0375, y - 0.1100), (0.0410, y - 0.1200), (0.0415, y - 0.1300), (0.0415, y - 0.1530), (0.0400, y - 0.1540),
          (0.0400, y - 0.1560), (0.0405, y - 0.1570), (0.0405, y - 0.1660), (0.0385, y - 0.1670), (0.0350, y - 0.1670), (0.0350, y - 0.1300), (0, y - 0.1250)]
    p.torno(pr, 'acero', segs=56)
    p.torno([(0, y - 0.1010), (0.0190, y - 0.1010), (0.0190, y - 0.0985), (0.0128, y - 0.0975), (0.0128, y + 0.0190), (0.0098, y + 0.0215), (0.0098, y + 0.0300), (0, y + 0.0300)], 'acero', segs=32)
    estrias(p, 26, 0.0133, 0.0122, y - 0.0940, y + 0.0180, 'acero', punta=0.0020)
    ro = [(0, y + 0.0290)]                                   # punta roscada que asoma por la tuerca del cubo
    for i in range(11):
        ro += [(0.0092, y + 0.0290 + i * 0.0020), (0.0100, y + 0.0300 + i * 0.0020)]
    ro += [(0.0090, y + 0.0512), (0.0072, y + 0.0520), (0.0060, y + 0.0520), (0.0040, y + 0.0495), (0, y + 0.0495)]
    p.torno(ro, 'acero', segs=18)
    n = 48                                                   # corona del sensor de rueda (ABS)
    ap = 2 * PI / n
    dientes(p, n, [(0.0412, -ap * 0.32), (0.0432, -ap * 0.24), (0.0432, ap * 0.24), (0.0412, ap * 0.32)], [(y - 0.1330, 0, None), (y - 0.1240, 0, None)], 'acero_negro', 0.0405)


def _fuelle_semieje(p, a, b, r0, r1, n):
    """Fuelle cónico de goma entre dos puntos con sus dos cintas metálicas: la grande en a, la chica en b."""
    a, b = V(a), V(b)
    u = (b - a).normalized()
    L = (b - a).length
    pr = [(r0 - 0.0040, 0), (r0, 0), (r0 + 0.0006, 0.0010), (r0 + 0.0006, 0.0120), (r0 - 0.0010, 0.0135)]
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        q0, q1 = r0 * 1.02 + (r1 * 1.35 - r0) * t0, r0 * 1.02 + (r1 * 1.35 - r0) * t1
        h = lambda t: 0.0135 + (L - 0.0135 - 0.0180) * t
        d = (t1 - t0)
        pr += [(q0 * 0.86, h(t0 + d * 0.10)), (q0 * 0.86, h(t0 + d * 0.18)), (q0 * 1.03, h(t0 + d * 0.50)), (q0 * 1.03, h(t0 + d * 0.68)), (q1 * 0.86, h(t0 + d * 0.98))]
    pr += [(r1 + 0.0030, L - 0.0170), (r1 + 0.0028, L - 0.0010), (r1, L), (r1 - 0.0005, L)]
    p.torno(pr, 'goma', a, u, segs=32)
    for r, h, w in ((r0 + 0.0006, 0.0065, 0.0085), (r1 + 0.0030, L - 0.0090, 0.0075)):
        q = a + u * h
        p.torno([(r - 0.0002, -w / 2), (r + 0.0009, -w / 2), (r + 0.0009, w / 2), (r - 0.0002, w / 2)], 'acero_pulido', q, u, segs=36, cerrado=True)
        with p.en(marco(q, u, 35)):                          # oreja engarzada de la cinta
            p.caja((r + 0.0022, 0, 0), (0.0036, 0.0060, w * 0.96), 'acero_pulido', 0.0010, seg=1)
            p.caja((r + 0.0011, 0.0065, 0), (0.0010, 0.0140, w * 0.96), 'acero_pulido', 0.0003, Matrix.Rotation(math.radians(9), 3, 'Z'), seg=1)


def _tripode(p, y0, s):
    """Junta de trípode del lado de la caja: copa de tres lóbulos con el eje a lo largo de Y. y0: fondo; s: hacia la rueda."""
    n = 60
    sec = []
    for r, h, lob in ((0.0170, 0.0, 0), (0.0260, 0.0015, 0), (0.0345, 0.0060, 0.3), (0.0370, 0.0110, 1), (0.0370, 0.0500, 1), (0.0385, 0.0510, 0.3), (0.0385, 0.0660, 0.0), (0.0372, 0.0670, 0.0), (0.0330, 0.0670, 0.0), (0.0330, 0.0200, 0.0)):
        sec.append([(ED.x + (r - 0.0045 * lob * (0.5 - 0.5 * math.cos(3 * t))) * math.cos(t), y0 + s * h, ED.z + (r - 0.0045 * lob * (0.5 - 0.5 * math.cos(3 * t))) * math.sin(t)) for t in [2 * PI * k / n for k in range(n)]])
    p.loft(sec, 'acero')
    return V(ED.x, y0 + s * 0.0480, ED.z)


def _semieje(p, s, y0, y1):
    """Parte común: trípode (fondo en y0), eje con sus dos fuelles y junta de la rueda. s: lado del auto."""
    ji = _tripode(p, y0, s)
    jr = V(XF, s * (YF - 0.1370), ZA)
    with p.en(Matrix.Diagonal((1, s, 1, 1)) @ ejey(XF, ZA)):
        _junta_rueda(p)
    u = (jr - ji).normalized()
    a, b = ji + u * 0.0060, jr - u * 0.0050
    p.torno([(0, 0), (0.0120, 0), (0.0130, 0.0010), (0.0130, 0.0900), (0.0115, 0.0930), (0.0115, (b - a).length - 0.0860), (0.0130, (b - a).length - 0.0830), (0.0130, (b - a).length), (0, (b - a).length)], 'acero_negro', a, u, segs=28)
    # fuelles: la boca grande sobre cada junta y la chica sobre el eje
    _fuelle_semieje(p, V(ED.x, y0 + s * 0.0535, ED.z), ji + u * 0.0950, 0.0388, 0.0128, 4)
    _fuelle_semieje(p, V(XF, s * (YF - 0.1575), ZA), jr - u * 0.1000, 0.0408, 0.0128, 5)
    # cruceta del trípode (se ve al despiezar o en corte)
    with p.en(marco(ji, u)):
        p.cil((0, 0, -0.0090), (0, 0, 0.0090), 0.0175, 'acero', segs=28)
        for k in range(3):
            e = V(*pol(1, 120 * k), 0)
            p.cil(e * 0.0150, e * 0.0305, 0.0085, 'acero_pulido', segs=20)


def _punta_diferencial(p, y0, y1):
    """Punta estriada que entra en el planetario, con su anillo elástico. y0: extremo interior; y1: lado de la rueda."""
    s = 1 if y1 > y0 else -1
    L = abs(y1 - y0)
    with p.en(marco_xy((ED.x, y0, ED.z), (1, 0, 0), (0, s, 0))):
        p.torno([(0, 0), (0.0105, 0), (0.0118, 0.0012), (0.0118, 0.0040), (0.0104, 0.0044), (0.0104, 0.0062), (0.0118, 0.0066), (0.0118, 0.0330), (0.0135, 0.0345), (0.0135, L - 0.0200), (0.0168, L - 0.0180), (0.0168, L), (0, L)], 'acero_pulido', segs=32)
        estrias(p, 24, 0.0125, 0.0116, 0.0070, 0.0330, 'acero', punta=0.0018)
        seguro(p, 0.0104, 0.0053, 0.0014, 0.0018)


def semieje_izq(p):
    """Semieje izquierdo: punta estriada, junta de trípode, eje y junta esférica de la rueda. Gira entero."""
    with movil(p, 'giro_izq'):
        _punta_diferencial(p, 0.1385, 0.2330)
        _semieje(p, 1, 0.2310, None)


def semieje_der(p):
    """Semieje derecho del motor M15: eje central con su rodamiento y soporte al bloque, junta de trípode, eje y junta de la rueda."""
    with movil(p, 'giro_der'):
        _punta_diferencial(p, 0.1175, 0.0250)
    yr = -0.1650                                             # rodamiento del eje central
    with movil(p, 'giro_der'):
        p.torno([(0.0150, 0.0), (0.0168, 0.0), (0.0168, 0.0200), (0.0142, 0.0260), (0.0142, 0.1550), (0.0160, 0.1600), (0.0160, 0.1650), (0.0150, 0.1660), (0.0150, 0.2060), (0.0165, 0.2070), (0.0165, 0.2220), (0.0140, 0.2220), (0, 0.2220), (0, 0)],
                'acero_negro', (ED.x, 0.0260, ED.z), (0, -1, 0), segs=32)
    with p.en(ejey(ED.x, ED.z)):
        rod_bolas(p, 0.0151, 0.0300, 0.0140, yr, 9, sello='goma')
        seguro(p, 0.0295, yr + 0.0088, 0.0016, 0.0025, 60)
        reten(p, 0.0302, 0.0163, 0.0060, yr - 0.0130, -1)
        reten(p, 0.0302, 0.0163, 0.0060, yr + 0.0150, 1)
    # soporte de fundición con tres tornillos al bloque
    b = Pieza()
    b.cil((ED.x, yr - 0.0170, ED.z), (ED.x, yr + 0.0190, ED.z), 0.0375, 'hierro_fundido', bisel=0.002)
    PB = [V(1.2820, -0.1000, 0.4400), V(1.2820, -0.1850, 0.4050), V(1.2820, -0.1380, 0.3720)]
    for q in PB:
        b.cil(q - V(0.0160, 0, 0), q, 0.0105, 'hierro_fundido', bisel=0.001)
    b.prisma(casco([(q.y, q.z, 0.0085) for q in PB]), 0.0080, 'hierro_fundido', Matrix(((0, 0, 1, 1.2740), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), bisel=0.002)
    for q0, q1, w in ((V(1.2150, yr - 0.004, 0.3300), V(1.2720, -0.1780, 0.4000), 0.013), (V(1.2150, yr + 0.004, 0.3300), V(1.2720, -0.1080, 0.4320), 0.013), (V(1.2250, yr, 0.3200), V(1.2720, -0.1400, 0.3700), 0.012)):
        b.barrido(circulo(1, 14), suavizar([q0, (q0 + q1) / 2 + V(-0.004, 0, 0.004), q1], 0.008), 'hierro_fundido', escala=lambda t, w=w: w * (1.1 - 0.35 * t))
    c = Pieza().cil((ED.x, yr - 0.03, ED.z), (ED.x, yr + 0.03, ED.z), 0.0302, 'acero', bisel=0, segs=48)
    for q in PB:
        c.cil(q - V(0.05, 0, 0), q + V(0.02, 0, 0), 0.0053, 'acero', bisel=0, segs=16)
        c.cil(q - V(0.05, 0, 0), q - V(0.0150, 0, 0), 0.0115, 'acero', bisel=0, segs=24)
    c.caja((1.3020, -0.14, 0.41), (0.0400, 0.2, 0.2), 'acero', 0)
    mecanizar(p, b, 'hierro_fundido', c, 0.0018, 4, 2000)
    for q in PB:
        p.tornillo(q - V(0.0150, 0, 0), (-1, 0, 0), 10, 0.035, 'brida', par=55, nombre='Perno del soporte del cojinete central')
    with movil(p, 'giro_der'):
        _semieje(p, -1, -0.1980, None)


# ------------------------------------------------------------------ mando hidráulico del embrague
P_BOMBA = V(0.9710, 0.5202, 0.7800)                        # cilindro maestro, en el torpedo delante del pedal (volante a la izquierda)


def bomba_embrague(p):
    """Bomba del embrague en el torpedo, manguera del depósito, cañería con abrazaderas y cilindro receptor sobre la caja."""
    a13 = math.radians(13)                                   # girada hacia afuera, como la chapa: deja lugar al servofreno
    q, e, w = P_BOMBA, V(math.cos(a13), math.sin(a13), 0), V(-math.sin(a13), math.cos(a13), 0)
    # cuerpo de plástico con anillo de montaje, entrada del depósito y salida abajo
    p.torno([(0, -0.0350), (0.0150, -0.0350), (0.0165, -0.0335), (0.0165, -0.0270), (0.0235, -0.0265), (0.0245, -0.0250), (0.0245, -0.0205), (0.0235, -0.0190), (0.0170, -0.0185), (0.0160, -0.0170), (0.0160, 0.0350),
             (0.0175, 0.0360), (0.0175, 0.0480), (0.0150, 0.0560), (0.0080, 0.0590), (0, 0.0590)], 'plastico_liso', q, e, segs=44)
    for k in range(5):
        aro(p, q + e * (-0.0100 + k * 0.0085), q + e * (-0.0080 + k * 0.0085), 0.0172, 0.0158, 'plastico_liso', segs=30)
    for k in range(3):                                       # trabas de media vuelta contra la chapa
        with p.en(marco(q - e * 0.0290, e, 120 * k)):
            p.caja((0.0200, 0, 0), (0.0080, 0.0140, 0.0040), 'plastico_liso', 0.001)
    p.torno([(0.0166, -0.0275), (0.0290, -0.0275), (0.0290, -0.0262), (0.0166, -0.0262)], 'goma', q, e, segs=40, cerrado=True)
    # fuelle de la varilla de empuje (la varilla es de la pedalera y entra inclinada, desde abajo)
    p.fuelle(q - e * 0.0340, V(0.9120, 0.5200, 0.7505), 0.0140, 0.0062, 3, 'goma', prof=0.25, segs=18)
    # manguera desde el depósito del líquido de freno
    n = q + e * 0.0120 + V(0, 0, 0.0140)
    p.cil(n, n + V(0, 0.0020, 0.0170), 0.0052, 'plastico_liso', segs=18)
    P_DEP = V(1.1500, 0.4000, 0.8900)
    man = [n + V(0, 0.0010, 0.0085), n + V(0.0040, 0.0040, 0.0380), V(1.0250, 0.5320, 0.8580), V(1.0700, 0.5020, 0.8850), V(1.1080, 0.4620, 0.8960), V(1.1330, 0.4250, 0.8950), P_DEP]
    p.tubo(man, 0.0062, 'goma_manguera', segs=12, paso=0.010)
    c = suavizar(man, 0.004)
    for i in (2, len(c) - 4):                                # abrazaderas elásticas
        t = V(*(c[i + 1] - c[i - 1])).normalized()
        p.cano(V(*c[i]) - t * 0.0030, V(*c[i]) + t * 0.0030, 0.0070, 0.0061, 'zincado', segs=24)
        with p.en(marco(c[i], t, 90)):
            for s in (1, -1):
                p.caja((0.0095, s * 0.0022, 0), (0.0055, 0.0010, 0.0055), 'zincado', 0.0003, seg=1)
    # salida: codo con traba rápida
    s0 = q + e * 0.0420 - V(0, 0, 0.0100)
    p.cil(s0, s0 + V(0, 0.0040, -0.0180), 0.0072, 'plastico_liso', segs=20)
    s1 = s0 + V(0, 0.0040, -0.0180)
    p.torno([(0, 0), (0.0100, 0), (0.0105, 0.0010), (0.0105, 0.0100), (0.0090, 0.0115), (0.0072, 0.0190), (0, 0.0190)], 'plastico_gris', s1, (0, 0.2, -1), segs=28)
    p.tubo([s1 + V(0, 0.0006, -0.0030), s1 + V(0.0106, 0.0006, -0.0040), s1 + V(0, 0.0112, -0.0040), s1 + V(-0.0106, 0.0006, -0.0040), s1 + V(0, 0.0006, -0.0030)], 0.0009, 'acero_pulido', segs=6, paso=0.004)
    # receptor
    r = V(0, Y_REC, Z_REC)
    x0 = E_DES.x + 0.0330                                    # boca del cilindro; la varilla empuja hacia atrás
    b = Pieza().cil(r + V(x0, 0, 0), r + V(x0 + 0.0720, 0, 0), 0.0140, 'aluminio_fundido', bisel=0.002)
    b.cil(r + V(x0, 0, 0), r + V(x0 + 0.0060, 0, 0), 0.0165, 'aluminio_fundido', bisel=0.001)
    zp = 0.5230                                              # apoyo sobre la plataforma de la caja
    for x, y in P_REC:
        b.cil((x, y, zp), (x, y, zp + 0.0130), 0.0092, 'aluminio_fundido', bisel=0.001)
        b.caja((x, (y + Y_REC) / 2 + 0.002, zp + 0.0065), (0.0130, 0.0160, 0.0120), 'aluminio_fundido', 0.002)
    b.caja((1.4800, 0.1545, zp + 0.0065), (0.0300, 0.0070, 0.0080), 'aluminio_fundido', 0.002)
    b.cil(r + V(x0 + 0.0640, 0, 0.004), r + V(x0 + 0.0640, 0, 0.0220), 0.0065, 'aluminio_fundido', bisel=0.001)       # purgador
    b.cil(r + V(x0 + 0.0560, 0, 0), r + V(x0 + 0.0560, 0.0210, 0), 0.0080, 'aluminio_fundido', bisel=0.001)           # entrada
    c = Pieza().cil(r + V(x0 - 0.01, 0, 0), r + V(x0 + 0.0400, 0, 0), 0.0098, 'aluminio', bisel=0, segs=32)
    for x, y in P_REC:
        c.cil((x, y, 0.51), (x, y, 0.56), 0.0043, 'aluminio', bisel=0, segs=14)
    c.caja((1.48, 0.150, zp - 0.0100), (0.08, 0.030, 0.0200), 'aluminio', 0)
    mecanizar(p, b, 'aluminio_fundido', c, 0.0014, 3, 2300)
    for x, y in P_REC:
        p.tornillo((x, y, zp + 0.0130), (0, 0, 1), 8, 0.028, 'brida', par=23, nombre='Perno del cilindro de accionamiento del embrague')
    p.fuelle(r + V(x0 + 0.0040, 0, 0), r + V(x0 - 0.0190, 0, 0), 0.0135, 0.0060, 4, 'goma', prof=0.24, segs=18)
    with movil(p, 'varilla_receptor'):
        p.cil(r + V(x0 + 0.010, 0, 0), r + V(E_DES.x + 0.0140, 0, 0), 0.0040, 'acero_pulido', segs=16)
        p.esfera(r + V(E_DES.x + 0.0140, 0, 0), 0.0062, 'acero_pulido', 16)
    g = r + V(x0 + 0.0640, 0, 0.0220)
    p.cil(g, g + V(0, 0, 0.0070), 0.0050, 'zincado_amarillo', segs=6)
    p.cil(g + V(0, 0, 0.0065), g + V(0, 0, 0.0190), 0.0045, 'goma', 0.0036, segs=16)
    # cañería rígida, soporte y flexible
    h0 = V(1.3950, 0.2980, 0.5240)
    ent = r + V(x0 + 0.0560, 0.0210, 0)
    cano = [s1 + V(0, 0.0030, -0.0150), s1 + V(0.0090, 0.0000, -0.0300), V(1.0420, 0.5120, 0.7160), V(1.0850, 0.4900, 0.7080), V(1.1220, 0.4800, 0.7000), V(1.1500, 0.4500, 0.6720), V(1.1900, 0.4240, 0.6450), V(1.2450, 0.4150, 0.6380), V(1.2900, 0.3820, 0.6000), V(1.3300, 0.3550, 0.5650), V(1.3700, 0.3360, 0.5450), h0 + V(-0.0106, 0.0169, 0.0015), h0]
    p.tubo(cano, 0.0026, 'zincado', segs=8, paso=0.006)
    p.caja((1.1240, 0.4790, 0.6990), (0.0130, 0.0120, 0.0120), 'plastico_blanco', 0.0025)                                 # abrazadera en la torre
    p.cil((1.1300, 0.4790, 0.6990), (1.1390, 0.4790, 0.6990), 0.0048, 'plastico_blanco', 0.0030, segs=16)
    d = (h0 - V(1.3750, 0.3300, 0.5250)).normalized()
    p.cil(h0 - d * 0.0060, h0 + d * 0.0040, 0.0062, 'zincado', segs=6, bisel=0.0008)                                  # tuerca del caño
    p.cil(h0 + d * 0.0040, h0 + d * 0.0200, 0.0075, 'zincado', segs=20)
    M = marco(h0 + d * 0.0070, d)
    p.prisma(rect(0.0260, 0.0220, 0.004), 0.0022, 'acero_negro', M, bisel=0.0005, huecos=[circulo(0.0077, 20)])
    F = marco_xy(h0 + d * 0.0070, d.cross(V(0, 0, 1)), d)     # Y local hacia abajo: pata doblada y atornillada a la caja
    zf = h0.z - 0.4692
    p.prisma([(-0.0105, 0.0095), (0.0105, 0.0095), (0.0085, zf), (-0.0085, zf)], 0.0022, 'acero_negro', F, bisel=0.0005, seg=1)
    p.prisma(redondear([(-0.0085, -0.001), (0.0085, -0.001), (0.0085, 0.0205), (-0.0085, 0.0205)], 0.004, 3), 0.0022, 'acero_negro', marco_xy(V(h0.x, h0.y, 0.4681) + d * 0.0070, V(0, 0, 1).cross(d), (0, 0, -1)), bisel=0.0005, seg=1)
    p.tornillo((*P_FLEX, 0.4692), (0, 0, 1), 6, 0.014, 'brida', nombre='Perno del soporte de la manguera del embrague')
    p.tubo([h0 + d * 0.0180, h0 + d * 0.0420, V(1.4700, 0.2450, 0.5230), ent + V(0.0020, 0.0420, 0.0010), ent + V(0, 0.0140, 0)], 0.0055, 'goma_manguera', segs=12, paso=0.010)
    p.cil(ent - V(0, 0.0010, 0), ent + V(0, 0.0060, 0), 0.0068, 'zincado', segs=6, bisel=0.0008)
    p.cil(ent + V(0, 0.0060, 0), ent + V(0, 0.0200, 0), 0.0069, 'zincado', segs=20)


PIEZAS_GRUPO = ('ciguenal', 'pistones', 'arboles_levas', 'valvulas', 'cadena', 'bombas', 'embrague', 'caja_5mt', 'eje_entrada', 'contraeje', 'caja_diferencial',
                'horquillas', 'eje_marcha_atras', 'semieje_izq', 'semieje_der', 'bomba_embrague')


def construir():
    solo = [s for s in os.environ.get('SOLO', '').split(',') if s]
    for pid in PIEZAS_GRUPO:
        if (solo and pid not in solo) or pid not in globals():
            continue
        p = Pieza(pid)
        globals()[pid](p)
        p.terminar()
