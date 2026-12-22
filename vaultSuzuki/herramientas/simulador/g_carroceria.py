"""Carrocería: chapa exterior, vidrios, paragolpes y puertas. Usa juntas.py (contornos), luces.py (faros y
calaveras) y estructura.py (bastidor autoportante). Espesores y estructura interior son aproximados."""
import os
import time
from juntas import *  # noqa: F401,F403
from juntas import _k
import estructura
import luces


# ------------------------------------------------------------------ casco
def casco_chapa(p):
    # techo con sus dos nervaduras
    def nerv(p3, uv):
        y = np.abs(p3[:, 1])
        return -0.004 * np.exp(-((y - .40) / .016) ** 2) * S._ventana(p3[:, 0], -1.10, .22, .10)
    pan(p, ARRIBA, [sim(vid_techo[::-1])[::-1], moldura, sim(porton_techo[::-1])[::-1][:0], porton_techo, esp(porton_techo)[::-1], esp(moldura)[::-1]], 'pintura', h=.022, luz=.004, extra=nerv)
    dos(p, lateral)
    dos(p, guardabarros)


def lateral(p, hueco=True):
    tapa = LADO.sube(elipse((-1.348, .851), .074, .074, 72))
    pan(p, OB_LAT, [moldura, porton_lado, cala_ext, junta_pt, arco(XR, R_T, A_BT, -10, 60), lin(LADO, [(XR + R_T * .985, ZA - R_T * .1736), (-.70, .232), (.70, .232), (XF - R_D * .985, ZA - R_D * .1736)]),
                    arco(XF, R_D, 190, 182, 5), lin(LADO, [(XF - R_D, .305), (.8196, .312)]), piso_d[::-1], piso_t[::-1], puerta_cola[::-1], puerta_techo[::-1], parante_puerta[::-1][:8]], 'pintura', [tapa] if hueco else [], h=.014, luz=.0022, vuelta=.030)


lateral.boca = True


def guardabarros(p):
    pan(p, OB_GUA, [capo_lado, parante_pie, lin(LADO, [(.85, 1.030), P_ESQ]), puerta_frente[::-1], lin(LADO, [(.8196, .312), (XF - R_D, .307)]), arco(XF, R_D, 178, A_BD), junta_pd[::-1], faro_ext[::-1], faro_sup[::-1]],
        'pintura', h=.013, luz=.0022)


def parantes(p):
    """Parantes delanteros en negro brillante."""
    pan(p, OB_PAR, [parante_pie, lin(LADO, [(.85, 1.030), P_ESQ]), parante_puerta, moldura[:3][::-1], vid_lado[::-1]], 'negro_brillo', h=.014, luz=.002)


def casco():
    p = Pieza('casco')
    casco_chapa(p)
    dos(p, parantes)
    dos(p, repetidor)
    antena(p)
    estructura.armar(p)
    return p.terminar()


def repetidor(p):
    """Luz de giro lateral del guardabarros."""
    with p.en(marco_sup(punto(LADO, .911, .800))):
        p.prisma(elipse((0, 0), .030, .0155, 40), .003, 'plastico_negro', marco((0, 0, .001)), bisel=.001)
        p.esfera((0, 0, .001), 1, 'lente', 28, (.027, .0130, .0085))
        p.esfera((0, 0, .001), 1, 'lente_ambar', 16, (.010, .006, .0050))


def antena(p):
    c = punto(ARRIBA, -.89, 0)
    p.torno([(0, .034), (.006, .033), (.008, .026), (.013, .012), (.026, .003), (.028, 0)][::-1], 'plastico_negro', V(*c), (-.15, 0, 1), segs=36)
    a, d = V(*c) + V(-.005, 0, .030), V(-.72, 0, .70).normalized()
    p.cil(a, a + d * .030, .0042, 'plastico_liso', .0034)
    p.cil(a + d * .030, a + d * .185, .0026, 'goma', .0020)
    p.resorte(a + d * .032, a + d * .180, .0026, .0006, 34, 'goma', segs=5)
    p.esfera(a + d * .186, .0036, 'goma', 12)


# ------------------------------------------------------------------ paneles móviles
def espalda(p, pro, cont, huecos, off, mat='pintura', h=.030, luz=.022, vuelta=None, **k):
    """Refuerzo interior de un panel: segunda chapa con alivianamientos y las paredes que la unen a la de afuera."""
    q = pro.a2d(une(*cont))
    panel(p, pro, q, mat, [pro.a2d(x) if np.shape(x)[1] == 3 else x for x in huecos], h=h, luz=luz, off=off, vuelta=-abs(off) * .9 if vuelta is None else vuelta, **k)


