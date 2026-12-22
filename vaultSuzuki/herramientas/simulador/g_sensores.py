"""Sensores y actuadores del M15A, la caja y los pedales (capa 'electrico').

Cada pieza apoya en su asiento real: los puntos salen de g_motor, g_tren, g_chasis y g_interior.
Fuentes: manual de taller 1A (ubicación), 1B (EGR y purga), 1C (sensores), 1D (válvula del VVT), 1G (inyectores),
1H (encendido), 4A (interruptor de freno), 5B (VSS y marcha atrás), 7B (presión del A/C) y 9C (nivel y presión de aceite).
Los pares y la luz de la bujía (1,0 a 1,1 mm) son del manual. Las demás medidas de las formas son aproximadas.

Las bocas de los conectores (centro del plano de enchufe y dirección de salida) quedan en CONECTORES y se imprimen
al construir: las usa el grupo del mazo de cables. SOLO=pid1,pid2 en el entorno arma solo esas piezas."""
import math
import os
import bpy
from mathutils import Matrix, Vector
from comun import Pieza, V, CIL_Y, marco, marco_xy, circulo, redondear, rect, suavizar
import g_motor as mo

PI = math.pi
XC = mo.XC
CONECTORES = {}


# ------------------------------------------------------------------ ayudas
def pol(r, a, c=(0, 0)):
    a = math.radians(a)
    return c[0] + r * math.cos(a), c[1] + r * math.sin(a)


def zocalo(p, M, w, h, L, vias=2, mat='plastico_liso', nombre=None, filas=1, traba=True, r=0.0028, clave=True):
    """Boca de conector hueca: origen en el fondo, Z local hacia el enchufe, X lado ancho, traba en +Y."""
    e = 0.0014
    with p.en(M):
        ext, bis, inn = rect(w, h, r, 2), rect(w - 0.0008, h - 0.0008, r * 0.9, 2), rect(w - 2 * e, h - 2 * e, r * 0.6, 2)
        z0 = 0.0045
        p.loft([[(a, b, z) for a, b in q] for q, z in ((bis, 0), (ext, 0.0005), (ext, L - 0.0005), (bis, L), (inn, L), (inn, z0))], mat)
        for z in (0.0030,):                                        # collar de la base
            p.loft([[(a, b, z + d) for a, b in rect(w + k, h + k, r, 2)] for k, d in ((0.0, -0.0010), (0.0015, 0.0), (0.0, 0.0010))], mat, tapas=False)
        if traba:                                                  # rampa de la traba entre dos guías
            v = [(s * w * 0.13, h / 2 - 0.0002 + b, z) for s in (-1, 1) for b, z in ((0, L * 0.42), (0.0020, L * 0.52), (0.0020, L * 0.62), (0, L * 0.90))]
            p.agregar(v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (0, 3, 7, 4)], mat)
            for s in (1, -1):
                p.caja((s * w * 0.24, h / 2 + 0.0006, L * 0.58), (0.0012, 0.0022, L * 0.74), mat, 0, seg=1)
        if clave:                                                  # nervio de posición, del lado opuesto a la traba
            p.caja((0, -h / 2 - 0.0004, L * 0.55), (w * 0.22, 0.0012, L * 0.80), mat, 0, seg=1)
        n = math.ceil(vias / filas)
        for f in range(filas):
            for i in range(n):
                x = (i - (n - 1) / 2) * (w - 2 * e - 0.0012) / n
                y = (f - (filas - 1) / 2) * (h - 2 * e) / filas
                p.caja((x, y, z0 + (L - z0) * 0.40), (0.0021, 0.0009, (L - z0) * 0.80), 'cobre', 0, seg=1)
        if nombre:
            T = p._mtx[-1]
            CONECTORES[nombre] = (tuple(round(x, 4) for x in T @ V(0, 0, L)), tuple(round(x, 3) for x in T.to_3x3().col[2].normalized()))


def hexa(p, q, e, af, h, mat='zincado', giro=0):
    """Hexágono de entrecaras af con chaflán en las dos caras y altura h."""
    n = 18
    v, c = [], af / 2 * 0.95
    rh = [af / 2 / math.cos(2 * PI * i / n % (PI / 3) - PI / 6) for i in range(n)]
    for k in range(4):
        for i in range(n):
            a = 2 * PI * i / n
            baja = (rh[i] - c) * 0.55
            R, z = [(c, 0), (rh[i], baja), (rh[i], h - baja), (c, h)][k]
            v.append((R * math.cos(a), R * math.sin(a), z))
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(3) for i in range(n)]
    f += [tuple(range(n))[::-1], tuple(3 * n + i for i in range(n))]
    with p.en(marco(q, e, giro)):
        p.agregar(v, f, mat)


def colada(p, b, mat, voxel, suave, caras, *cortes):
    """Fundición por vóxeles con los cortes en varias tandas: cada cortador debe ser un cuerpo sin cruces internos."""
    t = Pieza()
    t.fundir(b, mat, voxel=voxel, suave=suave, caras=caras)
    p.booleana(t, *cortes)


def rosca(p, q, e, r, L, paso=0.00125, mat='zincado', segs=12):
    """Rosca de anillos en V entre q y q + e·L, con las puntas achaflanadas."""
    paso *= 1.25
    n = max(2, int(L / paso))
    d = paso * 0.54
    pr = [(0, 0), (r - d, 0)]
    for i in range(n):
        pr += [(r - d, L * (i + 0.10) / n), (r, L * (i + 0.60) / n)]
    pr += [(r - d, L), (0, L)]
    p.torno(pr, mat, q, e, segs=segs)


def toro(p, q, e, R, r=0.0012, mat='goma', segs=16):
    p.torno([(R + r * math.cos(2 * PI * k / 6), r * math.sin(2 * PI * k / 6)) for k in range(6)], mat, q, e, segs=segs, cerrado=True)


def arandela(p, q, e, ri, re, h, mat='cobre', segs=18):
    p.torno([(ri, 0), (re - 0.0002, 0), (re, 0.0002), (re, h), (ri, h)], mat, q, e, segs=segs, cerrado=True)


def oreja(p, M, d, r0, r1, h, mat, agujero=0.0034, manguito=True):
    """Brida en gota: disco r0 en el origen y ojal r1 a la distancia d sobre X, con casquillo metálico."""
    b = math.acos((r0 - r1) / d)
    c = [(r0 * math.cos(t), r0 * math.sin(t)) for t in [b + (2 * PI - 2 * b) * k / 22 for k in range(23)]]
    c += [(d + r1 * math.cos(t), r1 * math.sin(t)) for t in [-b + 2 * b * k / 12 for k in range(13)]]
    p.prisma(c, h, mat, M @ Matrix.Translation((0, 0, h / 2)), bisel=0.0007, seg=1, huecos=[circulo(agujero + (0.0011 if manguito else 0), 16, (d, 0))])
    if manguito:
        with p.en(M):
            arandela(p, (d, 0, 0), (0, 0, 1), agujero, agujero + 0.0012, (h + 0.0004) - (0), 'zincado_amarillo', 14)


def rotulo(p, t, alto, mat, mtx, prof=0.0003, deforma=None):
    """Texto en relieve con curvas de pocos lados: a este tamaño alcanza."""
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.extrude, cu.resolution_u = t, alto * 1.38, prof / 2, 1
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    p._curva(cu, mat, mtx, deforma)


def cable(p, pts, r, mat='cable_negro'):
    """Cola de cables con funda lisa de fibra."""
    return p.tubo(pts, r, mat, segs=10, paso=0.0095)


# ------------------------------------------------------------------ encendido (1H)
Z_BOB = 0.8050                                                     # cara de los postes de la tapa de válvulas


def _capuchon(p, y, codo=None):
    """Tubo de goma sobre la bujía, con el retén que tapa el pozo. codo: dirección por la que entra el cable."""
    q = V(XC, y, 0)
    p.torno([(0.0066, 0.6660), (0.0090, 0.6655), (0.0096, 0.6680), (0.0092, 0.6800), (0.0088, 0.6840), (0.0088, 0.7680), (0.0104, 0.7710), (0.0104, 0.7750), (0.0092, 0.7780), (0.0092, 0.7850),
             (0.0112, 0.7880), (0.0112, 0.7920), (0.0098, 0.7960), (0.0098, 0.8024), (0.0150, 0.8026), (0.0158, 0.8038), (0.0154, 0.8062), (0.0122, 0.8078), (0.0112, 0.8100)] +
            ([(0.0112, 0.8180), (0.0128, 0.8192), (0.0128, 0.8222), (0.0112, 0.8238), (0.0108, 0.8290), (0.0092, 0.8332), (0.0050, 0.8348), (0, 0.8350)] if codo else [(0.0112, 0.8150), (0, 0.8150)]),
            'goma', q, segs=14)
    p.torno([(0.0066, 0.6660), (0.0058, 0.6720), (0.0058, 0.6900), (0, 0.6900)], 'goma', q, segs=14)
    if codo:
        d = V(codo).normalized()
        c = q + V(0, 0, 0.8268)
        p.torno([(0.0072, 0.004), (0.0072, 0.0130), (0.0078, 0.0138), (0.0078, 0.0158), (0.0064, 0.0168), (0.0060, 0.0230), (0.0044, 0.0245), (0.0034, 0.0245)], 'goma', c, d, segs=14)
        return c, d


