"""Ruedas, freno de disco delantero y suspensión delantera. Es el grupo de referencia de calidad:
los demás grupos siguen este nivel de detalle y esta forma de armar las piezas.

Fuentes: manual de taller 2B (puntal, pivote, brazo, bastidor), 4B (freno) y 2D (rueda 185/60R15).
Las formas siguen los dibujos del manual; las medidas que el manual no da son aproximadas."""
import math
from mathutils import Matrix, Vector
from comun import (Pieza, V, XF, XR, YF, YR, ZA, RR, marco, marco_xy, circulo, redondear, rect, suavizar,
                   espejar, copiar)

Y_APOYO = YF + 0.040            # cara de apoyo de la llanta en el cubo
Y_DISCO = YF - 0.012            # plano medio del disco
R_DISCO = 0.126
PI = math.pi


def pol(r, a):
    a = math.radians(a)
    return r * math.cos(a), r * math.sin(a)


# ------------------------------------------------------------------ rueda
def rueda(p):
    """Rueda en coordenadas locales: eje Z hacia afuera, z = 0 en el plano medio del neumático."""
    R = RR
    fondo = R - 0.0072

    def corona(y):                                      # abombado de la banda
        return R - 0.0022 * (abs(y) / 0.07) ** 2.6

    # carcasa: talón, flanco con cordones y fondo de los surcos
    fl = [(0.1885, 0.062), (0.1935, 0.0735), (0.2000, 0.0815), (0.2035, 0.0838), (0.2060, 0.0838), (0.2080, 0.0822),
          (0.2160, 0.0868), (0.2300, 0.0912), (0.2420, 0.0925), (0.2435, 0.0934), (0.2455, 0.0934), (0.2470, 0.0924),
          (0.2600, 0.0908), (0.2700, 0.0878), (0.2708, 0.0884), (0.2726, 0.0880), (0.2732, 0.0868), (0.2840, 0.0815),
          (0.2895, 0.0770), (fondo - 0.0025, 0.0715), (fondo, 0.066)]
    prof = [(r, -z) for r, z in fl] + [(fondo, 0.0)] + fl[::-1]
    p.torno(prof, 'goma_neumatico', segs=96)
    # banda de rodamiento: cinco filas de tacos, con surcos transversales inclinados y laminillas
    paso = 2 * PI / 62
    filas = [(-0.0735, -0.0465, 0.10, 0.22, 'h'), (-0.0385, -0.0175, 0.42, 0.10, 'm'), (-0.0095, 0.0095, 0.0, 0.0, 'c'),
             (0.0175, 0.0385, 0.42, 0.10, 'm'), (0.0465, 0.0735, 0.10, 0.22, 'h')]
    for y0, y1, incl, hueco, tipo in filas:
        n = 62 if tipo != 'c' else 31
        ps = 2 * PI / n
        for i in range(n):
            a0 = i * ps
            partes = [(0.0, 1.0 - hueco)] if tipo == 'c' else [(0.0, 0.46 - hueco / 2), (0.46 - hueco / 2 + 0.035, 1 - hueco)]
            for u0, u1 in partes:
                v, NS, NY = [], 2, 2
                for nivel in (0, 1):
                    for k in range(NS + 1):
                        for j in range(NY + 1):
                            y = y0 + (y1 - y0) * j / NY
                            sg = 1 if y0 >= 0 else -1
                            t = u0 + (u1 - u0) * k / NS
                            a = a0 + ps * t + sg * incl * ps * (j / NY - 0.5)
                            r = corona(y) if nivel else fondo - 0.0012
                            dy = 0.0
                            if nivel:                    # cantos apenas matados
                                dy = 0.0005 * ((j == 0) - (j == NY))
                                if tipo == 'h' and abs(y) > 0.07:
                                    r -= 0.0014
                            v.append((r * math.cos(a), r * math.sin(a), y + dy))
                m = (NS + 1) * (NY + 1)
                f = []

                def ix(k, j, nv):
                    return nv * m + k * (NY + 1) + j
                for k in range(NS):
                    for j in range(NY):
                        f.append((ix(k, j, 1), ix(k + 1, j, 1), ix(k + 1, j + 1, 1), ix(k, j + 1, 1)))
                    f.append((ix(k, 0, 0), ix(k + 1, 0, 0), ix(k + 1, 0, 1), ix(k, 0, 1)))
                    f.append((ix(k, NY, 1), ix(k + 1, NY, 1), ix(k + 1, NY, 0), ix(k, NY, 0)))
                for j in range(NY):
                    f.append((ix(0, j, 0), ix(0, j, 1), ix(0, j + 1, 1), ix(0, j + 1, 0)))
                    f.append((ix(NS, j, 1), ix(NS, j, 0), ix(NS, j + 1, 0), ix(NS, j + 1, 1)))
                p.agregar(v, f, 'goma_neumatico')
    # nervios del hombro
    for i in range(124):
        a = i * PI / 62
        for s in (1, -1):
            c, d = math.cos(a), math.sin(a)
            r0, z0, r1, z1 = 0.2745, 0.0862, 0.2885, 0.0782
            w = 0.0014
            v = []
            for r, z, h in ((r0, z0, 0.0009), (r1, z1, 0.0012)):
                for q, hh in ((-w, -0.001), (0, h), (w, -0.001)):
                    v.append(((r + hh * 0.5) * c - q * d, (r + hh * 0.5) * d + q * c, s * (z + hh)))
            f = [(0, 3, 4, 1), (1, 4, 5, 2)]
            p.agregar(v, f if s > 0 else [q[::-1] for q in f], 'goma_neumatico')

    # marcas del flanco (medida real del auto, sin marca comercial)
    def arco(r0, a0):
        def f(x, y):
            r = r0 + y
            a = math.radians(a0) - x / r0
            return r * math.cos(a), r * math.sin(a), 0.0905 + 0.0021 - abs(r - 0.2435) * 0.09
        return f
    for a0 in (90, 270):
        p.texto('185/60R15 84H', 0.0145, 'goma_neumatico', Matrix.Identity(4), 0.0016, deforma=arco(0.2575, a0))
        p.texto('TUBELESS   RADIAL', 0.0085, 'goma_neumatico', Matrix.Identity(4), 0.0014, deforma=arco(0.2300, a0 + 90))

    # llanta: garganta de 15 x 5 1/2 J con pestañas
    bar = [(0.1985, 0.0745), (0.2010, 0.0735), (0.2010, 0.0715), (0.1970, 0.0700), (0.1925, 0.0660), (0.1905, 0.0600), (0.1895, 0.0480),
           (0.1870, 0.0440), (0.1730, 0.0300), (0.1715, 0.0250), (0.1715, 0.0020), (0.1740, -0.0040), (0.1875, -0.0240),
           (0.1895, -0.0300), (0.1905, -0.0600), (0.1925, -0.0660), (0.1970, -0.0700), (0.2010, -0.0715), (0.2010, -0.0735),
           (0.1985, -0.0745), (0.1935, -0.0725), (0.1880, -0.0660), (0.1865, -0.0600), (0.1855, -0.0290), (0.1700, -0.0060),
           (0.1675, 0.0000), (0.1675, 0.0260), (0.1690, 0.0310), (0.1760, 0.0390), (0.1800, 0.0480), (0.1840, 0.0600), (0.1880, 0.0690), (0.1935, 0.0730)]
    p.torno(bar[::-1], 'llanta', segs=96, cerrado=True)

    # cara: seis rayos fundidos con el centro y el aro
    b = Pieza()
    b.torno([(0.030, 0.0405), (0.071, 0.0405), (0.074, 0.044), (0.074, 0.056), (0.068, 0.0655), (0.040, 0.0675), (0.030, 0.064)], 'llanta', segs=72, cerrado=True)
    b.torno([(0.1660, 0.030), (0.1760, 0.038), (0.1830, 0.056), (0.1850, 0.0655), (0.1800, 0.0675), (0.1725, 0.0610), (0.1670, 0.0500)], 'llanta', segs=96, cerrado=True)
    NR = 6
    for k in range(NR):
        a = 90 + 360 * k / NR
        with b.en(Matrix.Rotation(math.radians(a), 4, 'Z')):
            secs = []
            for t in [i / 14 for i in range(15)]:
                r = 0.055 + 0.124 * t
                w = 0.0245 - 0.0075 * math.sin(PI * min(1, t * 1.15)) + 0.0075 * max(0, t - 0.55) / 0.45
                zt = 0.0655 - 0.0085 * math.sin(PI * t) + 0.001 * t
                zb = 0.043 + 0.004 * t
                g = 0.0030 * math.sin(PI * min(1, max(0, (t - 0.12) / 0.8)))         # canal central del rayo
                s = [(-w * 1.12, zb), (w * 1.12, zb), (w * 1.05, zt - 0.007), (w * 0.86, zt - 0.0015), (w * 0.62, zt), (w * 0.40, zt - g * 0.4),
                     (0, zt - g), (-w * 0.40, zt - g * 0.4), (-w * 0.62, zt), (-w * 0.86, zt - 0.0015), (-w * 1.05, zt - 0.007)]
                secs.append([(r, y, z) for y, z in s])
            b.loft(secs, 'llanta')
    c = Pieza()
    for k in range(4):                                   # alojamientos de las tuercas (4 x 100)
        x, y = pol(0.050, 45 + 90 * k)
        c.cil((x, y, 0.0545), (x, y, 0.09), 0.0135, 'llanta', bisel=0, segs=40)
        c.cil((x, y, 0.03), (x, y, 0.09), 0.0068, 'llanta', bisel=0, segs=24)
    c.cil((0, 0, 0.0), (0, 0, 0.1), 0.0285, 'llanta', bisel=0, segs=64)
    p.fundir(b, 'llanta', voxel=0.0016, suave=5, caras=24000, cortes=c)
    # tapa central con el emblema en relieve
    p.torno([(0, 0.055), (0.0280, 0.055), (0.0295, 0.064), (0.0285, 0.0675), (0.0255, 0.0690), (0.012, 0.0700), (0, 0.0702)], 'llanta', segs=56)
    s = 0.0092
    med = [(-1.15, 0.28), (0.18, 1.32), (1.15, 0.62), (0.72, 0.30), (0.18, 0.68), (-0.32, 0.30), (1.15, -0.28 + 0.02)]
    emb = [(x * s, y * s) for x, y in [(-1.15, 0.30), (0.10, 1.30), (1.15, 0.52), (0.62, 0.14), (0.10, 0.52), (-0.18, 0.30),
                                      (1.15, -0.30), (-0.10, -1.30), (-1.15, -0.52), (-0.62, -0.14), (-0.10, -0.52), (0.18, -0.30)]]
    p.prisma(emb, 0.0016, 'acero_pulido', marco((0, 0, 0.0707)), bisel=0.0003)
    # válvula y contrapesos
    vx, vy = pol(0.171, 120)
    e = Vector((-math.cos(math.radians(120)) * 0.55, -math.sin(math.radians(120)) * 0.55, 1)).normalized()
    q = Vector((vx, vy, 0.030))
    p.cil(q, q + e * 0.012, 0.0062, 'goma', 0.0042)
    p.cil(q + e * 0.012, q + e * 0.030, 0.0038, 'goma')
    p.cil(q + e * 0.026, q + e * 0.035, 0.0044, 'plastico_liso', segs=12)
    for a, n in ((205, 5), (35, 3)):
        for i in range(n):
            x, y = pol(0.1832, a + i * 3.6)
            p.caja((x, y, -0.050), (0.0035, 0.0105, 0.018), 'zincado', 0.001, Matrix.Rotation(math.radians(a + i * 3.6), 3, 'Z'))
    for k in range(4):
        x, y = pol(0.050, 45 + 90 * k)
        p.tornillo((x, y, 0.0585), (0, 0, 1), 12, 0.02, 'tuerca_rueda', 'cromo', par=85, llave=19, nombre='Tuerca de rueda')