def capo():
    p = Pieza('capo')
    izq = une(faro_int[_k:], capo_lado)
    cont = [sim(capo_frente), izq, capo_atras, esp(capo_atras)[::-1], esp(izq)[::-1]]
    P = oblicua((-.35, 0, -1))
    pan(p, P, cont, 'pintura', h=.016)
    hue = []
    for s in (1, -1):
        for q in ([(1.06, .08), (1.52, .05), (1.66, .10), (1.34, .33), (1.05, .36)], [(1.02, .43), (1.33, .40), (1.55, .30), (1.52, .50), (1.35, .59), (1.05, .59)],
                  [(1.60, .22), (1.72, .16), (1.74, .34), (1.62, .46)]):
            q = np.array(redondear(q, .035, 5)) * np.array([1, s])
            hue.append(ARRIBA.sube(densificar(q, .02)))
    espalda(p, P, cont, hue, -.020, h=.035)
    for s in (1, -1):                                    # lanzaaguas, bisagras y topes
        c = punto(ARRIBA, 1.045, s * .235)
        with p.en(marco_sup(c, (1, 0, 0))):
            p.prisma(redondear([(-.007, -.012), (.007, -.012), (.005, .010), (-.005, .010)], .003), .005, 'plastico_negro', marco((0, 0, .002)), bisel=.0015)
            p.cil((0, 0, -.020), (0, 0, 0), .005, 'plastico_negro')
            p.esfera((0, -.011, .003), .002, 'aluminio', 10)
        nervio(p, suavizar([(.965, s * .640, .925), (1.02, s * .640, .955), (1.13, s * .632, .958)], .015), .028, .006, 'acero_estampado', r=.0018)
        for x in (1.07, 1.11):
            p.tornillo((x, s * .634, .954), (0, 0, -1), 8, .018, 'brida', nombre='Bulón de la bisagra del capó')
        p.torno([(0, 0), (.011, 0), (.012, .004), (.008, .016), (.008, .024), (0, .024)], 'goma', (1.60, s * .55, .752), (0, 0, 1), segs=20)
    z = float(S.techo_z(1.775, 0)) - .040
    p.tubo([(1.755, 0, z), (1.768, 0, z - .042), (1.795, 0, z - .042), (1.800, 0, z + .001)], .0045, 'zincado', suave=False, segs=10)
    p.caja((1.778, 0, z), (.070, .050, .003), 'zincado', .001)
    return p.terminar()


INT_FR = [(0, .468), (.30, .466), (.392, .463), (.386, .425), (.365, .355), (.340, .330), (.30, .322), (0, .318)]
ANT_FR = [(.500, .462), (.690, .489), (.688, .460), (.676, .392), (.655, .366), (.60, .356), (.462, .344)]


def cont_gir(pro, pts, r=.012):
    """Hueco medido de frente (y, z) → línea 3D con esquinas redondeadas."""
    return pro.sube(densificar(np.array(redondear(pts, r, 5)), .010))


INT_C = INT_FR + [(-y, z) for y, z in INT_FR[1:-1]][::-1]
rej_borde = une(lin(FRENTE, [(0, .622), (.20, .624), (.335, .631), (.368, .650), (.386, .690), (.400, .744)], True), capo_frente[-8:])


def patente(p, mtx, ancho=.330, alto=.165):
    """Patente japonesa de 330 x 165 mm, sin número."""
    with p.en(mtx):
        p.prisma(redondear(rect(ancho, alto), .010, 5), .0022, 'patente', marco((0, 0, 0)), bisel=.0008)
        a, b = redondear(rect(ancho - .012, alto - .012), .008, 5), redondear(rect(ancho - .017, alto - .017), .007, 5)
        p.prisma(a, .0012, 'plastico_verde', marco((0, 0, .0012)), bisel=.0003, huecos=[b])
        for x in (-.105, .105):
            p.tornillo((x, .064, .0013), (0, 0, 1), 6, .016, 'phillips', nombre='Tornillo de la patente')


def paragolpes_del():
    p = Pieza('paragolpes_del')
    bajo = lin(GIR_D, [(q[0], q[1]) for q in GIR_D.a2d(np.array([[XF + R_D * .985, .78, .235], [1.72, .62, .232], [1.86, .35, .230], [1.88, 0, .230]]))], True)
    izq = une(rej_borde, faro_int[:_k][::-1], faro_inf[::-1], junta_pd, arco(XF, R_D, A_BD, -10), bajo)
    hue = [cont_gir(FRENTE, INT_C, .018), cont_gir(FRENTE, ANT_FR), esp(cont_gir(FRENTE, ANT_FR))]
    rem = cont_gir(FRENTE, rect(.050, .050, .008, c=(-.50, .545)), .006)
    pan(p, GIR_D, [izq, esp(izq)[::-1]], 'pintura', [*hue, rem], h=.013, vuelta=.026)
    pan(p, GIR_D, [rem], 'pintura', h=.02, luz=.0008, off=-.0006)           # tapa del gancho de remolque
    # deflector inferior negro
    a = np.radians(np.linspace(-48, 48, 60))
    x0 = np.array([punto(FRENTE, y, .24)[0] for y in np.linspace(-.54, .54, 40)])
    ys = np.linspace(-.54, .54, 40)
    chapa(p, lambda i, t: (np.interp(i, range(40), x0) - .030 - .010 * t, np.interp(i, range(40), ys), .243 - .048 * t * np.clip((19.6 - np.abs(i - 19.5)) / 5, .1, 1)), np.arange(40), np.linspace(0, 1, 5), 'plastico_negro', .003)
    # soporte y patente
    c = punto(FRENTE, 0, .545)
    M = marco_xy((c[0] + .008, 0, .545), (0, 1, 0), (1, 0, .03))
    with p.en(M):
        p.prisma(redondear(rect(.345, .172), .012, 5), .010, 'plastico_negro', marco((0, 0, -.004)), bisel=.002)
    patente(p, M @ Matrix.Translation((0, 0, .003)))
    # alma metálica y absorbedor, detrás de la piel
    ys = np.linspace(-.56, .56, 30)
    pt = [(1.842 - .068 * (y / .56) ** 2, y, .470) for y in ys]
    nervio(p, pt, .022, .095, 'acero_estampado', r=.006)
    nervio(p, [(x + .028, y, z) for x, y, z in pt[5:-5]], .030, .080, 'plastico_natural', r=.012)
    for s in (1, -1):
        for y, z in ((.62, .600), (.66, .590)):
            p.tornillo((1.60, s * (y + .06), z), (0, s, 0), 6, .016, 'phillips', 'plastico_negro', nombre='Tornillo lateral del paragolpes')
        for y in (.15, .30):
            p.tornillo((punto(FRENTE, y, .742)[0] - .040, s * y, .726), (0, 0, 1), 6, .016, 'phillips', 'plastico_negro', nombre='Traba superior del paragolpes')
    return p.terminar()