def _bobina(p, M, L):
    """Bobina de doble salida: caja de resina con núcleo laminado, dos orejas y torre directa. Local: X ancho, Y largo
    (hacia el conector), Z arriba; origen sobre la bujía, a la altura de las orejas."""
    with p.en(M):
        b, w = Pieza(), 0.0355
        y0, y1 = -0.0165, L
        ym, ly = (y0 + y1) / 2, y1 - y0
        b.caja((0, ym, 0.0190), (w, ly, 0.0250), 'plastico_liso', 0.0030)
        b.caja((0, ym, 0.0300), (w * 0.80, ly - 0.010, 0.0080), 'plastico_liso', 0.0025)
        b.cil((0, 0, 0.0040), (0, 0, 0.0120), 0.0145, 'plastico_liso', bisel=0.001)
        a = Pieza()
        for i in range(4):                                         # canales de la tapa de resina
            a.caja((-0.0105 + i * 0.0070, ym - 0.004, 0.0348), (0.0036, ly - 0.034, 0.0036), 'plastico_liso', 0.0008, seg=1)
        p.fundir(b, 'plastico_liso', voxel=0.0011, suave=3, caras=650, cortes=a)
        # núcleo de chapas de hierro que abraza la caja
        for i in range(7):
            z = 0.0122 + i * 0.0022
            p.prisma(redondear([(-w / 2 - 0.0026, ym - ly * 0.27), (w / 2 + 0.0026, ym - ly * 0.27), (w / 2 + 0.0026, ym + ly * 0.27), (-w / 2 - 0.0026, ym + ly * 0.27)], 0.0014, 1), 0.0018, 'acero_estampado',
                     Matrix.Translation((0, 0, z)), bisel=0, seg=1)
        for s in (1, -1):                                          # soldaduras de las chapas
            for t in (-0.010, 0.010):
                p.caja((s * (w / 2 + 0.0027), ym + t, 0.0188), (0.0010, 0.0022, 0.0150), 'acero', 0, seg=1)
        rotulo(p, '12V', 0.0040, 'impreso_blanco', Matrix.Translation((0, y1 - 0.0080, 0.0342)) @ Matrix.Rotation(PI, 4, 'Z'), 0.0003)


def _oreja_bobina(p, x, y, lado, xb):
    """Oreja de la caja sobre su poste, con casquillo y perno."""
    b = Pieza()
    b.cil((x, y, Z_BOB), (x, y, Z_BOB + 0.0080), 0.0080, 'plastico_liso', bisel=0.0008)
    b.caja(((x + xb) / 2 - lado * 0.004, y, Z_BOB + 0.0050), (abs(x - xb) + 0.010, 0.0130, 0.0096), 'plastico_liso', 0.0010)
    p.fundir(b, 'plastico_liso', voxel=0.0010, suave=2, caras=160, cortes=Pieza().cil((x, y, Z_BOB - 0.01), (x, y, Z_BOB + 0.02), 0.0044, 'plastico_liso', bisel=0, segs=14))
    arandela(p, (x, y, Z_BOB), (0, 0, 1), 0.0032, 0.0044, (Z_BOB + 0.0084) - (Z_BOB), 'zincado_amarillo', 14)
    p.tornillo((x, y, Z_BOB + 0.0084), (0, 0, 1), 6, 0.022, 'brida', par=10, nombre='Perno de la bobina de encendido')


def bobinas(p):
    """Dos bobinas de doble salida (1H): una sobre la bujía 4, con cable a la 1, y otra sobre la 2, con cable a la 3."""
    y1, y2, y3, y4 = CIL_Y
    _capuchon(p, y4)
    _capuchon(p, y2)
    # bobina de 4 y 1: el cuerpo va hacia adentro y el conector sale hacia la caja de cambios
    _bobina(p, Matrix.Translation((XC, y4, Z_BOB)) @ Matrix.Rotation(PI, 4, 'Z'), 0.0640)
    _bobina(p, Matrix.Translation((XC, y2, Z_BOB)) @ Matrix.Rotation(PI, 4, 'Z'), 0.0560)
    for x, y in mo.BOB_PERNOS:
        _oreja_bobina(p, x, y, 1 if x > XC else -1, XC + (0.016 if x > XC else -0.016))
    zocalo(p, marco_xy((XC, y4 + 0.0160, Z_BOB + 0.0205), (1, 0, 0), (0, 1, 0)), 0.0220, 0.0125, 0.0215, 3, nombre='bobinas (1-4)')
    zocalo(p, marco_xy((XC - 0.0170, y2 - 0.0425, Z_BOB + 0.0215), (0, 1, 0), (-1, 0, 0)), 0.0220, 0.0125, 0.0215, 3, nombre='bobinas (2-3)')
    # bocas de alta de las bobinas
    na, da = V(XC + 0.0145, y4 - 0.0600, Z_BOB + 0.0230), V(0.55, -0.85, 0.10).normalized()
    nb, db = V(XC - 0.0060, y2 + 0.0150, Z_BOB + 0.0230), V(-0.10, 1, 0.05).normalized()
    for q, d in ((na, da), (nb, db)):
        p.torno([(0.0085, -0.002), (0.0085, 0.0060), (0.0074, 0.0068), (0, 0.0068)], 'plastico_liso', q, d, segs=14)
        p.torno([(0.0060, 0.0060), (0.0078, 0.0066), (0.0078, 0.0098), (0.0066, 0.0108), (0.0062, 0.0180), (0.0046, 0.0200), (0.0034, 0.0200)], 'goma', q, d, segs=14)
    ca, ea = _capuchon(p, y1, (0.70, 0.70, 0.12))
    cb, eb = _capuchon(p, y3, (-0.12, -1, 0.05))
    xa = XC + 0.0310
    r = 0.0035
    ruta_a = [na + da * 0.018, na + da * 0.028, V(xa, y3 + 0.004, 0.8330), V(xa, y2 + 0.050, 0.8310), V(xa, y2 - 0.010, 0.8300), V(xa - 0.004, y1 + 0.034, 0.8295), ca + ea * 0.034, ca + ea * 0.021]
    p.tubo(ruta_a, r, 'cable_negro', segs=10, paso=0.006)
    ruta_b = [nb + db * 0.018, nb + db * 0.026, cb + eb * 0.030, cb + eb * 0.021]
    p.tubo(ruta_b, r, 'cable_negro', segs=10, paso=0.006)
    # grampa peine del cable largo, entre las bobinas, apoyada en el lomo de la tapa
    y = y3 - 0.040
    p.torno([(r - 0.0002, -0.0045), (r + 0.0016, -0.0045), (r + 0.0016, 0.0045), (r - 0.0002, 0.0045)], 'plastico_liso', (xa, y, 0.8310), (0, 1, 0), segs=14, cerrado=True)
    p.caja((xa, y, 0.8160), (0.0034, 0.0080, 0.0230), 'plastico_liso', 0.0008, seg=1)
    p.caja((xa, y, 0.8055), (0.0120, 0.0110, 0.0026), 'plastico_liso', 0.0008, seg=1)
    # número de cilindro impreso en los dos cables
    for t, q, d in (('1', V(xa, -0.215, 0.8310 + r), (0, 1, 0)), ('3', (V(ruta_b[1]) + V(ruta_b[2])) / 2 + V(0, 0, r), (0, 1, 0))):
        rotulo(p, t, 0.0040, 'impreso_blanco', marco_xy(q, d, (0, 0, 1)), 0.0004)


def bujias(p):
    """Cuatro bujías M14 de asiento plano con hexágono de 16 mm: 25 N·m y luz de 1,0 a 1,1 mm."""
    b = Pieza()
    # cuerpo de acero: rosca, collar, garganta, hexágono y engarce
    pr = [(0.0044, -0.0190), (0.0060, -0.0190), (0.0062, -0.0186)]
    for i in range(7):
        z = -0.0184 + i * 0.00226
        pr += [(0.0061, z), (0.0069, z + 0.0009)]
    pr += [(0.0062, -0.0024), (0.0062, 0.0), (0.0092, 0.0014), (0.0098, 0.0018), (0.0098, 0.0068), (0.0092, 0.0074), (0.0082, 0.0080), (0.0082, 0.0094)]
    b.torno(pr, 'zincado', segs=14)
    b.torno([(0.0044, -0.0190), (0.0044, -0.0060), (0.0026, -0.0050)], 'acero_negro', segs=14)      # cavidad
    hexa(b, (0, 0, 0.0092), (0, 0, 1), 0.0160, 0.0090)
    b.torno([(0.0080, 0.0178), (0.0080, 0.0194), (0.0070, 0.0204), (0.0056, 0.0206)], 'zincado', segs=18)
    b.torno([(0.0064, 0.0002), (0.0090, 0.0), (0.0096, 0.0008), (0.0090, 0.0017), (0.0064, 0.0016)], 'cobre', segs=18, cerrado=True)   # junta aplastable
    # aislador con nervios, borne y pie cónico
    ai = [(0.0058, 0.0200), (0.0058, 0.0290)]
    for i in range(4):
        z = 0.0300 + i * 0.0030
        ai += [(0.0046, z + 0.0002), (0.0055, z + 0.0013), (0.0055, z + 0.0022)]
    ai += [(0.0050, 0.0424), (0.0048, 0.0448), (0.0034, 0.0462), (0, 0.0462)]
    b.torno(ai, 'ceramica', segs=14)
    b.torno([(0.0022, 0.0460), (0.0026, 0.0466), (0.0020, 0.0484), (0.0033, 0.0496), (0.0033, 0.0520), (0.0026, 0.0530), (0, 0.0530)], 'zincado', segs=12)
    b.torno([(0, -0.0200), (0.0016, -0.0200), (0.0022, -0.0194), (0.0030, -0.0060)], 'ceramica', segs=14)
    # electrodos: central fino y de masa doblado, con luz de 1,05 mm
    b.cil((0, 0, -0.0215), (0, 0, -0.0190), 0.0011, 'acero', bisel=0.0001, segs=12)
    zt = -0.0215 - 0.00105 - 0.0007
    b.barrido(rect(0.0024, 0.0014, 0.0003, 1), suavizar([(0.0053, 0, -0.0186), (0.0053, 0, -0.0208), (0.0044, 0, zt + 0.0003), (0.0026, 0, zt), (-0.0010, 0, zt)], 0.0014), 'acero', arriba=lambda t: (-1, 0, 0.01) if t < 0.3 else (-0.6, 0, 0.8) if t < 0.55 else (0, 0, 1))
    T = 'K20PR-U11'
    rotulo(b, T, 0.0026, 'plastico_verde', Matrix.Identity(4), 0.0002, deforma=lambda x, y: (0.00585 * math.cos(x / 0.00585), 0.00585 * math.sin(x / 0.00585), 0.0250 + y))
    for i, y in enumerate(CIL_Y):
        p.sumar(b, marco((XC, y, mo.Z_BUJIA), (0, 0, 1), 200 + 37 * i))