# ------------------------------------------------------------------ freno de disco
def disco(p):
    with p.en(marco_xy((XF, Y_DISCO, ZA), (1, 0, 0), (0, 1, 0))):
        e = 0.0085                                        # semiespesor total del disco ventilado
        for s in (1, -1):                                 # dos pistas
            z0, z1 = s * 0.0030, s * e
            pr = [(0.0745, z0), (R_DISCO - 0.001, z0), (R_DISCO, z0 + s * 0.001), (R_DISCO, z1 - s * 0.0012),
                  (R_DISCO - 0.0012, z1), (0.0800, z1), (0.0788, z1 - s * 0.0010), (0.0745, z1 - s * 0.0010)]
            p.torno(pr if s > 0 else pr[::-1], 'disco_freno', segs=96, cerrado=True)
        for k in range(36):                               # aletas de ventilación
            with p.en(Matrix.Rotation(2 * PI * k / 36, 4, 'Z')):
                p.caja((0.101, 0, 0), (0.046, 0.0042, 0.0075), 'hierro_fundido', 0.0012, seg=1)
        h = Y_APOYO - Y_DISCO                             # campana hasta la cara de apoyo de la llanta
        a = Pieza().torno([(0.0290, h - 0.0065), (0.0665, h - 0.0065), (0.0705, 0.024), (0.0745, -0.0085), (0.0800, -0.0085),
                           (0.0790, 0.0070), (0.0765, 0.026), (0.0742, h - 0.004), (0.0710, h), (0.0290, h)], 'hierro_fundido', segs=96, cerrado=True)
        c = Pieza()
        for k in range(4):
            c.cil((*pol(0.050, 45 + 90 * k), h - 0.02), (*pol(0.050, 45 + 90 * k), h + 0.02), 0.0066, 'acero', bisel=0, segs=24)
        for k in range(2):                                # roscas M8 para extraer el disco
            c.cil((*pol(0.050, 180 * k), h - 0.02), (*pol(0.050, 180 * k), h + 0.02), 0.0038, 'acero', bisel=0, segs=20)
        p.booleana(a, c)