def hexagonos(y0, y1, z0, z1, a, b, luz):
    """Panal achatado como el de la parrilla real: a = medio ancho, b = medio alto."""
    out = []
    for j, z in enumerate(np.arange(z0, z1, 1.5 * b + luz * .85)):
        for y in np.arange(y0, y1, 2 * a + luz):
            c = y + (a + luz / 2) * (j % 2)
            out.append(np.array([(c + a, z - b * .5), (c + a, z + b * .5), (c, z + b), (c - a, z + b * .5), (c - a, z - b * .5), (c, z - b)]))
    return out


def parrilla():
    p = Pieza('parrilla')
    # superior: marco y panal
    izq = une(capo_frente[:-10], rej_borde[::-1][8:])
    izq = une(lin(FRENTE, [(0, .7425), (.398, .7400)]), rej_borde[::-1][8:])
    c = correr(densificar(FRENTE.a2d(une(izq, esp(izq)[::-1])), .010), .0035)
    huec = celdas(c, hexagonos(-.42, .43, .62, .76, .0150, .0128, .0042), .009, 2.5e-5)
    rejilla(p, FRENTE, c, huec, 'plastico_negro', -.016, .014)
    S._cinta(p, [FRENTE.sube(c, -.010), FRENTE.sube(correr(c, .002), -.0065), FRENTE.sube(correr(c, .007), -.0075), FRENTE.sube(correr(c, .009), -.016)], 'negro_brillo')
    S._cinta(p, [FRENTE.sube(c, -.034), FRENTE.sube(c, -.010)], 'plastico_negro')
    q = punto(FRENTE, 0, .684)
    with p.en(marco_sup(q, off=-.012)):
        e = [(x * .031, y * .031) for x, y in EMB]
        p.prisma(correr(np.array(e), -.005), .012, 'plastico_negro', marco((0, 0, .000)), bisel=.002)
        p.prisma(e, .012, 'cromo', marco((0, 0, .008)), bisel=.0028, seg=3)
    # inferior: marco con barras horizontales
    c = correr(densificar(np.array(redondear(INT_C, .018, 5)), .010), .003)
    ran = []
    bor = np.linspace(-.40, .40, 8)
    for z0, z1 in ((.328, .354), (.366, .392), (.404, .430), (.442, .462)):
        for a, b in zip(bor[:-1], bor[1:]):
            ran.append(densificar(np.array([(a + .002, z0), (b - .002, z0), (b - .002, z1), (a + .002, z1)]), .03))
    ran = celdas(c, ran, .010, 1e-4)
    rejilla(p, FRENTE, c, ran, 'plastico_negro', -.028, .022)
    S._cinta(p, [FRENTE.sube(c, -.050), FRENTE.sube(c, -.012), FRENTE.sube(correr(c, .003), -.010), FRENTE.sube(correr(c, .010), -.028)], 'plastico_negro')
    dos(p, marco_antiniebla)
    for s in (1, -1):
        for y in (.12, .34):
            p.tornillo((q[0] - .045, s * y, .728), (0, 0, 1), 6, .016, 'phillips', 'plastico_negro', nombre='Traba de la parrilla')
    return p.terminar()


def marco_antiniebla(p):
    """Cubierta negra del antiniebla, con listones y el alojamiento redondo de la luz."""
    c = correr(densificar(np.array(redondear(ANT_FR, .012, 5)), .009), .003)
    CA = luces.CA
    ag = elipse(CA, .053, .053, 56)

    def lis(p3, uv):
        z = p3[:, 2]
        d = np.hypot(p3[:, 1] - CA[0], z - CA[1])
        return np.where(d > .062, .005 * (np.abs(((z - .352) % .027) - .0135) < .008), .004)
    panel(p, FRENTE, c, 'plastico_negro', [ag], h=.0065, luz=0, off=-.026, vuelta=-.018, extra=lis, vuelta_huecos=False)
    x = punto(FRENTE, *CA)[0]
    a = FRENTE.sube(ag, -.022)
    b = np.stack([np.full(56, x - .044), CA[0] + (ag[:, 0] - CA[0]) * .93, CA[1] + (ag[:, 1] - CA[1]) * .93], 1)
    S._cinta(p, [FRENTE.sube(elipse(CA, .058, .058, 56), -.022), FRENTE.sube(elipse(CA, .055, .055, 56), -.018), a, b], 'plastico_negro')