# ------------------------------------------------------------------ inyectores (1G)
def inyectores(p):
    """Cuatro inyectores entre las copas del riel y la culata, con sus anillos O, aislador y conector de dos vías."""
    e = mo.INY_EJE.normalized()
    b = Pieza()
    with b.en(marco_xy((0, 0, 0), (0.835, 0, 0.55), e)):           # Z local: de la punta al riel; X: hacia la tapa de válvulas
        b.torno([(0, 0.0020), (0.0030, 0.0018), (0.0036, 0.0026), (0.0040, 0.0100), (0.0056, 0.0112), (0.0056, 0.0178), (0.0064, 0.0182)], 'acero_pulido', segs=14)
        b.torno([(0, 0.0014), (0.0022, 0.0014), (0.0024, 0.0024), (0, 0.0026)], 'bronce', segs=12)
        b.torno([(0.0050, 0.0182), (0.0067, 0.0182), (0.0067, 0.0190), (0.0054, 0.0192), (0.0054, 0.0222), (0.0067, 0.0224), (0.0067, 0.0232), (0.0072, 0.0320)], 'acero', segs=14)
        toro(b, (0, 0, 0.0207), (0, 0, 1), 0.0060, 0.0013, 'goma')
        b.torno([(0.0072, 0.0332), (0.0114, 0.0332), (0.0120, 0.0340), (0.0120, 0.0362), (0.0108, 0.0372), (0.0072, 0.0372)], 'goma', segs=18)      # aislador
        b.torno([(0.0074, 0.0365), (0.0094, 0.0370), (0.0100, 0.0378), (0.0100, 0.0480), (0.0094, 0.0488), (0.0080, 0.0492)], 'zincado', segs=18)
        c = Pieza()                                                # cuerpo sobremoldeado con el codo del conector
        c.cil((0, 0, 0.0470), (0, 0, 0.0680), 0.0086, 'plastico_liso', bisel=0.0015)
        c.cil((0, 0, 0.0660), (0, 0, 0.0740), 0.0072, 'plastico_liso', bisel=0.0012)
        for k in (45, 135, 225, 315):
            x, y = pol(0.0084, k)
            c.caja((x, y, 0.0570), (0.0028, 0.0028, 0.0170), 'plastico_liso', 0.0006, Matrix.Rotation(math.radians(k), 3, 'Z'), seg=1)
        c.cil((0.0030, 0, 0.0520), (0.0150, 0, 0.0600), 0.0062, 'plastico_liso', bisel=0.001)
        b.fundir(c, 'plastico_liso', voxel=0.0009, suave=3, caras=260)
        b.torno([(0.0056, 0.0730), (0.0056, 0.0802), (0.0074, 0.0806), (0.0074, 0.0814), (0.0058, 0.0818), (0.0058, 0.0852), (0.0070, 0.0856), (0.0070, 0.0866), (0.0050, 0.0874), (0.0042, 0.0890), (0, 0.0890)], 'acero', segs=14)
        toro(b, (0, 0, 0.0835), (0, 0, 1), 0.0063, 0.0014, 'plastico_marron')
    d = V(0.06, 0, 1).normalized()
    n = V(0.835, 0, 0.55).normalized()
    q0 = e * 0.0575 + n * 0.0135
    for i, y in enumerate(CIL_Y):
        q = V(mo.INY_PUNTA.x, y, mo.INY_PUNTA.z)
        p.sumar(b, Matrix.Translation(q))
        zocalo(p, marco_xy(q + q0, (0, 1, 0), d), 0.0160, 0.0112, 0.0200, 2, nombre=f'inyector {i + 1}')


# ------------------------------------------------------------------ cuerpo de aceleración (1C)
def sensor_tp(p):
    """Sensor de posición de la mariposa: cuerpo oval con cuadrante de nervios, dos ojales corridos y conector."""
    F = marco_xy(mo.P_TP, (0, 1, 0), (1, 0, 0))                    # x local = +Y del auto, y local = arriba
    a = 50
    G = F @ Matrix.Rotation(math.radians(-a), 4, 'Z')              # y del cuerpo inclinada hacia el lado de la caja
    with p.en(F):
        ov = redondear([(-0.0205, -0.0085), (0.0205, -0.0085), (0.0205, 0.0085), (-0.0205, 0.0085)], 0.0083, 6)
        p.prisma(ov, 0.0040, 'plastico_liso', Matrix.Translation((0, 0, 0.0022)), bisel=0.0007, huecos=[redondear([(s * 0.0165 - 0.0024, -0.0040), (s * 0.0165 + 0.0024, -0.0040), (s * 0.0165 + 0.0024, 0.0040), (s * 0.0165 - 0.0024, 0.0040)], 0.0023, 4) for s in (1, -1)])
        for s in (1, -1):
            p.tornillo((s * 0.0165, 0, 0.0043), (0, 0, 1), 4, 0.012, 'phillips', par=2.5, nombre='Tornillo del sensor TP')
    with p.en(G):
        co = redondear([(-0.0115, -0.0125), (0.0115, -0.0125), (0.0115, 0.0135), (-0.0115, 0.0135)], [0.0110, 0.0110, 0.0040, 0.0040], 6)
        cu = redondear([(-0.0084, -0.0095), (0.0084, -0.0095), (0.0084, 0.0095), (-0.0084, 0.0095)], [0.0080, 0.0080, 0.0030, 0.0030], 5)
        p.booleana(Pieza().prisma(co, 0.0132, 'plastico_liso', Matrix.Translation((0, 0, 0.0070)), bisel=0.0012), Pieza().prisma(cu, 0.0040, 'plastico_liso', Matrix.Translation((0, 0, 0.0136)), bisel=0))
        p.torno([(0, 0.0112), (0.0022, 0.0112), (0.0022, 0.0138), (0.0012, 0.0140), (0.0010, 0.0126), (0, 0.0126)], 'plastico_liso', segs=14)
        for k in range(16):                                        # nervios radiales de la tapa
            t = 360 * k / 16
            c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
            R = min(0.0080 / max(abs(c), 1e-6), 0.0091 / max(abs(s), 1e-6), 0.0098 if s > 0 else 0.0085)
            p.caja((c * (R + 0.002) / 2, s * (R + 0.002) / 2, 0.0123), (R - 0.0020, 0.0008, 0.0024), 'plastico_liso', 0, Matrix.Rotation(math.radians(t), 3, 'Z'), seg=1)
        zocalo(p, marco_xy((0, 0.0125, 0.0078), (1, 0, 0), (0, 1, 0)), 0.0190, 0.0110, 0.0190, 3, nombre='sensor_tp')


