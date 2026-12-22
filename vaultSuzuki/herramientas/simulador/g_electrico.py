"""Parte eléctrica: módulos, cerraduras, levantavidrios, limpiaparabrisas, lavador, desempañador y mazos de cables.

Fuentes: manual de taller 9A (rutas de los mazos y lista de conectores), 9D (limpia y lavaparabrisas), 9E
(levantavidrios), 9F (cerraduras), 1C (computadora), 6C (dirección eléctrica), 8B (airbag) y 10B/10C (BCM e
inmovilizador). El auto es de volante a la izquierda: donde el dibujo del manual es del otro lado, va espejado.
Los pares son los del manual. Las medidas de las formas y el recorrido fino de cada cable son aproximados.

SOLO=pid1,pid2 construye nada más que esas piezas."""
import math
import os
import numpy as np
from mathutils import Matrix, Vector
from comun import (Pieza, V, circulo, espejar, marco, marco_xy, rect, redondear, remuestrear, suavizar)
import superficie as S
from juntas import marco_sup, nervio, punto
from superficie import ARRIBA, ATRAS, LADO, densificar, normal

PI = math.pi
COLORES = ('cable_negro', 'cable_rojo', 'cable_azul', 'cable_blanco', 'cable_verde', 'cable_amarillo', 'cable_marron')


# ------------------------------------------------------------------ piezas comunes
def conector(p, M, w=0.022, h=0.014, l=0.024, mat='plastico_gris', n=3, cola=0.012, sello=False):
    """Conector de mazo. Local: Z hacia el cable (la boca mira a -Z), Y hacia la traba."""
    with p.en(M):
        p.caja((0, 0, l * 0.56), (w, h, l * 0.88), mat, 0.0014, seg=1)
        p.caja((0, 0, l * 0.14), (w * 1.10, h * 1.16, l * 0.28), mat, 0.0010, seg=1)
        p.caja((0, h * 0.60, l * 0.46), (w * 0.36, h * 0.20, l * 0.66), mat, 0, seg=1)
        p.caja((0, h * 0.74, l * 0.74), (w * 0.28, h * 0.20, l * 0.12), mat, 0, seg=1)
        if sello:
            p.caja((0, 0, l * 0.02), (w * 0.94, h * 0.96, l * 0.10), 'plastico_naranja', 0.0010, seg=1)
        for k in range(n):
            x = (k - (n - 1) / 2) * w * 0.80 / max(1, n)
            p.barrido(circulo(0.0012, 4), [(x, 0, l * 0.98), (x * 0.45, 0, l + cola)], COLORES[(k * 3 + n) % 7])


def zocalo(p, M, w, h, prof, mat='plastico_liso', filas=2, cols=6, e=0.0016):
    """Boca de conector con sus pines: marco hueco con fondo. Local: Z hacia afuera, base en z = 0."""
    with p.en(M):
        a, b = rect(w, h, 0.0022, 2), rect(w - 2 * e, h - 2 * e, 0.0014, 2)
        p.prisma(a, prof, mat, Matrix.Translation((0, 0, prof / 2)), bisel=0.0005, seg=1, huecos=[b])
        p.caja((0, 0, 0.0008), (w - e, h - e, 0.0016), mat, 0)
        for j in range(filas):
            for i in range(cols):
                p.caja(((i - (cols - 1) / 2) * (w - 4 * e) / cols, (j - (filas - 1) / 2) * (h - 3 * e) / filas, prof * 0.42), (0.0009, 0.0007, prof * 0.70), 'zincado_amarillo', 0)
        p.caja((0, h / 2 + 0.0008, prof * 0.55), (w * 0.24, 0.0018, prof * 0.55), mat, 0.0004, seg=1)


def chapita(p, poli, e, mat, M, r=0.004, huecos=(), bisel=0.0005):
    """Chapa estampada plana con esquinas redondeadas."""
    p.prisma(redondear(poli, r, 3), e, mat, M, bisel=bisel, seg=1, huecos=huecos)


def etiqueta(p, M, w, h, renglones, fondo='etiqueta_blanca'):
    """Etiqueta con renglones de texto y un código de barras: renglones = [(texto, alto, y)]."""
    with p.en(M):
        p.prisma(rect(w, h, 0.0015, 2), 0.0004, fondo, bisel=0.0001, seg=1)
        for t, a, y in renglones:
            p.texto(t, a, 'plastico_liso', Matrix.Translation((0, y, 0.0003)), 0.0003)


def barras(p, M, w, h, n=16):
    """Código de barras impreso."""
    x, f, v = 0.0, [], []
    for i in range(n):
        a = w / n * (0.35 + 0.35 * ((i * 7) % 3) / 2)
        b = len(v)
        x0 = -w / 2 + w * i / n
        v += [(x0, -h / 2, 0), (x0 + a, -h / 2, 0), (x0 + a, h / 2, 0), (x0, h / 2, 0), (x0, -h / 2, -0.0002), (x0 + a, -h / 2, -0.0002), (x0 + a, h / 2, -0.0002), (x0, h / 2, -0.0002)]
        f += [(b, b + 1, b + 2, b + 3), (b, b + 4, b + 5, b + 1), (b + 1, b + 5, b + 6, b + 2), (b + 2, b + 6, b + 7, b + 3), (b + 3, b + 7, b + 4, b), (b + 7, b + 6, b + 5, b + 4)]
    with p.en(M):
        p.agregar(v, f, 'plastico_liso')


def varilla(p, pts, r=0.0016, mat='zincado', segs=8, paso=0.012):
    p.barrido(circulo(r, segs), suavizar(pts, paso), mat)


def marco_ejes(o, x, y, z):
    """Matriz con los tres ejes dados (ortonormales)."""
    return Matrix.Translation(V(o)) @ Matrix((V(x), V(y), V(z))).transposed().to_4x4()


# ------------------------------------------------------------------ computadora del motor (1C)
Y_ECU = (0.0530, 0.0250)                                    # alturas de los conectores C37 y E23, arriba para no tocar el faro
C_ECU = V(1.5835, 0.482, 0.716)                             # centro de la cara de apoyo, sobre el frente de la batería


def ecu(p):
    """Carcasa de aluminio con aletas, tapa de chapa y dos conectores con palanca, en el frente de la batería."""
    F = marco_ejes(C_ECU, (0, 1, 0), (0, 0, 1), (1, 0, 0))      # X = izquierda, Y = arriba, Z = adelante
    W, H = 0.090, 0.150
    with p.en(F):
        # soporte de chapa con tres orejas (tres pernos: uno arriba y dos abajo)
        chapita(p, [(-0.045, -0.083), (0.045, -0.083), (0.045, 0.070), (0.020, 0.088), (-0.020, 0.088), (-0.045, 0.070)], 0.0016, 'acero_negro', Matrix.Translation((0, 0, 0.0008)), 0.008,
                [rect(0.050, 0.070, 0.008, 3, (0, 0.010))])
        for y in (-0.050, 0.055):
            p.caja((0, y, 0.0022), (0.070, 0.006, 0.0022), 'acero_negro', 0.0009, seg=1)
        # base estampada y tapa fundida con aletas de enfriamiento
        p.prisma(rect(W, H, 0.007, 4), 0.0040, 'acero_estampado', Matrix.Translation((0, 0, 0.0050)), bisel=0.0012, seg=2)
        b = Pieza().prisma(rect(W - 0.004, H - 0.004, 0.008, 5), 0.0130, 'aluminio_fundido', Matrix.Translation((0, 0, 0.0132)), bisel=0.0025, seg=3)
        c = Pieza()
        for i in range(10):
            c.caja((-0.036 + 0.008 * i, -0.034, 0.0205), (0.0046, 0.056, 0.0070), 'aluminio_fundido', 0.0008, seg=1)
        p.booleana(b, c)
        for x in (-0.0415, 0.0415):
            for y in (-0.0715, 0.0715):
                p.tornillo((x, y, 0.0190), (0, 0, 1), 4, 0.010, 'torx', nombre='Tornillo de la tapa del ECM')
        # etiqueta con el código, entre las aletas y los conectores
        etiqueta(p, Matrix.Translation((0, 0.0030, 0.0199)), 0.060, 0.013, [('ENGINE CONTROL', 0.0030, 0.0034), ('M15A  5MT', 0.0034, -0.0014)])
        # dos conectores de palanca (C37 y E23), acostados uno sobre otro
        for y in Y_ECU:
            M = Matrix.Translation((0.0, y, 0.0185))
            p.prisma(rect(0.070, 0.0235, 0.003, 3), 0.0090, 'plastico_gris', M @ Matrix.Translation((0, 0, 0.0040)), bisel=0.0010, seg=1)
            p.prisma(rect(0.064, 0.0200, 0.003, 3), 0.0150, 'plastico_liso', M @ Matrix.Translation((0, 0, 0.0120)), bisel=0.0012, seg=2)
            for i in range(9):
                p.caja((-0.026 + 0.0065 * i, y, 0.0387), (0.0028, 0.0150, 0.0016), 'plastico_liso', 0)
            # palanca de traba en U con su seguro
            for s in (1, -1):
                p.caja((s * 0.0345, y - 0.001, 0.0300), (0.0026, 0.0150, 0.0130), 'plastico_blanco', 0.0008, seg=1)
                p.cil((s * 0.0330, y, 0.0290), (s * 0.0368, y, 0.0290), 0.0034, 'plastico_blanco', segs=12)
            p.caja((0, y - 0.0095, 0.0352), (0.0716, 0.0040, 0.0044), 'plastico_blanco', 0.0012, seg=1)
            p.caja((0, y - 0.0095, 0.0382), (0.0140, 0.0052, 0.0022), 'plastico_blanco', 0.0008, seg=1)
        for x, y in ((0, 0.0815), (-0.0375, -0.0775), (0.0375, -0.0775)):
            p.torno([(0.0040, 0.0016), (0.0072, 0.0016), (0.0072, 0.0030), (0.0040, 0.0030)], 'zincado', (x, y, 0), segs=20, cerrado=True)
            p.tornillo((x, y, 0.0030), (0, 0, 1), 6, 0.016, 'brida', par=8, nombre='Perno de montaje del ECM')
        # patas hasta la bandeja de la batería
        for x in (-0.030, 0.030):
            chapita(p, [(-0.008, -0.121), (0.008, -0.121), (0.008, -0.078), (-0.008, -0.078)], 0.0016, 'acero_negro', Matrix.Translation((x, 0, 0.0008)), 0.003)


# ------------------------------------------------------------------ módulo de la dirección eléctrica (6C)
C_EPS = V(0.5775, 0.0, 0.3600)


def modulo_eps(p):
    """Módulo de control de la dirección eléctrica: caja de aluminio sobre el túnel, bajo la consola, con tres conectores."""
    with p.en(Matrix.Translation(C_EPS)):                    # X = adelante, conectores hacia la izquierda del auto (Y)
        chapita(p, [(-0.055, -0.058), (0.055, -0.058), (0.055, 0.050), (-0.055, 0.050)], 0.0020, 'acero_estampado', Matrix.Translation((0, 0, 0.0010)), 0.006)
        for i in range(2):
            p.caja((-0.028 + 0.056 * i, -0.004, 0.0025), (0.008, 0.085, 0.0030), 'acero_estampado', 0.0012, seg=1)
        b = Pieza().prisma(rect(0.094, 0.082, 0.009, 5), 0.0300, 'aluminio_fundido', Matrix.Translation((0, -0.004, 0.0185)), bisel=0.0050, seg=3)
        c = Pieza()
        for i in range(7):
            c.caja((-0.033 + 0.011 * i, -0.004, 0.0345), (0.0055, 0.060, 0.0060), 'aluminio_fundido', 0.0010, seg=1)
        p.booleana(b, c)
        p.prisma(rect(0.096, 0.084, 0.009, 4), 0.0016, 'junta', Matrix.Translation((0, -0.004, 0.0062)), bisel=0.0003, seg=1)
        etiqueta(p, marco_xy((0, -0.0451, 0.0180), (1, 0, 0), (0, -1, 0)), 0.062, 0.016, [('P/S CONTROL', 0.0040, 0.0036), ('12V', 0.0040, -0.0034)])
        # tres bocas (E49, E51 y E52)
        for x, w, m, n in ((-0.029, 0.032, 'plastico_liso', 6), (0.006, 0.020, 'plastico_azul', 2), (0.032, 0.022, 'plastico_liso', 3)):
            zocalo(p, marco_xy((x, 0.0370, 0.0170), (1, 0, 0), (0, 1, 0)), w, 0.0170, 0.0120, m, 0, n)
        for x, y in ((-0.047, -0.052), (0.047, -0.052), (-0.047, 0.044), (0.047, 0.044)):
            p.tornillo((x, y, 0.0020), (0, 0, 1), 6, 0.016, 'brida', par=9, nombre='Perno del módulo de la dirección eléctrica')


# ------------------------------------------------------------------ módulo de arranque sin llave (10E)
C_KEY = V(0.555, -0.220, 0.575)


def modulo_keyless(p):
    """Caja plástica de dos mitades con nervios, colgada del soporte de la dirección por un perno."""
    with p.en(marco_ejes(C_KEY, (1, 0, 0), (0, 0, 1), (0, -1, 0))):          # X adelante, Y arriba, Z hacia la guantera
        p.prisma(rect(0.112, 0.062, 0.006, 4), 0.0120, 'plastico_negro', Matrix.Translation((0, 0, 0.0065)), bisel=0.0015, seg=2)
        p.prisma(rect(0.108, 0.058, 0.006, 4), 0.0110, 'plastico_negro', Matrix.Translation((0, 0, 0.0175)), bisel=0.0025, seg=2)
        p.prisma(rect(0.1125, 0.0625, 0.006, 4), 0.0010, 'sellador', Matrix.Translation((0, 0, 0.0126)), bisel=0.0002, seg=1)
        for i in range(6):
            p.caja((-0.040 + 0.016 * i, 0.0175, 0.0232), (0.0100, 0.0140, 0.0012), 'plastico_negro', 0.0005, seg=1)
        etiqueta(p, Matrix.Translation((0.006, -0.010, 0.0232)), 0.062, 0.022, [('KEYLESS START', 0.0042, 0.0060), ('12V', 0.0036, -0.0010)])
        barras(p, Matrix.Translation((0.006, -0.0173, 0.0236)), 0.040, 0.0040)
        for s in (1, -1):                                     # trabas de las dos mitades
            for x in (-0.036, 0.036):
                p.caja((x, s * 0.0318, 0.0125), (0.0090, 0.0022, 0.0100), 'plastico_negro', 0.0006, seg=1)
        zocalo(p, marco_xy((-0.056, -0.004, 0.0100), (0, 1, 0), (-1, 0, 0)), 0.044, 0.0150, 0.0120, 'plastico_blanco', 2, 10)
        # ménsula con su perno
        chapita(p, [(0.030, 0.026), (0.052, 0.026), (0.052, 0.050), (0.030, 0.050)], 0.0018, 'acero_estampado', Matrix.Translation((0, 0, -0.0010)), 0.006)
        chapita(p, [(-0.045, -0.022), (0.050, -0.022), (0.050, 0.030), (-0.045, 0.030)], 0.0018, 'acero_estampado', Matrix.Translation((0, 0, -0.0010)), 0.006)
        p.tornillo((0.041, 0.041, 0.0002), (0, 0, 1), 6, 0.016, 'brida', nombre='Perno del módulo de arranque sin llave')


# ------------------------------------------------------------------ módulo del airbag (8B)
C_SDM = V(0.2780, 0.0, 0.3590)


def sdm(p):
    """Módulo del airbag: base de aluminio con tres patas, tapa escalonada, flecha hacia adelante y conector amarillo."""
    with p.en(Matrix.Translation(C_SDM)):                     # X = adelante; conector hacia atrás
        b = Pieza()
        b.prisma(rect(0.092, 0.074, 0.008, 4), 0.0080, 'aluminio_fundido', Matrix.Translation((0.004, 0, 0.0060)), bisel=0.0015, seg=2)
        PAT = ((-0.030, 0.0435), (-0.030, -0.0435), (0.044, -0.0415))
        for x, y in PAT:
            b.cil((x, y, 0.0), (x, y, 0.0085), 0.0085, 'aluminio_fundido', bisel=0.001)
            b.caja((x, y * 0.88, 0.0045), (0.017, 0.012, 0.0085), 'aluminio_fundido', 0.001)
        c = Pieza()
        for x, y in PAT:
            c.cil((x, y, -0.01), (x, y, 0.02), 0.0034, 'aluminio', bisel=0, segs=16)
        p.fundir(b, 'aluminio_fundido', 0.0011, 3, 1700, c)
        p.prisma(rect(0.086, 0.068, 0.007, 4), 0.0220, 'plastico_negro', Matrix.Translation((0.005, 0, 0.0195)), bisel=0.0030, seg=3)
        p.prisma(rect(0.058, 0.050, 0.005, 4), 0.0040, 'plastico_negro', Matrix.Translation((0.012, 0, 0.0318)), bisel=0.0015, seg=2)
        for i in range(3):
            p.caja((0.030 + 0.005 * i, 0, 0.0341), (0.0016, 0.042, 0.0010), 'plastico_negro', 0.0004, seg=1)
        M = marco_xy((0.006, 0, 0.0340), (0, -1, 0), (0, 0, 1))
        etiqueta(p, M, 0.044, 0.026, [('SDM', 0.0060, 0.0065), ('FRONT', 0.0036, -0.0082)], 'etiqueta_amarilla')
        with p.en(M):                                         # flecha que mira hacia adelante
            p.prisma([(-0.0022, -0.0052), (0.0022, -0.0052), (0.0022, -0.0010), (0.0050, -0.0010), (0, 0.0030), (-0.0050, -0.0010), (-0.0022, -0.0010)], 0.0006, 'plastico_liso', bisel=0.0001, seg=1)
        # conector con palanca amarilla
        p.prisma(rect(0.056, 0.018, 0.003, 3), 0.016, 'cable_amarillo', marco_xy((-0.0440, 0, 0.0185), (0, 1, 0), (-1, 0, 0)), bisel=0.0012, seg=2)
        p.caja((-0.0500, 0, 0.0290), (0.0120, 0.030, 0.0028), 'cable_amarillo', 0.0010, seg=1)
        for s in (1, -1):
            p.caja((-0.0500, s * 0.0295, 0.0200), (0.0100, 0.0024, 0.0130), 'cable_amarillo', 0.0008, seg=1)
        for x, y in PAT:
            p.tornillo((x, y, 0.0088), (0, 0, 1), 6, 0.018, 'brida', par=9, nombre='Perno del SDM')