def paragolpes_tra():
    p = Pieza('paragolpes_tra')
    g = lambda s: lin(GIR_T, GIR_T.a2d(np.array([[XR + R_T * -.985, .78, .245], [-1.68, .64, .243], [-1.78, .35, .242], [-1.80, 0, .242]]) * np.array([1, s, 1])), True)
    izq = une(porton_bajo[::-1], cala_inf, junta_pt, arco(XR, R_T, A_BT, 190), g(1))
    der = une(porton_bajo[::-1], cala_inf, junta_pt, arco(XR, R_T, A_BT, 190), g(1))
    esc = [q for q in esp(der)[::-1]]
    # paso del caño de escape (lado derecho): el borde inferior sube en arco
    esc = np.array([q for q in esc if not (q[2] < .26 and -.450 < q[1] < -.316)])
    t = np.radians(np.linspace(0, 180, 24))
    ar = ATRAS.sube(np.stack([-.383 + .064 * np.cos(t), .243 + .052 * np.sin(t)], 1))
    i = int(np.argmax([np.linalg.norm(a - b) for a, b in zip(esc[:-1], esc[1:])]))
    esc = np.concatenate([esc[:i + 1], ar, esc[i + 1:]])
    PT = [(-.245, .580), (.245, .580), (.222, .385), (-.222, .385)]
    pat = cont_gir(ATRAS, PT, .025)

    def nerv(p3, uv):                                  # escalón horizontal bajo la patente
        z, y = p3[:, 2], np.abs(p3[:, 1])
        return .007 / (1 + np.exp((z - .418) / .0035)) * S._ventana(y, .27, .72, .08) * S._ventana(z, .27, .5, .06)
    pan(p, GIR_T, [izq, esc], 'pintura', [pat], h=.012, vuelta=.026, extra=nerv)
    # nicho de la patente
    q = ATRAS.a2d(pat)
    S._cinta(p, [ATRAS.sube(correr(q, -.0005), -.008), ATRAS.sube(correr(q, .010), -.030)], 'pintura')
    panel(p, ATRAS, q, 'pintura', h=.02, luz=.009, off=-.029, vuelta=0)
    x = punto(ATRAS, 0, .48)[0]
    patente(p, marco_xy((x + .018, 0, .474), (0, -1, 0), (-1, 0, .04)))
    for s in (1, -1):                                  # luces de patente
        p.caja((x + .016, s * .100, .566), (.026, .046, .012), 'plastico_negro', .003)
        p.caja((x + .014, s * .100, .559), (.018, .034, .006), 'lente', .002)
    # luz antiniebla trasera roja
    c = punto(ATRAS, -.135, .300)
    c = punto(ATRAS, 0, .300)
    with p.en(marco_sup(c)):
        p.prisma(redondear(rect(.110, .036), .012, 5), .010, 'plastico_negro', marco((0, 0, .001)), bisel=.002)
        p.prisma(redondear(rect(.100, .027), .009, 5), .010, 'lente_roja', marco((0, 0, .004)), bisel=.003)
    for s in (1, -1):
        p.tornillo((-1.55, s * .728, .700), (0, s, 0), 6, .016, 'phillips', 'plastico_negro', nombre='Tornillo lateral del paragolpes')
        p.tornillo((-1.765, s * .30, .633), (0, 0, 1), 6, .016, 'phillips', 'plastico_negro', nombre='Traba superior del paragolpes')
    return p.terminar()


LUN = [(0, 1.062), (.40, 1.060), (.585, 1.062), (.614, 1.082), (.588, 1.150), (.541, 1.270), (.500, 1.375), (.462, 1.425), (.28, 1.443), (0, 1.447)]


def porton():
    p = Pieza('porton')
    izq = une(porton_techo[::-1], porton_lado, cala_int, porton_bajo)
    cont = [izq, esp(izq)[::-1]]
    lun = lin(ATRAS, LUN, True)
    lun = une(lun, esp(lun)[::-1])
    man = cont_gir(ATRAS, rect(.200, .050, .014, c=(0, .704)), .010)
    pan(p, OB_COLA, cont, 'pintura', [lun, man], h=.015)
    # luneta con banda negra serigrafiada y resistencias del desempañador
    ql = OB_COLA.a2d(lun)
    zi = [(0, 1.100), (.40, 1.098), (.520, 1.105), (.545, 1.135), (.522, 1.200), (.486, 1.290), (.448, 1.362), (.400, 1.392), (.25, 1.402), (0, 1.405)]
    zi = lin(ATRAS, zi, True)
    zi = une(zi, esp(zi)[::-1])
    panel(p, OB_COLA, ql, 'vidrio', h=.03, luz=.003, off=-.002, vuelta=.004)
    panel(p, OB_COLA, ql, 'negro_brillo', [OB_COLA.a2d(zi)], h=.03, luz=.003, off=-.0045, vuelta=0)
    for z in np.linspace(1.125, 1.375, 11):
        y = float(np.interp(z, [1.10, 1.20, 1.29, 1.36, 1.40], [.525, .522, .486, .448, .40]))
        a = densificar(np.array([(-y, z), (y, z)]), .06, False)
        S._cinta(p, [ATRAS.sube(a, -.0043), ATRAS.sube(a + np.array([0, .0016]), -.0043)], 'cable_marron', False)
    # contramarco interior con alivianamientos
    hz = [ATRAS.sube(densificar(np.array(redondear(q, .03, 5)) * np.array([s, 1]), .02)) for s in (1, -1)
          for q in ([(.06, .76), (.26, .76), (.26, .97), (.06, .97)], [(.32, .76), (.42, .76), (.52, .97), (.32, .97)])]
    espalda(p, OB_COLA, cont, [zi, *hz], -.034, h=.035, luz=.016)
    # manija
    qm = ATRAS.a2d(man)
    S._cinta(p, [ATRAS.sube(correr(qm, -.005), .0005), ATRAS.sube(correr(qm, -.002), .004), ATRAS.sube(qm, .002), ATRAS.sube(correr(qm, .004), -.022)], 'pintura')
    panel(p, ATRAS, qm, 'plastico_negro', h=.02, luz=.004, off=-.022, vuelta=0)
    c = punto(ATRAS, 0, .716)
    p.caja((c[0] + .010, 0, .717), (.022, .150, .014), 'plastico_negro', .005)
    # emblema y nombre
    with p.en(marco_sup(punto(ATRAS, 0, .845), off=.001)):
        p.prisma([(x * .030, y * .030) for x, y in EMB], .005, 'cromo', marco((0, 0, .001)), bisel=.0015, seg=3)
    with p.en(marco_sup(punto(ATRAS, .375, .700), off=.001)):
        p.texto('SWIFT', .026, 'cromo', marco((0, 0, .001)), prof=.003, bisel=.0005)
    aleron(p)
    with p.parte('limpialuneta'):
        limpialuneta(p)
    for s in (1, -1):
        p.caja((-1.232, s * .36, 1.462), (.050, .036, .006), 'pintura', .002)
        for dx in (-.012, .012):
            p.tornillo((-1.232 + dx, s * .36, 1.459), (0, 0, -1), 8, .016, 'brida', nombre='Bulón de la bisagra del portón')
        # amortiguador neumático del portón
        a, b = V(-1.30, s * .492, 1.365), V(-1.515, s * .592, 1.00)
        m = a + (b - a) * .52
        p.cil(b, m, .0095, 'acero_negro', bisel=.002)
        p.cil(m, a, .0042, 'acero_pulido')
        p.esfera(a, .008, 'plastico_negro', 14)
        p.esfera(b, .008, 'plastico_negro', 14)
    return p.terminar()