def valvula_iac(p):
    """Válvula del aire de ralentí: cuerpo de aluminio con su junta perfilada, solenoide rotativo y conector."""
    F = marco_xy(mo.P_IAC, (-1, 0, 0), (0, 1, 0))                  # x local = hacia atrás, y local = arriba, z = +Y
    br = redondear([(-0.0185, -0.0160), (0.0185, -0.0160), (0.0185, 0.0160), (-0.0185, 0.0160)], 0.0060, 4)
    to = [(sx * 0.0142, sy * 0.0116) for sx in (1, -1) for sy in (1, -1)]
    with p.en(F):
        p.prisma(redondear([(-0.0160, -0.0085), (-0.0085, -0.0135), (0.0085, -0.0135), (0.0160, -0.0085), (0.0160, 0.0085), (0.0085, 0.0135), (-0.0085, 0.0135), (-0.0160, 0.0085)], 0.003, 3), 0.0012, 'goma',
                 Matrix.Translation((0, 0, 0.0004)), bisel=0.0002, seg=1)
        b = Pieza()
        b.prisma(br, 0.0070, 'aluminio_fundido', Matrix.Translation((0, 0, 0.0043)), bisel=0.0008)
        b.caja((0.0, 0, 0.0120), (0.0290, 0.0210, 0.0160), 'aluminio_fundido', 0.0030)
        b.cil((-0.0170, 0, 0.0210), (0.0200, 0, 0.0210), 0.0128, 'aluminio_fundido', bisel=0.0015)
        b.cil((0.0190, 0, 0.0210), (0.0235, 0, 0.0210), 0.0148, 'aluminio_fundido', bisel=0.0012)
        b.cil((-0.0220, 0, 0.0210), (-0.0140, 0, 0.0210), 0.0085, 'aluminio_fundido', bisel=0.0015)
        for x, y in to:
            b.cil((x, y, 0.0010), (x, y, 0.0092), 0.0052, 'aluminio_fundido', bisel=0.0006)
        for x in (-0.0060, 0.0060):                                # nervios del cuerpo
            b.caja((x, 0, 0.0215), (0.0022, 0.0275, 0.0240), 'aluminio_fundido', 0.0008, seg=1)
        for a in (90, 210, 330):
            y, z = pol(0.0135, a)
            b.cil((0.0188, y, 0.0210 + z), (0.0235, y, 0.0210 + z), 0.0042, 'aluminio_fundido', bisel=0.0006)
        c = Pieza()
        for x, y in to:
            c.cil((x, y, 0.0092), (x, y, 0.0300), 0.0048, 'aluminio', bisel=0, segs=14)
        colada(p, b, 'aluminio_fundido', 0.0010, 3, 1200, c)
        for x, y in to:
            p.tornillo((x, y, 0.0092), (0, 0, 1), 4, 0.016, 'phillips', par=3.5, nombre='Tornillo de la válvula IAC')
        # solenoide rotativo con su tapa y el conector
        p.torno([(0, 0.0235), (0.0155, 0.0235), (0.0160, 0.0241), (0.0160, 0.0265), (0.0136, 0.0275), (0.0136, 0.0430), (0.0126, 0.0446), (0.0095, 0.0450), (0.0090, 0.0442), (0, 0.0442)], 'plastico_liso', (0, 0, 0.0210), (1, 0, 0), segs=22)
        for k in range(8):
            y, z = pol(0.0136, 45 * k)
            p.caja((0.0350, y, 0.0210 + z), (0.0150, 0.0018, 0.0014), 'plastico_liso', 0.0004, Matrix.Rotation(math.radians(45 * k + 90), 3, 'X'), seg=1)
        for a in (90, 210, 330):
            y, z = pol(0.0135, a)
            p.cil((0.0235, y, 0.0210 + z), (0.0265, y, 0.0210 + z), 0.0044, 'plastico_liso', bisel=0.0005, segs=14)
            p.tornillo((0.0265, y, 0.0210 + z), (1, 0, 0), 4, 0.007, 'phillips', nombre='Tornillo del solenoide de la IAC (no se desarma)')
        zocalo(p, marco_xy((0.0360, 0, 0.0325), (0, 1, 0), (0.35, 0, 1)), 0.0190, 0.0120, 0.0210, 3, nombre='valvula_iac')
        rotulo(p, 'IAC', 0.0036, 'aluminio', marco_xy((0, 0, 0.0338), (1, 0, 0), (0, 0, 1)) , 0.0005)


def sensor_map(p):
    """Sensor MAP: cápsula enchufada en el pleno con anillo O, oreja con tornillo y conector de tres vías."""
    q = mo.P_MAP + V(0.0062, 0, 0)
    F = marco_xy(q, (0, 1, 0), (1, 0, 0))                          # x local = +Y, y local = arriba, z = +X
    with p.en(F):
        p.torno([(0.0014, -0.0145), (0.0030, -0.0145), (0.0036, -0.0135), (0.0036, -0.0095), (0.0044, -0.0090), (0.0044, 0.0)], 'plastico_liso', segs=14)
        toro(p, (0, 0, -0.0060), (0, 0, 1), 0.0044, 0.0008, 'goma')
        b = Pieza()
        b.caja((0, 0.0035, 0.0075), (0.0280, 0.0270, 0.0150), 'plastico_liso', 0.0022)
        b.caja((0, 0.0045, 0.0130), (0.0230, 0.0190, 0.0120), 'plastico_liso', 0.0022)
        b.cil((0, -0.0160, 0.0002), (0, -0.0160, 0.0060), 0.0068, 'plastico_liso', bisel=0.0008)
        b.caja((0, -0.0110, 0.0031), (0.0136, 0.0120, 0.0056), 'plastico_liso', 0.0008)
        for s in (1, -1):
            b.caja((s * 0.0072, -0.0120, 0.0050), (0.0018, 0.0120, 0.0080), 'plastico_liso', 0.0006, seg=1)
        c = Pieza().cil((0, -0.0160, -0.01), (0, -0.0160, 0.02), 0.0034, 'plastico_liso', bisel=0, segs=14)
        c2 = Pieza().cil((0, -0.0160, 0.0061), (0, -0.0160, 0.03), 0.0060, 'plastico_liso', bisel=0, segs=14)
        c2.caja((0, 0.0045, 0.0192), (0.0180, 0.0140, 0.0020), 'plastico_liso', 0.0004)
        colada(p, b, 'plastico_liso', 0.0009, 3, 650, c2, c)
        arandela(p, (0, -0.0160, 0.0002), (0, 0, 1), 0.0025, 0.0034, (0.0064) - (0.0002), 'zincado_amarillo', 14)
        p.tornillo((0, -0.0160, 0.0064), (0, 0, 1), 5, 0.014, 'phillips', nombre='Tornillo del sensor MAP')
        rotulo(p, 'MAP', 0.0036, 'impreso_blanco', Matrix.Translation((0, 0.0065, 0.0183)), 0.0003)
        rotulo(p, '100 kPa', 0.0022, 'impreso_blanco', Matrix.Translation((0, 0.0015, 0.0183)), 0.0003)
        zocalo(p, marco_xy((-0.0125, 0.0045, 0.0080), (0, 1, 0), (-1, 0, 0)), 0.0190, 0.0112, 0.0190, 3, nombre='sensor_map')


# ------------------------------------------------------------------ emisiones (1B)
def valvula_egr(p):
    """Válvula EGR de motor paso a paso: cuerpo de fundición entre la culata y el caño, cuatro columnas y motor."""
    y0, x0, z0 = 0.0117, 1.3040, 0.6610
    F = marco_xy((x0, y0, z0), (-1, 0, 0), (0, 1, 0))              # x local = hacia atrás, y local = arriba, z = +Y
    bo = [(1.289, 0.675), (1.319, 0.647)]
    hb = [(x0 - x, z - z0) for x, z in bo]
    with p.en(F):
        rom = redondear([(0.0230, 0.0200), (0.0080, 0.0215), (-0.0205, -0.0060), (-0.0225, -0.0200), (-0.0080, -0.0215), (0.0205, 0.0060)], 0.0055, 4)
        p.prisma(rom, 0.0010, 'junta', Matrix.Translation((0, 0, -0.0005)), bisel=0, seg=1, huecos=[circulo(0.0095, 20)])
        b = Pieza()
        b.prisma(rom, 0.0080, 'aluminio_fundido', Matrix.Translation((0, 0, 0.0040)), bisel=0.0010)
        b.cil((0, 0, 0.0040), (0, 0, 0.0480), 0.0165, 'aluminio_fundido', bisel=0.002)
        b.cil((0.0100, 0, 0.0283), (0.0410, 0, 0.0283), 0.0140, 'aluminio_fundido', bisel=0.001)
        d = V(0, 1, 0.35).normalized()                             # brida del caño, girada como en el múltiple
        b.prisma(redondear([(-0.026, -0.006), (-0.012, -0.015), (0.012, -0.015), (0.026, -0.006), (0.026, 0.006), (0.012, 0.015), (-0.012, 0.015), (-0.026, 0.006)], 0.005, 3), 0.0080, 'aluminio_fundido',
                 marco_xy((0.0378, 0, 0.0283), d, (1, 0, 0)), bisel=0.0008)
        for a in (45, 135, 225, 315):
            b.cil((*pol(0.0192, a), 0.0380), (*pol(0.0192, a), 0.0500), 0.0052, 'aluminio_fundido', bisel=0.0006)
            b.caja((*pol(0.0150, a), 0.0440), (0.0120, 0.0060, 0.0100), 'aluminio_fundido', 0.001, Matrix.Rotation(math.radians(a), 3, 'Z'), seg=1)
        c, c2, c3 = Pieza(), Pieza(), Pieza()
        for x, y in hb:
            c.cil((x, y, 0.0080), (x, y, 0.0300), 0.0070, 'aluminio', bisel=0, segs=16)
        c2.cil((0.0300, 0, 0.0283), (0.0600, 0, 0.0283), 0.0080, 'aluminio', bisel=0, segs=16)
        c3.caja((0.0418 + 0.01, 0, 0.0283), (0.0200, 0.08, 0.06), 'aluminio', 0)
        colada(p, b, 'aluminio_fundido', 0.0011, 3, 1200, c3, c2, c)
        for x, y in hb:
            p.tornillo((x, y, 0.0080), (0, 0, 1), 6, 0.022, 'brida', nombre='Perno de la válvula EGR')
        # columnas, disipador y motor paso a paso
        for a in (45, 135, 225, 315):
            q = V(*pol(0.0192, a), 0)
            p.cil(q + V(0, 0, 0.0500), q + V(0, 0, 0.0600), 0.0036, 'zincado', segs=12)
            p.tornillo(q + V(0, 0, 0.0720), (0, 0, 1), 4, 0.030, 'phillips', nombre='Tornillo del motor de la EGR (no se desarma)')
        p.torno([(0, 0.0470), (0.0130, 0.0470), (0.0130, 0.0510), (0.0090, 0.0515), (0.0090, 0.0545), (0.0130, 0.0550), (0.0130, 0.0605), (0, 0.0605)], 'aluminio_fundido', segs=18)
        ta = redondear([(-0.0178, -0.0178), (0.0178, -0.0178), (0.0178, 0.0178), (-0.0178, 0.0178)], 0.0050, 4)
        p.prisma(ta, 0.0050, 'zincado', Matrix.Translation((0, 0, 0.0625)), bisel=0.0008)
        p.prisma([(a * 0.98, b_ * 0.98) for a, b_ in ta], 0.0066, 'plastico_liso', Matrix.Translation((0, 0, 0.0685)), bisel=0.0010)
        p.torno([(0.0154, 0.0700), (0.0142, 0.0735), (0.0124, 0.0800), (0.0116, 0.0920), (0.0100, 0.0950), (0.0072, 0.0955), (0.0072, 0.1010), (0.0060, 0.1025), (0, 0.1025)], 'plastico_liso', segs=24)
        for k in range(12):
            if k in (11, 0, 1):
                continue
            p.caja((*pol(0.0154, 30 * k), 0.0735), (0.0018, 0.0022, 0.0080), 'plastico_liso', 0.0005, Matrix.Rotation(math.radians(30 * k), 3, 'Z'), seg=1)
        p.caja((0.0150, 0, 0.0805), (0.0130, 0.0136, 0.0200), 'plastico_liso', 0.0016)
        zocalo(p, marco_xy((0.0205, 0, 0.0805), (0, 0, 1), (1, 0, 0)), 0.0235, 0.0150, 0.0210, 6, filas=2, nombre='valvula_egr')
        rotulo(p, 'EGR', 0.0045, 'plastico_liso', Matrix.Translation((0, 0, 0.1025)), 0.0006)