# ------------------------------------------------------------------ antena del inmovilizador (10C)
C_LLAVE = V(0.460, 0.320, 0.910)                            # boca del cilindro de la llave
N_LLAVE = V(-0.80, -0.42, 0.42).normalized()                # hacia la mano del conductor


def antena_inmovilizador(p):
    """Módulo del inmovilizador: aro con la bobina alrededor del cilindro y caja con el conector y su tornillo."""
    y = V(0, 0, 1)
    M = marco_xy(C_LLAVE, N_LLAVE.cross(y), N_LLAVE)               # la caja sube, dentro de la tapa de la columna
    with p.en(M):
        # aro plástico con la bobina de cobre a la vista en la ranura
        p.torno([(0.0172, -0.0060), (0.0232, -0.0060), (0.0248, -0.0045), (0.0248, 0.0010), (0.0232, 0.0032), (0.0190, 0.0040), (0.0172, 0.0026)], 'plastico_negro', segs=48, cerrado=True)
        for z in (-0.0048, -0.0036, -0.0024, -0.0012):
            p.torno([(0.0246, z - 0.0005), (0.0253, z - 0.0005), (0.0253, z + 0.0005), (0.0246, z + 0.0005)], 'cobre', segs=40, cerrado=True)
        p.torno([(0.0240, -0.0066), (0.0262, -0.0066), (0.0262, -0.0056), (0.0240, -0.0056)], 'plastico_negro', segs=40, cerrado=True)
        for k in range(6):
            a = PI / 3 * k + 0.3
            p.caja((0.0215 * math.cos(a), 0.0215 * math.sin(a), 0.0028), (0.0030, 0.0030, 0.0024), 'plastico_negro', 0.0006, seg=1)
        # caja de la electrónica, colgada del aro
        p.caja((0, -0.0245, -0.0045), (0.0230, 0.0080, 0.0070), 'plastico_negro', 0.0012, seg=1)
        p.prisma(redondear([(-0.0170, -0.0660), (0.0170, -0.0660), (0.0170, -0.0300), (0.0120, -0.0250), (-0.0120, -0.0250), (-0.0170, -0.0300)], 0.0025, 3), 0.0120, 'plastico_negro',
                 Matrix.Translation((0, 0, -0.0070)), bisel=0.0012, seg=2)
        p.prisma(rect(0.0240, 0.0260, 0.002, 3, (0, -0.0470)), 0.0010, 'plastico_negro', Matrix.Translation((0, 0, -0.0009)), bisel=0.0004, seg=1)
        etiqueta(p, Matrix.Translation((0, -0.0470, -0.0002)) @ Matrix.Rotation(PI, 4, 'Z'), 0.0200, 0.0160, [('ICM', 0.0050, 0.0028), ('12V', 0.0034, -0.0040)])
        # oreja del tornillo y boca del conector
        p.cano((0.0205, -0.0360, -0.0120), (0.0205, -0.0360, -0.0050), 0.0052, 0.0024, 'plastico_negro', segs=20)
        p.tornillo((0.0205, -0.0360, -0.0050), (0, 0, 1), 4, 0.012, 'phillips', nombre='Tornillo del módulo del inmovilizador')
        zocalo(p, marco_xy((0.0168, -0.0540, -0.0070), (0, 1, 0), (1, 0, 0)), 0.0170, 0.0090, 0.0090, 'plastico_blanco', 1, 4, 0.0012)


# ------------------------------------------------------------------ bloque de empalmes con el BCM (10B)
C_JB = V(0.7430, 0.655, 0.549)
FUSIBLES = {10: 'plastico_rojo', 15: 'plastico_azul', 20: 'plastico_amarillo', 30: 'plastico_verde', 25: 'plastico_blanco'}


def fusible(p, M, a):
    """Fusible de cuchilla visto desde arriba: cuerpo de color, hombros y número."""
    with p.en(M):
        p.caja((0, 0, 0.0030), (0.0108, 0.0036, 0.0060), FUSIBLES[a], 0.0006, seg=1)
        p.caja((0, 0, 0.0062), (0.0080, 0.0030, 0.0020), FUSIBLES[a], 0.0004, seg=1)
        for s in (1, -1):
            p.caja((s * 0.0030, 0, 0.0073), (0.0014, 0.0012, 0.0004), 'zincado', 0)


def rele(p, M, w=0.018, h=0.015, alto=0.022, mat='plastico_liso'):
    with p.en(M):
        p.caja((0, 0, alto / 2), (w, h, alto), mat, 0.0016, seg=2)
        p.caja((0, 0, alto + 0.0002), (w * 0.72, h * 0.60, 0.0008), 'etiqueta_blanca', 0.0002, seg=1)
        for k in range(2):
            p.caja((0, (k - 0.5) * 0.0034, alto + 0.0007), (w * 0.5, 0.0009, 0.0003), 'plastico_liso', 0)
        p.caja((0, 0, 0.0014), (w + 0.0024, h + 0.0024, 0.0028), 'plastico_negro', 0.0006, seg=1)