def aleron(p):
    """Alerón de techo con la tercera luz de freno."""
    ys = np.linspace(-.530, .530, 54)
    sec = []
    for y in ys:
        k = abs(y) / .53
        baja = .050 * max(0, k - .72) ** 2 / .0784
        zt = float(S.techo_z(-1.235, min(abs(y), .46) * 1.0))
        x0, x1 = -1.215 - .010 * k, -1.415 + .070 * k ** 4
        z0 = zt + .002 - baja * .9
        z1 = 1.462 - .035 * k * k - baja
        perf = [(x0, z0 - .006), (x0 - .004, z0 + .003), (x0 - .06, z0 + .008 - .1 * 0), ((x0 + x1) / 2 - .02, (z0 + z1) / 2 + .012), (x1 + .03, z1 + .010), (x1 + .004, z1 + .002), (x1, z1 - .006),
                (x1 + .003, z1 - .018), (x1 + .012, z1 - .024), (x1 + .06, z1 - .022), ((x0 + x1) / 2, z0 - .034), (x0 - .02, z0 - .030)]
        e = 1 if k < .97 else .35
        cx, cz = np.mean([a for a, _ in perf]), np.mean([b for _, b in perf])
        s2 = suavizar([(cx + (a - cx) * e, cz + (b - cz) * e, 0) for a, b in perf], .01, cerrado=True, n=36)
        sec.append([(a, y, b) for a, b in s2[:36, :2]])
    p.loft(sec, 'pintura')
    p.prisma(redondear(rect(.250, .017), .007, 4), .010, 'plastico_negro', marco_xy((-1.4120, 0, 1.4495), (0, -1, 0), (-1, 0, .12)), bisel=.002)
    p.prisma(redondear(rect(.240, .011), .005, 4), .010, 'lente_roja', marco_xy((-1.4145, 0, 1.4495), (0, -1, 0), (-1, 0, .12)), bisel=.002)


def limpialuneta(p):
    c = punto(ATRAS, 0, 1.088)
    with p.en(marco_sup(c, off=0)):
        p.torno([(0, .034), (.014, .033), (.021, .026), (.023, .010), (.024, 0)][::-1], 'plastico_negro', segs=36)
        p.torno([(.013, .034), (.013, .037), (.0, .039)], 'plastico_liso', segs=6)
    br = lin(ATRAS, [(0, 1.090), (.10, 1.098), (.20, 1.112)], True)
    p.barrido(redondear(rect(.022, .011), .004, 3), br[::2] + normal(br[::2]) * .022, 'plastico_negro', arriba=lambda t: normal(br[:1])[0], escala=lambda t: 1 - .35 * t)
    es = lin(ATRAS, [(.055, 1.092), (.20, 1.108), (.345, 1.122)], True)
    n = normal(es)
    p.barrido(redondear(rect(.012, .009), .003, 3), es[::2] + n[::2] * .014, 'plastico_negro', arriba=lambda t: n[0])
    p.barrido([(-.0035, .0), (.0035, 0), (.001, -.008), (-.001, -.008)][::-1], es[::2] + n[::2] * .0085, 'goma', arriba=lambda t: n[0])


def parabrisas():
    p = Pieza('parabrisas')
    izq = une(vid_base, vid_lado, vid_techo)
    q = OB_VID.a2d(une(izq, esp(izq)[::-1]))
    panel(p, OB_VID, q, 'vidrio', h=.03, luz=.004, off=-.002, vuelta=.005)
    c = densificar(q, .011)
    v, f = None, None
    # serigrafía mate, más ancha arriba y abajo (tapa el borde del techo y del tablero)
    def adentro(q):
        k = int(np.argmin(np.ptp(c, axis=0)))
        m, h = c[:, k].mean(), np.ptp(c[:, k]) / 2
        q = q.copy()
        q[:, k] = m + (q[:, k] - m) * (1 - .042 / h)
        return q
    panel(p, OB_VID, c, 'serigrafia', [adentro(correr(c, .032))], h=.03, luz=.0045, off=-.0072, vuelta=0)
    # punteado de la serigrafía, base del espejo y etiqueta
    d = adentro(correr(c, .040))
    for t in d[::2]:
        a = OB_VID.sube(t + .0028 * np.array([[1, 0], [.5, .87], [-.5, .87], [-1, 0], [-.5, -.87], [.5, -.87]]), -.0072)
        p.agregar(a, [tuple(range(6))], 'serigrafia')
    # moldura de goma
    S._cinta(p, [OB_VID.sube(correr(c, -.0005), -.004), OB_VID.sube(correr(c, .001), .0008), OB_VID.sube(correr(c, .006), .0008), OB_VID.sube(correr(c, .0075), -.002)], 'goma')
    return p.terminar()