def valvula_purga(p):
    """Válvula de purga del canister: solenoide con armadura de chapa, dos picos y soporte sobre el pleno."""
    a = V(1.1150, -0.1010, 0.7120)                                 # punta de la manguera que llega del canister (g_chasis)
    zc = 0.6920                                                    # eje del solenoide (paralelo a X)
    with p.en(marco_xy((a.x, a.y, zc), (0, 1, 0), (-1, 0, 0))):    # z local = hacia atrás, x = +Y, y = -Z... se usa simétrico
        p.torno([(0, -0.0110), (0.0085, -0.0110), (0.0098, -0.0098), (0.0098, 0.0080), (0.0088, 0.0090), (0, 0.0090)], 'plastico_liso', segs=24)
        for k in range(8):
            p.caja((*pol(0.0098, 45 * k + 22), -0.0010), (0.0014, 0.0018, 0.0150), 'plastico_liso', 0.0004, Matrix.Rotation(math.radians(45 * k + 22), 3, 'Z'), seg=1)
        p.torno([(0, 0.0090), (0.0122, 0.0090), (0.0122, 0.0106), (0.0112, 0.0110), (0.0112, 0.0350), (0.0122, 0.0354), (0.0122, 0.0370), (0, 0.0370)], 'plastico_liso', segs=22)
        p.prisma(circulo(0.0128, 28), 0.0016, 'zincado', Matrix.Translation((0, 0, 0.0100)), bisel=0.0003, seg=1)
        p.prisma(circulo(0.0128, 28), 0.0016, 'zincado', Matrix.Translation((0, 0, 0.0378)), bisel=0.0003, seg=1)
        p.cil((0, 0, 0.0380), (0, 0, 0.0402), 0.0045, 'acero', segs=14)
        for s in (1, -1):                                          # armadura en U remachada
            p.caja((s * 0.0126, 0, 0.0239), (0.0016, 0.0150, 0.0290), 'zincado', 0.0004, seg=1)
    # pico superior dentro de la manguera e inferior en el pleno, con ojal de goma
    p.torno([(0.0022, 0), (0.0045, 0), (0.0045, 0.0140), (0.0050, 0.0150), (0.0036, 0.0190), (0.0022, 0.0190)], 'plastico_liso', (a.x, a.y, zc + 0.0080), segs=14, cerrado=True)
    p.torno([(0, -0.0080), (0.0056, -0.0080), (0.0056, -0.0270), (0, -0.0270)][::-1], 'plastico_liso', (a.x, a.y, zc), segs=14)
    p.torno([(0.0050, 0), (0.0100, 0), (0.0100, 0.0050), (0.0080, 0.0070), (0.0050, 0.0070)], 'goma', (a.x, a.y, zc - 0.0260), segs=16, cerrado=True)
    d = V(-0.30, -0.42, 0.86).normalized()
    q = V(a.x - 0.0240, a.y - 0.0020, zc + 0.0060)
    p.prisma(rect(0.0130, 0.0095, 0.0025, 2), 0.0140, 'plastico_liso', marco_xy(q, (-0.80, 0.55, 0), d), bisel=0.0006, seg=1)
    zocalo(p, marco_xy(q + d * 0.0050, (-0.80, 0.55, 0), d), 0.0155, 0.0112, 0.0180, 2, 'plastico_liso', nombre='valvula_purga')


# ------------------------------------------------------------------ distribución variable (1D)
def solenoide_vvt(p):
    """Válvula de control de aceite del VVT: corredera en la tapa de distribución, solenoide de chapa y cola con conector."""
    x0, yv, zv = 1.4100, -0.4335, 0.6985                           # asiento en el cuerpo de la tapa
    ys, zs = -0.4445, 0.7015                                       # eje del solenoide, corrido hacia afuera para librar la tapa
    # corredera (dentro del cuerpo) con ventanas y filtro
    pr = [(0, 0.0)]
    for z, r in ((0.0, 0.0078), (0.0080, 0.0078), (0.0082, 0.0058), (0.0140, 0.0058), (0.0142, 0.0078), (0.0240, 0.0078), (0.0242, 0.0058), (0.0300, 0.0058), (0.0302, 0.0078), (0.0400, 0.0078), (0.0402, 0.0058), (0.0460, 0.0058), (0.0462, 0.0078), (0.0560, 0.0078)):
        pr.append((r, z))
    p.torno(pr + [(0, 0.0560)], 'acero', (x0, yv, zv), (1, 0, 0), segs=16)
    toro(p, (x0 - 0.0006, yv, zv), (1, 0, 0), 0.0096, 0.0014, 'goma')
    # placa de unión y ojal del soporte
    pl = redondear([(yv + 0.0040, zv - 0.0110), (yv + 0.0040, zv + 0.0130), (ys - 0.0118, zs + 0.0112), (ys - 0.0118, zs - 0.0112)], 0.0060, 4)
    p.prisma(pl[::-1], 0.0050, 'acero', marco_xy((x0 - 0.0046, 0, 0), (0, 1, 0), (1, 0, 0)), bisel=0.0008)
    q = V(1.4180, -0.4380, 0.6800)
    p.prisma(redondear([(-0.0175, -0.0080), (0.0070, -0.0080), (0.0070, 0.0070), (-0.0100, 0.0095), (-0.0100, 0.0270), (-0.0175, 0.0270)], [0.004, 0.006, 0.006, 0.002, 0.002, 0.002], 3), 0.0024, 'zincado', marco_xy(q + V(0, -0.0012, 0), (1, 0, 0), (0, -1, 0)), bisel=0.0004, seg=1, huecos=[circulo(0.0033, 14)])
    p.tornillo(q + V(0, -0.0025, 0), (0, -1, 0), 6, 0.020, 'tuerca_brida', par=11, nombre='Tuerca de la válvula de control de aceite')
    # bobina en su vaso de chapa, con la tapa plástica atrás
    p.torno([(0, 0.0), (0.0118, 0.0), (0.0124, 0.0008), (0.0124, 0.0040), (0.0116, 0.0046), (0.0116, 0.0058), (0.0124, 0.0064), (0.0124, 0.0400), (0.0114, 0.0412), (0, 0.0412)], 'zincado', (x0 - 0.0070, ys, zs), (-1, 0, 0), segs=24)
    p.torno([(0, 0.0408), (0.0106, 0.0408), (0.0106, 0.0440), (0.0094, 0.0455), (0, 0.0455)], 'plastico_liso', (x0 - 0.0070, ys, zs), (-1, 0, 0), segs=24)
    c = V(x0 - 0.0490, ys, zs + 0.0060)
    p.caja(c + V(0, 0, 0.0030), (0.0085, 0.0110, 0.0140), 'plastico_liso', 0.0014)
    p.torno([(0.0048, 0), (0.0048, 0.0060), (0.0036, 0.0080), (0.0030, 0.0080)], 'goma', c + V(0, 0, 0.0095), (0, 0, 1), segs=14)
    # cola con conector propio, como en la figura
    f = V(1.3450, -0.4465, 0.7570)
    d = V(-0.60, 0.08, 0.80).normalized()
    cable(p, [c + V(0, 0, 0.0130), c + V(-0.001, 0, 0.0230), f - d * 0.0180 + V(0, 0, 0.0020), f + d * 0.001], 0.0034)
    p.torno([(0, 0), (0.0052, 0), (0.0062, 0.0020), (0.0062, 0.0070), (0, 0.0070)], 'plastico_liso', f - d * 0.0020, d, segs=14)
    zocalo(p, marco_xy(f + d * 0.0040, (0, 0.2, 1), d), 0.0160, 0.0115, 0.0210, 2, 'plastico_liso', nombre='solenoide_vvt')