ANG = 163                                                 # posición angular de la pinza (atrás, apenas arriba)


def mordaza(p):
    """Pinza flotante de un pistón, portapinza, pastillas, pernos guía y manguera (4B)."""
    # marco local: x radial hacia afuera, y tangencial, z hacia el lado exterior del auto
    a = math.radians(ANG)
    M = Matrix((Vector((math.cos(a), 0, math.sin(a))), Vector((math.sin(a), 0, -math.cos(a))), Vector((0, 1, 0)))).transposed().to_4x4()
    if M.determinant() < 0:
        M = Matrix((Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a))), Vector((0, 1, 0)))).transposed().to_4x4()
    M = Matrix.Translation((XF, Y_DISCO, ZA)) @ M
    with p.en(M):
        # portapinza de hierro: dos orejas al pivote y dos torres que abrazan el disco
        b = Pieza()
        for s in (1, -1):
            b.caja((0.118, s * 0.062, 0.0), (0.056, 0.024, 0.050), 'hierro_fundido', 0.005)
            b.caja((0.106, s * 0.056, -0.028), (0.044, 0.040, 0.013), 'hierro_fundido', 0.004)
            b.cil((0.092, s * 0.058, -0.036), (0.092, s * 0.058, -0.020), 0.0155, 'hierro_fundido', bisel=0.002)
            b.cil((0.139, s * 0.067, -0.024), (0.139, s * 0.067, 0.010), 0.0125, 'hierro_fundido', bisel=0.002)
        b.caja((0.122, 0, -0.030), (0.017, 0.110, 0.011), 'hierro_fundido', 0.004)
        b.caja((0.128, 0, 0.0245), (0.016, 0.126, 0.010), 'hierro_fundido', 0.004)
        c = Pieza().caja((0.110, 0, 0), (0.090, 0.200, 0.0205), 'acero', 0.0)      # paso del disco
        for s in (1, -1):
            c.cil((0.092, s * 0.058, -0.06), (0.092, s * 0.058, 0.0), 0.0060, 'acero', bisel=0, segs=24)
        c.caja((0.105, 0, 0), (0.0385, 0.101, 0.046), 'acero', 0.001)               # guías de las pastillas
        p.fundir(b, 'hierro_fundido', voxel=0.0013, suave=3, caras=7000, cortes=c)
        # cuerpo de la pinza: cilindro del pistón, puente y dedos exteriores
        b = Pieza()
        b.cil((0.103, 0, -0.060), (0.103, 0, -0.0215), 0.0325, 'hierro_fundido', bisel=0.004)
        b.cil((0.103, 0, -0.064), (0.103, 0, -0.056), 0.024, 'hierro_fundido', bisel=0.002)
        b.caja((0.1395, 0, -0.012), (0.018, 0.074, 0.076), 'hierro_fundido', 0.005)
        for s in (1, -1):
            b.caja((0.1435, s * 0.029, -0.005), (0.013, 0.012, 0.074), 'hierro_fundido', 0.004)     # nervios del puente
            b.caja((0.115, s * 0.026, 0.0290), (0.056, 0.025, 0.0115), 'hierro_fundido', 0.004)     # dedos
            b.caja((0.128, s * 0.048, -0.046), (0.022, 0.044, 0.012), 'hierro_fundido', 0.004)      # orejas de los pernos guía
            b.cil((0.139, s * 0.067, -0.052), (0.139, s * 0.067, -0.040), 0.0125, 'hierro_fundido', bisel=0.002)
        b.cil((0.083, 0.017, -0.060), (0.076, 0.026, -0.050), 0.0075, 'hierro_fundido')
        b.cil((0.128, 0.024, -0.058), (0.120, 0.018, -0.045), 0.0085, 'hierro_fundido')
        c = Pieza()
        for s in (1, -1):
            c.cil((0.139, s * 0.067, -0.08), (0.139, s * 0.067, 0.0), 0.0052, 'acero', bisel=0, segs=20)
        c.caja((0.150, 0, -0.012), (0.012, 0.026, 0.030), 'acero', 0.002)            # ventana de inspección
        c.caja((0.106, 0, 0), (0.049, 0.115, 0.0430), 'acero', 0.0)                    # disco y pastillas
        p.fundir(b, 'hierro_fundido', voxel=0.0013, suave=3, caras=9000, cortes=c)
        # pistón, guardapolvo y pastillas
        with p.parte('piston'):
            p.cano((0.103, 0, -0.030), (0.103, 0, -0.0172), 0.0255, 0.020, 'acero_pulido')
        p.fuelle((0.103, 0, -0.0235), (0.103, 0, -0.0180), 0.0265, 0.0265, 2, 'goma', prof=0.10, segs=40)
        poli = redondear([(0.0785, -0.046), (0.119, -0.052), (0.126, -0.040), (0.126, 0.040), (0.119, 0.052), (0.0785, 0.046), (0.0745, 0.0)], 0.005, 4)
        for s in (1, -1):
            with p.parte('pastilla_ext' if s > 0 else 'pastilla_int'):
                p.prisma([(x, y * 0.94) for x, y in poli], 0.0068, 'pastilla', marco((0, 0, s * 0.0121)), bisel=0.0010)
                p.prisma(poli, 0.0042, 'acero_negro', marco((0.001, 0, s * 0.0178)), bisel=0.0005)
                p.caja((0.127, 0, s * 0.0178), (0.010, 0.022, 0.0040), 'acero_negro', 0.0008)
                for t in (1, -1):                               # muelles antirruido de acero inoxidable
                    p.tubo([(0.127, t * 0.052, s * 0.0185), (0.133, t * 0.044, s * 0.0170), (0.130, t * 0.030, s * 0.0120)], 0.0009, 'acero_pulido', segs=6, paso=0.003)
                    p.caja((0.105, t * 0.0498, s * 0.0170), (0.030, 0.0012, 0.013), 'acero_pulido', 0.0003, seg=1)
        # pernos guía con sus fundas de goma
        for t in (1, -1):
            p.fuelle((0.139, t * 0.067, -0.0405), (0.139, t * 0.067, -0.0235), 0.0072, 0.0072, 4, 'goma', prof=0.28, segs=28)
            p.tornillo((0.139, t * 0.067, -0.052), (0, 0, -1), 8, 0.022, 'brida', par=26, nombre='Perno del pasador de la pinza')
            p.tornillo((0.092, t * 0.058, -0.036), (0, 0, -1), 12, 0.030, 'brida', par=85, nombre='Perno del portapinza')
        # purgador con capuchón
        q, e = V(0.128, 0.024, -0.058), V(0.35, 0.25, -0.9).normalized()
        p.cil(q, q + e * 0.007, 0.0055, 'zincado_amarillo', segs=6)
        p.cil(q + e * 0.007, q + e * 0.018, 0.0028, 'zincado_amarillo')
        p.cil(q + e * 0.009, q + e * 0.022, 0.0050, 'goma', 0.0042, bisel=0.001)
        # manguera: racor banjo, arandelas de cobre y perno hueco
        r0 = V(0.103, 0, -0.064)
        for z in (0.0, -0.0098):
            p.cano(r0 + V(0, 0, z), r0 + V(0, 0, z - 0.0012), 0.0085, 0.0052, 'cobre')
        p.cano(r0 + V(0, 0, -0.0012), r0 + V(0, 0, -0.0098), 0.0095, 0.0052, 'zincado')
        p.tornillo(r0 + V(0, 0, -0.0110), (0, 0, -1), 10, 0.022, 'hex', par=23, nombre='Perno de unión de la manguera')
        n = V(math.cos(math.radians(25)), math.sin(math.radians(25)) * (1 if M.to_3x3().col[1].z > 0 else -1), 0)
        p1 = M @ (r0 + n * 0.009 + V(0, 0, -0.0055))
        p2 = M @ (r0 + n * 0.030 + V(0, 0, -0.0055))
    p.cil(p1, p2, 0.0052, 'zincado')
    p.cil(p1 + (p2 - p1) * 0.45, p2 + (p2 - p1) * 0.45, 0.0072, 'zincado')
    fin = V(XF - 0.075, YF - 0.225, 0.640)
    d = (p2 - p1).normalized()
    ruta = [p2, p2 + d * 0.030, V(XF - 0.135, YF - 0.115, 0.455), V(XF - 0.100, YF - 0.165, 0.555), fin]
    p.tubo(ruta, 0.0054, 'goma_manguera', segs=14, paso=0.006)
    p.cil(fin + V(0.003, -0.004, -0.018), fin + V(0.004, -0.004, 0.010), 0.0075, 'zincado')
    p.prisma(rect(0.034, 0.026, 0.004), 0.002, 'acero_negro', marco(fin + V(0.004, -0.004, 0.011), (0.1, 0, 1)))
    p.cil(fin + V(0.004, -0.004, 0.012), fin + V(0.005, -0.005, 0.026), 0.0055, 'zincado', segs=6)