def limpiaparabrisas():
    """Dos brazos: ejes a la izquierda y al centro, escobillas en reposo hacia la derecha (volante a la izquierda)."""
    p = Pieza('limpiaparabrisas')
    for n, (y0, y1, y2) in enumerate(((.470, .310, -.130), (-.030, -.190, -.585)), 1):
        with p.parte(f'brazo_{n}'):
            g = lambda y, s: (1.022 - .36 * y * y - s, y)
            e = punto(ARRIBA, 1.050 - .37 * y0 * y0, y0)
            with p.en(marco_sup(e, (1, 0, 0))):
                p.torno([(0, .026), (.007, .025), (.013, .021), (.015, .008), (.016, -.012)][::-1], 'plastico_negro', segs=32)
                p.tornillo((0, 0, .020), (0, 0, 1), 8, .01, 'tuerca', nombre='Tuerca del brazo limpiaparabrisas')
            ym = (y1 + y2) / 2
            br = lin(ARRIBA, [(e[0], y0), g(y0 - .10, .010), g(ym + .06, .036), g(ym, .036)], True)
            nb = normal(br)
            t = np.linspace(0, 1, len(br))
            alt = .016 + .010 * np.sin(t * math.pi) - .001 * t
            p.barrido(redondear(rect(.017, .009), .003, 3), (br + nb * alt[:, None])[::2], 'acero_negro', arriba=lambda t: nb[0], escala=lambda t: 1.15 - .45 * t)
            es = lin(ARRIBA, [g(y1, .030), g(ym, .034), g(y2, .034)], True)
            ne = normal(es)
            L = len(es)
            for a, b, h in ((.0, 1.0, .0085),):
                p.barrido(redondear(rect(.0085, .0040), .0015, 2), es[::2] + ne[::2] * h, 'plastico_negro', arriba=lambda t: ne[0])
            p.barrido([(-.0030, .003), (-.0008, -.0075), (.0008, -.0075), (.0030, .003)], es[::2] + ne[::2] * .0060, 'goma', arriba=lambda t: ne[0])
            for a, b in ((.10, .42), (.58, .90), (.24, .76)):          # estribos articulados
                i, j = int(a * (L - 1)), int(b * (L - 1))
                q = es[i:j + 1:2]
                u = np.linspace(0, 1, len(q))
                h = .010 + (.012 if a == .24 else .007) * np.sin(u * math.pi) ** .6 + (.006 if a == .24 else 0)
                p.barrido(redondear(rect(.0075, .0035), .0012, 2), q + ne[i:j + 1:2] * h[:, None], 'acero_negro', arriba=lambda t: ne[0])
            c = es[L // 2] + ne[L // 2] * .026
            p.caja(c, (.018, .026, .010), 'plastico_negro', .003)
    return p.terminar()


def tapa_combustible():
    p = Pieza('tapa_combustible')
    q = elipse((-1.348, .851), .074, .074, 72)
    panel(p, LADO, q, 'pintura', h=.014, luz=.0018, off=0, vuelta=.007)
    panel(p, LADO, q, 'pintura', h=.03, luz=.010, off=-.010, vuelta=-.006)
    with p.en(marco_sup(punto(LADO, -1.348, .851), off=-.012)):
        p.caja((.062, 0, -.006), (.030, .040, .010), 'plastico_negro', .003)
        p.tubo([(.066, 0, -.006), (.082, 0, -.020), (.070, 0, -.034)], .0045, 'acero_estampado', segs=10)
        p.caja((-.058, 0, -.006), (.012, .016, .014), 'plastico_blanco', .002)
    return p.terminar()


CIN_D = [(.745, 1.018), (.514, 1.049), (.15, 1.063), (-.2145, 1.074)]
CIN_T = [(-.2145, 1.074), (-.658, 1.088), (-.960, 1.099), (-1.012, 1.125)]


def cazoleta(x, z):
    """Hundido de la chapa detrás de la manija."""
    def f(p3, uv):
        r = np.clip(np.hypot((p3[:, 0] - x) / .046, (p3[:, 2] - z) / .034), 0, 1)
        return -.0075 * (1 + np.cos(r * math.pi))
    return f


def manija(p, x, z, llave=False):
    """Manija de tirar: cazoleta, puente y cilindro."""
    c = punto(LADO, x, z)
    with p.en(marco_sup(c)):
        # X del marco queda hacia atrás o adelante según el lado: el puente es casi simétrico
        q = [(-.080, 0, .002), (-.074, 0, .010), (-.050, 0, .0190), (0, 0, .0225), (.045, 0, .0195), (.066, 0, .012), (.072, 0, .002)]
        r = suavizar(q, .005)
        p.barrido(circulo(1, 18), r, 'pintura', arriba=(0, 0, 1), escala=lambda t: .0078 + .0030 * math.sin(math.pi * t))
        for dx, a in ((-.078, .013), (.075, .017)):
            p.prisma(elipse((0, 0), a, .0150, 36), .006, 'pintura', marco((dx, 0, .002)), bisel=.0025, seg=3)
        p.torno([(0, .0062), (.0062, .0062), (.0070, .0050), (.0070, .003)][::-1], 'cromo' if llave else 'pintura', (.075, 0, 0), (0, 0, 1), segs=28)
        if llave:
            p.caja((.075, 0, .0062), (.0012, .0065, .0010), 'plastico_negro', 0)


def interior_puerta(p, cont, hue, off=-.066):
    """Contrachapa de la puerta, burlete, barra antiimpacto."""
    q = OB_PTA.a2d(une(*cont))
    c = correr(densificar(q, .012), .020)
    panel(p, OB_PTA, c, 'pintura', [OB_PTA.a2d(LADO.sube(densificar(np.array(redondear(x, .025, 5)), .02))) for x in hue], h=.035, luz=0, off=off, vuelta=.006)
    d = densificar(q, .012)
    S._cinta(p, [OB_PTA.sube(correr(d, .004), -.012), OB_PTA.sube(correr(d, .007), -.026), OB_PTA.sube(correr(d, .012), -.034), OB_PTA.sube(correr(d, .020), off)], 'pintura')
    p.tubo(OB_PTA.sube(densificar(correr(q, .015), .025), -.040), .0055, 'goma', segs=8, suave=False, cerrado=True)


def marco_ventana(p, cont, vids):
    """Cara interior del marco de la ventana y burletes del vidrio."""
    q = OB_PTA.a2d(une(*cont))
    h = [OB_PTA.a2d(une(v)) for v in vids]
    panel(p, OB_PTA, q, 'pintura', h, h=.03, luz=.010, off=-.036, vuelta=-.030, vuelta_huecos=False)
    for v in h:
        d = densificar(v, .010)
        S._cinta(p, [OB_PTA.sube(correr(d, -.001), -.0022), OB_PTA.sube(correr(d, .002), -.0010), OB_PTA.sube(correr(d, .0045), -.0040), OB_PTA.sube(correr(d, .0045), -.022), OB_PTA.sube(correr(d, -.001), -.036)], 'goma')


def espejo(p):
    """Retrovisor exterior: carcasa, base y cristal."""
    ys = np.concatenate([np.linspace(.735, .760, 5), np.linspace(.775, .895, 14), np.linspace(.900, .9135, 6)])
    sec, bor = [], []
    n = 40
    for y in ys:
        t = (y - .735) / .1785
        k = (1 - max(0, (t - .52) / .485) ** 3.2) ** .5 * (1 - .20 * max(0, .25 - t) / .25)
        zc = 1.058 + .006 * t
        hz = .061 * k * (1 - .06 * (1 - t))
        prof_ = .070 * k ** .8
        xb = .588 - .012 * t                              # plano del cristal
        s = []
        for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
            ca, sa = math.cos(a), math.sin(a)
            e = .62
            u = math.copysign(abs(ca) ** e, ca)
            w = math.copysign(abs(sa) ** e, sa)
            s.append((xb + (prof_ * abs(u) ** 1.15 if u > 0 else .012 * u * k), y, zc + hz * w * (1 - .12 * max(0, u))))
        sec.append(s)
    p.loft(sec, 'pintura')
    # borde y cristal, mirando hacia atrás
    M = marco_xy((.5745, .823, 1.061), (.066, 1, .02), (-1, .066, 0))
    b = redondear([(-.076, -.044), (.052, -.050), (.074, -.036), (.076, .030), (.060, .048), (-.070, .046)], .020, 6)
    with p.en(M):
        p.prisma(correr(np.array(b), -.007), .010, 'plastico_negro', marco((0, 0, -.001)), bisel=.003)
        p.prisma(b, .003, 'espejo', marco((0, 0, .0045)), bisel=.0008)
    # brazo y triángulo de la base
    c = float(S.lado_y(.635, 1.045))
    p.loft([[(.640 + a * .040, c - .006, 1.028 + d * .020) for a, d in circulo(1, 24)], [(.632 + a * .034, c + .018, 1.024 + d * .014) for a, d in circulo(1, 24)],
            [(.622 + a * .032, .765, 1.026 + d * .014) for a, d in circulo(1, 24)], [(.615 + a * .030, .790, 1.032 + d * .014) for a, d in circulo(1, 24)]], 'plastico_negro')
    t = LADO.sube(densificar(np.array(redondear([(.725, 1.030), (.560, 1.052), (.575, 1.195), (.600, 1.170)], .008, 4)), .010), .0)
    panel(p, LADO, LADO.a2d(t), 'plastico_negro', h=.02, luz=0, off=.004, vuelta=.006)
    for dz, dx in ((-.0, .055), (.0, -.04), (.075, -.03)):
        p.tornillo((.640 + dx * .5, c - .040, 1.050 + dz), (0, -1, 0), 6, .02, 'tuerca_brida', nombre='Tuerca del espejo')


def moldura_cintura(p, cin):
    """Goma exterior al pie de los vidrios."""
    u = LADO.a2d(cin)
    S._cinta(p, [LADO.sube(u + np.array([0, -.004]), .0005), LADO.sube(u + np.array([0, 0]), .0045), LADO.sube(u + np.array([0, .010]), .0035), LADO.sube(u + np.array([0, .013]), -.008)], 'goma', False)


def bisagras(p, x, y=.785):
    for z in (.45, .82):
        yy = float(S.lado_y(x, z)) - .044
        p.caja((x - .030, yy, z), (.050, .008, .052), 'pintura', .003)
        p.cil((x + .002, yy + .004, z - .030), (x + .002, yy + .004, z + .030), .0065, 'zincado')
        for dz in (-.015, .015):
            p.tornillo((x - .034, yy - .004, z + dz), (0, -1, 0), 8, .02, 'brida', nombre='Bulón de la bisagra de la puerta')
    yy = float(S.lado_y(x, .64)) - .055
    p.caja((x + .010, yy, .640), (.110, .005, .016), 'acero', .002)           # tirante limitador
    p.caja((x - .035, yy, .640), (.020, .030, .034), 'acero_negro', .003)


def puerta_del():
    p = Pieza('puerta_del_izq')
    cin = lin(LADO, CIN_D, True)
    corte = lin(LADO, [(-.2145, 1.074), (-.2145, .316)])
    cont = [puerta_frente, cin, corte, piso_d]
    pan(p, OB_PTA, cont, 'pintura', h=.013, extra=cazoleta(-.087, .948))
    arr = lin(LADO, [(-.2145, 1.425), (-.2145, 1.074)])
    k = int(np.argmin(np.abs(puerta_techo[:, 0] + .2145)))
    vid = lin(LADO, redondear([(.545, 1.068), (.335, 1.352), (.29, 1.377), (-.145, 1.386), (-.145, 1.094)], .02, 5) + [(.545, 1.068)])
    cm = [parante_puerta, puerta_techo[:k], arr, cin[::-1]]
    pan(p, OB_PTA, cm, 'negro_brillo', [une(vid)], h=.016, off=-.002)
    marco_ventana(p, cm, [vid])
    with p.parte('vidrio'):
        pan(p, OB_PTA, [vid], 'vidrio', h=.04, luz=-.004, off=-.012, vuelta=.0035)
    interior_puerta(p, cont, [[(.62, .42), (.62, .80), (.30, .88), (.30, .42)], [(.24, .42), (.24, .88), (-.05, .88), (-.05, .42)]])
    p.cano((.74, float(S.lado_y(.74, .60)) - .030, .600), (-.17, float(S.lado_y(-.17, .56)) - .030, .560), .0165, .014, 'acero_negro')
    moldura_cintura(p, cin[8:-1])
    manija(p, -.087, .948, True)
    espejo(p)
    bisagras(p, .800)
    return p.terminar()


def puerta_tra():
    p = Pieza('puerta_tra_izq')
    cin = lin(LADO, CIN_T, True)
    ven = lin(LADO, [(-1.012, 1.125), (-1.020, 1.25), (-1.005, 1.345), (-.965, 1.395), (-.93, 1.418)], True)
    sub = lin(LADO, [(-.2145, .316), (-.2145, 1.074)])
    cont = [sub, cin, ven, puerta_cola, piso_t]
    pan(p, OB_PTA, cont, 'pintura', h=.013, extra=cazoleta(-.972, .982))
    k = int(np.argmin(np.abs(puerta_techo[:, 0] + .2145)))
    v1 = lin(LADO, redondear([(-.285, 1.098), (-.285, 1.386), (-.655, 1.386), (-.655, 1.112)], .012, 5) + [(-.285, 1.098)])
    v2 = lin(LADO, redondear([(-.695, 1.114), (-.695, 1.384), (-.93, 1.378), (-.985, 1.33), (-.978, 1.128)], .02, 5) + [(-.695, 1.114)])
    cm = [lin(LADO, [(-.2145, 1.074), (-.2145, 1.425)]), puerta_techo[k:], ven[::-1], cin[::-1]]
    pan(p, OB_PTA, cm, 'negro_brillo', [une(v1), une(v2)], h=.016, off=-.002)
    marco_ventana(p, cm, [v1, v2])
    with p.parte('vidrio'):
        pan(p, OB_PTA, [v1], 'vidrio_oscuro', h=.04, luz=-.004, off=-.012, vuelta=.0035)
    pan(p, OB_PTA, [v2], 'vidrio_oscuro', h=.04, luz=-.004, off=-.012, vuelta=.0035)
    bajo = [sub, cin, lin(LADO, [(-1.012, 1.125), (-1.140, 1.120)]), puerta_cola[int(np.argmin(np.abs(puerta_cola[:, 2] - 1.115))):], piso_t]
    interior_puerta(p, bajo, [[(-.34, .42), (-.34, .90), (-.62, .90), (-.62, .42)], [(-.69, .50), (-.69, .90), (-.96, .90), (-.92, .66)]])
    p.cano((-.27, float(S.lado_y(-.27, .60)) - .030, .600), (-.98, float(S.lado_y(-.98, .66)) - .032, .660), .0165, .014, 'acero_negro')
    moldura_cintura(p, cin[1:-3])
    manija(p, -.972, .982)
    bisagras(p, -.232)
    return p.terminar()


TODAS = dict(casco=casco, capo=capo, paragolpes_del=paragolpes_del, paragolpes_tra=paragolpes_tra, parrilla=parrilla, porton=porton, parabrisas=parabrisas,
             limpiaparabrisas=limpiaparabrisas, tapa_combustible=tapa_combustible, puerta_del=puerta_del, puerta_tra=puerta_tra,
             faro=luces.faro, calavera=luces.calavera, antiniebla=luces.antiniebla)
PAR = ('puerta_del', 'puerta_tra', 'faro', 'calavera', 'antiniebla')


def construir():
    q = os.environ.get('SOLO')
    for k, f in TODAS.items():
        if q and k not in q.split(','):
            continue
        t0 = time.time()
        ob = f()
        print(f'    {time.time() - t0:.1f} s')
        if k in PAR:
            espejar(ob, ob['pid'].replace('_izq', '_der'))