# ------------------------------------------------------------------ sensores del bloque y la culata (1C)
def _sensor_codo(p, M, r, prof, d_oreja, giro_oreja, sale, vias, nombre, alto=0.0190, par=10, texto='', col=0.0170, nom_perno='', gordo=0.0022):
    """Captador con anillo O, brida de una oreja, cuerpo con nervios y conector acodado. Z local sale del asiento."""
    with p.en(M):
        p.torno([(0, -prof), (r - 0.0012, -prof), (r - 0.0004, -prof + 0.0008), (r - 0.0004, -0.0075), (r - 0.0016, -0.0072), (r - 0.0016, -0.0040), (r - 0.0004, -0.0037), (r - 0.0004, 0.0004)], 'plastico_liso', segs=18)
        toro(p, (0, 0, -0.0056), (0, 0, 1), r - 0.0011, 0.0013, 'goma')
        O = Matrix.Rotation(math.radians(giro_oreja), 4, 'Z')
        oreja(p, O, d_oreja, r + (0.0062 if gordo else 0.0026), 0.0074, 0.0055, 'plastico_liso')
        with p.en(O):
            p.cil((d_oreja, 0, -col), (d_oreja, 0, -0.0001), 0.0076, 'aluminio_fundido', 0.0068, bisel=0.0003, segs=14)
            p.tornillo((d_oreja, 0, 0.0059), (0, 0, 1), 6, 0.018, 'brida', par=par, nombre=nom_perno)
        S = V(sale).normalized()
        b = Pieza()
        b.cil((0, 0, 0.0040), (0, 0, alto), r + gordo, 'plastico_liso', bisel=0.0015)
        b.esfera((0, 0, alto - 0.0040), r + gordo - 0.0002, 'plastico_liso', 16)
        q = V(0, 0, alto - 0.0060)
        w = V(0, 0, 1).cross(S).normalized()
        b.prisma(rect(0.0150, 0.0110, 0.003, 3), 0.0190, 'plastico_liso', marco_xy(q + S * 0.0080, w, S), bisel=0.0008)
        for k in range(6 if gordo else 0):
            b.caja((*pol(r + 0.0024, 60 * k + 30), 0.0085), (0.0018, 0.0020, 0.0090), 'plastico_liso', 0.0005, Matrix.Rotation(math.radians(60 * k + 30), 3, 'Z'), seg=1)
        p.fundir(b, 'plastico_liso', voxel=0.0009, suave=3, caras=380)
        zocalo(p, marco_xy(q + S * 0.0150, w if gordo else -w, S), 0.0190 if vias > 2 else 0.0160, 0.0120, 0.0200, vias, nombre=nombre)
        if texto:
            rotulo(p, texto, 0.0030, 'impreso_blanco', Matrix.Translation((0, 0, alto + r * 0.28 - 0.0001)) , 0.0003)


def sensor_ckp(p):
    """Captador del cigüeñal: frente a la corona de la punta de distribución, detrás del motor."""
    # x local = +Y del auto, y local = arriba, z = -X (hacia afuera del bloque)
    M = marco_xy((1.2800, -0.3570, 0.4000), (0, -1, 0), (-1, 0, 0))
    _sensor_codo(p, M, 0.0070, 0.0350, 0.0200, -90, (-1, -0.12, 0.25), 3, 'sensor_ckp', alto=0.0155, gordo=0.0, nom_perno='Perno del sensor CKP')


def sensor_cmp(p):
    """Captador del árbol de levas de admisión, en la punta izquierda de la culata."""
    M = marco_xy((mo.XA, 0.0090, 0.7100), (1, 0, 0), (0, 1, 0))    # y local = -Z
    _sensor_codo(p, M, 0.0080, 0.0072, 0.0205, 0, (0, -1, 0.55), 3, 'sensor_cmp', nom_perno='Perno del sensor CMP', col=0.0120)


def sensor_detonacion(p):
    """Sensor de detonación roscado en el bloque, con cola blindada y conector propio."""
    q, e = V(1.2935, -0.1550, 0.4920), V(-1, 0, 0)
    rosca(p, q + V(0.0110, 0, 0), e, 0.0040, 0.0110, segs=12)
    p.torno([(0.0040, 0), (0.0115, 0), (0.0120, 0.0006), (0.0120, 0.0024), (0.0040, 0.0024)], 'acero', q, e, segs=22)
    hexa(p, q + e * 0.0022, e, 0.0220, 0.0120, 'acero', 30)
    p.torno([(0.0100, 0.0140), (0.0104, 0.0144), (0.0104, 0.0170), (0.0092, 0.0184), (0.0080, 0.0188), (0, 0.0190)], 'plastico_liso', q, e, segs=22)
    rotulo(p, 'KNOCK', 0.0028, 'impreso_blanco', marco_xy(q + e * 0.0190, (0, -1, 0), e), 0.0003)
    s = V(-0.55, -0.35, 0.80).normalized()
    c = q + e * 0.0155
    p.torno([(0, 0.004), (0.0045, 0.004), (0.0045, 0.0130), (0.0052, 0.0136), (0.0052, 0.0152), (0.0040, 0.0162), (0.0036, 0.0220), (0.0026, 0.0225)], 'goma', c, s, segs=14)
    f, d = V(1.2350, -0.1960, 0.5900), V(-0.05, -0.10, 0.99).normalized()
    cable(p, [c + s * 0.021, c + s * 0.034, V(1.2380, -0.1880, 0.5450), f - d * 0.018, f + d * 0.001], 0.0029)
    p.torno([(0, 0), (0.0048, 0), (0.0058, 0.0020), (0.0058, 0.0080), (0, 0.0080)], 'plastico_liso', f - d * 0.0020, d, segs=14)
    zocalo(p, marco_xy(f + d * 0.0050, (0, 1, 0), d), 0.0140, 0.0108, 0.0195, 1, 'plastico_liso', nombre='sensor_detonacion')


def sensor_ect(p):
    """Sensor de temperatura del refrigerante, roscado en la tapa de salida del agua."""
    c = mo.SAL_AGUA
    e = V(-0.006, 0.002, 0.036).normalized()
    q = V(c.x - 0.010, c.y + 0.0022 + 0.018, c.z + 0.036)
    p.torno([(0, -0.0240), (0.0024, -0.0236), (0.0030, -0.0226), (0.0030, -0.0110), (0.0044, -0.0100)], 'bronce', q, e, segs=14)
    rosca(p, q - e * 0.0105, e, 0.0056, 0.0105, segs=14, mat='bronce')
    arandela(p, q, e, 0.0058, 0.0092, 0.0014, 'cobre')
    hexa(p, q + e * 0.0014, e, 0.0170, 0.0068, 'bronce', 10)
    p.torno([(0.0076, 0.0078), (0.0076, 0.0100), (0.0068, 0.0106), (0.0068, 0.0130), (0.0076, 0.0136), (0.0076, 0.0156), (0, 0.0158)], 'plastico_verde', q, e, segs=18)
    zocalo(p, marco_xy(q + e * 0.0145, (1, 0.35, 0), e), 0.0150, 0.0115, 0.0195, 2, 'plastico_verde', nombre='sensor_ect')


def sensor_maf(p):
    """Sensor de caudal y temperatura de aire: módulo plano sobre la caja, con la sonda dentro del paso de aire."""
    n, t = V(-1, 0, 1).normalized(), V(-1, 0, -1).normalized()
    q = mo.C_MAF + V(-0.026, 0.032, 0.022) + n * 0.0130
    F = marco_xy(q, t, n)                                          # x local = hacia el torpedo y abajo (conector), y = +Y o -Y
    with p.en(F):
        pl = redondear([(-0.0190, -0.0145), (0.0150, -0.0145), (0.0150, 0.0145), (-0.0190, 0.0145)], [0.004, 0.004, 0.004, 0.004], 4)
        oj = [(-0.0060, 0.0190), (0.0060, -0.0190)]
        b = Pieza()
        b.prisma(pl, 0.0040, 'plastico_liso', Matrix.Translation((0, 0, 0.0022)), bisel=0.0006)
        for x, y in oj:
            b.cil((x, y, 0.0002), (x, y, 0.0042), 0.0062, 'plastico_liso', bisel=0.0006)
            b.caja((x, y * 0.80, 0.0022), (0.0124, 0.0100, 0.0040), 'plastico_liso', 0.0006, seg=1)
        b.prisma(redondear([(-0.0170, -0.0125), (0.0140, -0.0125), (0.0140, 0.0125), (-0.0110, 0.0125), (-0.0170, 0.0070)], 0.0030, 4), 0.0110, 'plastico_liso', Matrix.Translation((0, 0, 0.0080)), bisel=0.0014)
        c = Pieza().prisma(rect(0.0200, 0.0130, 0.002, 3), 0.0016, 'plastico_liso', Matrix.Translation((0.0010, -0.0015, 0.0135)), bisel=0)
        for x, y in oj:
            c.cil((x, y, -0.01), (x, y, 0.02), 0.0030, 'plastico_liso', bisel=0, segs=12)
        p.fundir(b, 'plastico_liso', voxel=0.0009, suave=2, caras=720, cortes=c)
        p.prisma(rect(0.0196, 0.0126, 0.002, 3), 0.0008, 'etiqueta_blanca', Matrix.Translation((0.0010, -0.0015, 0.0130)), bisel=0, seg=1)
        T = Matrix.Translation((0.0010, -0.0015, 0.01345))
        rotulo(p, 'MAF / IAT', 0.0026, 'plastico_liso', T @ Matrix.Translation((0, 0.0022, 0)), 0.0002)
        rotulo(p, '12V  5 PIN', 0.0020, 'plastico_liso', T @ Matrix.Translation((0, -0.0024, 0)), 0.0002)
        for x, y in oj:
            arandela(p, (x, y, 0.0002), (0, 0, 1), 0.0022, 0.0031, (0.0046) - (0.0002), 'zincado_amarillo', 14)
            p.tornillo((x, y, 0.0046), (0, 0, 1), 4, 0.014, 'phillips', par=1.5, nombre='Tornillo del sensor MAF e IAT')
        # sonda: canal con el hilo caliente y perla del termistor
        p.caja((0, 0, -0.0165), (0.0095, 0.0130, 0.0330), 'plastico_liso', 0.0012, seg=1)
        for s in (1, -1):
            p.caja((s * 0.0038, 0, -0.0385), (0.0018, 0.0125, 0.0130), 'plastico_liso', 0.0004, seg=1)
        p.caja((0, 0, -0.0445), (0.0094, 0.0125, 0.0018), 'plastico_liso', 0.0004, seg=1)
        p.cil((-0.0030, 0, -0.0385), (0.0030, 0, -0.0385), 0.0005, 'ceramica', bisel=0, segs=8)
        zocalo(p, marco_xy((0.0130, 0, 0.0078), (0, 1, 0), (1, 0, 0)), 0.0240, 0.0112, 0.0190, 5, nombre='sensor_maf')