# ------------------------------------------------------------------ puntal, pivote y cubo
P_BASE = V(XF + 0.008, YF - 0.137, 0.388)
P_TOPE = V(XF + 0.035, 0.520, 0.872)
P_ROT = V(XF - 0.005, 0.605, 0.158)                       # centro de la rótula inferior
P_DIR = V(XF - 0.115, 0.548, 0.335)                       # rótula de la barra de dirección (la usa la cremallera)
P_BIE = V(XF - 0.030, 0.5650, 0.5050)                     # bieleta de la estabilizadora en el puntal


def amortiguador(p):
    eje = (P_TOPE - P_BASE).normalized()
    F = marco_xy(P_BASE, (1, 0, 0), eje)                   # x adelante, z a lo largo del puntal
    with p.en(F):
        # tubo, collarín y vástago
        p.torno([(0, -0.045), (0.0255, -0.045), (0.0262, -0.043), (0.0262, 0.262), (0.0255, 0.265), (0.0225, 0.268), (0.0125, 0.268), (0.0115, 0.262)],
                'amortiguador', segs=48, red=0.0008)
        with p.parte('arriba'):
            p.torno([(0.0112, 0.262), (0.0112, 0.470), (0.0100, 0.472), (0.0080, 0.474), (0.0080, 0.500), (0, 0.500)], 'acero_pulido', segs=28)
        # soporte en U soldado: abraza el tubo y toma al pivote con dos bulones (cabeza adelante)
        y1 = 0.060                                         # +Y local apunta hacia la rueda o al revés según el marco
        sg = 1 if (F.to_3x3() @ V(0, 1, 0)).y > 0 else -1
        for s in (1, -1):
            pol_ = redondear([(-0.048, -0.030), (-0.048, 0.062), (0.058, 0.055), (0.060, -0.040)], 0.012, 5)
            hu = [circulo(0.0066, 20, (0.040, 0.030)), circulo(0.0066, 20, (0.040, -0.018))]
            p.prisma([(sg * a, b) for a, b in pol_], 0.0036, 'amortiguador',
                     Matrix.Translation((s * 0.0240, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), bisel=0.0009,
                     huecos=[[(sg * a, b) for a, b in h] for h in hu])
            for zz in (0.062, -0.030):                     # cordones de soldadura
                p.tubo([(s * 0.0255, sg * -0.010, zz * 0.96), (s * 0.0262, 0, zz * 0.96), (s * 0.0255, sg * 0.010, zz * 0.96)], 0.0016, 'amortiguador', segs=6, paso=0.004)
        p.prisma(redondear([(-0.0258, -0.046), (0.0258, -0.046), (0.0258, 0.046), (-0.0258, 0.046)], 0.004), 0.0036, 'amortiguador',
                 marco((0, -sg * 0.0290, 0.016), (0, 1, 0)), bisel=0.0009)
        for zz in (0.030, -0.018):
            q = (0.0258, sg * 0.040, zz)
            p.tornillo(q, (1, 0, 0), 12, 0.064, 'brida', nombre='Perno del soporte del puntal')
            p.tornillo((-0.0258, sg * 0.040, zz), (-1, 0, 0), 12, 0.01, 'tuerca_brida', par=105, nombre='Tuerca del soporte del puntal')
        # platillo inferior, resorte, platillo superior, tope de goma y guardapolvo
        p.torno([(0.0262, 0.196), (0.0300, 0.196), (0.0345, 0.208), (0.0560, 0.209), (0.0665, 0.203), (0.0800, 0.204), (0.0845, 0.209),
                 (0.0870, 0.2215), (0.0852, 0.2218), (0.0828, 0.211), (0.0795, 0.2065), (0.0670, 0.2055), (0.0568, 0.2115), (0.0335, 0.2105), (0.0285, 0.2000), (0.0262, 0.2000)],
                'acero_negro', segs=64)
        p.torno([(0.0600, 0.2085), (0.0790, 0.2085), (0.0790, 0.2110), (0.0600, 0.2110)], 'goma', segs=56, cerrado=True)
        with p.parte('resorte'):
            p.resorte((0, 0, 0.2110), (0, 0, 0.4290), lambda t: 0.0695 - 0.0075 * max(0, (t - 0.82) / 0.18) - 0.004 * max(0, (0.12 - t) / 0.12), 0.0058, 5.3, 'resorte_azul', segs=14)
        with p.parte('arriba'):
            p.torno([(0.0785, 0.4240), (0.0800, 0.4245), (0.0800, 0.4300), (0.0760, 0.4355), (0.0560, 0.4365), (0.0480, 0.4440), (0.0300, 0.4500), (0.0140, 0.4500), (0.0140, 0.4480),
                     (0.0290, 0.4480), (0.0465, 0.4420), (0.0550, 0.4345), (0.0750, 0.4335), (0.0780, 0.4295)], 'acero_negro', segs=64, cerrado=True)
            p.torno([(0.0118, 0.386), (0.0205, 0.386), (0.0235, 0.392), (0.0225, 0.400), (0.0260, 0.408), (0.0245, 0.418), (0.0285, 0.428), (0.0285, 0.447), (0.0118, 0.447)],
                    'plastico_amarillo', segs=36, cerrado=True)
        with p.parte('fuelle'):
            p.fuelle((0, 0, 0.272), (0, 0, 0.440), 0.0300, 0.0335, 9, 'goma', prof=0.16, segs=40)
        # rodamiento del puntal, copela de goma con alma de acero, tuercas y tapa
        with p.parte('arriba'):
            p.torno([(0.0300, 0.4505), (0.0480, 0.4470), (0.0510, 0.4500), (0.0510, 0.4570), (0.0480, 0.4600), (0.0300, 0.4600)], 'plastico_liso', segs=56, cerrado=True, red=0.0012)
            p.torno([(0.0085, 0.4600), (0.0600, 0.4560), (0.0680, 0.4500), (0.0735, 0.4500), (0.0755, 0.4530), (0.0700, 0.4680), (0.0560, 0.4790), (0.0300, 0.4835), (0.0085, 0.4835)],
                    'goma', segs=64, cerrado=True, red=0.002)
            p.torno([(0.0085, 0.4835), (0.0290, 0.4835), (0.0300, 0.4850), (0.0285, 0.4865), (0.0085, 0.4865)], 'zincado', segs=40, cerrado=True)
            p.tornillo((0, 0, 0.4865), (0, 0, 1), 12, 0.02, 'tuerca_brida', par=50, nombre='Tuerca del puntal')
            for k in range(3):                                 # aletas de la copela
                with p.en(Matrix.Rotation(2 * PI * k / 3, 4, 'Z')):
                    p.caja((0.066, 0, 0.4600), (0.024, 0.020, 0.010), 'goma', 0.003)
    # ménsula de la bieleta y del flexible, soldadas al tubo
    q = P_BASE + eje * ((P_BIE - P_BASE).dot(eje))
    d = (P_BIE - q).normalized()
    p.prisma(redondear([(-0.013, 0.018), (0.013, 0.018), (0.013, 0.047), (-0.013, 0.047)], 0.006), 0.0045, 'amortiguador',
             marco_xy(q, eje, d.cross(eje)) @ Matrix.Identity(4), bisel=0.0008)
    pivote(p)


def pivote(p):
    """Pivote (mangueta) de fundición nodular, cubo con espárragos, rodamiento y chapa guardapolvo."""
    b = Pieza()
    b.cil((XF, YF - 0.108, ZA), (XF, YF - 0.056, ZA), 0.0475, 'hierro_fundido', bisel=0.003)
    eje = (P_TOPE - P_BASE).normalized()
    F = marco_xy(P_BASE, (1, 0, 0), eje)
    sg = 1 if (F.to_3x3() @ V(0, 1, 0)).y > 0 else -1
    a1, a2 = F @ V(0, sg * 0.040, 0.030), F @ V(0, sg * 0.040, -0.018)
    for a in (a1, a2):
        b.cil(a - V(0.0215, 0, 0), a + V(0.0215, 0, 0), 0.0155, 'hierro_fundido', bisel=0.001)
    c0 = V(XF, YF - 0.082, ZA)

    def brazo(pts, r0, r1, aplast=1.0):
        c = suavizar(pts, 0.008)
        per = [(x, y * aplast) for x, y in circulo(1, 14)]
        b.barrido(per, c, 'hierro_fundido', escala=lambda t: r0 + (r1 - r0) * t)
    for s in (1, -1):
        brazo([c0 + V(s * 0.026, 0, 0.022), (c0 + a2) / 2 + V(s * 0.018, 0.002, 0), a2 + V(s * 0.010, 0, 0)], 0.017, 0.0125)
    b.caja((a1 + a2) / 2 + V(0, 0.002, 0), (0.043, 0.020, 0.060), 'hierro_fundido', 0.004)
    brazo([c0 + V(0, 0, -0.030), V(XF - 0.003, YF - 0.100, 0.205), P_ROT + V(0, 0.002, 0.030)], 0.024, 0.0165)
    b.cil(P_ROT + V(0, 0, 0.018), P_ROT + V(0, 0, 0.045), 0.0170, 'hierro_fundido', bisel=0.002)
    brazo([c0 + V(-0.036, -0.008, 0.004), V(XF - 0.075, YF - 0.150, ZA + 0.018), P_DIR + V(0.004, 0.0, 0.006)], 0.017, 0.0120)
    b.cil(P_DIR + V(0, 0, -0.012), P_DIR + V(0, 0, 0.014), 0.0140, 'hierro_fundido', bisel=0.0015)
    # orejas del portapinza
    a = math.radians(ANG)
    ux, ut = V(math.cos(a), 0, math.sin(a)), V(-math.sin(a), 0, math.cos(a))
    for s in (1, -1):
        q = V(XF, Y_DISCO - 0.036, ZA) + ux * 0.092 + ut * (s * 0.058)
        b.cil(q + V(0, -0.016, 0), q, 0.0150, 'hierro_fundido', bisel=0.0015)
        brazo([c0 + ux * 0.034 + ut * (s * 0.016) + V(0, 0.006, 0), (c0 + q) / 2 + ux * 0.010, q + V(0, -0.009, 0) - ux * 0.004], 0.016, 0.0115)
    c = Pieza()
    c.cil((XF, YF - 0.2, ZA), (XF, YF, ZA), 0.0370, 'acero', bisel=0, segs=64)
    c.cil((XF, YF - 0.069, ZA), (XF, YF, ZA), 0.0385, 'acero', bisel=0, segs=64)
    for q in (a1, a2):
        c.cil(q - V(0.05, 0, 0), q + V(0.05, 0, 0), 0.0064, 'acero', bisel=0, segs=20)
    c.cil(P_DIR + V(0, 0, -0.05), P_DIR + V(0, 0, 0.05), 0.0062, 'acero', bisel=0, segs=20)
    p.fundir(b, 'hierro_fundido', voxel=0.0020, suave=5, caras=16000, cortes=c)
    with p.en(marco_xy((XF, 0, ZA), (1, 0, 0), (0, 1, 0))):
        # rodamiento de bolas de doble hilera con sus sellos y el anillo elástico
        y0 = YF - 0.1055
        p.cano((0, 0, y0), (0, 0, y0 + 0.034), 0.0368, 0.0315, 'acero_pulido')
        p.cano((0, 0, y0), (0, 0, y0 + 0.034), 0.0250, 0.0195, 'acero_pulido')
        for z in (y0 + 0.0015, y0 + 0.0325):
            p.cano((0, 0, z - 0.001), (0, 0, z + 0.001), 0.0315, 0.0250, 'goma')
        p.torno([(0.0345, y0 + 0.0355), (0.0384, y0 + 0.0355), (0.0384, y0 + 0.0372), (0.0345, y0 + 0.0372)], 'acero_negro', segs=48, a0=100, a1=440 - 20, cerrado=True)
        # cubo con plato para el disco y espárragos
        h = Y_APOYO - 0.0068
        a = Pieza().torno([(0.0135, YF - 0.100), (0.0192, YF - 0.100), (0.0192, YF - 0.0660), (0.0290, YF - 0.0640), (0.0330, YF - 0.0380), (0.0390, h - 0.0140), (0.0655, h - 0.0110),
                           (0.0665, h - 0.0100), (0.0665, h - 0.0010), (0.0655, h), (0.0288, h), (0.0283, h + 0.0170), (0.0270, h + 0.0185), (0.0225, h + 0.0185), (0.0215, h - 0.0020),
                           (0.0135, h - 0.0020)], 'acero', segs=72, cerrado=True)
        c = Pieza()
        for k in range(4):
            c.cil((*pol(0.0665, 90 * k), h - 0.03), (*pol(0.0665, 90 * k), h + 0.03), 0.0130, 'acero', bisel=0, segs=28)
            c.cil((*pol(0.045, 90 * k + 0), h - 0.03), (*pol(0.045, 90 * k), h + 0.03), 0.0042, 'acero', bisel=0, segs=16)
        p.booleana(a, c, bisel=0.0005, seg=1)
        for k in range(4):
            x, y = pol(0.050, 45 + 90 * k)
            p.cil((x, y, h - 0.016), (x, y, h - 0.0105), 0.0085, 'acero_negro')
            pr = [(0, h), (0.0059, h)]
            for i in range(14):
                pr += [(0.0060, h + 0.0095 + i * 0.0016), (0.0053, h + 0.0103 + i * 0.0016)]
            pr += [(0.0048, h + 0.0330), (0, h + 0.0335)]
            p.torno(pr, 'zincado', (x, y, 0), segs=20)
        p.tornillo((0, 0, h - 0.0020), (0, 0, 1), 20, 0.02, 'tuerca_brida', par=175, nombre='Tuerca del eje propulsor (se reemplaza)')
        # chapa guardapolvo del disco
        z = Y_DISCO - 0.0200
        zona = [math.radians(t) for t in range(-140, 131, 6)]
        off = math.radians(180 - ANG) if False else 0
        ext = [(0.127 * math.cos(t + off), -0.127 * math.sin(t + off)) for t in zona]
        # el hueco de la pinza queda atrás (x < 0)
        inn = [(0.055 * math.cos(t), 0.055 * math.sin(t)) for t in [2 * PI * i / 40 for i in range(40)]]
        cierre = [(-0.055, -0.066), (-0.060, 0.0), (-0.052, 0.066)]
        p.prisma(ext + cierre[::-1] if ext[-1][1] > 0 else ext + cierre, 0.0010, 'acero_estampado', marco((0, 0, z)), bisel=0.0003, seg=1, huecos=[inn])
        p.torno([(0.1262, z), (0.1275, z), (0.1285, z + 0.0065), (0.1272, z + 0.0065)], 'acero_estampado', segs=72, a0=-130, a1=140, cerrado=True)


# ------------------------------------------------------------------ brazo, estabilizadora y bastidor
B_DEL = V(XF + 0.030, 0.330, 0.190)                       # buje delantero (eje X... atornillado al bastidor)
B_TRA = V(XF - 0.240, 0.360, 0.196)                       # buje trasero (vertical)


def brazo_inf(p):
    """Brazo de chapa estampada en forma de L, con pestañas, bujes de goma y rótula."""
    n = ((B_TRA - B_DEL).cross(P_ROT + V(0, 0, 0.012) - B_DEL)).normalized()
    if n.z < 0:
        n = -n
    F = marco_xy(B_DEL, (1, 0, 0), n)
    Fi = F.inverted()
    r, t = Fi @ (P_ROT + V(0, 0, 0.012)), Fi @ B_TRA
    con = [(0.030, -0.018), (0.034, 0.030), (0.024, 0.120), (r.x + 0.030, r.y - 0.040), (r.x + 0.028, r.y + 0.020), (r.x - 0.026, r.y + 0.022),
           (r.x - 0.040, r.y - 0.030), (-0.070, 0.150), (-0.120, 0.098), (t.x + 0.030, t.y + 0.036), (t.x - 0.030, t.y + 0.026), (t.x - 0.032, t.y - 0.026),
           (t.x + 0.030, t.y - 0.032), (-0.115, 0.030), (-0.055, 0.020), (-0.030, -0.018)]
    con = redondear(con, 0.022, 7)
    a = Pieza().prisma(con, 0.026, 'acero_negro', F, bisel=0.004, seg=3)
    # vaciado inferior: queda chapa de 3,5 mm con pestaña perimetral
    from mathutils import geometry  # noqa: F401
    cx = sum(q[0] for q in con) / len(con)
    cu = Pieza().prisma(con, 0.026, 'acero_negro', F @ Matrix.Translation((0, 0, -0.0035)), bisel=0.0)
    ins = _encoger(con, 0.0036)
    cu = Pieza().prisma(ins, 0.026, 'acero_negro', F @ Matrix.Translation((0, 0, -0.0036)), bisel=0.003)
    hu = Pieza()
    hu.cil(F @ V(-0.045, 0.082, -0.05), F @ V(-0.045, 0.082, 0.05), 0.0165, 'acero_negro', bisel=0)
    hu.cil(F @ V(0.000, 0.150, -0.05), F @ V(0.000, 0.150, 0.05), 0.0110, 'acero_negro', bisel=0)
    hu.cil(F @ V(-0.150, t.y * 0.5 + 0.030, -0.05), F @ V(-0.150, t.y * 0.5 + 0.030, 0.05), 0.0100, 'acero_negro', bisel=0)
    p.booleana(a, cu, hu, bisel=0.0008, seg=2)
    for x, y, rr in ((-0.045, 0.082, 0.0165), (0.000, 0.150, 0.0110)):               # bordes embutidos de los alivianos
        with p.en(F):
            p.torno([(rr - 0.0015, 0.004), (rr + 0.0035, 0.0125), (rr + 0.0035, 0.0142), (rr - 0.0002, 0.0138), (rr - 0.0030, 0.0045)], 'acero_negro', (x, y, 0), segs=32, cerrado=True)
    # buje delantero (eje longitudinal) y trasero (eje vertical)
    p.cano(B_DEL - V(0.024, 0, 0), B_DEL + V(0.024, 0, 0), 0.0215, 0.0190, 'acero_negro')
    p.torno([(0.0095, -0.026), (0.0165, -0.026), (0.0185, -0.021), (0.0185, 0.021), (0.0165, 0.026), (0.0095, 0.026)], 'goma', B_DEL, (1, 0, 0), segs=36, cerrado=True)
    p.cano(B_DEL - V(0.029, 0, 0), B_DEL + V(0.029, 0, 0), 0.0098, 0.0064, 'zincado')
    p.tornillo(B_DEL + V(0.031, 0, 0), (1, 0, 0), 12, 0.075, 'brida', par=170, nombre='Perno de montaje del brazo')
    p.cano(B_TRA - V(0, 0, 0.022), B_TRA + V(0, 0, 0.022), 0.0305, 0.0280, 'acero_negro')
    p.torno([(0.0105, -0.026), (0.0240, -0.026), (0.0275, -0.020), (0.0275, 0.020), (0.0240, 0.026), (0.0105, 0.026)], 'goma', B_TRA, segs=40, cerrado=True)
    p.cano(B_TRA - V(0, 0, 0.030), B_TRA + V(0, 0, 0.030), 0.0108, 0.0066, 'zincado')
    p.tornillo(B_TRA - V(0, 0, 0.0305), (0, 0, -1), 12, 0.080, 'brida', par=170, nombre='Perno de montaje del brazo')
    # rótula: carcasa remachada, guardapolvo y perno con tuerca castillo
    p.torno([(0, -0.024), (0.0140, -0.024), (0.0195, -0.020), (0.0215, -0.006), (0.0215, 0.006), (0.0170, 0.010), (0.0130, 0.0115), (0, 0.0115)], 'acero_negro', P_ROT + V(0, 0, 0.006), segs=40, red=0.0015)
    p.torno([(0.0135, 0.0100), (0.0205, 0.0110), (0.0215, 0.0150), (0.0165, 0.0210), (0.0110, 0.0240), (0.0085, 0.0240)], 'goma', P_ROT + V(0, 0, 0.004), segs=36)
    p.cil(P_ROT + V(0, 0, 0.012), P_ROT + V(0, 0, 0.050), 0.0080, 'zincado', 0.0062)
    p.tornillo(P_ROT + V(0, 0, 0.045), (0, 0, 1), 12, 0.02, 'tuerca_brida', par=60, nombre='Tuerca de la rótula (se reemplaza)')


def _encoger(poli, d):
    """Corre un polígono hacia adentro una distancia d (bisectrices)."""
    n = len(poli)
    ar = sum(poli[i][0] * poli[(i + 1) % n][1] - poli[(i + 1) % n][0] * poli[i][1] for i in range(n))
    s = 1 if ar > 0 else -1
    out = []
    for i in range(n):
        a, b, c = V(*poli[i - 1]), V(*poli[i]), V(*poli[(i + 1) % n])
        e1, e2 = (b - a), (c - b)
        if e1.length < 1e-9 or e2.length < 1e-9:
            continue
        e1, e2 = e1.normalized(), e2.normalized()
        m = V(-e1.y - e2.y, e1.x + e2.x) * s
        if m.length < 1e-6:
            continue
        m.normalize()
        k = 1 / max(0.5, m.dot(V(-e1.y, e1.x) * s))
        q = b + m * d * k
        out.append((q.x, q.y))
    return out


def estabilizadora(p):
    x0 = XF - 0.190
    pts = [(XF - 0.045, 0.578, 0.330), (XF - 0.085, 0.570, 0.300), (XF - 0.150, 0.535, 0.262), (x0, 0.430, 0.257), (x0, 0.330, 0.256), (x0, 0.0, 0.256)]
    pts = pts + [(x, -y, z) for x, y, z in pts[-2::-1]]
    c = suavizar(pts, 0.012)
    p.barrido(circulo(0.0105, 20), c, 'acero_negro')
    for s in (1, -1):
        # punta aplastada con ojal
        q = V(XF - 0.045, s * 0.578, 0.330)
        d = V(0.8, s * 0.12, 0.60).normalized()
        p.prisma(redondear([(-0.012, -0.013), (0.034, -0.013), (0.034, 0.013), (-0.012, 0.013)], 0.0125, 6), 0.0065, 'acero_negro', marco_xy(q, d, (0, s, 0)),
                 bisel=0.0012, huecos=[circulo(0.0052, 18, (0.021, 0))])
        oj = q + d * 0.021
        # buje de goma y abrazadera con dos pernos
        b = V(x0, s * 0.300, 0.256)
        a = Pieza().prisma(redondear([(-0.019, -0.017), (0.019, -0.017), (0.019, 0.010), (0.010, 0.021), (-0.010, 0.021), (-0.019, 0.010)], 0.007, 5), 0.036, 'goma', marco_xy(b, (1, 0, 0), (0, 1, 0)), bisel=0.002)
        p.sumar(a)
        for k in range(1):
            per = redondear([(-0.040, 0.019), (-0.0225, 0.019), (-0.0215, -0.012), (-0.011, -0.0245), (0.011, -0.0245), (0.0215, -0.012), (0.0225, 0.019), (0.040, 0.019),
                             (0.040, 0.0160), (0.0245, 0.0160), (0.0240, -0.0135), (0.0125, -0.0270), (-0.0125, -0.0270), (-0.0240, -0.0135), (-0.0245, 0.0160), (-0.040, 0.0160)], 0.0012, 2)
            # la abrazadera apoya en el bastidor (abajo): se dibuja con el arco hacia arriba
            p.prisma([(x, y) for x, y in per], 0.024, 'zincado', Matrix.Translation(b) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))), bisel=0.0005)
        for t in (1, -1):
            p.tornillo(b + V(t * 0.032, 0, -0.0160), (0, 0, 1), 8, 0.022, 'brida', par=23, nombre='Perno del soporte de la estabilizadora')
        # bieleta con dos rótulas
        up = V(P_BIE.x, s * P_BIE.y, P_BIE.z)
        lo = oj + V(0, -s * 0.020, 0.0)
        hi = up + V(-0.002, -s * 0.0, 0)
        p.cil(lo, hi, 0.0052, 'zincado')
        for q2, sal in ((lo, V(0, s, 0)), (hi, V(0.0, s, 0))):
            p.esfera(q2, 0.0118, 'acero_negro', 24, (1, 0.9, 1))
            p.fuelle(q2 + sal * 0.008, q2 + sal * 0.0165, 0.0095, 0.0068, 2, 'goma', prof=0.25, segs=24)
            p.cil(q2, q2 + sal * 0.031, 0.0049, 'zincado')
            p.tornillo(q2 + sal * 0.0245, sal, 10, 0.02, 'tuerca_brida', par=50, nombre='Tuerca de la bieleta (se reemplaza)')


