"""Bastidor autoportante: piso, túnel, torpedo, torres, largueros, pasaruedas, parantes y refuerzos.
Formas y medidas aproximadas (de las cajas de las piezas vecinas y de las vistas del manual)."""
from juntas import *  # noqa: F401,F403
import bmesh
import bpy


def paso(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def z_piso(x, y):
    """Altura del piso: cabina, túnel, escalón bajo el asiento trasero y baúl con el pozo del auxilio."""
    z = .222 + .165 * paso(-x, .50, .64) + .035 * paso(-x, 1.05, 1.16)
    tun = .135 * (1 - .55 * paso(-x, .1, .55)) * (1 - paso(-x, .60, .72))
    z = z + tun * (1 - paso(np.abs(y), .085, .150))
    z = z + .055 * paso(x, .74, .93)
    r = np.hypot(x + 1.435, y)
    z = z - .150 * (1 - paso(r, .255, .345))
    # nervaduras a lo largo del piso
    n = np.cos(np.clip((np.abs(y) - .34) / .018, -math.pi, math.pi)) + 1
    z = z + .0045 * n * paso(x, -.45, -.38) * (1 - paso(x, .66, .74))
    n = np.cos(np.clip((r - .19) / .016, -math.pi, math.pi)) + 1
    return z + .004 * n * (r < .28)


def perforar(p, a, agujeros):
    """Agrega el borrador a (chapas de dos caras) con agujeros redondos: (centro, dirección, radio, media longitud)."""
    o = a._objeto()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    aux = []
    for q, d, rr, h in agujeros:
        q, d = V(*q), V(*d).normalized()
        c = Pieza().cil(q - d * h, q + d * h, rr, 'pintura', bisel=0, segs=28)._objeto()
        aux.append(c)
        md = o.modifiers.new('b', 'BOOLEAN')
        md.object, md.operation, md.solver, md.use_self, md.material_mode = c, 'DIFFERENCE', 'EXACT', True, 'TRANSFER'
    p._evaluar(o)
    for c in aux:
        me = c.data
        bpy.data.objects.remove(c)
        bpy.data.meshes.remove(me)


def piso(p):
    xs = np.unique(np.concatenate([np.linspace(-1.70, .93, 120), np.linspace(-.66, -.48, 14)]))
    ys = np.linspace(-.755, .755, 100)
    a = Pieza()
    chapa(a, lambda x, y: (x, y * (1 - .23 * paso(-x, .74, .84) * (1 - paso(-x, 1.60, 1.70) * .2)), z_piso(x, y)), xs, ys, 'pintura', .003, 'bajos')
    perforar(p, a, [((-.957, .492, .39), (0, 0, 1), .052, .10), ((-.51, .12, .27), (0, 0, 1), .024, .06)])      # boca de carga y caños de nafta
    # travesaños de los asientos y largueros bajo el piso
    for x in (.24, -.18):
        for s in (1, -1):
            nervio(p, [(x, s * .155, .245), (x, s * .70, .245)], .075, .040, 'pintura', r=.010)
    for s in (1, -1):
        nervio(p, remuestrear([(.99, s * .42, .235), (.80, s * .41, .195), (.55, s * .40, .188), (-.45, s * .40, .188)], .05), .060, .050, 'bajos', r=.008)
        nervio(p, suavizar([(-.52, s * .47, .30), (-.75, s * .475, .352), (-1.10, s * .46, .375), (-1.45, s * .44, .372), (-1.72, s * .44, .370)], .05), .060, .055, 'bajos', r=.008)


PASOS = ((.304, .621, .034), (.400, .800, .030), (.520, .768, .024), (.270, .728, .013), (.100, .720, .017), (.160, .700, .020), (-.205, .680, .030), (.495, .610, .020))


def torpedo(p):
    """Tabique entre el vano motor y la cabina, con la cuna del limpiaparabrisas arriba."""
    def f(y, z):
        x = .895 + .050 * paso(z, .28, .50) - .015 * paso(z, .80, .92)
        x = x - .045 * paso(np.abs(y), .50, .66)
        for zz in (.60, .74):
            x = x + .004 * (np.cos(np.clip((z - zz) / .015, -math.pi, math.pi)) + 1) * (np.abs(y) < .62)
        x = x - .18 * (1 - paso(np.abs(y), .09, .15)) * (1 - paso(z, .30, .40))
        return x, y, z
    a = Pieza()
    chapa(a, f, np.linspace(-.715, .715, 80), np.linspace(.235, .945, 48), 'pintura', .002)
    # insonorizante del lado del motor
    chapa(a, lambda y, z: (f(y, z)[0] + .012 + .002 * np.cos(y * 90) * np.cos(z * 90), y, z), np.linspace(-.42, .42, 60), np.linspace(.47, .82, 30), 'alfombra', .010)
    perforar(p, a, [((.92, y, z), (1, 0, 0), rr, .12) for y, z, rr in PASOS])      # columna, bombas, cable, calefacción y A/C
    # cuna del limpiaparabrisas
    ys = np.linspace(-.70, .70, 40)
    pf = [(.925, .940), (.930, .925), (1.045, .918), (1.075, .930), (1.080, .985), (1.092, .990)]
    chapa(p, lambda u, y: (np.interp(u, range(6), [a for a, _ in pf]) - .30 * y ** 2 * paso(u, 1, 3), y, np.interp(u, range(6), [b for _, b in pf])),
          np.linspace(0, 5, 26), ys, 'pintura', .0015)
    # repisa negra del tablero al parabrisas: tapa el mecanismo del limpiaparabrisas visto desde la cabina
    def repisa(y, t):
        xb = .925 - .15 * y ** 2
        xt = np.minimum(1.012 - .37 * y ** 2 - .055, xb + .03)
        x = xb + (xt - xb) * t
        return x, y, .975 - .03 * y ** 2 + (1.131 - .68 * (xt - .92) - .24 * y ** 2 - .016 - .975 + .03 * y ** 2) * t
    chapa(p, repisa, np.linspace(-.62, .62, 50), np.linspace(0, 1, 6), 'plastico_negro', .002)


def torpedo_tapa(p):
    """Rejilla plástica entre el capó y el parabrisas (entrada de aire de la cabina)."""
    izq = une(capo_atras[::-1], lin(ARRIBA, [(.945, .605), (.892, .600)]), vid_base[::-1])
    cont = ARRIBA.a2d(une(izq, esp(izq)[::-1]))
    cont = correr(densificar(cont, .012), .002)
    ran = []
    for lado in (1, -1):
        for y in np.arange(.13, .52, .0125):
            x = 1.052 - .372 * y * y
            ran.append(np.array([(x - .016, lado * y - .0035), (x + .016, lado * y - .0035), (x + .016, lado * y + .0035), (x - .016, lado * y + .0035)]))
    rejilla(p, ARRIBA, cont, ran, 'plastico_negro', -.007, .012)
    g = une(esp(capo_atras), capo_atras[::-1])
    p.tubo(g[::3] + np.array([-.006, 0, -.012]), .0065, 'goma', suave=False)


def vano(p):
    """Torres, pasaruedas interiores, largueros y frente del vano motor (lado izquierdo)."""
    T = np.array([XF + .035, .520, .872])
    ax = V(-.02, -.10, 1).normalized()
    p.torno([(.030, .0045), (.034, .0065), (.074, .0065), (.081, .001), (.088, -.012), (.100, -.095), (.112, -.200), (.116, -.200), (.104, -.095), (.091, -.014), (.082, -.003),
             (.034, .002), (.030, .0025)][::-1], 'pintura', V(*T), ax, segs=64, cerrado=True)
    for v in p.v:                                           # cara interior plana: deja lugar a las correas y a la caja
        v[:, 1] = np.maximum(v[:, 1], .458)
    # costado del vano: del larguero al refuerzo superior, abierto alrededor de la torre
    def lado(x, t):
        z0 = np.maximum(.44, ZA + np.sqrt(np.maximum(.345 ** 2 - (x - XF) ** 2, 0)))
        zt = .835 - .07 * paso(x, 1.40, 1.72)
        z = z0 + (zt - z0) * t
        y = .505 + .150 * paso(t, .45, 1.0) + .035 * paso(t, 0, .4) * (np.abs(x - XF) > .1)
        return x, y, z
    chapa(p, lado, np.linspace(.90, 1.47, 46), np.linspace(0, 1, 16), 'pintura', .0015)
    top = suavizar([(.88, .672, .872), (1.10, .675, .862), (1.30, .668, .842), (1.42, .620, .812), (1.51, .520, .780), (1.62, .462, .765), (1.735, .452, .760)], .025)
    nervio(p, top, .046, .055, 'pintura', r=.008)
    nervio(p, suavizar([(.92, .470, .400), (1.02, .505, .440), (1.12, .528, .462), (1.50, .528, .465), (1.64, .520, .465), (1.72, .475, .465), (1.775, .465, .465)], .03), .048, .085, 'pintura', r=.008)
    p.prisma(redondear([(-.05, -.06), (.05, -.06), (.05, .06), (-.05, .06)], .010), .006, 'pintura', marco_xy((1.780, .465, .465), (0, 1, 0), (1, 0, 0)))
    for y, z in ((.435, .505), (.495, .505), (.435, .425), (.495, .425)):
        p.tornillo((1.795, y, z), (1, 0, 0), 8, .02, 'tuerca_brida', nombre='Tuerca del alma del paragolpes')
    # soporte del radiador, lado
    nervio(p, [(1.735, .455, .275), (1.735, .455, .500), (1.715, .470, .722)], .045, .035, 'pintura', arriba=(1, 0, 0), r=.006)
    # bisagra del capó
    p.caja((.985, .640, .905), (.075, .030, .004), 'acero_estampado', .0015)
    for dx in (-.022, .022):
        p.tornillo((.985 + dx, .640, .907), (0, 0, 1), 8, .018, 'brida', nombre='Bulón de la bisagra del capó')


def frente(p):
    c = lambda y: 1.735 - .10 * (y / .6) ** 2
    ys = np.linspace(-.60, .60, 26)
    nervio(p, [(c(y), y, .722 + .010 * (abs(y) > .52)) for y in ys], .050, .024, 'pintura', r=.006)
    nervio(p, [(1.735 - .03 * (y / .5) ** 2, y, .268) for y in np.linspace(-.50, .50, 16)], .060, .040, 'pintura', r=.008)
    # cerradura del capó con su soporte vertical
    nervio(p, suavizar([(1.780, 0, .270), (1.830, 0, .300), (1.836, 0, .48), (1.832, 0, .615), (1.790, 0, .655), (1.768, 0, .700)], .02), .035, .016, 'pintura', arriba=(1, 0, 0), r=.005)
    p.prisma(redondear([(-.042, -.040), (.042, -.040), (.042, .022), (.012, .030), (.007, .004), (-.007, .004), (-.012, .030), (-.042, .022)], .004), .012,
             'zincado', marco_xy((1.780, 0, .700), (0, 1, 0), (1, 0, 0)))
    p.resorte((1.794, -.028, .690), (1.794, .028, .690), .006, .0011, 9, 'acero', segs=6)
    p.caja((1.792, .0, .711), (.006, .052, .010), 'zincado_amarillo', .002)
    for y in (-.034, .034):
        p.tornillo((1.791, y, .700), (1, 0, 0), 6, .016, 'brida', nombre='Bulón de la cerradura del capó')
    # varilla del capó
    p.tubo([(1.715, -.43, .744), (1.712, -.10, .746), (1.715, .33, .744), (1.72, .36, .752)], .0032, 'acero_negro', segs=10)


def bulto(x):
    return paso(x, -1.46, -1.39) * (1 - paso(x, -1.03, -.96))


def pasaruedas(p):
    """Guardabarros interiores plásticos (adelante) y pasaruedas de chapa (atrás), lado izquierdo."""
    def g(xa, r, y0, y1):
        def f(a, t):
            rr = r - .030 * (1 - t) ** 3 + .0025 * np.cos(np.degrees(a) / 9 * math.pi) * (t > .1) * (t < .85)
            return xa + rr * np.cos(a), y0 + (y1 - y0) * t, ZA + rr * np.sin(a)
        return f
    for xa, r, y0, y1, m, a0, a1 in ((XF, .352, .575, .806, 'plastico_negro', -12, 196), (XR, .356, .545, .802, 'bajos', -8, 188)):
        # el borde sigue la planta de la carrocería
        f = g(xa, r, y0, y1)
        def h(a, t, f=f):
            x, y, z = f(a, t)
            if y0 < .55:                                    # atrás: lugar para el resorte y el amortiguador
                y = y - .13 * bulto(x) * (1 - t)
                z = z + .115 * np.exp(-((x + 1.33) / .075) ** 2) * (1 - paso(y, .60, .69))
            y = np.minimum(y, S.lado_y(x, np.maximum(z, .22)) - (.030 if y0 < .55 else .016))
            return x, y, z
        chapa(p, h, np.radians(np.linspace(a0, a1, 72)), np.linspace(0, 1, 14), m, .0025)
        # cara interna
        xs, zs = np.linspace(-1, 1, 30), np.linspace(0, 1, 12)
        r2 = r - .028
        if xa == XR:
            chapa(p, lambda u, t: (xa + r2 * u, y0 + .001 - .13 * bulto(xa + r2 * u),
                                   ZA + .06 + (np.sqrt(np.maximum(r2 ** 2 - (r2 * u) ** 2, 0)) - .06 + .115 * np.exp(-((xa + r2 * u + 1.33) / .075) ** 2)) * t),
                  np.linspace(-.97, .97, 44), zs, m, .0025)
    # guardabarro (faldón) de goma detrás de cada rueda
    for a in (150, 172, 190):
        p.tornillo((XF + .349 * math.cos(math.radians(a)), .770, ZA + .349 * math.sin(math.radians(a))), (-math.cos(math.radians(a)), 0, -math.sin(math.radians(a))), 6, .014, 'phillips',
                   'plastico_negro', nombre='Traba del guardabarros interior')


BOCA = ((-1.3442, .777, .848), (-.159, .978, .136))         # eje de la boca de carga


def lados(p, hueco=True):
    """Costado interior: parantes, zócalos y refuerzo del techo (izquierda)."""
    # segunda chapa del costado, más adentro
    a = Pieza()
    pan(a, OB_LAT, [moldura[4:-3], porton_lado[6:-2], lin(LADO, [(-1.40, .99), (-1.45, .80), (-1.36, .70), (-.80, .62)]), lin(LADO, [(-.70, .30), (.78, .29)]), piso_d[::-1], piso_t[::-1], puerta_cola[::-1],
                    puerta_techo[::-1], parante_puerta[::-1][:14]], 'chapa_int', h=.04, luz=.004, off=-.055, vuelta=-.045)
    perforar(p, a, [(*BOCA, .034, .10)] if hueco else [])
    # parante central
    b = lin(LADO, [(-.150, 1.422), (-.142, 1.10), (-.118, .60), (-.100, .318)], True)
    c = lin(LADO, [(-.330, .318), (-.312, .60), (-.285, 1.10), (-.275, 1.422)], True)
    pan(p, OB_PTA, [b, c], 'pintura', h=.03, luz=0, off=-.050, vuelta=.040)
    pan(p, OB_PTA, [b, c], 'chapa_int', h=.05, luz=0, off=-.090, vuelta=0)
    # parante de las bisagras (tapado por el guardabarros)
    b = lin(LADO, [(.905, .310), (.905, .80), (.880, .985)], True)
    c = lin(LADO, [(.78, .99), (.775, .60), (.775, .310)], True)
    pan(p, OB_PTA, [b[::-1], c[::-1]][::1], 'pintura', h=.03, luz=0, off=-.052, vuelta=.050)
    # zócalo
    nervio(p, [(.86, .745, .275), (-.78, .745, .275)], .090, .075, 'pintura', r=.012)
    # burletes de las dos aberturas
    k = int(np.argmin(np.abs(puerta_techo[:, 0] + .2145)))
    ada = une(puerta_frente, parante_puerta, puerta_techo[:k], lin(LADO, [(-.2145, 1.425), (-.2145, .316)]), piso_d)
    atr = une(puerta_techo[k:], puerta_cola, piso_t, lin(LADO, [(-.2145, .316), (-.2145, 1.425)]))
    for q in (ada, atr):
        u = LADO.a2d(q)
        u = densificar(correr(u, .024), .022)
        p.tubo(LADO.sube(u, -.043), .0065, 'goma', segs=8, suave=False, cerrado=True)
    for z in (.45, .82):                                    # bisagras de la puerta delantera y trasera
        for x in (.800, -.232):
            y = float(S.lado_y(x, z)) - .050
            p.caja((x, y, z), (.050, .010, .056), 'pintura', .003)
            for dz in (-.017, .017):
                p.tornillo((x + .012, y + .005, z + dz), (0, 1, 0), 8, .02, 'brida', nombre='Bulón de la bisagra')


def cola(p):
    """Panel trasero, alma del paragolpes trasero y canaleta del portón."""
    f = lambda y, z: (-1.690 + .10 * paso(np.abs(y), .42, .70) - .012 * paso(z, .56, .62), y, z)
    chapa(p, f, np.linspace(-.66, .66, 56), np.linspace(.31, .632, 18), 'pintura', .002)
    nervio(p, [(-1.735 + .09 * (y / .6) ** 2, y, .628) for y in np.linspace(-.52, .52, 24)], .075, .014, 'pintura', r=.004)
    # pestillo del portón
    p.tubo([(-1.728, -.020, .637), (-1.728, -.020, .665), (-1.728, .020, .665), (-1.728, .020, .637)], .0045, 'zincado', suave=False, segs=12)
    p.caja((-1.728, 0, .638), (.040, .070, .004), 'zincado', .0015)
    # burlete del portón
    q = une(porton_techo[::-1], porton_lado, cala_int, porton_bajo)
    u = OB_COLA.a2d(une(q, esp(q)[::-1]))
    p.tubo(OB_COLA.sube(densificar(correr(u, .022), .025), -.030), .008, 'goma', segs=8, suave=False, cerrado=True)
    nervio(p, [(-1.735 + .085 * (y / .6) ** 2, y, .470) for y in np.linspace(-.56, .56, 24)], .030, .095, 'acero_estampado', r=.008)


lados.boca = True


def lateral_baul(p, hueco=True):
    """Costado interior del baúl y tapa del pasarruedas (izquierda)."""
    f = lambda x, z: (x, LADO.sube(np.stack([x.ravel(), z.ravel()], 1), -.060)[:, 1].reshape(x.shape), z)
    a = Pieza()
    chapa(a, f, np.linspace(-1.50, -.88, 30), np.linspace(.62, 1.02, 20), 'chapa_int', .002)
    perforar(p, a, [(*BOCA, .034, .10)] if hueco else [])


lateral_baul.boca = True


def apoyos_traseros(p):
    """Copa del amortiguador trasero y asiento superior del resorte (izquierda)."""
    with p.en(marco((-1.33, .556, .735))):
        p.torno([(.012, .000), (.040, .000), (.046, -.006), (.050, -.060), (.066, -.066), (.066, -.069), (.047, -.063), (.043, -.009), (.012, -.003)], 'pintura', segs=40)
    with p.en(marco((-1.11, .495, .605))):
        p.torno([(.000, .012), (.030, .012), (.036, .004), (.062, .002), (.070, -.012), (.073, -.012), (.066, .006), (.040, .008), (.034, .016), (.000, .016)], 'bajos', segs=44)


def techo(p):
    """Cerchas del techo y chapa interior."""
    for x, a in ((.300, .06), (-.10, .05), (-.52, .05), (-1.16, .07)):
        ys = np.linspace(-.49, .49, 20)
        nervio(p, [(x - .05 * y * y, y, float(S.techo_z(x, y)) - .022) for y in ys], a, .014, 'chapa_int', r=.004)
    q = une(moldura[2:-2], porton_techo[3:], esp(porton_techo[3:])[::-1], esp(moldura[2:-2])[::-1])
    pan(p, ARRIBA, [q], 'chapa_int', h=.07, luz=.01, off=-.008, vuelta=0)
    for s in (1, -1):
        m = moldura * np.array([1, s, 1])
        p.tubo(m[1:-1:3] + np.array([0, 0, -.0025]), .0055, 'negro_brillo', suave=False, segs=8)


def tapa_hueco(p):
    """Alojamiento de la boca de carga, detrás de la tapa."""
    c = punto(LADO, -1.348, .851)
    with p.en(marco_sup(c)):
        p.torno([(.066, -.004), (.064, -.030), (.030, -.034), (.024, -.030), (.024, -.070), (.021, -.070), (.021, -.028), (.030, -.030)][::-1], 'plastico_negro', segs=48)


def armar(p):
    piso(p)
    torpedo(p)
    torpedo_tapa(p)
    frente(p)
    cola(p)
    techo(p)
    dos(p, vano)
    dos(p, pasaruedas)
    dos(p, lados)
    dos(p, lateral_baul)
    dos(p, apoyos_traseros)
    b = Pieza()
    tapa_hueco(b)
    p.sumar(b)