def sensor_presion_ac(p):
    """Transductor de presión del refrigerante, en la cañería de líquido."""
    q, e = V(1.6060, 0.4850, 0.5615), V(0, 0, 1)
    rosca(p, q - e * 0.0085, e, 0.0052, 0.0088, segs=12, mat='aluminio')
    toro(p, q + e * 0.0008, e, 0.0062, 0.0010, 'plastico_verde')
    hexa(p, q + e * 0.0016, e, 0.0200, 0.0090, 'aluminio', 15)
    p.torno([(0.0090, 0.0104), (0.0098, 0.0106), (0.0098, 0.0136), (0.0088, 0.0146), (0.0084, 0.0148), (0.0084, 0.0185), (0.0070, 0.0205), (0, 0.0206)], 'plastico_liso', q, e, segs=22)
    zocalo(p, marco_xy(q + e * 0.0190, (1, 0, 0), e), 0.0180, 0.0125, 0.0200, 3, nombre='sensor_presion_ac')


def sensor_presion_aceite(p):
    """Interruptor de presión de aceite: cuerpo hexagonal, aislador cónico y paleta agujereada (9C)."""
    q, e = V(1.4570, -0.0550, 0.4920), V(1, 0, 0)
    rosca(p, q - e * 0.0100, e, 0.0049, 0.0102, 0.0009, segs=12)
    p.torno([(0.0050, 0.0), (0.0084, 0.0004), (0.0092, 0.0014)], 'zincado', q, e, segs=18)
    hexa(p, q + e * 0.0012, e, 0.0240, 0.0085, 'zincado')
    p.torno([(0.0114, 0.0090), (0.0120, 0.0098), (0.0120, 0.0122), (0.0106, 0.0138), (0.0092, 0.0142)], 'zincado', q, e, segs=22)
    p.torno([(0.0098, 0.0136), (0.0094, 0.0160), (0.0072, 0.0225), (0.0066, 0.0236), (0, 0.0238)], 'plastico_marron', q, e, segs=18)
    pal = redondear([(-0.0036, 0), (0.0036, 0), (0.0036, 0.0085), (0.0024, 0.0110), (-0.0024, 0.0110), (-0.0036, 0.0085)], 0.0010, 2)
    p.prisma(pal, 0.0009, 'zincado', Matrix.Translation(q + e * 0.0232) @ Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, -1, 0), (0, 0, 0, 1))),
             bisel=0.0002, seg=1, huecos=[circulo(0.0013, 12, (0, 0.0070))])
    CONECTORES['sensor_presion_aceite'] = (tuple(round(x, 4) for x in q + e * 0.0342), (1, 0, 0))


# ------------------------------------------------------------------ caja de cambios (5B)
def sensor_vss(p):
    """Sensor de velocidad sobre la corona del diferencial: caña acanalada, anillo O, brida y conector (5B)."""
    e = V(-0.5, 0, 0.866).normalized()
    q = V(1.2000, 0.0840, 0.3000) + V(-0.5, 0, 0.866) * 0.0722 + e * 0.0010
    F = marco_xy(q, (0, 1, 0), e)
    with p.en(F):
        p.torno([(0, -0.0310), (0.0052, -0.0310), (0.0058, -0.0300), (0.0058, -0.0170), (0.0084, -0.0166), (0.0084, -0.0150), (0.0066, -0.0146), (0.0066, -0.0112), (0.0084, -0.0108), (0.0084, -0.0096), (0.0070, -0.0094),
                 (0.0070, -0.0064), (0.0084, -0.0062), (0.0084, 0.0002)], 'plastico_liso', segs=18)
        toro(p, (0, 0, -0.0079), (0, 0, 1), 0.0075, 0.0013, 'goma')
        oreja(p, Matrix.Identity(4), 0.0200, 0.0130, 0.0074, 0.0058, 'plastico_liso')
        p.tornillo((0.0200, 0, 0.0062), (0, 0, 1), 6, 0.018, 'brida', par=5, nombre='Perno del sensor de velocidad (VSS)')
        b = Pieza()
        b.cil((0, 0, 0.0040), (0, 0, 0.0150), 0.0098, 'plastico_liso', bisel=0.0012)
        b.prisma(rect(0.0176, 0.0135, 0.003, 3), 0.0120, 'plastico_liso', Matrix.Translation((0, 0, 0.0140)), bisel=0.0010)
        p.fundir(b, 'plastico_liso', voxel=0.0010, suave=3, caras=380)
        zocalo(p, marco_xy((0, 0, 0.0180), (1, 0, 0), (0, 0, 1)), 0.0190, 0.0140, 0.0200, 3, nombre='sensor_vss')


def interruptor_marcha_atras(p):
    """Interruptor de la luz de marcha atrás: émbolo, rosca, hexágono y cuerpo con ranuras de traba (5B)."""
    q, e = V(1.3320, 0.2050, 0.4980), V(0, 0, 1)
    p.torno([(0, -0.0290), (0.0020, -0.0288), (0.0030, -0.0278), (0.0030, -0.0250), (0.0052, -0.0246), (0.0062, -0.0130)], 'acero', q, e, segs=14)
    rosca(p, q - e * 0.0130, e, 0.0069, 0.0132, 0.0015, segs=14)
    arandela(p, q, e, 0.0070, 0.0106, 0.0015, 'cobre')
    hexa(p, q + e * 0.0015, e, 0.0220, 0.0105, 'zincado')
    p.torno([(0.0100, 0.0115), (0.0108, 0.0120), (0.0108, 0.0140), (0.0092, 0.0150), (0.0086, 0.0152), (0.0086, 0.0250), (0, 0.0252)], 'plastico_marron', q, e, segs=22)
    for k in range(10):
        with p.en(marco(q, e, 36 * k)):
            p.caja((0.0088, 0, 0.0195), (0.0014, 0.0018, 0.0085), 'plastico_marron', 0.0004, seg=1)
    zocalo(p, marco_xy(q + e * 0.0235, (0, 1, 0), e), 0.0155, 0.0125, 0.0200, 2, 'plastico_marron', nombre='interruptor_marcha_atras')