def bastidor(p):
    """Bastidor auxiliar: caja estampada en mariposa con brazos hacia los soportes delanteros."""
    z = 0.212
    con = [(-0.075, 0.0), (-0.072, 0.180), (-0.095, 0.300), (-0.098, 0.420), (-0.060, 0.462), (0.000, 0.455), (0.060, 0.430), (0.150, 0.402), (0.235, 0.398), (0.262, 0.420),
           (0.300, 0.440), (0.330, 0.415), (0.318, 0.372), (0.250, 0.340), (0.150, 0.300), (0.085, 0.235), (0.062, 0.120), (0.058, 0.0)]
    con = con + [(x, -y) for x, y in con[-2:0:-1]]
    con = redondear(con, 0.025, 5)
    F = marco((XF - 0.215, 0, z))
    a = Pieza().prisma(con, 0.046, 'acero_negro', F, bisel=0.010, seg=4)
    c = Pieza().prisma(_encoger(con, 0.0035), 0.046, 'acero_negro', F @ Matrix.Translation((0, 0, -0.0045)), bisel=0.007, seg=2)
    h = Pieza()
    for s in (1, -1):
        for x, y, r in ((0.000, 0.120, 0.026), (-0.012, 0.225, 0.020), (0.110, 0.330, 0.015), (0.200, 0.366, 0.012)):
            h.cil(F @ V(x, s * y, -0.05), F @ V(x, s * y, 0.05), r, 'acero_negro', bisel=0, segs=32)
    p.booleana(a, c, h, bisel=0.0010, seg=2)
    p.prisma(_encoger(con, -0.009), 0.0030, 'acero_negro', F @ Matrix.Translation((0, 0, -0.0225)), bisel=0.0008, huecos=[_encoger(con, 0.004)])   # pestaña soldada
    for s in (1, -1):
        for x, y in ((-0.060, 0.430), (0.300, 0.408)):     # cuatro puntos de fijación a la carrocería
            q = F @ V(x, s * y, 0)
            p.cano(q + V(0, 0, -0.026), q + V(0, 0, 0.034), 0.0170, 0.0085, 'acero_negro')
            p.torno([(0.0085, 0.030), (0.030, 0.030), (0.030, 0.034), (0.0085, 0.034)], 'zincado', q, segs=36, cerrado=True)
            p.tornillo(q + V(0, 0, -0.0265), (0, 0, -1), 14, 0.085, 'brida', par=150, nombre='Perno del bastidor de la suspensión')
        # orejas del buje delantero del brazo
        q = V(B_DEL.x, s * B_DEL.y, B_DEL.z)
        for d in (1, -1):
            p.prisma(redondear([(-0.026, -0.022), (0.026, -0.022), (0.026, 0.020), (0.012, 0.034), (-0.012, 0.034), (-0.026, 0.020)], 0.008), 0.0040, 'acero_negro',
                     marco_xy(q + V(d * 0.0315 - 0.0, 0, 0.004), (0, 1, 0), (1, 0, 0)), bisel=0.0008, huecos=[circulo(0.0070, 20, (0, -0.004))])
        p.caja(q + V(0, -s * 0.029, 0.010), (0.067, 0.006, 0.050), 'acero_negro', 0.002)
        # asiento del buje trasero
        q = V(B_TRA.x, s * B_TRA.y, B_TRA.z)
        p.torno([(0.012, 0.031), (0.036, 0.031), (0.036, 0.035), (0.012, 0.035)], 'acero_negro', q, segs=36, cerrado=True)
    # soporte del motor trasero y apoyo de la cremallera
    for s in (1, -1):
        p.cil((XF - 0.150, s * 0.200, z + 0.018), (XF - 0.150, s * 0.200, 0.318), 0.0140, 'acero_negro', 0.0125)
        p.torno([(0.0125, 0.0), (0.021, 0.0), (0.0150, 0.010)], 'acero_negro', (XF - 0.150, s * 0.200, z + 0.0225), segs=28)


def construir():
    p = Pieza('rueda_del_izq')
    with p.en(marco_xy((XF, YF, ZA), (1, 0, 0), (0, 1, 0))):
        rueda(p)
    r = p.terminar()
    # las otras tres comparten la malla (giradas, no espejadas: el texto del flanco se lee bien)
    for pid, x, y, giro in (('rueda_tra_izq', XR, YR, 0), ('rueda_del_der', XF, -YF, PI), ('rueda_tra_der', XR, -YR, PI)):
        copiar(r, pid, Matrix.Translation((x, y, ZA)) @ Matrix.Rotation(giro, 4, 'Z') @ Matrix.Translation((-XF, -YF, -ZA)))
    for f, a in ((disco, 'disco'), (mordaza, 'mordaza'), (amortiguador, 'amortiguador_del'), (brazo_inf, 'brazo')):
        p = Pieza(a + '_izq')
        f(p)
        espejar(p.terminar(), a + '_der')
    for f in (estabilizadora, bastidor):
        p = Pieza(f.__name__)
        f(p)
        p.terminar()