def bloque_empalmes(p):
    """Bloque de empalmes: placa con conectores, relés y fusibles por un lado y el BCM por el otro."""
    with p.en(marco_ejes(C_JB, (0, -1, 0), (0, 0, 1), (-1, 0, 0))):     # X = hacia el centro del auto, Y = arriba, Z = hacia el conductor
        # cuerpo de dos mitades
        c = [(-0.058, -0.052), (-0.046, -0.076), (0.046, -0.076), (0.058, -0.052), (0.058, 0.070), (-0.058, 0.070)]
        p.prisma(redondear(c, 0.006, 3), 0.0180, 'plastico_negro', bisel=0.0016, seg=2)
        p.prisma(redondear([(x * 1.03, y * 1.02) for x, y in c], 0.006, 3), 0.0030, 'plastico_negro', bisel=0.0008, seg=1)
        # lado del conductor: BCM con tapa de aluminio, y abajo la fila de fusibles
        p.prisma(rect(0.106, 0.078, 0.005, 3, (0, 0.028)), 0.0130, 'plastico_negro', Matrix.Translation((0, 0, 0.0145)), bisel=0.0018, seg=2)
        p.prisma(rect(0.050, 0.040, 0.004, 3, (0.004, 0.020)), 0.0012, 'aluminio', Matrix.Translation((0, 0, 0.0215)), bisel=0.0004, seg=1)
        etiqueta(p, Matrix.Translation((0.004, 0.024, 0.0223)), 0.044, 0.020, [('BCM', 0.0060, 0.0044), ('12V', 0.0040, -0.0045)])
        for x, y, w, m, n in ((-0.036, 0.052, 0.026, 'plastico_azul', 7), (0.036, 0.052, 0.030, 'plastico_azul', 8), (0.0, 0.054, 0.034, 'plastico_gris', 9)):
            zocalo(p, Matrix.Translation((x, y, 0.0205)), w, 0.0130, 0.0100, m, 0, n)
        zocalo(p, Matrix.Translation((0.002, -0.0215, 0.0090)), 0.090, 0.0140, 0.0130, 'plastico_blanco', 2, 16)
        amp = (15, 10, 20, 15, 30, 10, 15, 25, 10, 20, 15, 10, 15, 20)
        for i, a in enumerate(amp):
            fusible(p, Matrix.Translation((-0.0375 + 0.0125 * (i % 7), -0.0440 - 0.0125 * (i // 7), 0.0090)), a)
        # lado del motor: cinco relés, el de los intermitentes y las bocas
        R = Matrix.Rotation(PI, 4, 'Y')
        for x, y in ((-0.034, 0.052), (0.0, 0.052), (0.034, 0.052), (-0.034, 0.030), (0.0, 0.030)):
            rele(p, R @ Matrix.Translation((x, y, 0.0090)))
        rele(p, R @ Matrix.Translation((0.0, -0.058, 0.0090)), 0.022, 0.022, 0.026)
        for x, y, w, h, m, n in ((-0.032, 0.006, 0.036, 0.013, 'plastico_marron', 5), (0.024, 0.006, 0.046, 0.013, 'plastico_blanco', 9), (-0.026, -0.016, 0.050, 0.013, 'plastico_blanco', 9),
                                 (0.032, -0.016, 0.044, 0.013, 'plastico_blanco', 8), (-0.032, -0.050, 0.020, 0.013, 'plastico_blanco', 2), (0.034, -0.050, 0.026, 0.013, 'plastico_amarillo', 4),
                                 (0.034, 0.030, 0.022, 0.013, 'plastico_blanco', 3)):
            zocalo(p, R @ Matrix.Translation((x, y, 0.0090)), w, h, 0.0110, m, 1 if n == 3 else 0, n)      # solo la boca libre muestra los pines
        # ménsulas de chapa y sus dos tuercas
        chapita(p, [(-0.014, 0.060), (0.014, 0.060), (0.014, 0.092), (-0.014, 0.092)], 0.0018, 'acero_estampado', Matrix.Translation((-0.018, 0, -0.0080)), 0.005, [circulo(0.0033, 14, (0, 0.082))])
        chapita(p, [(-0.012, -0.100), (0.012, -0.100), (0.012, -0.066), (-0.012, -0.066)], 0.0018, 'acero_estampado', Matrix.Translation((-0.032, 0, -0.0080)), 0.005, [circulo(0.0033, 14, (0, -0.089))])
        for x, y in ((-0.018, 0.082), (-0.032, -0.089)):
            p.tornillo((x, y, -0.0071), (0, 0, 1), 6, 0.016, 'tuerca_brida', nombre='Tuerca del bloque de empalmes')
    # ménsula de arriba hasta el lateral de la carrocería
    a = C_JB + V(0.0080, 0.018, 0.085)
    nervio(p, suavizar([a + V(0, -0.012, 0), a + V(0, 0.058, 0), V(0.768, 0.742, a.z - 0.004), V(0.7725, 0.766, a.z - 0.004)], 0.02), 0.022, 0.0018, 'acero_estampado', arriba=(-1, 0.3, 0), r=0.0006)


# ------------------------------------------------------------------ cerraduras (9F)
def _horquilla(r=0.0150):
    """Contorno de la horquilla (pestillo giratorio) con la boca hacia +X y el diente de traba."""
    a = [(r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for t in range(28, 215, 14)]
    b = [(r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for t in range(228, 336, 14)]
    return a + [(-0.0100, -0.0110), (-0.0075, -0.0125)] + b + [(0.0100, -0.0045), (0.0010, -0.0040), (-0.0010, 0.0), (0.0010, 0.0040), (0.0100, 0.0045)]


def pestillo(p):
    """Conjunto del pestillo de una puerta. Local: Z = canto de la puerta (sale), X = hacia la cabina, Y = arriba."""
    # placa de acero con la boca abierta hacia la cabina
    c = [(-0.026, -0.044), (0.027, -0.044), (0.027, -0.0085), (-0.004, -0.0085), (-0.009, 0.0), (-0.004, 0.0085), (0.027, 0.0085), (0.027, 0.044), (-0.026, 0.044)]
    chapita(p, c, 0.0022, 'zincado', Matrix.Translation((0, 0, -0.0011)), 0.0055)
    # horquilla y trinquete recubiertos, con sus ejes remachados y resortes
    p.prisma(_horquilla(), 0.0050, 'zincado_amarillo', Matrix.Translation((-0.0010, 0, -0.0052)), bisel=0.0007, seg=1)
    p.prisma(redondear([(-0.004, 0.034), (0.006, 0.036), (0.009, 0.022), (0.002, 0.0125), (-0.006, 0.0135), (-0.005, 0.024)], 0.002, 3), 0.0050, 'acero', Matrix.Translation((-0.004, 0, -0.0052)), bisel=0.0007, seg=1)
    for x, y in ((-0.0125, 0.0), (0.0, 0.0290)):
        p.torno([(0, 0.0018), (0.0030, 0.0016), (0.0042, 0.0004), (0.0044, -0.0004)][::-1], 'acero', (x, y, 0), segs=16)
        p.resorte((x, y, -0.0150), (x, y, -0.0085), 0.0052, 0.0007, 4, 'acero_pulido', n=34, segs=3)
    # carcasa plástica con nervios
    h = [(-0.024, -0.040), (0.025, -0.040), (0.030, -0.020), (0.030, 0.030), (0.020, 0.048), (-0.024, 0.048)]
    p.prisma(redondear(h, 0.005, 3), 0.0240, 'plastico_negro', Matrix.Translation((0, 0, -0.0210)), bisel=0.0018, seg=2)
    p.prisma(redondear([(x * 1.05, y * 1.04) for x, y in h], 0.005, 3), 0.0030, 'plastico_negro', Matrix.Translation((0, 0, -0.0140)), bisel=0.0006, seg=1)
    # parte del actuador, que se extiende hacia adelante
    p.prisma(redondear([(-0.068, -0.026), (-0.030, -0.034), (-0.030, 0.044), (-0.052, 0.044), (-0.068, 0.030)], 0.006, 3), 0.0210, 'plastico_negro',
             marco_ejes((0.0095, 0, 0), (0, 0, 1), (0, 1, 0), (-1, 0, 0)), bisel=0.0020, seg=2)
    with p.en(marco_ejes((0.0190, 0, 0), (0, 0, -1), (0, 1, 0), (1, 0, 0))):              # cara que mira a la cabina: X = adelante
        p.torno([(0.0135, 0), (0.0145, 0.0012), (0.0125, 0.0026), (0, 0.0030)], 'plastico_negro', (0.052, 0.020, 0.0008), segs=24)
        p.barrido(circulo(0.0085, 12), [(0.040, -0.020, -0.002), (0.040, 0.004, -0.002)], 'plastico_negro')
        for i in range(4):
            p.caja((0.050, -0.018 + 0.006 * i, 0.0014), (0.0180, 0.0012, 0.0016), 'plastico_negro', 0)
        for x, y in ((0.034, 0.038), (0.062, 0.030), (0.062, -0.020), (0.034, -0.030)):
            p.tornillo((x, y, 0.0010), (0, 0, 1), 3, 0.010, 'phillips', nombre='Tornillo de la tapa del actuador')
        # palancas de la manija interior y del seguro, con los terminales de los dos cables
        for y, m in ((-0.006, 'zincado'), (-0.020, 'plastico_blanco')):
            chapita(p, [(0.026, y - 0.004), (0.046, y - 0.003), (0.046, y + 0.003), (0.026, y + 0.004)], 0.0018, m, Matrix.Translation((0, 0, 0.0048)), 0.0025)
            p.cil((0.043, y, 0.0040), (0.043, y, 0.0078), 0.0022, 'zincado', segs=10)
    zocalo(p, marco_ejes((-0.004, -0.030, -0.0560), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.0240, 0.0110, 0.0110, 'plastico_blanco', 0, 5)
    for x, y in ((-0.017, 0.034), (0.019, 0.034), (0.010, -0.034)):
        p.tornillo((x, y, 0.0002), (0, 0, 1), 6, 0.014, 'phillips', par=5, nombre='Tornillo del pestillo de la puerta')


def _marco_canto(x, y, z, n):
    """Marco del pestillo en el canto de la puerta izquierda: Z = n (hacia atrás), X hacia la cabina, Y arriba."""
    z_ = V(n).normalized()
    y_ = (V(0, 0, 1) - z_ * z_.z).normalized()
    return marco_ejes((x, y, z), y_.cross(z_), y_, z_)


M_CERR = {'del': _marco_canto(-0.2094, 0.7850, 0.800, (-1, 0, 0)), 'tra': _marco_canto(-1.1555, 0.7740, 0.860, (-0.945, -0.27, -0.18))}
P_MANIJA = {'del': V(0.545, 0.742, 0.872), 'tra': V(-0.470, 0.742, 0.872)}      # manijas interiores (g_interior.panel_puerta)


def cerraduras(p):
    """Pestillos de las cuatro puertas, del portón y del capó, con sus actuadores, cables y varillas."""
    for k in ('del', 'tra'):
        b = Pieza()
        M = M_CERR[k]
        with b.en(M):
            pestillo(b)
        # cables forrados hasta la manija interior
        q = P_MANIJA[k]
        for dy, dz in ((-0.006, 0.006), (-0.020, -0.006)):
            a = M @ V(0.0252, dy, -0.050)
            f = q + V(-0.070, 0.004, dz)

            def y(x, z):
                return float(S.lado_y(x, z)) - 0.058
            m1, m2 = a + V(0.09, 0, 0), a + (f - a) * 0.55
            m1 = V(m1.x, y(m1.x, m1.z - 0.004), m1.z - 0.004)
            m2 = V(m2.x, y(m2.x, 0.835 + dz * 1.4), 0.835 + dz * 1.4)
            b.tubo([a, a + V(0.028, 0, 0), m1, m2, f], 0.0027, 'goma', segs=5, paso=0.036)
            for r in (a - V(0.001, 0, 0), f + V(0.001, 0, 0)):
                b.cil(r - V(0.011, 0, 0), r + V(0.011, 0, 0), 0.0042, 'plastico_blanco', bisel=0, segs=8)
            b.cil(f + V(0.012, 0, 0), f + V(0.034, 0, 0), 0.0009, 'acero', segs=6)
        # varilla que sube a la manija exterior, con su traba plástica
        xm, zm = (-0.087, 0.948) if k == 'del' else (-0.972, 0.982)
        h = V(xm - 0.045, float(S.lado_y(xm - 0.045, zm)) - 0.032, zm - 0.012)
        a = M @ V(-0.012, 0.050, -0.030)
        varilla(b, [M @ V(-0.012, 0.030, -0.030), a, a + (h - a) * 0.5 + V(0, 0.002, 0), h - V(0.004, 0, 0.006), h], 0.0017)
        b.caja(a, (0.009, 0.007, 0.007), 'plastico_verde', 0.0012, seg=1)
        # bastidor de la manija exterior, por dentro de la chapa
        g = [V(x, float(S.lado_y(x, zm)) - 0.0245, zm) for x in np.linspace(xm - 0.070, xm + 0.075, 9)]
        nervio(b, g, 0.006, 0.020, 'plastico_negro', arriba=(0, 0, 1), r=0.002)
        for i in range(1, 8):
            b.caja(g[i] - V(0, 0.005, 0), (0.0022, 0.008, 0.017), 'plastico_negro', 0)
        chapita(b, [(-0.010, -0.018), (0.010, -0.018), (0.012, 0.010), (-0.012, 0.010)], 0.0030, 'zincado', marco_ejes(h + V(0.004, -0.004, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.003)
        b.resorte(h + V(0.020, -0.006, 0.002), h + V(0.042, -0.006, 0.002), 0.0040, 0.0007, 5, 'acero_pulido', n=40, segs=3)
        if k == 'del':                                        # cilindro de la llave con su paleta
            q = V(-0.012, float(S.lado_y(-0.012, zm)) - 0.010, zm)
            b.cil(q, q - V(0, 0.040, 0), 0.0088, 'zincado', segs=18)
            b.cil(q - V(0, 0.040, 0), q - V(0, 0.046, 0), 0.0055, 'zincado_amarillo', segs=14)
        with p.parte(k + '_izq'):
            p.sumar(b)
        with p.parte(k + '_der'):
            p.sumar(b, Matrix.Diagonal((1, -1, 1, 1)))
    with p.parte('porton'):
        pestillo_porton(p)
    pestillo_capo(p)


P_GANCHO = V(-1.7280, 0.0, 0.6650)                          # perno del pestillo del portón (estructura.cola)


def pestillo_porton(p):
    """Pestillo del portón: base con tres pernos, horquilla y trinquete abiertos hacia abajo, y actuador encima."""
    with p.en(marco_ejes(P_GANCHO, (1, 0, 0), (0, 0, 1), (0, -1, 0))):       # X adelante, Y arriba, Z hacia la derecha
        # dos placas laterales con la ranura del perno
        c = [(-0.024, 0.044), (-0.024, -0.008), (-0.0075, -0.008), (-0.0062, 0.0040), (0, 0.0072), (0.0062, 0.0040), (0.0075, -0.008), (0.022, -0.008), (0.022, 0.044)]
        for z in (-0.0095, 0.0095):
            chapita(p, c, 0.0020, 'zincado', Matrix.Translation((0, 0, z)), 0.0020)
        p.prisma(_horquilla(0.0170), 0.0050, 'zincado_amarillo', Matrix.Translation((0, 0, 0.0025)) @ Matrix.Rotation(-PI / 2, 4, 'Z'), bisel=0.0007, seg=1)
        p.prisma(redondear([(0.004, 0.036), (0.016, 0.034), (0.017, 0.018), (0.009, 0.0165), (0.006, 0.024)], 0.002, 3), 0.0050, 'acero', Matrix.Translation((0, 0, 0.0025)), bisel=0.0007, seg=1)
        for x, y in ((0.0, 0.0130), (0.0135, 0.0320)):
            p.cil((x, y, -0.0118), (x, y, 0.0118), 0.0036, 'acero', bisel=0.0008, segs=16)
        p.resorte((0.0, 0.0130, -0.0080), (0.0, 0.0130, -0.0010), 0.0062, 0.0008, 4, 'acero_pulido', n=36, segs=4)
        # brida horizontal con las tres orejas
        chapita(p, [(-0.017, -0.040), (0.034, -0.040), (0.034, 0.040), (-0.017, 0.040)], 0.0022, 'zincado', marco_ejes((0, 0.0455, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.008)
        for x, z in ((-0.012, 0.031), (0.010, 0.031), (-0.001, -0.031)):
            p.tornillo((x, 0.0440, z), (0, -1, 0), 6, 0.018, 'brida', par=10, nombre='Perno del pestillo del portón')
        # actuador, corrido hacia la cabina para librar el panel interior: caja de engranajes, motor y dos bocas de conector
        p.prisma(redondear([(-0.010, 0.047), (0.044, 0.047), (0.044, 0.096), (0.030, 0.106), (-0.010, 0.106)], 0.006, 3), 0.0240, 'plastico_negro', bisel=0.0020, seg=2)
        p.prisma(redondear([(-0.012, 0.052), (0.046, 0.052), (0.046, 0.096), (0.030, 0.108), (-0.012, 0.108)], 0.006, 3), 0.0026, 'plastico_negro', bisel=0.0005, seg=1)
        p.torno([(0.0150, 0), (0.0160, 0.0012), (0.0140, 0.0026), (0, 0.0030)], 'plastico_negro', (0.014, 0.072, 0.0120), segs=28)
        p.cil((0.018, 0.106, 0), (0.018, 0.140, 0), 0.0120, 'zincado', bisel=0.0015, segs=24)
        p.caja((0.018, 0.144, 0), (0.022, 0.014, 0.022), 'plastico_blanco', 0.0020, seg=1)
        for z, m in ((-0.009, 'plastico_blanco'), (0.009, 'plastico_verde')):
            zocalo(p, marco_ejes((0.018, 0.1500, z), (1, 0, 0), (0, 0, -1), (0, 1, 0)), 0.0190, 0.0130, 0.0110, m, 1, 2)
        # palanca de emergencia
        chapita(p, [(0.012, 0.020), (0.034, 0.024), (0.034, 0.032), (0.012, 0.032)], 0.0020, 'zincado_amarillo', Matrix.Translation((0, 0, 0.0128)), 0.003)
        for x, y in ((-0.004, 0.058), (0.038, 0.058), (-0.004, 0.100)):
            p.tornillo((x, y, 0.0122), (0, 0, 1), 4, 0.016, 'phillips', nombre='Tornillo del actuador del portón')


def pestillo_capo(p):
    """Pestillo del capó, delante de la placa del frente: gancho giratorio, trinquete, traba de seguridad, resortes y cable."""
    with p.en(marco_ejes((1.7970, 0, 0.700), (0, 1, 0), (0, 0, 1), (1, 0, 0))):   # X = izquierda, Y = arriba, Z = adelante
        p.prisma(redondear([(-0.030, -0.020), (-0.012, -0.024), (-0.008, 0.012), (0.012, 0.014), (0.013, 0.021), (-0.010, 0.022), (-0.0095, 0.031), (0.013, 0.036), (0.010, 0.041), (-0.016, 0.038), (-0.024, 0.010)], 0.002, 3),
                 0.0036, 'zincado_amarillo', bisel=0.0007, seg=1)
        p.prisma(redondear([(0.012, -0.030), (0.030, -0.026), (0.026, -0.004), (0.004, -0.012), (-0.010, -0.018), (-0.008, -0.025)], 0.003, 3), 0.0032, 'zincado', bisel=0.0007, seg=1)
        for x, y in ((-0.020, -0.012), (0.020, -0.020)):
            p.torno([(0, 0.0052), (0.0040, 0.0048), (0.0062, 0.0030), (0.0062, -0.0100)][::-1], 'acero', (x, y, 0), segs=18)
        p.resorte((0.016, 0.004, 0.0032), (-0.012, -0.014, 0.0032), 0.0032, 0.0007, 9, 'acero_pulido', n=60, segs=3)
        # traba de seguridad con su palanca para la mano
        p.prisma(redondear([(-0.004, 0.044), (0.016, 0.044), (0.016, 0.050), (0.004, 0.052), (0.004, 0.060), (-0.004, 0.060)], 0.002, 3), 0.0026, 'zincado', Matrix.Translation((0.004, 0, -0.0060)), bisel=0.0005, seg=1)
        chapita(p, [(-0.004, -0.004), (0.008, -0.004), (0.008, 0.050), (0.000, 0.050)], 0.0022, 'zincado', Matrix.Translation((0.004, 0, -0.0060)), 0.002)
        p.cil((0.016, 0.004, -0.0075), (0.016, 0.004, 0.0060), 0.0022, 'acero', bisel=0, segs=8)
        # tope de la funda del cable
        chapita(p, [(-0.052, -0.034), (-0.030, -0.034), (-0.030, -0.018), (-0.052, -0.018)], 0.0018, 'zincado', Matrix.Translation((0, 0, -0.0020)), 0.003)
        p.cil((-0.046, -0.026, 0.0030), (-0.062, -0.022, 0.0010), 0.0042, 'plastico_negro', segs=12)
        varilla(p, [(-0.008, -0.022, 0.0026), (-0.028, -0.025, 0.0030), (-0.046, -0.026, 0.0030)], 0.0009, 'acero', 6)
    # funda del cable: por el travesaño del frente hacia la izquierda y por el borde del guardabarros
    pts = [(1.7980, -0.062, 0.678), (1.7960, -0.090, 0.690), (1.760, -0.110, 0.742), (1.740, -0.060, 0.7465), (1.744, 0.120, 0.7450), (1.744, 0.330, 0.7440), (1.690, 0.440, 0.7600), (1.625, 0.530, 0.7950),
           (1.560, 0.592, 0.8100), (1.450, 0.628, 0.8200), (1.300, 0.640, 0.8300), (1.100, 0.646, 0.8420), (0.960, 0.630, 0.8300), (0.905, 0.600, 0.8000)]
    p.tubo(pts, 0.0027, 'goma', segs=6, paso=0.03)


# ------------------------------------------------------------------ desempañador de la luneta (9E)
Z_RES = np.linspace(1.125, 1.375, 11)                       # las mismas líneas de g_carroceria.porton


def _y_res(z):
    return float(np.interp(z, [1.10, 1.20, 1.29, 1.36, 1.40], [0.525, 0.522, 0.486, 0.448, 0.40]))


def _cinta_vidrio(p, linea, ancho, mat, off=-0.0052, esp=0.0003, vertical=False):
    """Pista impresa sobre la cara interior de la luneta: línea (y, z) de la proyección trasera."""
    a = np.asarray(linea, float)
    d = np.array([ancho / 2, 0]) if vertical else np.array([0, ancho / 2])
    f = [ATRAS.sube(a + s * d, o) for s, o in ((-1, off + esp), (1, off + esp), (1, off), (-1, off))]
    p.loft([[f[k][i] for k in range(4)] for i in range(len(a))], mat)


def desempanador(p):
    """Resistencias impresas color cobre, colectores laterales y dos bornes con sus terminales de cable."""
    for z in Z_RES:
        y = _y_res(z)
        _cinta_vidrio(p, densificar(np.array([(-y, z), (y, z)]), 0.045, False), 0.0019, 'cobre')
    zz = np.linspace(1.113, 1.387, 24)
    for s in (1, -1):
        _cinta_vidrio(p, [(s * (_y_res(z) - 0.004), z) for z in zz], 0.0115, 'cobre', -0.0056, vertical=True)
        # borne soldado, terminal de lengüeta con funda y cable corto
        q = punto(ATRAS, s * (_y_res(1.150) - 0.004), 1.150)
        with p.en(marco_sup(q, (0, 0, 1), -0.0056) @ Matrix.Rotation(PI, 4, 'Y')):           # Z hacia la cabina
            p.prisma(rect(0.0150, 0.0200, 0.0030, 3), 0.0010, 'zincado', Matrix.Translation((0, 0, 0.0004)), bisel=0.0003, seg=1)
            p.torno([(0.0050, 0.0008), (0.0040, 0.0020), (0, 0.0026)], 'zincado', segs=14)
            p.caja((0, 0.0, 0.0050), (0.0065, 0.0009, 0.0080), 'zincado', 0.0002, seg=1)
            p.caja((0, 0.0, 0.0120), (0.0110, 0.0068, 0.0120), 'plastico_liso', 0.0014, seg=1)
            p.barrido(circulo(0.0016, 8), suavizar([(0, 0, 0.016), (0, 0, 0.022), (0, -0.012, 0.028), (0, -0.030, 0.026)], 0.005), 'cable_negro' if s > 0 else 'cable_rojo')


# ------------------------------------------------------------------ depósito y bombas del lavaparabrisas (9D)
P_BOMBA_LAV = (V(1.5760, -0.5380, 0.3300), V(1.6260, -0.5380, 0.3300))     # bombas: luneta y parabrisas


def lavador(p):
    """Depósito de polietileno detrás del paragolpes, lado derecho: dos bombas, boca de carga y mangueras."""
    con = [(1.552, -0.548), (1.684, -0.548), (1.684, -0.655), (1.640, -0.712), (1.552, -0.735)]
    baj = [(1.556, -0.556), (1.672, -0.556), (1.672, -0.640), (1.636, -0.684), (1.556, -0.700)]

    def sec(c, z, r=0.014):
        return [(x, y, z) for x, y in redondear(c, r, 4)]

    def mez(t):
        return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(baj, con)]

    def enc(c, k):
        cx, cy = sum(q[0] for q in c) / len(c), sum(q[1] for q in c) / len(c)
        return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in c]
    s = [sec(enc(baj, 0.90), 0.284), sec(enc(baj, 0.97), 0.287), sec(baj, 0.294), sec(mez(0.35), 0.380), sec(mez(0.60), 0.440), sec(mez(0.62), 0.446), sec(enc(mez(0.62), 0.975), 0.450),
         sec(enc(mez(0.62), 0.975), 0.458), sec(mez(0.62), 0.462), sec(mez(0.9), 0.508)]
    lab = enc(con, 1.035)
    s += [sec(lab, 0.5095), sec(lab, 0.5155), sec(con, 0.517), sec(con, 0.548), sec(enc(con, 0.97), 0.556), sec(enc(con, 0.88), 0.560)]
    p.loft(s, 'plastico_natural')
    for x in (1.590, 1.640):
        p.caja((x, -0.5565, 0.420), (0.010, 0.006, 0.100), 'plastico_natural', 0.0025, seg=1)
    p.prisma(redondear([(1.625, -0.565), (1.672, -0.565), (1.672, -0.640), (1.625, -0.665)], 0.010, 3), 0.014, 'plastico_natural', Matrix.Translation((0, 0, 0.563)), bisel=0.004, seg=2)
    for z in np.linspace(0.33, 0.49, 6):                      # escala de nivel
        t = (z - 0.294) / 0.216
        p.caja((1.664, mez(t)[0][1] - 0.0002, z), (0.014, 0.0012, 0.0010), 'plastico_liso', 0)
    # orejas con sus pernos: dos arriba y una abajo
    for x, z, dz in ((1.566, 0.578, -0.030), (1.672, 0.578, -0.030), (1.660, 0.300, 0.010)):
        chapita(p, [(-0.014, -0.016), (0.014, -0.016), (0.014, 0.014), (-0.014, 0.014)], 0.0050, 'plastico_natural', marco_ejes((x, -0.5480, z), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0.008)
        p.caja((x, -0.5520, z + dz * 0.7), (0.012, 0.012, 0.026), 'plastico_natural', 0.003, seg=1)
        p.torno([(0.0035, 0.0025), (0.0075, 0.0025), (0.0075, 0.0038), (0.0035, 0.0038)], 'zincado', (x, -0.5480, z), (0, 1, 0), segs=18, cerrado=True)
        p.tornillo((x, -0.5442, z), (0, 1, 0), 6, 0.020, 'brida', par=4, nombre='Perno del depósito del lavaparabrisas')
    # bombas con arandela de goma, pico y boca de conector
    for q, m in zip(P_BOMBA_LAV, ('plastico_verde', 'plastico_azul')):
        p.torno([(0, -0.030), (0.0085, -0.030), (0.0105, -0.028), (0.0118, -0.022), (0.0118, 0.028), (0.0108, 0.031), (0.0085, 0.032), (0, 0.032)], 'plastico_negro', q, segs=26)
        for z in (-0.018, 0.022):
            p.torno([(0.0116, z - 0.0012), (0.0126, z - 0.0008), (0.0126, z + 0.0008), (0.0116, z + 0.0012)], 'plastico_negro', q, segs=26, cerrado=True)
        p.cil(q + V(0, -0.010, -0.020), q + V(0, -0.024, -0.020), 0.0060, 'plastico_negro', segs=16)
        p.torno([(0.0060, 0), (0.0100, 0), (0.0100, 0.003), (0.0078, 0.0045), (0.0100, 0.006), (0.0100, 0.009), (0.0060, 0.009)], 'goma', q + V(0, -0.012, -0.020), (0, -1, 0), segs=20, cerrado=True)
        zocalo(p, marco_ejes(q + V(0, 0.0110, 0.004), (-1, 0, 0), (0, 0, 1), (0, 1, 0)), 0.0130, 0.0100, 0.0120, m, 0, 2, 0.0012)
        p.cil(q + V(0.0100, 0.002, -0.022), q + V(0.0240, 0.002, -0.022), 0.0026, 'plastico_negro', segs=12)
    # boca de carga: tubo que cruza el lateral con su ojal y sube al lado del faro
    eje = [V(1.578, -0.598, 0.556), V(1.572, -0.598, 0.592), V(1.545, -0.594, 0.645), V(1.532, -0.584, 0.710), V(1.540, -0.566, 0.792)]
    c = suavizar(eje, 0.009)
    p.barrido(circulo(1, 16), c, 'plastico_natural', escala=lambda t: 0.0165 + 0.0012 * (int(t * 40) % 2) * (0.25 < t < 0.62))
    d = (V(*c[-1]) - V(*c[-3])).normalized()
    b = V(*c[-1])
    p.torno([(0.0166, -0.004), (0.0200, -0.003), (0.0200, 0.000), (0.0178, 0.001), (0.0178, 0.008), (0.0150, 0.008)], 'plastico_natural', b, d, segs=28)
    p.torno([(0.0170, 0.0040), (0.0262, 0.0040), (0.0278, 0.006), (0.0278, 0.0105), (0.0250, 0.0130), (0.0, 0.0140)], 'plastico_azul', b, d, segs=32)
    with p.en(marco(b + d * 0.0138, d, 90)):                 # símbolo del lavaparabrisas en relieve
        a = [(0.013 * math.cos(math.radians(t)), 0.013 * math.sin(math.radians(t)) - 0.007) for t in range(35, 146, 10)]
        p.barrido(circulo(0.0006, 4), [(x, y, 0) for x, y in a] + [(-0.007, -0.006, 0), (0.007, -0.006, 0), (*a[0], 0)], 'impreso_blanco')
        for x in (-0.003, 0, 0.003):
            p.barrido(circulo(0.0005, 4), [(x * 0.3, -0.007, 0), (x, 0.001, 0), (x * 1.6, 0.0035, 0)], 'impreso_blanco')
    p.caja(b + V(-0.031, 0, 0.004), (0.014, 0.012, 0.005), 'plastico_azul', 0.0018, seg=1)
    # brazo del cuello con su traba al refuerzo superior
    chapita(p, [(-0.012, 0), (0.012, 0), (0.010, 0.045), (-0.010, 0.045)], 0.0030, 'plastico_natural', marco_ejes(b + V(0.004, -0.015, -0.012), (1, 0, 0), (0, -0.94, 0.34), (0, -0.34, -0.94)), 0.004)
    p.tornillo(b + V(0.004, -0.047, 0.0015), (0, 0.34, 0.94), 6, 0.016, 'phillips', 'plastico_negro', nombre='Traba del cuello del depósito')
    # ojal donde cruza el lateral
    i = int(np.argmin(np.abs(c[:, 2] - 0.668)))
    p.torno([(0.0170, -0.004), (0.0250, -0.004), (0.0260, -0.001), (0.0215, 0.0), (0.0260, 0.001), (0.0250, 0.004), (0.0170, 0.004)], 'goma', V(*c[i]), V(*c[i + 1]) - V(*c[i - 1]), segs=28, cerrado=True)
    # mangueras por el guardabarros derecho hasta el torpedo: una va a los picos del capó y la otra sigue a la luneta
    a, b2 = P_BOMBA_LAV[1] + V(0.0170, 0.002, -0.022), P_BOMBA_LAV[0] + V(0.0170, 0.002, -0.022)

    def sube(o):
        return [V(1.6560, -0.5350 + o, 0.340), V(1.6450, -0.5340 + o, 0.480), V(1.600, -0.5560, 0.6050 + o), V(1.505, -0.6060, 0.710 + o), V(1.480, -0.6230, 0.7600 + o), V(1.380, -0.6330, 0.7850 + o),
                V(1.250, -0.6440, 0.8200 + o), V(1.080, -0.6430, 0.8200 + o), V(0.990, -0.6100, 0.8600 + o)]
    p.tubo([a, a + V(0.007, 0, 0)] + sube(0.0) + [V(0.985, -0.560, 0.890), V(1.018, -0.470, 0.898), V(1.040, -0.300, 0.900)], 0.0029, 'goma', segs=6, paso=0.03)
    p.tubo([b2, b2 + V(0.012, 0.004, -0.010), V(1.630, -0.5300, 0.292)] + sube(0.0075) + [V(0.950, -0.606, 0.850), V(0.912, -0.604, 0.838)], 0.0029, 'goma', segs=6, paso=0.03)
    p.torno([(0.0028, -0.005), (0.0095, -0.005), (0.0105, -0.001), (0.0070, 0.0), (0.0105, 0.001), (0.0095, 0.005), (0.0028, 0.005)], 'goma', (0.912, -0.604, 0.838), (1, 0, 0.3), segs=18, cerrado=True)
    # del torpedo a la bisagra del capó, derivación en Y y ramales a los dos picos
    p.tubo([V(1.040, -0.300, 0.900), V(1.052, -0.180, 0.905), V(1.070, -0.090, 0.930), V(1.082, -0.060, 0.985), V(1.075, -0.050, 1.0120)], 0.0029, 'goma', segs=7, paso=0.018)
    q = V(1.075, -0.045, 1.0150)
    p.cil(q - V(0, 0.012, 0), q + V(0, 0.012, 0), 0.0034, 'plastico_blanco', segs=10)
    p.cil(q, q - V(0, 0.004, 0.012), 0.0032, 'plastico_blanco', segs=10)
    for s in (1, -1):
        f = V(*punto(ARRIBA, 1.045, s * 0.235)) + V(0.004, 0, -0.026)
        p.tubo([q + V(0, s * 0.010, 0), V(1.070, (q.y + s * 0.235) / 2, 1.0140), f + V(0.006, -s * 0.030, -0.004), f + V(0, 0, 0.002)], 0.0025, 'goma', segs=7, paso=0.018)
        p.cil(f, f + V(-0.001, 0, 0.010), 0.0038, 'plastico_liso', segs=10)


# ------------------------------------------------------------------ levantavidrios (9E)
def _marco_puerta(x, y, z, k):
    """Plano del mecanismo dentro de la puerta: X = adelante, Y = arriba (acostado k hacia la cabina), Z = hacia la cabina."""
    u = V(0, -k, 1).normalized()
    return marco_ejes((x, y, z), (1, 0, 0), u, V(1, 0, 0).cross(u))


L_DEL, A_DEL = 0.360, math.radians(26)                      # brazo principal delantero y ángulo con el vidrio arriba
M_DEL = _marco_puerta(0.420, 0.7800, 0.855, 0.30)            # origen = pivote del brazo principal
L_TRA, A_TRA = 0.290, math.radians(26)
M_TRA = _marco_puerta(-0.700, 0.7820, 0.885, 0.30) @ Matrix.Diagonal((-1, 1, 1, 1))     # espejado: el pivote queda atrás


def _brazo_chapa(p, a, b, w0, w1, z, mat='zincado', e=0.0026):
    """Brazo estampado con nervadura central entre dos puntos del plano."""
    a, b = V(*a, 0), V(*b, 0)
    d = (b - a).normalized()
    M = marco_ejes((a.x, a.y, z), d, V(-d.y, d.x, 0), (0, 0, 1))
    L = (b - a).length
    p.prisma(redondear([(-w0 * 0.55, -w0 / 2), (L * 0.3, -w0 / 2), (L + w1 * 0.55, -w1 / 2), (L + w1 * 0.55, w1 / 2), (L * 0.3, w0 / 2), (-w0 * 0.55, w0 / 2)], [w0 * 0.45, 0.05, w1 * 0.45, w1 * 0.45, 0.05, w0 * 0.45], 5),
             e, mat, M, bisel=0.0007, seg=1)
    p.prisma(redondear([(w0 * 0.6, -w0 * 0.20), (L - w1 * 1.1, -w1 * 0.20), (L - w1 * 1.1, w1 * 0.20), (w0 * 0.6, w0 * 0.20)], w1 * 0.18, 3), 0.0022, mat, M @ Matrix.Translation((0, 0, e / 2 + 0.0006)), bisel=0.0008, seg=1)


def _canal(p, x0, x1, y, z, mat='zincado', h=0.020, prof=0.0100):
    """Guía en C con los labios hacia el rodillo (abierta hacia -Z)."""
    e = 0.0013
    c = [(-h / 2, 0), (h / 2, 0), (h / 2, -prof), (h / 2 - 0.005, -prof), (h / 2 - 0.005, -prof + e), (h / 2 - e, -prof + e), (h / 2 - e, -e), (-h / 2 + e, -e), (-h / 2 + e, -prof + e), (-h / 2 + 0.005, -prof + e),
         (-h / 2 + 0.005, -prof), (-h / 2, -prof)]
    p.prisma(c[::-1], x1 - x0, mat, marco_ejes(((x0 + x1) / 2, y, z), (0, 1, 0), (0, 0, 1), (1, 0, 0)), bisel=0)


def _rodillo(p, x, y, z0, z1):
    p.cil((x, y, z0), (x, y, z1), 0.0036, 'acero', segs=12)
    p.torno([(0.0036, 0), (0.0066, 0), (0.0072, 0.0008), (0.0072, 0.0050), (0.0066, 0.0058), (0.0036, 0.0058)], 'plastico_blanco', (x, y, min(z0, z1)), segs=18, cerrado=True)


def _motor_lv(p, ang=0.0):
    """Motorreductor. Local: eje de salida en el origen hacia -Z, motor hacia +X."""
    with p.en(Matrix.Rotation(ang, 4, 'Z')):
        p.torno([(0, 0.0195), (0.0160, 0.0195), (0.0185, 0.0180), (0.0205, 0.0160), (0.0290, 0.0150), (0.0305, 0.0135), (0.0305, 0.0010), (0.0290, 0.0), (0, 0.0)][::-1], 'plastico_negro', segs=36)
        for k in range(8):
            a = PI / 4 * k
            p.caja((0.0235 * math.cos(a), 0.0235 * math.sin(a), 0.0160), (0.0110, 0.0016, 0.0030), 'plastico_negro', 0.0005, Matrix.Rotation(a, 3, 'Z'), seg=1)
        p.torno([(0.0085, 0.0195), (0.0085, 0.0210), (0, 0.0215)], 'zincado', segs=18)
        # tubo del sinfín y motor achatado
        p.barrido(rect(0.024, 0.0165, 0.006, 3), [(-0.026, 0.0265, 0.0090), (0.022, 0.0265, 0.0090)], 'plastico_negro', arriba=(0, 0, 1))
        p.barrido(rect(0.0375, 0.0265, 0.0110, 5), [(0.022, 0.0265, 0.0105), (0.0235, 0.0265, 0.0105), (0.080, 0.0265, 0.0105), (0.083, 0.0265, 0.0105)], 'zincado', arriba=(0, 0, 1), escala=lambda t: 1 if 0.1 < t < 0.95 else 0.93)
        p.cil((0.0825, 0.0265, 0.0105), (0.0885, 0.0265, 0.0105), 0.0075, 'zincado', bisel=0.002, segs=18)
        p.barrido(rect(0.0385, 0.0275, 0.0110, 4), [(0.0225, 0.0265, 0.0105), (0.0275, 0.0265, 0.0105)], 'plastico_negro', arriba=(0, 0, 1))
        zocalo(p, marco_ejes((-0.0050, 0.0420, 0.0090), (-1, 0, 0), (0, 0, 1), (0, 1, 0)), 0.0200, 0.0110, 0.0120, 'plastico_gris', 0, 2, 0.0012)
        for a in (100, 215, 330):
            x, y = 0.0350 * math.cos(math.radians(a)), 0.0350 * math.sin(math.radians(a))
            p.cil((x, y, 0.0), (x, y, 0.0100), 0.0062, 'plastico_negro', bisel=0.0012, segs=16)
            p.caja((x * 0.86, y * 0.86, 0.0045), (0.011, 0.011, 0.0080), 'plastico_negro', 0.002, seg=1)
            p.tornillo((x, y, 0.0100), (0, 0, 1), 5, 0.014, 'torx', nombre='Tornillo del motor del levantavidrios')


def _sector(R, a0, a1, r0, n):
    """Sector dentado alrededor del origen, de a0 a a1 grados."""
    pts = []
    for i in range(n * 4 + 1):
        a = math.radians(a0 + (a1 - a0) * i / (n * 4))
        r = R + (0.0016 if i % 4 in (1, 2) else -0.0016)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts + [(r0 * math.cos(math.radians(a)), r0 * math.sin(math.radians(a))) for a in np.linspace(a1 + 25, a0 + 335, 9)]


A_PINON = math.radians(-60)                                  # dirección del piñón vista desde el pivote
R_SECTOR = 0.078


def _elevador(p, M, L, A, delantera):
    """Mecanismo con el vidrio arriba: brazos a ángulo A. Partes: del/tra = fijo a la puerta; carro_del/carro_tra = lo que
    toma el vidrio; del_brazo, del_comp, del_pinon (y tra_brazo, tra_pinon) = eslabones que giran."""
    s, c = math.sin(A), math.cos(A)
    k = 'del' if delantera else 'tra'
    Q = (-L * c, L * s)                                      # rodillo del brazo principal; el pivote es el origen
    yc = L * s
    mx, my = (R_SECTOR + 0.0085) * math.cos(A_PINON), (R_SECTOR + 0.0085) * math.sin(A_PINON)
    with p.en(M):
        with p.parte(k):
            base = [(-0.030, -0.030), (-0.024, -0.085), (0.020, -0.118), (0.108, -0.112), (0.126, -0.080), (0.110, -0.026), (0.040, 0.030), (-0.022, 0.032)]
            chapita(p, base, 0.0020, 'zincado', Matrix.Translation((0, 0, 0.0)), 0.012, [circulo(0.013, 20, (0.040, -0.012)), circulo(0.009, 16, (0.004, -0.078))])
            p.barrido(rect(0.007, 0.0040, 0.0015, 2), suavizar([(-0.016, -0.076, 0.0014), (0.022, -0.106, 0.0014), (0.098, -0.102, 0.0014), (0.114, -0.078, 0.0014), (0.100, -0.030, 0.0014)], 0.012), 'zincado', arriba=(0, 0, 1))
            for x, y in ((-0.016, 0.020), (0.096, -0.034), (0.006, -0.102), (0.100, -0.100)):
                p.torno([(0, 0.0045), (0.0040, 0.0045), (0.0080, 0.0030), (0.0095, 0.0005)][::-1], 'zincado', (x, y, 0), segs=18)
                p.tornillo((x, y, 0.0048), (0, 0, 1), 6, 0.014, 'phillips', nombre='Tornillo del regulador de la ventanilla')
            p.torno([(0, 0.0060), (0.0055, 0.0052), (0.0080, 0.0030), (0.0080, -0.0100), (0, -0.0110)][::-1], 'acero', (0, 0, 0), segs=22)
            # resorte espiral de compensación sobre el pivote
            esp = [((0.0100 + 0.0011 * t) * math.cos(t), (0.0100 + 0.0011 * t) * math.sin(t), 0.0042) for t in np.linspace(0, 4.2 * PI, 40)]
            p.barrido(rect(0.0009, 0.0050), esp, 'acero_negro', arriba=(0, 0, 1))
            p.caja((esp[-1][0] + 0.003, esp[-1][1], 0.0035), (0.0065, 0.0030, 0.0070), 'zincado', 0.0006, seg=1)
            with p.en(Matrix.Translation((mx, my, 0.0012))):
                _motor_lv(p, math.radians(-20 if delantera else -90))
            if delantera:                                     # guía fija de compensación atornillada a la puerta
                _canal(p, -L - 0.020, -L * c + 0.075, 0, 0.0100)
                for x in (-L - 0.004, -L * c + 0.062):
                    p.torno([(0, 0.0030), (0.0040, 0.0030), (0.0075, 0.0)][::-1], 'zincado', (x, 0, 0.0100), segs=16)
                    p.tornillo((x, 0, 0.0132), (0, 0, 1), 6, 0.014, 'phillips', nombre='Tornillo de la guía del regulador')
        # brazo principal con el sector dentado del otro lado del pivote (gira con el brazo)
        with p.parte(k + '_brazo'):
            _brazo_chapa(p, (0, 0), Q, 0.030, 0.017, -0.0060)
            a = math.degrees(-A)
            p.prisma(_sector(R_SECTOR, a - 95, a - 25, 0.020, 20), 0.0030, 'zincado', Matrix.Translation((0, 0, -0.0060)), bisel=0)
            _rodillo(p, *Q, -0.0145, -0.0040)
        with p.parte(k + '_pinon'), p.en(Matrix.Translation((mx, my, -0.0060))):
            g = [((0.0085 + (0.0016 if i % 2 else -0.0016)) * math.cos(PI * i / 9), (0.0085 + (0.0016 if i % 2 else -0.0016)) * math.sin(PI * i / 9)) for i in range(18)]
            p.prisma(g, 0.0050, 'acero', bisel=0)
        if delantera:
            x0, xf, xs = -L - 0.018, 0.030, (-0.285, -0.055)
            with p.parte('del_comp'):
                _brazo_chapa(p, (0, yc), (-L * c, 0), 0.017, 0.017, -0.0028)
                _rodillo(p, 0, yc, -0.0145, -0.0020)
                _rodillo(p, -L * c, 0, -0.0010, 0.0085)
                p.torno([(0, 0.0022), (0.0055, 0.0018), (0.0075, 0.0), (0.0075, -0.0060)][::-1], 'acero', (-L * c / 2, yc / 2, -0.0010), segs=18)
        else:
            x0, xf, xs = -L * c - 0.055, -L * c + 0.120, (-L * c - 0.028, -L * c + 0.090)
        with p.parte('carro_' + k):
            with p.en(Matrix.Translation((0, yc, -0.0115)) @ Matrix.Rotation(PI, 4, 'X')):
                _canal(p, x0, xf, 0, 0.0055)
            dz = 0 if delantera else 0.014                    # atrás la chapa está más cerca
            for x in xs:                                      # pinza con taco de goma para el borde del vidrio
                chapita(p, [(-0.017, 0.0), (0.017, 0.0), (0.013, 0.030), (-0.013, 0.030)], 0.0022, 'zincado', Matrix.Translation((x, yc + 0.004, -0.0175 + dz)), 0.004)
                p.caja((x, yc + 0.0275, -0.0205 + dz), (0.034, 0.013, 0.0085), 'plastico_negro', 0.0018, seg=1)
                p.caja((x, yc + 0.0320, -0.0205 + dz), (0.036, 0.0060, 0.0050), 'goma', 0.0010, seg=1)
                p.tornillo((x, yc + 0.012, -0.0162 + dz), (0, 0, 1), 6, 0.014, 'phillips', nombre='Tornillo de montaje del cristal')
        # el cristal bajo ocupa la misma línea: eje de avance para el visor
        u = M.to_3x3() @ V(0, 1, 0)
        print(f"    regulador {k}: pivote {tuple(round(q, 4) for q in M.translation)}, eje de giro {tuple(round(q, 4) for q in M.to_3x3() @ V(0, 0, 1))}, avance {tuple(round(q, 4) for q in u)}, carrera {2 * yc:.3f}")


def levantavidrios_izq(p):
    """Reguladores de brazo: adelante con brazos cruzados (tijera) y guía fija; atrás de un solo brazo. Vidrio arriba."""
    _elevador(p, M_DEL, L_DEL, A_DEL, True)
    _elevador(p, M_TRA, L_TRA, A_TRA, False)


# ------------------------------------------------------------------ limpiaparabrisas (9D)
Y_PIV = (0.470, -0.030)                                      # pivotes del conductor y del acompañante
E_PIV = [V(*punto(ARRIBA, 1.050 - 0.37 * y * y, y)) for y in Y_PIV]
_n = V(*normal(np.array([punto(ARRIBA, 1.050 - 0.37 * 0.05, 0.22)]))[0])
N_LIM = V(_n.x, 0, _n.z).normalized()                        # eje común del varillaje
W_LIM = V(N_LIM.z, 0, -N_LIM.x)                              # hacia adelante y abajo, en el plano del varillaje
R_MAN, R_BRA = 0.0290, 0.0420                                # manivela y palancas (entre centros)
Y_MOT = 0.235


def _varillaje():
    """Posición de reposo (punto muerto): centros de los pernos y largos, en el plano (y, w)."""
    A = Vector((E_PIV[0].y, E_PIV[0].dot(W_LIM)))
    B = Vector((E_PIV[1].y, E_PIV[1].dot(W_LIM)))
    C = Vector((Y_MOT, A.y + R_BRA * 1.10))
    medio = A + Vector((0, R_BRA))
    L1 = (medio - C).length

    def pin(d):                                               # perno de la palanca a distancia d del eje de la manivela
        c_ = (A - C).length
        x = (c_ * c_ + R_BRA ** 2 - d * d) / (2 * c_)
        h = math.sqrt(max(0, R_BRA ** 2 - x * x))
        u = (C - A).normalized()
        n = Vector((-u.y, u.x))
        q, r = A + u * x + n * h, A + u * x - n * h
        return q if q.y > r.y else r
    p0, p1 = pin(L1 - R_MAN), pin(L1 + R_MAN)
    a0, a1 = (math.degrees(math.atan2((q - A).y, (q - A).x)) for q in (p0, p1))
    man = C - (p0 - C).normalized() * R_MAN                   # punto muerto: manivela opuesta a la biela
    return dict(A=A, B=B, C=C, L1=L1, pin=p0, pin2=B + (p0 - A), man=man, a0=a0, a1=a1, L2=(A - B).length)


def _3d(q, h):
    """Punto (y, w) del plano del varillaje a la altura h sobre el eje común (0 = piel en el pivote izquierdo)."""
    return V(0, q[0], 0) + W_LIM * q[1] + N_LIM * (E_PIV[0].dot(N_LIM) + h)


def motor_limpiaparabrisas(p):
    """Conjunto bajo la rejilla: tubo con los dos pivotes, motor con reductor, manivela, dos bielas y dos palancas."""
    g = _varillaje()
    n, w, y_ = N_LIM, W_LIM, V(0, 1, 0)
    hB = E_PIV[1].dot(n) - E_PIV[0].dot(n)                    # la piel del centro queda a otra altura
    H_PAL, H_B1, H_B2 = -0.0600, -0.0680, -0.0520

    def F(q, h):
        return marco_xy(_3d(q, h), y_, n)
    # pivotes: cuerpo de aluminio con oreja, eje estriado y retén
    for i, q in enumerate((g['A'], g['B'])):
        up = 0.0 if i == 0 else hB
        sg = 1 if i == 0 else -1
        with p.en(F(q, 0)):
            p.torno([(0.0075, -0.0500), (0.0115, -0.0500), (0.0125, -0.0480), (0.0125, up - 0.024), (0.0105, up - 0.020), (0.0105, up - 0.010), (0.0060, up - 0.009)], 'aluminio_fundido', segs=26)
            p.torno([(0.0048, -0.0640), (0.0048, up + 0.012), (0.0040, up + 0.022), (0, up + 0.022)], 'acero', segs=18)
            p.torno([(0.0050, up - 0.009), (0.0115, up - 0.009), (0.0125, up - 0.006), (0.0090, up - 0.002), (0.0050, up - 0.001)], 'goma', segs=22)
            with p.en(Matrix.Translation((0, 0, -0.006))):
                b = Pieza()                                       # oreja con taco de goma y buje
                b.prisma(redondear([(0.0, -0.013), (sg * 0.036, -0.012), (sg * 0.036, 0.012), (0.0, 0.013)], 0.008, 3), 0.0100, 'aluminio_fundido', Matrix.Translation((0, 0, -0.0300)), bisel=0.001)
                b.cil((sg * 0.036, 0, -0.0370), (sg * 0.036, 0, -0.0230), 0.0135, 'aluminio_fundido', bisel=0.001)
                b.cil((-sg * 0.004, 0, -0.0300), (-sg * 0.040, 0, -0.0300), 0.0105, 'aluminio_fundido', bisel=0.001)
                b.cil((0, 0, -0.048), (0, 0, -0.022), 0.0130, 'aluminio_fundido', bisel=0.001)
                c = Pieza().cil((sg * 0.036, 0, -0.05), (sg * 0.036, 0, -0.01), 0.0095, 'aluminio', bisel=0, segs=20)
                c.cil((0, 0, -0.06), (0, 0, 0), 0.0060, 'aluminio', bisel=0, segs=16)
                p.fundir(b, 'aluminio_fundido', 0.0014, 3, 760, c)
                p.torno([(0.0045, -0.0400), (0.0120, -0.0400), (0.0120, -0.0375), (0.0094, -0.0365), (0.0094, -0.0235), (0.0120, -0.0225), (0.0120, -0.0195), (0.0045, -0.0195)], 'goma', (sg * 0.036, 0, 0), segs=22, cerrado=True)
                p.torno([(0.0035, -0.0405), (0.0045, -0.0405), (0.0045, -0.0190), (0.0095, -0.0190), (0.0095, -0.0178), (0.0035, -0.0178)], 'zincado', (sg * 0.036, 0, 0), segs=20, cerrado=True)
                p.tornillo((sg * 0.036, 0, -0.0178), (0, 0, 1), 6, 0.030, 'brida', par=8, nombre='Perno del limpiaparabrisas')
        # soporte de chapa desde el torpedo hasta la oreja
        o = _3d(q, -0.0475) + y_ * (sg * 0.036)
        pie = V(o.x - 0.012, o.y, 0.9240)
        nervio(p, suavizar([o + w * 0.011, o - w * 0.003, o - w * 0.011 - n * 0.004, V(pie.x, pie.y, 0.945), pie + V(0.004, 0, 0.0015), pie + V(0.024, 0, 0.0005)], 0.006), 0.024, 0.0022, 'acero_estampado', arriba=lambda t, n=n: n if t < 0.35 else (V(1, 0, 0.2) if t < 0.65 else V(0.2, 0, 1)), r=0.0008)
    # tubo del bastidor
    a, b = _3d(g['A'], -0.0360) - y_ * 0.022, _3d(g['B'], -0.0360) + y_ * 0.022
    p.tubo([a, b], 0.0088, 'acero_negro', segs=16, paso=0.03)
    # motor: caja reductora de aluminio con tapa plástica y carcasa cilíndrica
    C = g['C']
    tub = a + (b - a) * ((a.y - Y_MOT) / (a.y - b.y))
    with p.en(F(C, 0)):
        sw = 1 if (F(C, 0).to_3x3() @ V(0, 1, 0)).dot(w) > 0 else -1
        zt = -0.0835
        p.cil((0, 0, zt), (0, 0, H_B1 - 0.0085), 0.0100, 'aluminio_fundido', bisel=0.001, segs=20)
        m = Pieza()
        m.cil((0, 0, zt - 0.026), (0, 0, zt), 0.0335, 'aluminio_fundido', bisel=0.002)
        m.caja((0.022, sw * 0.0100, zt - 0.0130), (0.050, 0.036, 0.0260), 'aluminio_fundido', 0.004)
        for t in (40, 150, 260):
            x, y = 0.0350 * math.cos(math.radians(t)), sw * 0.0350 * math.sin(math.radians(t))
            m.cil((x, y, zt - 0.010), (x, y, zt), 0.0080, 'aluminio_fundido', bisel=0.001)
            p.tornillo((x, y, zt + 0.0024), (0, 0, 1), 6, 0.016, 'brida', nombre='Tornillo del motor al soporte')
        for k in range(8):
            t = PI / 4 * k
            m.caja((0.0230 * math.cos(t), 0.0230 * math.sin(t), zt + 0.0010), (0.0240, 0.0030, 0.0050), 'aluminio_fundido', 0.0005, Matrix.Rotation(t, 3, 'Z'))
        p.fundir(m, 'aluminio_fundido', 0.0015, 3, 1650)
        p.prisma(circulo(0.0320, 32), 0.0060, 'plastico_negro', Matrix.Translation((0, 0, zt - 0.0285)), bisel=0.0015, seg=2)
        ym, zm = sw * 0.0110, zt - 0.0130
        p.torno([(0.0170, 0), (0.0250, 0), (0.0256, 0.0010), (0.0256, 0.0045), (0.0243, 0.0055), (0.0243, 0.0610), (0.0230, 0.0650), (0.0110, 0.0665), (0.0110, 0.0710), (0.0090, 0.0725), (0, 0.0725)], 'acero_negro', (0.0440, ym, zm), (1, 0, 0), segs=34)
        for s in (1, -1):
            p.tornillo((0.0495, ym + s * 0.0215, zm), (1, 0, 0), 5, 0.018, 'phillips', nombre='Tornillo de la carcasa del motor')
        # cable corto hasta la ficha (E01)
        p.tubo([(-0.020, sw * -0.0260, zt - 0.0280), (-0.036, sw * -0.0340, zt - 0.0250), (-0.052, sw * -0.0330, zt - 0.0080), (-0.0600, sw * -0.0290, zt + 0.0040)], 0.0036, 'cable_negro', segs=8, paso=0.008)
        # soporte estampado que abraza el tubo
        yt = (tub - _3d(C, 0)).dot(w) * sw
        pl = [(-0.034, sw * 0.044), (0.034, sw * 0.044), (0.044, sw * 0.010), (0.030, yt + sw * -0.004), (-0.030, yt + sw * -0.004), (-0.046, sw * 0.010)]
        chapita(p, pl, 0.0020, 'acero_negro', Matrix.Translation((0, 0, zt + 0.0014)), 0.008, [circulo(0.0140, 24)])
        for x in (-0.024, 0.024):
            p.caja((x, yt, (zt - 0.0440) / 2), (0.0120, 0.0022, -0.0440 - zt), 'acero_negro', 0)
            p.torno([(0.0088, -0.006), (0.0104, -0.006), (0.0104, 0.006), (0.0088, 0.006)], 'acero_negro', (x, yt, -0.0360), (1, 0, 0), segs=18, cerrado=True)
    c0, c1 = _3d(C, H_B1 - 0.0050), _3d(g['man'], H_B1 - 0.0050)
    with p.parte('manivela'):
        chapita(p, [(-0.0110, -0.0110), (R_MAN + 0.0090, -0.0085), (R_MAN + 0.0090, 0.0085), (-0.0110, 0.0110)], 0.0036, 'zincado', marco_xy(c0, c1 - c0, n), 0.0075)
        p.cil(c0 - n * 0.004, c0 + n * 0.0075, 0.0046, 'zincado', segs=14)
        p.esfera(_3d(g['man'], H_B1), 0.0060, 'acero_pulido', 12)
    p.tornillo(c0 + n * 0.0019, n, 8, 0.012, 'tuerca', nombre='Tuerca de la manivela')

    def biela(a, b, h, nom):
        A3, B3 = _3d(a, h), _3d(b, h)
        d = (B3 - A3).normalized()
        with p.parte(nom):
            p.barrido(redondear(rect(0.013, 0.0052), 0.0024, 3), [A3 + d * 0.012, A3 + d * 0.030, (A3 + B3) / 2, B3 - d * 0.030, B3 - d * 0.012], 'acero_negro', arriba=n)
            for q, s in ((A3, 1), (B3, -1)):
                p.torno([(0, -0.0052), (0.0085, -0.0052), (0.0098, -0.0040), (0.0098, 0.0030), (0.0085, 0.0046), (0.0055, 0.0052), (0, 0.0052)], 'plastico_blanco', q, n, segs=20)
                p.caja(q + d * (s * 0.010), (0.014, 0.012, 0.0070), 'plastico_blanco', 0.0014, marco_xy((0, 0, 0), d, n).to_3x3(), seg=1)
    biela(g['man'], g['pin'], H_B1, 'biela_1')
    biela(g['pin'], g['pin2'], H_B2, 'biela_2')
    for q, pn, nom in ((g['A'], g['pin'], 'brazo_1'), (g['B'], g['pin2'], 'brazo_2')):
        a3, b3 = _3d(q, H_PAL), _3d(pn, H_PAL)
        with p.parte(nom):
            chapita(p, [(-0.0105, -0.0105), (R_BRA + 0.0090, -0.0085), (R_BRA + 0.0090, 0.0085), (-0.0105, 0.0105)], 0.0034, 'zincado', marco_xy(a3, b3 - a3, n), 0.0078)
            p.cil(a3 - n * 0.0040, a3 + n * 0.0045, 0.0078, 'acero', segs=16)
            p.cil(b3 + n * ((H_B1 - H_PAL) if nom == 'brazo_1' else -0.0030), b3 + n * (H_B2 - H_PAL), 0.0040, 'acero_pulido', segs=12)

    def r3(v):
        return tuple(round(x, 4) for x in v)
    print(f"    limpiaparabrisas: eje {r3(n)}, manivela en {r3(_3d(C, H_B1))}, perno {r3(_3d(g['man'], H_B1))}")
    print(f"    palancas en {r3(_3d(g['A'], H_PAL))} y {r3(_3d(g['B'], H_PAL))}; pernos {r3(_3d(g['pin'], H_PAL))} y {r3(_3d(g['pin2'], H_PAL))}")
    print(f"    biela_1 {g['L1']:.4f}, biela_2 {g['L2']:.4f}, manivela {R_MAN}, palancas {R_BRA}, giro de las palancas {g['a0']:.1f} a {g['a1']:.1f} grados")


# ------------------------------------------------------------------ motor del limpialuneta (9D)
Q_LUN = V(*punto(ATRAS, 0, 1.088))
M_LUN = marco_sup(Q_LUN) @ Matrix.Rotation(PI, 4, 'Y')       # X = izquierda, Y = hacia arriba del vidrio, Z hacia la cabina


def motor_limpialuneta(p):
    """Soporte estampado en trapecio con tres patas, reductor con el eje que cruza el vidrio, motor y ficha."""
    with p.en(M_LUN):
        p.torno([(0, -0.030), (0.0040, -0.030), (0.0045, -0.024), (0.0058, -0.022), (0.0058, 0.050), (0, 0.050)], 'acero', segs=18)
        p.torno([(0.0058, -0.002), (0.0120, -0.002), (0.0140, 0.001), (0.0140, 0.007), (0.0095, 0.010), (0.0095, 0.022), (0.0058, 0.022)], 'goma', segs=26, cerrado=True)
        p.torno([(0.0058, 0.010), (0.0092, 0.010), (0.0092, 0.042), (0.0170, 0.053), (0.0058, 0.053)], 'aluminio_fundido', segs=24, cerrado=True)
        # chapa: contorno trapecial con ventana y pestaña perimetral
        z = 0.0540
        con = [(-0.030, 0.026), (0.030, 0.028), (0.086, -0.030), (0.086, -0.098), (0.066, -0.098), (0.062, -0.060), (0.026, -0.060), (0.020, -0.098), (0.000, -0.098), (-0.006, -0.050), (-0.044, -0.046), (-0.060, -0.066),
               (-0.076, -0.060), (-0.060, -0.010)]
        v1 = redondear([(0.046, -0.020), (0.072, -0.036), (0.072, -0.050), (0.034, -0.050), (0.036, -0.030)], 0.006, 3)
        chapita(p, con, 0.0020, 'zincado', Matrix.Translation((0, 0, z)), 0.007, [v1, circulo(0.0040, 12, (-0.046, -0.022)), circulo(0.0040, 12, (0.012, -0.070))])
        p.barrido(rect(0.0070, 0.0020, 0.0005, 1), suavizar([(-0.074, -0.056, z + 0.003), (-0.060, -0.008, z + 0.003), (-0.030, 0.025, z + 0.003), (0.030, 0.027, z + 0.003), (0.085, -0.030, z + 0.003), (0.085, -0.096, z + 0.003)], 0.012), 'zincado',
                  arriba=lambda t: (0.05, 1, 0) if 0.35 < t < 0.6 else (-1 if t <= 0.35 else 1, 0.6, 0))
        for x, y in ((-0.066, -0.060), (0.010, -0.090), (0.076, -0.090)):
            p.torno([(0.0042, z - 0.0080), (0.0110, z - 0.0080), (0.0110, z - 0.0035), (0.0085, z - 0.0020), (0.0085, z + 0.0020), (0.0110, z + 0.0035), (0.0110, z + 0.0060), (0.0042, z + 0.0060)], 'goma', (x, y, 0), segs=20, cerrado=True)
            p.torno([(0.0034, z - 0.0085), (0.0042, z - 0.0085), (0.0042, z + 0.0062), (0.0090, z + 0.0062), (0.0090, z + 0.0074), (0.0034, z + 0.0074)], 'zincado', (x, y, 0), segs=18, cerrado=True)
            p.tornillo((x, y, z + 0.0074), (0, 0, 1), 6, 0.024, 'brida', par=8, nombre='Perno de montaje del motor del limpialuneta')
        # reductor de aluminio con tapa de chapa y motor
        b = Pieza()
        b.cil((0, 0, z + 0.001), (0, 0, z + 0.024), 0.0290, 'aluminio_fundido', bisel=0.002)
        b.caja((0.024, -0.0180, z + 0.0125), (0.044, 0.030, 0.0230), 'aluminio_fundido', 0.004)
        for t in (60, 150, 250, 330):
            x, y = 0.0300 * math.cos(math.radians(t)), 0.0300 * math.sin(math.radians(t))
            b.cil((x, y, z + 0.001), (x, y, z + 0.024), 0.0055, 'aluminio_fundido', bisel=0.001)
            p.tornillo((x, y, z + 0.0242), (0, 0, 1), 4, 0.012, 'phillips', nombre='Tornillo de la tapa del reductor')
        p.fundir(b, 'aluminio_fundido', 0.0013, 3, 1350)
        p.prisma(circulo(0.0285, 30), 0.0030, 'acero_estampado', Matrix.Translation((0, 0, z + 0.0252)), bisel=0.0009, seg=2)
        p.prisma(redondear([(-0.014, -0.010), (0.014, -0.010), (0.014, 0.012), (-0.014, 0.012)], 0.003), 0.0020, 'acero_estampado', Matrix.Translation((0, 0, z + 0.0274)), bisel=0.0007, seg=1)
        p.torno([(0.0120, 0), (0.0200, 0), (0.0208, 0.0010), (0.0208, 0.0040), (0.0195, 0.0050), (0.0195, 0.0480), (0.0180, 0.0515), (0.0085, 0.0525), (0.0085, 0.0565), (0, 0.0575)], 'zincado', (0.0440, -0.0180, z + 0.0140), (1, 0, 0), segs=30)
        p.tubo([(-0.018, -0.016, z + 0.026), (-0.030, -0.024, z + 0.028), (-0.038, -0.040, z + 0.024), (-0.036, -0.056, z + 0.016)], 0.0032, 'cable_negro', segs=7, paso=0.008)
        conector(p, marco_ejes((-0.036, -0.0800, z + 0.012), (-1, 0, 0), (0, 0, 1), (0, 1, 0)), 0.0200, 0.0120, 0.0220, 'plastico_blanco', 4, 0.006)


# ------------------------------------------------------------------ mazos de cables (9A): ayudas
_BOCAS = {}


def bocas():
    """Bocas de los sensores (centro del plano de enchufe, dirección de salida), leídas de g_sensores al armar cada pieza en memoria."""
    if not _BOCAS:
        import g_sensores as gs
        for pid in gs.PIDS:
            if hasattr(gs, pid):
                getattr(gs, pid)(Pieza())
        _BOCAS.update({k: (V(*q), V(*d).normalized()) for k, (q, d) in gs.CONECTORES.items()})
    return _BOCAS


def mazo(p, pts, r=0.0055, mat='plastico_liso', segs=6, paso=None):
    """Tramo encintado (o cable suelto) por los puntos dados."""
    p.barrido(circulo(r, segs), suavizar(pts, paso or (0.030 if r > 0.0062 else 0.045)), mat)


def tubo_corrugado(p, pts, r=0.0075, paso=0.0050):
    """Tramo protegido con tubo corrugado: un anillo saliente cada dos secciones, y cinta en las puntas."""
    c = suavizar(pts, paso)
    n = len(c) - 1
    p.barrido(circulo(1, 7), c, 'corrugado', escala=lambda t: r * (1.0 if int(round(t * n)) % 2 else 0.80))
    for q, e in ((V(*c[0]), V(*c[2]) - V(*c[0])), (V(*c[-1]), V(*c[-3]) - V(*c[-1]))):
        d = e.normalized()
        p.barrido(circulo(r * 1.06, 8), [q - d * 0.006, q + d * 0.014], 'plastico_liso')


def fuelle_goma(p, a, b, r=0.0105, n=5):
    """Fuelle de goma entre dos bocas: anillos alternados."""
    a, b = V(*a), V(*b)
    m = 2 * n
    p.barrido(circulo(1, 10), [a + (b - a) * (i / m) for i in range(m + 1)], 'goma', escala=lambda t: r * (1.12 if int(round(t * m)) % 2 else 0.82))


def grampa(p, q, e, pie, r=0.0055):
    """Grapa plástica: abrazadera alrededor del mazo y pie con su clavo hacia el panel (dirección pie)."""
    q, e, d = V(*q), V(*e).normalized(), V(*pie).normalized()
    p.barrido(circulo(r + 0.0013, 8), [q - e * 0.004, q + e * 0.004], 'plastico_natural')
    M = marco_xy(q + d * (r + 0.0025), e, d)
    with p.en(M):
        p.caja((0, 0, 0), (0.014, 0.010, 0.0026), 'plastico_natural', 0)


def ojal(p, q, e, r=0.0075, R=0.0200):
    """Ojal de goma donde el mazo cruza un panel, con cuello cónico a los dos lados."""
    p.torno([(r, -0.018), (r + 0.002, -0.018), (R * 0.72, -0.005), (R, -0.004), (R, -0.0012), (R * 0.86, 0), (R, 0.0012), (R, 0.004), (R * 0.72, 0.005), (r + 0.002, 0.018), (r, 0.018)], 'goma', V(*q), V(*e), segs=16)


def ficha(p, q, z, via=(), w=0.0200, h=0.0130, l=0.0220, mat='plastico_gris', n=2, r=0.0032, entra=0.004, x=None, cola=0.012):
    """Conector enchufado en la boca q (que mira hacia z) con su ramal: via = puntos desde el tronco hasta el conector."""
    q, z = V(*q), V(*z).normalized()
    if x is None:
        x = z.cross(V(0, 0, 1)) if abs(z.z) < 0.9 else V(1, 0, 0)
    x = V(*x)
    x = (x - z * x.dot(z)).normalized()
    conector(p, marco_xy(q - z * entra, x, z), w, h, l, mat, n, cola)
    f = q + z * (l + cola - entra - 0.003)
    if len(via):
        mazo(p, [*via, f + z * 0.014, f], r, segs=5, paso=0.035)
    return f


def terminal(p, q, eje, hacia, r=0.0045, mat='cobre'):
    """Terminal de ojo prensado: aro en q con el agujero según eje y cuello hacia el cable."""
    with p.en(marco_xy(V(*q), V(*hacia), V(*eje))):
        chapita(p, [(-0.0085, -0.0080), (0.008, -0.0080), (0.020, -0.0045), (0.020, 0.0045), (0.008, 0.0080), (-0.0085, 0.0080)], 0.0018, mat, Matrix.Identity(4), 0.004, [circulo(0.0036, 12)])
        p.cil((0.017, 0, 0.0012), (0.032, 0, 0.0012), r, mat, bisel=0, segs=10)


# ------------------------------------------------------------------ mazo del motor (C)
def mazo_motor(p):
    """Del portafusibles, por detrás de la tapa de válvulas, a inyectores, bobinas y sensores; ramal delantero y ramal bajo."""
    B = bocas()
    X, Z = 1.2430, 0.8020
    ini = V(1.2520, 0.2380, 0.7420)
    tubo_corrugado(p, [ini, (1.250, 0.200, 0.745), (1.243, 0.120, 0.790), (X, 0.060, Z), (X, -0.100, Z), (X, -0.290, Z)], 0.0085, 0.0056)
    for y in (0.045, -0.110, -0.200):
        grampa(p, (X, y, Z), (0, 1, 0), (1, 0, -0.6), 0.0085)
    for i in range(1, 5):
        q, z = B[f'inyector {i}']
        ficha(p, q, z, [V(X, q.y + 0.022, Z), V(X + 0.012, q.y + 0.008, Z + 0.004)], 0.0180, 0.0130, 0.0200, 'plastico_gris', 2, 0.0026, cola=0.009)
    q, z = B['bobinas (2-3)']
    ficha(p, q, z, [V(X, q.y + 0.01, Z), V(X + 0.018, q.y + 0.002, Z + 0.012)], 0.0200, 0.0130, 0.0200, 'plastico_negro', 3, 0.0030)
    # solenoide del VVT y generador, por la punta derecha
    q, z = B['solenoide_vvt']
    ficha(p, q, z, [V(X, -0.285, Z), V(1.246, -0.330, 0.806), V(1.256, -0.400, 0.815), V(1.285, -0.436, 0.822)], 0.0180, 0.0130, 0.0200, 'plastico_azul', 2)
    # caño bajo, por detrás de los conductos de admisión: MAP, detonación, CKP, arranque, VSS, purga
    baja = [V(X, 0.075, Z - 0.004), V(1.222, 0.075, 0.755), V(1.218, 0.070, 0.690), V(1.222, 0.050, 0.630), V(1.224, 0.000, 0.585)]
    mazo(p, baja, 0.0068)
    q, z = B['sensor_map']
    ficha(p, q, z, [V(1.224, 0.0, 0.585), V(1.215, -0.080, 0.590), V(1.198, -0.190, 0.610)], 0.0180, 0.0130, 0.0200, 'plastico_negro', 3, 0.0028)
    q, z = B['sensor_detonacion']
    ficha(p, q, z, [V(1.224, 0.0, 0.585), V(1.216, -0.100, 0.592), V(1.224, -0.165, 0.640)], 0.0160, 0.0120, 0.0200, 'plastico_gris', 1, 0.0028)
    q, z = B['sensor_ckp']
    ficha(p, q, z, [V(1.224, 0.0, 0.585), V(1.203, -0.120, 0.560), V(1.198, -0.200, 0.500), V(1.215, -0.232, 0.420)], 0.0180, 0.0130, 0.0200, 'plastico_negro', 3, 0.0030)
    q, z = B['sensor_vss']
    ficha(p, q, z, [V(1.222, 0.050, 0.630), V(1.190, 0.075, 0.560), V(1.120, 0.084, 0.500)], 0.0180, 0.0130, 0.0200, 'plastico_negro', 3, 0.0030)
    # alrededor de la mariposa: posición, ralentí, purga y caudalímetro
    q, z = B['sensor_tp']
    ficha(p, q, z, [V(1.246, 0.120, 0.792), V(1.215, 0.160, 0.785)], 0.0180, 0.0130, 0.0200, 'plastico_negro', 3, 0.0028)
    q, z = B['valvula_iac']
    ficha(p, q, z, [V(1.250, 0.180, 0.752), V(1.170, 0.235, 0.745), V(1.090, 0.285, 0.720)], 0.0200, 0.0130, 0.0200, 'plastico_negro', 3, 0.0030)
    q, z = B['sensor_maf']
    ficha(p, q, z, [V(1.170, 0.235, 0.745), V(1.090, 0.225, 0.765), V(1.020, 0.170, 0.805), V(1.005, 0.090, 0.822)], 0.0220, 0.0130, 0.0200, 'plastico_gris', 4, 0.0030)
    q, z = B['valvula_purga']
    ficha(p, q, z, [V(X, -0.095, Z), V(1.190, -0.110, 0.812), V(1.110, -0.125, 0.800)], 0.0160, 0.0120, 0.0200, 'plastico_negro', 2, 0.0026)
    q, z = B['valvula_egr']
    ficha(p, q, z, [V(1.218, 0.070, 0.700), V(1.205, 0.082, 0.680)], 0.0200, 0.0140, 0.0200, 'plastico_negro', 3, 0.0030)
    # ramal delantero, sobre el extremo de la culata del lado de la caja
    d = [V(X, 0.085, Z - 0.004), V(1.290, 0.078, 0.800), V(1.360, 0.075, 0.795), V(1.440, 0.070, 0.785), V(1.492, 0.045, 0.770)]
    mazo(p, d, 0.0066)
    q, z = B['bobinas (1-4)']
    ficha(p, q, z, [V(1.340, 0.075, 0.798), V(1.365, 0.055, 0.822)], 0.0200, 0.0130, 0.0200, 'plastico_negro', 3, 0.0030)
    q, z = B['sensor_cmp']
    ficha(p, q, z, [V(1.290, 0.078, 0.800), V(1.315, 0.072, 0.795)], 0.0180, 0.0130, 0.0200, 'plastico_negro', 3, 0.0028)
    q, z = B['sensor_ect']
    ficha(p, q, z, [V(1.375, 0.074, 0.794), V(1.398, 0.045, 0.790)], 0.0160, 0.0120, 0.0200, 'plastico_verde', 2, 0.0028)
    q, z = B['sonda_o2_1']
    ficha(p, q, z, [V(1.492, 0.045, 0.770), V(1.500, 0.000, 0.768), V(1.500, -0.180, 0.768), V(1.500, -0.320, 0.775), V(1.512, -0.372, 0.768)], 0.0200, 0.0150, 0.0220, 'plastico_gris', 4, 0.0034)
    q, z = B['sonda_o2_2']
    ficha(p, q, z, [V(1.492, 0.045, 0.770), V(1.512, 0.010, 0.715), V(1.526, 0.004, 0.680)], 0.0200, 0.0150, 0.0220, 'plastico_gris', 4, 0.0034)
    q, z = B['sensor_presion_aceite']
    ficha(p, q, z, [V(1.500, 0.000, 0.768), V(1.512, 0.012, 0.700), V(1.516, 0.016, 0.580), V(1.538, -0.010, 0.500)], 0.0160, 0.0120, 0.0200, 'plastico_gris', 1, 0.0028)
    q, z = B['interruptor_marcha_atras']
    ficha(p, q, z, [V(1.262, 0.200, 0.742), V(1.318, 0.200, 0.700), V(1.332, 0.206, 0.620)], 0.0180, 0.0130, 0.0200, 'plastico_negro', 2, 0.0030)
    # hacia la computadora, por el costado de la batería
    a = [V(1.288, 0.238, 0.742), V(1.318, 0.250, 0.748), V(1.336, 0.310, 0.800), V(1.380, 0.330, 0.838), V(1.470, 0.330, 0.838), V(1.575, 0.352, 0.822), V(1.650, 0.390, 0.800), V(1.668, 0.440, 0.785)]
    y1 = C_ECU.z + Y_ECU[0]
    tubo_corrugado(p, a[2:7], 0.0080, 0.0060)
    mazo(p, a[:3], 0.0070)
    mazo(p, [a[6], a[7], V(1.660, 0.474, y1 + 0.004), V(1.640, C_ECU.y, y1), V(1.622, C_ECU.y, y1)], 0.0074, paso=0.018)


# ------------------------------------------------------------------ cables de batería
def cable_bateria(p):
    """Positivo a la caja de fusibles (con fusible principal), al arranque y al generador; negativo a la carrocería y a la caja."""
    import g_motor as mo
    pos, neg = V(1.3640, 0.3760, 0.8130), V(1.5420, 0.3760, 0.8130)
    # positivo: funda roja con fusible principal junto al borne
    p.caja((1.3480, 0.3560, 0.8350), (0.034, 0.024, 0.022), 'plastico_rojo', 0.003, seg=1)
    p.caja((1.3480, 0.3560, 0.8470), (0.026, 0.017, 0.004), 'plastico_liso', 0.001, seg=1)
    terminal(p, pos + V(0, 0, 0.0060), (0, 0, 1), (-0.5, -0.85, 0))
    mazo(p, [(1.338, 0.350, 0.832), (1.329, 0.338, 0.800), (1.325, 0.322, 0.765), (1.312, 0.300, 0.752), (1.304, 0.296, 0.762)], 0.0052, 'cable_negro', 7, 0.02)
    terminal(p, (1.3040, 0.2940, 0.7745), (0, 0, 1), (0.3, 0.2, 0))
    x0, z0 = mo.ARR
    b1 = V(x0 - 0.028, -0.1165, z0 + 0.0665)
    mazo(p, [(1.340, 0.352, 0.828), (1.329, 0.330, 0.770), (1.300, 0.270, 0.715), (1.235, 0.180, 0.665), (1.205, 0.110, 0.620), (1.183, 0.030, 0.575), (1.172, -0.060, 0.560), (b1.x, b1.y, b1.z + 0.050), (b1.x, b1.y, b1.z + 0.030)], 0.0052, 'cable_negro', 7, 0.03)
    terminal(p, b1, (0, -1, 0), (0, 0, 1))
    gx, gz = mo.GEN
    q = V(gx + 0.034, -0.2810, gz + 0.040)
    mazo(p, [(b1.x, b1.y, b1.z + 0.040), (1.170, -0.160, 0.575), (1.186, -0.215, 0.560), (q.x + 0.002, q.y + 0.004, q.z + 0.045), (q.x, q.y, q.z + 0.030)], 0.0040, 'cable_blanco', 6, 0.03)
    terminal(p, q, (0, 1, 0), (0, 0, 1), 0.0040)
    conector(p, marco_xy((gx + 0.019, -0.2950, gz + 0.040), (0, 1, 0), (1, 0, 0)), 0.0190, 0.0130, 0.0200, 'plastico_verde', 3, 0.008)
    # negativo: a la carrocería (larguero izquierdo) y a la tapa de la caja
    terminal(p, neg + V(0, 0, 0.0060), (0, 0, 1), (0.5, -0.85, 0))
    mazo(p, [(1.556, 0.350, 0.820), (1.566, 0.332, 0.790), (1.560, 0.322, 0.700), (1.545, 0.330, 0.600), (1.530, 0.400, 0.540), (1.526, 0.440, 0.5230)], 0.0052, 'cable_negro', 7, 0.03)
    terminal(p, (1.5260, 0.4640, 0.5100), (0, 0, 1), (0, -1, 0.0))
    p.tornillo((1.5260, 0.4640, 0.5110), (0, 0, 1), 6, 0.016, 'brida', nombre='Perno de masa de la carrocería')
    mazo(p, [(1.560, 0.322, 0.700), (1.545, 0.310, 0.600), (1.500, 0.290, 0.530), (1.462, 0.270, 0.505)], 0.0052, 'cable_negro', 7, 0.03)


# ------------------------------------------------------------------ mazo principal (E): vano motor y paso al habitáculo
def boca_jb(x, y, cara=1):
    """Boca del bloque de empalmes: x, y locales; cara 1 = lado del motor, -1 = lado del conductor."""
    return (V(C_JB.x + 0.0200, C_JB.y + x, C_JB.z + y), V(1, 0, 0)) if cara > 0 else (V(C_JB.x - 0.0305, C_JB.y - x, C_JB.z + y), V(-1, 0, 0))


Q_TORP = V(0.9430, 0.4950, 0.6100)                          # paso del mazo por el torpedo, lado izquierdo


def mazo_principal(p):
    """Portafusibles, torpedo y bloque de empalmes; computadora, faros, frente, lavador, bocina, ABS y electroventilador."""
    B = bocas()
    # del portafusibles al torpedo, por debajo del servofreno
    a = [V(1.208, 0.240, 0.745), V(1.190, 0.250, 0.722), V(1.128, 0.280, 0.706), V(1.055, 0.372, 0.683), V(1.000, 0.455, 0.632), V(0.965, 0.488, 0.614)]
    tubo_corrugado(p, a, 0.0100, 0.0062)
    mazo(p, [a[-1], Q_TORP, V(0.910, 0.515, 0.604), V(0.865, 0.560, 0.585), V(0.820, 0.612, 0.560), V(0.812, 0.640, 0.556)], 0.0090)
    ojal(p, Q_TORP, (-1, 0.12, -0.02), 0.0090, 0.0250)
    mazo(p, [V(1.250, 0.292, 0.744), V(1.210, 0.280, 0.728), V(1.140, 0.288, 0.692)], 0.0060)
    # fichas del bloque de empalmes, del lado del motor
    for x, y, w, m, n in ((-0.032, 0.006, 0.032, 'plastico_marron', 5), (0.024, 0.006, 0.042, 'plastico_blanco', 6), (-0.026, -0.016, 0.046, 'plastico_blanco', 6), (0.032, -0.016, 0.040, 'plastico_blanco', 6)):
        q, z = boca_jb(x, y)
        ficha(p, q, z, [V(0.812, 0.640, 0.556)], w, 0.0110, 0.0180, m, n, 0.0040, 0.006, x=(0, 1, 0), cola=0.010)
    # sensores del lado izquierdo
    q, z = B['interruptor_nivel_freno']
    ficha(p, q, z, [V(1.130, 0.290, 0.690), V(1.156, 0.262, 0.760), V(1.150, 0.258, 0.850), V(1.125, 0.290, 0.905)], 0.0150, 0.0110, 0.0190, 'plastico_negro', 2, 0.0026)
    mazo(p, [V(1.020, 0.435, 0.645), V(1.050, 0.478, 0.690), V(1.085, 0.492, 0.735), V(1.110, 0.475, 0.737), V(1.114, 0.478, 0.7340)], 0.0028, segs=5, paso=0.03)
    # al frente, por el costado de la batería y por el travesaño superior
    f = [V(1.300, 0.292, 0.744), V(1.325, 0.300, 0.760), V(1.345, 0.328, 0.800), V(1.390, 0.346, 0.826), V(1.480, 0.346, 0.824), V(1.572, 0.366, 0.806), V(1.655, 0.385, 0.775), V(1.680, 0.372, 0.755), V(1.677, 0.330, 0.738)]
    mazo(p, f, 0.0075)
    t = [V(1.677, 0.330, 0.738), V(1.6760, 0.200, 0.734), V(1.6760, -0.200, 0.734), V(1.6730, -0.360, 0.742), V(1.666, -0.420, 0.752)]
    tubo_corrugado(p, t, 0.0075, 0.0080)
    for y in (0.250, 0.0, -0.250):
        grampa(p, (1.676, y, 0.734), (0, 1, 0), (1, 0, -0.1), 0.0075)
    y2 = C_ECU.z + Y_ECU[1]
    mazo(p, [f[6], V(1.672, 0.432, 0.768), V(1.664, 0.474, y2 + 0.004), V(1.642, C_ECU.y, y2), V(1.622, C_ECU.y, y2)], 0.0068, paso=0.018)
    for s in (1, -1):
        # faro: ficha en el casquillo de la lámpara y ramal bajo hacia el antiniebla
        if s > 0:
            via = [V(1.672, 0.432, 0.768), V(1.625, 0.500, 0.812), V(1.590, 0.530, 0.800), V(1.584, 0.535, 0.740)]
        else:
            via = [t[-1], V(1.655, -0.462, 0.755), V(1.622, -0.488, 0.775), V(1.592, -0.520, 0.755), V(1.586, -0.528, 0.725)]
        ficha(p, (1.5850, s * 0.5700, 0.7000), (0, -s, 0.25), via, 0.0220, 0.0160, 0.0200, 'plastico_negro', 3, 0.0036, x=(1, 0, 0), cola=0.008)
        b = [V(1.678, s * 0.370, 0.748), V(1.688, s * 0.422, 0.705), V(1.688, s * 0.465, 0.640), V(1.688, s * 0.505, 0.540), V(1.684, s * 0.535, 0.470), V(1.680, s * 0.565, 0.440)]
        mazo(p, b, 0.0050)
        ficha(p, (1.7040, s * 0.5950, 0.4300), (-1, 0, 0), [b[-1], V(1.664, s * 0.590, 0.432)], 0.0180, 0.0140, 0.0180, 'plastico_gris', 2, 0.0028, x=(0, 1, 0), cola=0.008)
        # sensor de impacto delantero, amarillo, en el refuerzo del radiador
        c = V(1.6890, s * 0.4640, 0.5700)
        p.caja(c + V(0.0070, 0, 0), (0.016, 0.034, 0.030), 'plastico_negro', 0.003, seg=1)
        ficha(p, c + V(0, 0, -0.0160), (0, 0, -1), (), 0.0160, 0.0110, 0.0180, 'plastico_amarillo', 2)
    # lado derecho: bombas del lavador, bocina, ABS y rueda
    for q0, m in zip(P_BOMBA_LAV, ('plastico_verde', 'plastico_azul')):
        ficha(p, q0 + V(0, 0.0230, 0.004), (0, 1, 0), [V(1.688, -0.505, 0.540), V(1.678, -0.515, 0.420), V(q0.x + 0.022, -0.508, 0.352)], 0.0110, 0.0085, 0.0170, m, 2, 0.0024, x=(1, 0, 0), cola=0.008)
    mazo(p, [V(1.680, -0.565, 0.440), V(1.690, -0.540, 0.360), V(1.708, -0.560, 0.258), V(1.720, -0.586, 0.2680)], 0.0026, segs=5, paso=0.03)
    mazo(p, [t[-1], V(1.660, -0.445, 0.700), V(1.640, -0.440, 0.590), V(1.590, -0.440, 0.560), V(1.520, -0.485, 0.560)], 0.0065)
    mazo(p, [V(1.520, -0.485, 0.560), V(1.440, -0.490, 0.620), V(1.400, -0.482, 0.680), V(1.360, -0.468, 0.770), V(1.315, -0.436, 0.835), V(1.230, -0.4215, 0.850), V(1.160, -0.436, 0.810), V(1.120, -0.460, 0.750), V(1.114, -0.479, 0.7340)], 0.0032, segs=5)
    # electroventilador y presión del aire acondicionado
    mazo(p, [V(1.676, 0.060, 0.734), V(1.654, 0.050, 0.718), V(1.632, 0.052, 0.660), V(1.636, 0.056, 0.580)], 0.0040, segs=5)
    conector(p, marco_xy((1.640, 0.056, 0.5200), (0, 1, 0), (0, 0, 1)), 0.0220, 0.0130, 0.0220, 'plastico_negro', 2, 0.012)
    q, z = B['sensor_presion_ac']
    ficha(p, q, z, [V(1.655, 0.385, 0.775), V(1.668, 0.440, 0.725), V(1.650, 0.462, 0.665)], 0.0160, 0.0120, 0.0190, 'plastico_negro', 3, 0.0028, cola=0.008)
    # limpiaparabrisas: ramal por el torpedo hasta la ficha del motor
    g = _varillaje()
    M = marco_xy(_3d(g['C'], 0), (0, 1, 0), N_LIM)
    sw = 1 if (M.to_3x3() @ V(0, 1, 0)).dot(W_LIM) > 0 else -1
    q = M @ V(-0.0600, sw * -0.0290, -0.0795)
    ficha(p, q + N_LIM * 0.024, -N_LIM, (), 0.0200, 0.0130, 0.0220, 'plastico_blanco', 4)
    mazo(p, [q + N_LIM * 0.024, q + N_LIM * 0.034 + V(0, -0.012, 0), V(1.010, 0.110, 0.945), V(1.018, 0.080, 0.924), V(1.012, 0.074, 0.880), V(0.975, 0.085, 0.800), V(0.972, 0.200, 0.705), V(1.010, 0.330, 0.690), V(1.060, 0.380, 0.668)], 0.0036, segs=5)
    ojal(p, (1.0180, 0.0790, 0.9200), (0, 0, 1), 0.0036, 0.0120)


# ------------------------------------------------------------------ mazo del tablero (G)
def mazo_tablero(p):
    """Del bloque de empalmes al travesaño del tablero: columna, cuadro, pedales, radio, climatizador, airbag y techo (K)."""
    B = bocas()
    sube = [V(0.672, 0.600, 0.592), V(0.690, 0.580, 0.592), V(0.760, 0.574, 0.606), V(0.800, 0.578, 0.690), V(0.816, 0.588, 0.800), V(0.816, 0.560, 0.862), V(0.815, 0.500, 0.874)]
    mazo(p, sube, 0.0088)
    tubo_corrugado(p, [sube[-1], V(0.816, 0.420, 0.878), V(0.816, 0.300, 0.884)], 0.0088, 0.0066)
    tr = [V(0.816, 0.300, 0.884), V(0.806, 0.200, 0.914), V(0.780, 0.100, 0.916), V(0.774, 0.000, 0.916), V(0.774, -0.200, 0.916), V(0.776, -0.330, 0.918), V(0.804, -0.420, 0.908), V(0.816, -0.490, 0.884), V(0.814, -0.560, 0.876)]
    mazo(p, tr, 0.0075)
    for q, e, d in ((V(0.816, 0.530, 0.868), (0, 1, 0), (-1, 0, 0)), (V(0.774, -0.100, 0.916), (0, 1, 0), (0, 0, -1)), (V(0.815, -0.525, 0.880), (0, 1, 0), (-1, 0, 0))):
        grampa(p, q, e, d, 0.0078)
    # fichas del BCM y del bloque, del lado del conductor
    for x, w, m in ((-0.036, 0.024, 'plastico_azul'), (0.0, 0.032, 'plastico_gris'), (0.036, 0.028, 'plastico_azul')):
        q, z = boca_jb(x, 0.053, -1)
        ficha(p, q, z, [V(0.672, 0.600, 0.592), V(0.668, q.y * 0.6 + 0.24, 0.596)], w, 0.0110, 0.0180, m, 6, 0.0040, 0.005, x=(0, 1, 0), cola=0.010)
    # cuadro de instrumentos, columna y pedales
    mazo(p, [V(0.816, 0.350, 0.882), V(0.760, 0.355, 0.925), V(0.715, 0.352, 0.958), V(0.690, 0.350, 0.9640)], 0.0056)
    mazo(p, [V(0.816, 0.430, 0.878), V(0.740, 0.460, 0.866), V(0.640, 0.462, 0.868), V(0.560, 0.440, 0.892), V(0.522, 0.415, 0.918), V(0.496, 0.396, 0.9230)], 0.0046, segs=5)
    mazo(p, [V(0.522, 0.415, 0.918), V(0.522, 0.375, 0.923), V(0.510, 0.350, 0.920), V(0.496, 0.344, 0.9230)], 0.0032, segs=5, paso=0.02)
    for k in ('interruptor_freno', 'interruptor_embrague'):
        q, z = B[k]
        ficha(p, q, z, [V(0.815, 0.500, 0.874), V(0.765, 0.485, 0.845), V(0.690, q.y * 0.6 + 0.19, 0.810), V(0.668, q.y, 0.750)], 0.0150, 0.0110, 0.0180, 'plastico_blanco', 2, 0.0028, x=(0, 1, 0), cola=0.010)
    # radio, luces de emergencia y mandos del climatizador, en la consola central
    c = V(0.700, -0.030, 0.912)
    mazo(p, [V(0.774, -0.010, 0.916), V(0.740, -0.028, 0.922), c, V(0.690, -0.030, 0.900)], 0.0050)
    for y, z, w, m, n, v in ((-0.030, 0.872, 0.038, 'plastico_blanco', 6, [c]), (0.040, 0.745, 0.024, 'plastico_verde', 4, [V(0.690, -0.030, 0.900), V(0.682, -0.030, 0.820), V(0.678, 0.000, 0.755)]),
                             (0.000, 0.935, 0.020, 'plastico_blanco', 4, [c, V(0.692, -0.020, 0.932)])):
        ficha(p, (0.6470, y, z), (1, 0, 0), v, w, 0.0120, 0.0150, m, n, 0.0032, 0.0, x=(0, 1, 0), cola=0.006)
    # airbag del acompañante, soplador, resistencia, recirculación y módulo de arranque sin llave
    mazo(p, [V(0.776, -0.330, 0.918), V(0.768, -0.360, 0.912), V(0.7560, -0.370, 0.9050)], 0.0036, segs=5, paso=0.015)
    mazo(p, [V(0.814, -0.560, 0.876), V(0.850, -0.605, 0.820), V(0.880, -0.612, 0.700), V(0.872, -0.590, 0.665), V(0.856, -0.572, 0.6930)], 0.0038, segs=5)
    mazo(p, [V(0.804, -0.420, 0.908), V(0.840, -0.360, 0.880), V(0.866, -0.348, 0.780), V(0.862, -0.338, 0.6960)], 0.0034, segs=5)
    z0 = C_KEY + V(-0.0560, -0.0100, -0.0040)
    ficha(p, z0 + V(-0.012, 0, 0), (-1, 0, 0), [V(0.774, -0.205, 0.916), V(0.690, -0.200, 0.890), V(0.600, -0.235, 0.780), V(0.520, -0.250, 0.680), V(0.440, -0.236, 0.600)], 0.0400, 0.0130, 0.0180, 'plastico_blanco', 6, 0.0040, 0.004, x=(0, 1, 0), cola=0.010)
    # antena del inmovilizador
    M = marco_xy(C_LLAVE, N_LLAVE.cross(V(0, 0, 1)), N_LLAVE)
    e = M.to_3x3() @ V(1, 0, 0)
    ficha(p, M @ V(0.0168 + 0.0090, -0.0540, -0.0070), e, (), 0.0150, 0.0080, 0.0140, 'plastico_blanco', 3, x=M.to_3x3() @ V(0, 1, 0), cola=0.008)
    # masas del tablero, al refuerzo izquierdo
    terminal(p, (0.8300, 0.6750, 0.7600), (1, 0, 0), (0, -1, 0.3))
    p.tornillo((0.8310, 0.6750, 0.7600), (1, 0, 0), 6, 0.012, 'brida', nombre='Perno de masa del tablero')
    mazo(p, [V(0.8300, 0.6440, 0.7700), V(0.824, 0.620, 0.780), V(0.816, 0.588, 0.800)], 0.0030, 'cable_negro', 5, 0.015)
    # ramal del techo (K): parante delantero izquierdo y lámpara interior
    k = [V(0.816, 0.588, 0.800), V(0.850, 0.670, 0.880), V(0.838, 0.700, 0.960), V(0.780, 0.694, 1.030)]
    mazo(p, k + RUTA_TECHO, 0.0027, segs=5, paso=0.05)
    ficha(p, RUTA_TECHO[-1] + V(-0.030, 0, 0), (1, 0, 0), (), 0.0140, 0.0090, 0.0160, 'plastico_blanco', 3, x=(0, 1, 0))


RUTA_TECHO = [V(0.640, 0.658, 1.130), V(0.480, 0.615, 1.250), V(0.340, 0.558, 1.345), V(0.270, 0.500, 1.396), V(0.240, 0.350, 1.442), V(0.225, 0.120, 1.457), V(0.215, 0.030, 1.458)]


# ------------------------------------------------------------------ dirección eléctrica
def cable_eps(p):
    """Cable propio de la dirección: alimentación desde el bloque, y del módulo del túnel al motor y al sensor de par de la columna."""
    b = [(-0.029, 0.029, 'plastico_negro', 5), (0.006, 0.0175, 'plastico_azul', 2), (0.032, 0.019, 'plastico_negro', 3)]
    n = C_EPS + V(0.030, 0.088, 0.018)
    for x, w, m, k in b:
        ficha(p, C_EPS + V(x, 0.0490, 0.0170), (0, 1, 0), [n], w, 0.0140, 0.0170, m, k, 0.0036, 0.005, x=(1, 0, 0), cola=0.008)
    u = [n, V(0.660, 0.118, 0.374), V(0.735, 0.165, 0.330), V(0.790, 0.200, 0.360), V(0.850, 0.225, 0.450), V(0.860, 0.215, 0.560), V(0.830, 0.180, 0.660), V(0.780, 0.165, 0.740)]
    mazo(p, u, 0.0070)
    mazo(p, [u[-1], V(0.735, 0.180, 0.800), V(0.700, 0.250, 0.845), V(0.668, 0.330, 0.880), V(0.672, 0.368, 0.8950)], 0.0040, segs=5)
    mazo(p, [u[-1], V(0.745, 0.175, 0.770), V(0.715, 0.182, 0.768)], 0.0050, segs=6)
    conector(p, marco_xy((0.7100, 0.1960, 0.7640), (0, 0, 1), (0, -1, 0)), 0.0200, 0.0160, 0.0220, 'plastico_negro', 2, 0.006)
    # alimentación protegida desde el bloque de empalmes, bajo la alfombra
    q, z = boca_jb(0.034, -0.050)
    ficha(p, q, z, [u[4], V(0.885, 0.330, 0.530), V(0.880, 0.460, 0.530), V(0.840, 0.600, 0.510), V(0.812, 0.680, 0.500)], 0.0230, 0.0110, 0.0180, 'plastico_amarillo', 3, 0.0050, 0.006, x=(0, 1, 0), cola=0.010)
    grampa(p, u[5], (0, 0, 1), (1, 0, 0), 0.0070)


# ------------------------------------------------------------------ mazo del piso (L y R)
RUTA_PISO = [V(0.790, 0.700, 0.490), V(0.800, 0.712, 0.440), V(0.760, 0.708, 0.375), V(0.690, 0.697, 0.290), V(0.620, 0.6930, 0.2300), V(0.300, 0.6930, 0.2290), V(-0.200, 0.6930, 0.2290), V(-0.550, 0.6930, 0.2290)]
RUTA_COLA = [V(-0.660, 0.690, 0.260), V(-0.760, 0.700, 0.390), V(-0.850, 0.710, 0.4130), V(-0.920, 0.690, 0.480), V(-1.000, 0.690, 0.600), V(-1.080, 0.690, 0.676), V(-1.200, 0.690, 0.6760), V(-1.340, 0.690, 0.660), V(-1.440, 0.680, 0.640), V(-1.500, 0.660, 0.690)]


def mazo_piso(p):
    """Del bloque de empalmes por el zócalo izquierdo hasta la cola: consola, asientos, bomba, faros traseros y portón."""
    q, z = boca_jb(-0.032, -0.050)
    ficha(p, q, z, [RUTA_PISO[0]], 0.0170, 0.0110, 0.0180, 'plastico_blanco', 2, 0.0050, 0.006, x=(0, 1, 0), cola=0.010)
    mazo(p, RUTA_PISO, 0.0055, paso=0.06)
    mazo(p, [RUTA_PISO[-1], *RUTA_COLA], 0.0055, paso=0.05)
    for x in (0.45, 0.10, -0.40):
        grampa(p, (x, 0.6930, 0.2290), (1, 0, 0), (0, 0, -1), 0.0050)
    # travesía hacia el túnel y el lado derecho, por delante de los asientos
    tr = [V(0.440, 0.6900, 0.2300), V(0.405, 0.650, 0.2275), V(0.400, 0.400, 0.2275), V(0.400, 0.180, 0.2275)]
    mazo(p, tr, 0.0045, segs=5)
    sub = [tr[-1], V(0.396, 0.150, 0.236), V(0.380, 0.115, 0.310), V(0.360, 0.092, 0.360), V(0.300, 0.080, 0.3850)]
    mazo(p, sub, 0.0042, segs=5, paso=0.03)
    ficha(p, C_SDM + V(-0.0520, 0, 0.0185), (-1, 0, 0), [sub[-1], V(0.230, 0.076, 0.392), V(0.170, 0.040, 0.395)], 0.0500, 0.0150, 0.0100, 'plastico_amarillo', 6, 0.0040, 0.0, x=(0, 1, 0), cola=0.007)
    # freno de mano y airbag/hebillas de los asientos delanteros
    ficha(p, (0.0550, 0.0300, 0.3950), (1, 0, 0), [V(0.230, 0.076, 0.392), V(0.140, 0.070, 0.392)], 0.0120, 0.0090, 0.0160, 'plastico_blanco', 1, 0.0026, x=(0, 1, 0), cola=0.008)
    mazo(p, [tr[2], V(0.330, 0.420, 0.2290), V(0.262, 0.408, 0.2680), V(0.2180, 0.3750, 0.2795)], 0.0030, segs=5)
    der = [sub[3], V(0.372, 0.000, 0.3680), V(0.372, -0.092, 0.358), V(0.386, -0.120, 0.300), V(0.396, -0.150, 0.236), V(0.400, -0.180, 0.2275), V(0.400, -0.400, 0.2275), V(0.392, -0.650, 0.2275), V(0.350, -0.6930, 0.2290), V(0.200, -0.6930, 0.2290), V(-0.120, -0.6930, 0.2290)]
    mazo(p, der, 0.0045, segs=5)
    mazo(p, [der[6], V(0.330, -0.420, 0.2290), V(0.262, -0.408, 0.2680), V(0.2180, -0.3750, 0.2795)], 0.0030, segs=5)
    for s in (1, -1):                                         # pretensores
        mazo(p, [V(-0.080, s * 0.6930, 0.2300), V(-0.125, s * 0.6900, 0.270), V(-0.160, s * 0.7000, 0.330), V(-0.176, s * 0.7080, 0.430), V(-0.191, s * 0.7380, 0.4780)], 0.0030, segs=5)
    # bomba de combustible: bajo el asiento trasero, con su ojal
    mazo(p, [RUTA_COLA[1], V(-0.775, 0.600, 0.3950), V(-0.770, 0.350, 0.3930), V(-0.750, 0.230, 0.3930), V(-0.747, 0.185, 0.3900), V(-0.747, 0.176, 0.3760)], 0.0040, segs=5)
    # cola: faros traseros, a la derecha por el travesaño, patente
    fin = RUTA_COLA[-1]
    ficha(p, (-1.5390, 0.5690, 0.8600), (0.75, -0.65, 0), [fin, V(-1.490, 0.600, 0.760), V(-1.490, 0.520, 0.820), V(-1.500, 0.525, 0.850)], 0.0240, 0.0150, 0.0200, 'plastico_blanco', 5, 0.0042, x=(0, 0, 1))
    pa = [RUTA_COLA[-2], V(-1.520, 0.630, 0.600), V(-1.600, 0.570, 0.560), V(-1.660, 0.480, 0.545), V(-1.678, 0.350, 0.540), V(-1.678, 0.000, 0.540), V(-1.678, -0.350, 0.540), V(-1.660, -0.480, 0.545), V(-1.600, -0.570, 0.560), V(-1.520, -0.630, 0.620), V(-1.490, -0.600, 0.760)]
    mazo(p, pa, 0.0045, segs=5, paso=0.06)
    ficha(p, (-1.5390, -0.5690, 0.8600), (0.75, 0.65, 0), [pa[-1], V(-1.490, -0.520, 0.820), V(-1.500, -0.525, 0.850)], 0.0240, 0.0150, 0.0200, 'plastico_blanco', 5, 0.0042, x=(0, 0, 1))
    for y in (0.300, -0.300):
        grampa(p, (-1.678, y, 0.540), (0, 1, 0), (-1, 0, 0), 0.0045)


# ------------------------------------------------------------------ mazo del portón (O)
RUTA_PILAR = [V(-1.330, 0.695, 0.662), V(-1.250, 0.710, 0.760), V(-1.200, 0.728, 0.880), V(-1.190, 0.658, 1.040), V(-1.190, 0.564, 1.200), V(-1.190, 0.488, 1.330), V(-1.185, 0.420, 1.415), V(-1.195, 0.320, 1.438)]


def mazo_porton(p):
    """Del mazo del piso por el parante trasero izquierdo al fuelle del techo y al portón: luneta, limpialuneta, cerradura y patente."""
    mazo(p, RUTA_PILAR, 0.0050, paso=0.05)
    for i in (3, 4):
        grampa(p, RUTA_PILAR[i], RUTA_PILAR[i + 1] - RUTA_PILAR[i], (0, 0.88, 0.47), 0.0050)
    a, b = V(-1.2080, 0.3050, 1.4330), V(-1.2560, 0.3050, 1.4050)
    mazo(p, [RUTA_PILAR[-1], a], 0.0050, paso=0.01)
    p.torno([(0.0050, -0.004), (0.0135, -0.004), (0.0135, 0.0), (0.0105, 0.002), (0.0050, 0.002)], 'goma', a, b - a, segs=14)
    with p.parte('porton'):
        fuelle_goma(p, a, b, 0.0095, 6)
        p.torno([(0.0050, -0.004), (0.0135, -0.004), (0.0135, 0.0), (0.0105, 0.002), (0.0050, 0.002)], 'goma', b, a - b, segs=14)
        n = [b, V(-1.270, 0.340, 1.396), V(-1.280, 0.430, 1.386), V(-1.330, 0.500, 1.320), V(-1.420, 0.546, 1.205), V(-1.510, 0.555, 1.105), V(-1.575, 0.520, 1.050), V(-1.605, 0.420, 1.032), V(-1.628, 0.280, 1.022), V(-1.645, 0.140, 1.005)]
        mazo(p, n, 0.0046)
        # bornes de la luneta: positivo a la izquierda, negativo cruza al otro lado
        for s in (1, -1):
            q = punto(ATRAS, s * (_y_res(1.150) - 0.004), 1.150)
            M = marco_sup(q, (0, 0, 1), -0.0056) @ Matrix.Rotation(PI, 4, 'Y')
            f = M @ V(0, -0.030, 0.026)
            mazo(p, [f, f + V(-0.020, s * 0.004, -0.030), n[5] if s > 0 else V(-1.530, -0.545, 1.075), n[6] if s > 0 else V(-1.590, -0.470, 1.040)], 0.0024, 'cable_negro' if s > 0 else 'cable_rojo', 5, 0.03)
        mazo(p, [n[-1], V(-1.646, 0.000, 1.000), V(-1.640, -0.150, 1.010), V(-1.625, -0.300, 1.022), V(-1.590, -0.470, 1.040)], 0.0032, segs=5)
        # limpialuneta: la ficha recibe a la del motor
        q = M_LUN @ V(-0.0360, -0.0800, 0.0660)
        z = (M_LUN.to_3x3() @ V(0, -1, 0)).normalized()
        ficha(p, q + z * 0.001, z, (), 0.0210, 0.0130, 0.0200, 'plastico_blanco', 4, x=M_LUN.to_3x3() @ V(1, 0, 0), entra=0)
        f = q + z * 0.031
        mazo(p, [f, f + z * 0.012 + V(-0.012, 0.010, 0), V(-1.678, 0.055, 0.945), V(-1.660, 0.090, 0.985), n[-1]], 0.0032, segs=5, paso=0.03)
        # cerradura y pulsador de apertura
        c = P_GANCHO + V(0.018, 0, 0.1610)
        for y, m in ((0.009, 'plastico_blanco'), (-0.009, 'plastico_verde')):
            ficha(p, c + V(0, y, 0), (0, 0, 1), [V(-1.678, 0.055, 0.945), V(-1.700, 0.030, 0.900)], 0.0160, 0.0100, 0.0180, m, 2, 0.0026, x=(1, 0, 0), cola=0.008)
        # luces de patente y tercera luz de freno
        mazo(p, [V(-1.700, 0.030, 0.900), V(-1.738, 0.070, 0.860), V(-1.758, 0.110, 0.790)], 0.0024, segs=5, paso=0.03)
        conector(p, marco_xy((-1.7640, 0.1160, 0.7560), (0, 1, 0), V(0.12, -0.12, 0.98).normalized()), 0.0150, 0.0100, 0.0180, 'plastico_blanco', 2, 0.014)
        mazo(p, [V(-1.270, 0.340, 1.396), V(-1.256, 0.200, 1.408), V(-1.254, 0.040, 1.414)], 0.0026, segs=5)


# ------------------------------------------------------------------ mazos de las puertas (J)
def _boca_motor_lv(delantera):
    """Boca del motor del levantavidrios y su dirección, con la misma cuenta que _elevador."""
    M = (M_DEL if delantera else M_TRA)
    mx, my = (R_SECTOR + 0.0085) * math.cos(A_PINON), (R_SECTOR + 0.0085) * math.sin(A_PINON)
    T = M @ Matrix.Translation((mx, my, 0.0012)) @ Matrix.Rotation(math.radians(-20 if delantera else -90), 4, 'Z')
    return T @ V(-0.0050, 0.0540, 0.0090), (T.to_3x3() @ V(0, 1, 0)).normalized()


def mazo_puertas(p):
    """Un mazo por puerta: fuelle en el parante, motor del vidrio, cerradura, mando, espejo y parlante (adelante)."""
    for k in ('del', 'tra'):
        b = Pieza()
        if k == 'del':
            a, c = V(0.8260, 0.7900, 0.7000), V(0.7960, 0.8060, 0.7000)
            t = [c, V(0.760, 0.802, 0.698), V(0.660, 0.797, 0.690), V(0.500, 0.797, 0.684), V(0.300, 0.797, 0.684), V(0.060, 0.795, 0.694), V(-0.080, 0.793, 0.700), V(-0.140, 0.790, 0.704)]
        else:
            a, c = V(-0.2200, 0.7880, 0.6900), V(-0.2480, 0.8020, 0.6900)
            t = [c, V(-0.290, 0.800, 0.690), V(-0.420, 0.795, 0.684), V(-0.640, 0.795, 0.684), V(-0.840, 0.795, 0.700), V(-0.980, 0.790, 0.742), V(-1.060, 0.782, 0.775)]
        d = (c - a).normalized()
        fuelle_goma(b, a, c)
        for q, e in ((a, d), (c, -d)):
            b.torno([(0.0050, -0.004), (0.0150, -0.004), (0.0150, 0.0), (0.0110, 0.002), (0.0050, 0.002)], 'goma', q, e, segs=14)
        mazo(b, t, 0.0048)
        q, z = _boca_motor_lv(k == 'del')
        i = 2 if k == 'del' else 4
        ficha(b, q, z, [t[i], (t[i] + q) / 2 + V(0.030 if k == 'del' else -0.030, -0.004, 0.0)], 0.0170, 0.0090, 0.0180, 'plastico_blanco', 2, 0.0028, 0.005, cola=0.010)
        # cerradura: la ficha entra desde abajo
        M = M_CERR[k]
        q = M @ V(-0.0040, -0.0410, -0.0560)
        z = (M.to_3x3() @ V(0, -1, 0)).normalized()
        ficha(b, q, z, [t[-1]], 0.0210, 0.0085, 0.0170, 'plastico_blanco', 5, 0.0036, 0.005, x=M.to_3x3() @ V(0, 0, 1), cola=0.010)
        # mando del vidrio, detrás del apoyabrazos
        xm, zm = (0.330, 0.790) if k == 'del' else (-0.560, 0.790)
        ficha(b, (xm, 0.7640, zm), (0, 1, 0), [t[4 if k == 'del' else 3], V(xm - 0.030, 0.796, 0.720), V(xm - 0.025, 0.800, 0.765)], 0.0260 if k == 'del' else 0.0160, 0.0120, 0.0160, 'plastico_blanco', 5 if k == 'del' else 3, 0.0032, 0.0, x=(1, 0, 0), cola=0.008)
        if k == 'del':
            mazo(b, [t[1], V(0.735, 0.795, 0.780), V(0.715, 0.785, 0.880), V(0.690, 0.765, 0.950)], 0.0030, segs=5)
            conector(b, marco_xy((0.6830, 0.7480, 0.9900), (1, 0, 0), (0.15, 0.40, -0.90)), 0.0160, 0.0100, 0.0180, 'plastico_blanco', 4, 0.012)
            ficha(b, (0.5600, 0.7850, 0.5600), (0, 0, 1), [t[3], V(0.540, 0.797, 0.650)], 0.0140, 0.0100, 0.0160, 'plastico_blanco', 2, 0.0026)
        for j in ((2, 5) if k == 'del' else (3,)):
            grampa(b, t[j], t[j + 1] - t[j - 1], (0, -1, 0.0), 0.0048)
        with p.parte(k + '_izq'):
            p.sumar(b)
        with p.parte(k + '_der'):
            p.sumar(b, Matrix.Diagonal((1, -1, 1, 1)))


MAZOS = ('mazo_motor', 'cable_bateria', 'mazo_principal', 'mazo_tablero', 'cable_eps', 'mazo_piso', 'mazo_porton', 'mazo_puertas')
TODAS = {k: globals()[k] for k in ('ecu', 'modulo_eps', 'modulo_keyless', 'sdm', 'antena_inmovilizador', 'bloque_empalmes', 'cerraduras', 'desempanador', 'lavador', 'levantavidrios_izq',
                                   'motor_limpiaparabrisas', 'motor_limpialuneta', *MAZOS)}


def construir():
    solo = [s for s in os.environ.get('SOLO', '').split(',') if s]
    for pid, f in TODAS.items():
        if solo and pid not in solo:
            continue
        p = Pieza(pid)
        f(p)
        ob = p.terminar()
        if pid == 'levantavidrios_izq':
            espejar(ob, 'levantavidrios_der')