# ------------------------------------------------------------------ sondas de oxígeno (1C)
def _sonda(p, q, e, ruta, f, d, x, nombre, col):
    """Sonda calentada: rosca M18, hexágono de 22, escudo ranurado, cuerpo engarzado, cola de cuatro cables y conector."""
    e = V(e).normalized()
    arandela(p, q, e, 0.0088, 0.0118, 0.0016, 'acero')
    rosca(p, q - e * 0.0100, e, 0.0079, 0.0102, 0.0015, 'acero', 18)
    # escudo doble con ranuras (por dentro del caño)
    a = Pieza().torno([(0.0048, -0.0290), (0.0058, -0.0290), (0.0064, -0.0282), (0.0064, -0.0100), (0.0054, -0.0100), (0.0054, -0.0270), (0.0048, -0.0276)], 'escape_caliente', segs=18, cerrado=True)
    c = Pieza()
    for k in range(3):
        c.caja((0, 0, -0.0190), (0.0030, 0.03, 0.0110), 'escape_caliente', 0.0010, Matrix.Rotation(k * PI / 3, 3, 'Z'), seg=1)
    with p.en(marco(q, e)):
        p.booleana(a, c)
        p.torno([(0, -0.0290), (0.0052, -0.0290), (0.0052, -0.0284), (0, -0.0284)], 'escape_caliente', segs=14)
        p.torno([(0, -0.0262), (0.0024, -0.0256), (0.0030, -0.0240), (0.0034, -0.0100)], 'ceramica', segs=12)
    hexa(p, q + e * 0.0016, e, 0.0220, 0.0086, 'acero', 12)
    p.torno([(0.0092, 0.0098), (0.0092, 0.0118), (0.0080, 0.0124), (0.0080, 0.0132), (0.0072, 0.0140), (0.0072, 0.0290), (0.0062, 0.0300), (0.0062, 0.0318), (0.0072, 0.0328), (0.0072, 0.0400), (0.0064, 0.0412), (0.0050, 0.0414)], 'acero_pulido', q, e, segs=24)
    with p.en(marco(q, e)):                                        # respiraderos del cuerpo
        for k in range(3):
            x_, y_ = pol(0.0072, 120 * k)
            p.cil((x_ * 0.98, y_ * 0.98, 0.0240), (x_ * 1.02, y_ * 1.02, 0.0240), 0.0014, 'acero_negro', bisel=0, segs=8)
    p.torno([(0.0052, 0.0408), (0.0058, 0.0420), (0.0052, 0.0520), (0.0040, 0.0540), (0.0034, 0.0540)], 'goma', q, e, segs=14)
    d = V(d).normalized()
    pts = [q + e * 0.0530, q + e * 0.0680] + [V(r) for r in ruta] + [f - d * 0.0350, f - d * 0.0180]
    cable(p, pts, 0.0036)
    F = marco_xy(f, x, d)
    for k, m in enumerate(('cable_negro', 'cable_blanco', 'cable_blanco', col)):      # cables a la vista antes del conector
        a_ = V((k % 2 - 0.5) * 0.0060, (k // 2 - 0.5) * 0.0042, 0)
        p.tubo([f - d * 0.0205, f - d * 0.0120 + F.to_3x3() @ (a_ * 0.8), f + F.to_3x3() @ a_ + d * 0.001], 0.0011, m, segs=5, paso=0.007)
    with p.en(F):
        p.caja((0, 0, 0.0050), (0.0200, 0.0135, 0.0110), 'plastico_liso', 0.0018)
        for s in (1, -1):
            for t in (1, -1):
                p.cil((s * 0.0030, t * 0.0021, -0.0014), (s * 0.0030, t * 0.0021, 0.0010), 0.0018, 'plastico_azul', bisel=0.0003, segs=10)
        zocalo(p, Matrix.Translation((0, 0, 0.0095)), 0.0215, 0.0150, 0.0210, 4, 'plastico_liso', nombre=nombre, filas=2)


def _grampa(p, c, eje, r, base):
    """Grampa de chapa con goma: abraza el cable en c y llega hasta base."""
    c, base = V(c), V(base)
    p.torno([(r, -0.0055), (r + 0.0016, -0.0055), (r + 0.0016, 0.0055), (r, 0.0055)], 'goma', c, eje, segs=14, cerrado=True)
    p.torno([(r + 0.0015, -0.0045), (r + 0.0025, -0.0045), (r + 0.0025, 0.0045), (r + 0.0015, 0.0045)], 'zincado', c, eje, segs=14, cerrado=True)
    u = (base - c).normalized()
    p.barrido(rect(0.0090, 0.0014, 0.0004, 1), [c + u * (r + 0.0022), base], 'zincado', arriba=V(eje).cross(u))


def sonda_o2_1(p):
    """Sonda antes del catalizador: su cola sube y corre por delante de la tapa de válvulas hacia la distribución."""
    q, u = mo.P_O2[0]
    ruta = [(1.6090, -0.0480, 0.5800), (1.5980, -0.0320, 0.6500), (1.5650, -0.0360, 0.7120), (1.5200, -0.0700, 0.7420), (1.5100, -0.1300, 0.7480), (1.5090, -0.2100, 0.7480)]
    _sonda(p, q, u, ruta, V(1.5120, -0.2950, 0.7500), (0.02, -1, 0.02), (0, 0, 1), 'sonda_o2_1', 'cable_negro')
    for y in (-0.1300, -0.2100):                                   # grampas sobre el borde de la tapa
        _grampa(p, (1.5095, y, 0.7480), (0, 1, 0), 0.0034, (1.4950, y, 0.7520))


def sonda_o2_2(p):
    """Sonda después del catalizador: su cola sube entre el escape y la campana de la caja."""
    q, u = mo.P_O2[1]
    ruta = [(1.5900, -0.0560, 0.3560), (1.5700, -0.0200, 0.4100), (1.5480, -0.0080, 0.4800)]
    _sonda(p, q, u, ruta, V(1.5320, -0.0060, 0.5850), (-0.05, 0, 1), (0, 1, 0), 'sonda_o2_2', 'cable_verde')


# ------------------------------------------------------------------ pedales y líquido de frenos (4A, 5C, 4B)
def _interruptor_pedal(p, nombre, y, z, x_tope, luz, medio, x_ala, z_ala):
    """Interruptor de émbolo: cuerpo roscado con dos tuercas en su placa y conector hacia el conductor.
    x_tope: cara del brazo del pedal; luz: del cuerpo al tope; medio: del plano medio a la cara externa del soporte."""
    xp = 0.7570
    placa = redondear([(-medio - 0.0024, -0.0170), (medio + 0.0024, -0.0170), (medio + 0.0024, 0.0170), (-medio - 0.0024, 0.0170)], 0.0030, 2)
    p.prisma(placa, 0.0024, 'acero_estampado', marco_xy((xp, y, z), (0, -1, 0), (-1, 0, 0)), bisel=0, huecos=[circulo(0.0062, 12)])
    z0, z1 = z_ala
    for s in (1, -1):                                              # alas soldadas por fuera del soporte del pedal
        ala = [(xp - 0.0012, z - 0.0160), (xp + 0.0100, z - 0.0160), (x_ala, z0), (x_ala, z1), (xp + 0.0100, z + 0.0160), (xp - 0.0012, z + 0.0160)]
        p.prisma(ala, 0.0024, 'acero_estampado', marco_xy((0, y + s * (medio + 0.0012), 0), (1, 0, 0), (0, -1, 0)), bisel=0)
    q, e = V(x_tope - luz, y, z), V(-1, 0, 0)                      # punta del cuerpo; e hacia el conductor
    p.torno([(0, -luz), (0.0022, -luz), (0.0028, -luz + 0.0005), (0.0028, 0.0010)], 'plastico_blanco', q, e, segs=12)
    L = q.x - xp + 0.0085
    rosca(p, q, e, 0.0060, L, 0.0018, 'plastico_liso', 12)
    hexa(p, V(xp + 0.0056, y, z), e, 0.0160, 0.0044, 'zincado')
    hexa(p, V(xp - 0.0012, y, z), e, 0.0160, 0.0044, 'zincado', 10)
    c = V(xp - 0.0065, y, z)
    p.torno([(0, 0), (0.0088, 0), (0.0094, 0.0006), (0.0094, 0.0120), (0.0084, 0.0130), (0, 0.0130)], 'plastico_liso', c, e, segs=18)
    zocalo(p, marco_xy(c + e * 0.0125, (0, 1, 0), e), 0.0150, 0.0110, 0.0175, 2, 'plastico_liso', nombre=nombre)


def interruptor_freno(p):
    """Interruptor de la luz de freno: con el pedal suelto queda la luz "a" entre el cuerpo y el tope."""
    _interruptor_pedal(p, 'interruptor_freno', 0.4250, 0.7090, 0.7832, 0.0017, 0.0273, 0.7860, (0.7000, 0.7230))


def interruptor_embrague(p):
    """Interruptor de arranque del pedal de embrague, contra el taco de goma del brazo."""
    _interruptor_pedal(p, 'interruptor_embrague', 0.5200, 0.7000, 0.7760, 0.0015, 0.0237, 0.7900, (0.7050, 0.7180))


def interruptor_nivel_freno(p):
    """Interruptor de nivel del líquido de frenos: flotador dentro del depósito y conector al costado (4B)."""
    F = marco((0.985, 0.400, 0.820), (1, 0, 0.05))                 # mismo marco que el servofreno: x izquierda, y arriba, z adelante
    with p.en(F):
        q, e = V(0, 0.0705, 0.1440), V(0, 1, 0)
        p.torno([(0.0100, 0), (0.0112, 0.0004), (0.0112, 0.0042), (0.0104, 0.0050), (0, 0.0050)], 'plastico_natural', q, e, segs=20)
        toro(p, q + e * 0.0052, e, 0.0084, 0.0011, 'goma')
        p.torno([(0, 0.0050), (0.0100, 0.0058), (0.0100, 0.0092), (0.0090, 0.0102), (0, 0.0106)], 'plastico_liso', q, e, segs=20)
        p.caja(q + V(-0.0075, 0.0104, 0), (0.0170, 0.0100, 0.0130), 'plastico_liso', 0.0014, seg=1)
        zocalo(p, marco_xy(q + V(-0.0155, 0.0104, 0), (0, 0, 1), (-1, 0, 0)), 0.0155, 0.0110, 0.0190, 2, 'plastico_liso', nombre='interruptor_nivel_freno')
        # vástago con el imán y el flotador, dentro del líquido
        p.cil(q + e * 0.0010, q - e * 0.0250, 0.0024, 'plastico_blanco', bisel=0, segs=10)
        p.torno([(0.0030, -0.0170), (0.0072, -0.0170), (0.0072, -0.0080), (0.0030, -0.0080)], 'plastico_natural', q, e, segs=16, cerrado=True)
        p.torno([(0, -0.0255), (0.0040, -0.0255), (0.0040, -0.0240), (0, -0.0240)], 'plastico_blanco', q, e, segs=10)


PIDS = ['bobinas', 'bujias', 'inyectores', 'valvula_iac', 'valvula_egr', 'valvula_purga', 'solenoide_vvt', 'sensor_ckp', 'sensor_cmp', 'sensor_detonacion', 'sensor_ect',
        'sensor_maf', 'sensor_map', 'sensor_tp', 'sensor_vss', 'sensor_presion_ac', 'sensor_presion_aceite', 'sonda_o2_1', 'sonda_o2_2', 'interruptor_embrague', 'interruptor_freno',
        'interruptor_marcha_atras', 'interruptor_nivel_freno']


def construir():
    solo = [q for q in os.environ.get('SOLO', '').split(',') if q]
    for pid in PIDS:
        if (not solo or pid in solo) and pid in globals():
            p = Pieza(pid)
            globals()[pid](p)
            p.terminar()
    for k, (q, d) in CONECTORES.items():
        print(f'  conector {k}: {q} sale {d}')
