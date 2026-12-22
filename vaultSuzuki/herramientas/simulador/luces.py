"""Faros, calaveras y antinieblas, con reflectores, lámparas, lentes y carcasas."""
from juntas import *  # noqa: F401,F403


def lampara(p, pos, eje, tipo='h4'):
    """Lámpara con ampolla, casquillo y filamento."""
    with p.en(marco(pos, eje)):
        if tipo == 'h4':
            p.torno([(0, -.010), (.0190, -.010), (.0205, -.006), (.0205, 0), (.0090, .002), (.0085, .012), (0, .012)], 'zincado', segs=32)
            p.torno([(.0078, .008), (.0084, .014), (.0084, .044), (.0070, .052), (.0030, .057), (0, .058)], 'vidrio', segs=28)
            p.torno([(.0078, .046), (.0086, .046), (.0080, .0525), (.0035, .0578), (0, .0588)], 'acero_negro', segs=28)
            for x, z in ((-.002, .022), (.002, .035)):
                p.cil((x, -.0025, z), (x, .0025, z), .0008, 'filamento', bisel=0, segs=8)
                for y in (-.0025, .0025):
                    p.cil((x, y, .010), (x, y, z), .0004, 'acero', bisel=0, segs=6)
        else:
            m = 'lente_ambar' if tipo == 'ambar' else 'vidrio'
            k = .62 if tipo == 'chica' else 1
            p.torno([(0, -.012 * k), (.0078 * k, -.012 * k), (.0078 * k, .004 * k), (0, .004 * k)], 'bronce', segs=24)
            p.torno([(.0075 * k, .003 * k), (.0105 * k, .012 * k), (.0125 * k, .021 * k), (.0110 * k, .029 * k), (.0065 * k, .034 * k), (0, .0355 * k)], m, segs=28)
            p.cil((-.003 * k, 0, .018 * k), (.003 * k, 0, .018 * k), .0007, 'filamento', bisel=0, segs=8)


def casco_atras(p, cont3, dx, k, mat, off=-.006):
    """Carcasa: del borde de la óptica a una tapa trasera achicada."""
    a = np.asarray(cont3)
    n = normal(a)
    c = a.mean(0)
    filas = [a + n * off, a + n * (off - .012)]
    for t in (.35, .7, .93, 1.0):
        q = c + (a - c) * (1 - (1 - k) * t ** .8)
        q[:, 0] = a[:, 0] * (1 - t) + (c[0] + dx) * t + (n[:, 0] * off)
        filas.append(q)
    q = c + (a - c) * k * .92
    q[:, 0] = c[0] + dx * 1.03
    filas.append(q)
    S._cinta(p, filas, mat)
    p.agregar(q, [tuple(range(len(q)))], mat)
    return c + np.array([dx * 1.03, 0, 0])


def faro():
    p = Pieza('faro_izq')
    cont = une(faro_int, faro_sup, faro_ext, faro_inf)
    pan(p, OB_FARO, [cont], 'lente', h=.011, off=-.001, vuelta=.014, radio=.003)
    C1, C2 = (.592, .706), (.634, .826)
    a1 = elipse(C1, .078, .074, 72)
    clip = FRENTE.a2d(cont)
    a1 = densificar(recorte(correr(clip, .016), a1), .0065)
    a2 = elipse(C2, .058, .037, 56)
    a2 = densificar(recorte(correr(clip, .012), a2), .0065)
    a3 = elipse((.492, .648), .017, .017, 28)
    r = [FRENTE.sube(q, -.026) for q in (a1, a2, a3)]
    # bisel: la máscara plateada alrededor de los reflectores
    q = OB_FARO.a2d(cont)
    hue = [OB_FARO.a2d(FRENTE.sube(x)) for x in (a1, a2, a3)]
    panel(p, OB_FARO, q, 'plata_mate', hue, h=.012, luz=.004, off=-.026, vuelta=.012, vuelta_huecos=False)
    labio(p, OB_FARO, q)
    for x, anillo in zip((a1, a2, a3), r):
        S._cinta(p, [FRENTE.sube(correr(x, -.004), -.0255), FRENTE.sube(x, -.0235), FRENTE.sube(correr(x, .001), -.029)], 'cromo')
    xf1, xf2 = r[0][:, 0].mean() - .105, r[1][:, 0].mean() - .085
    cuenco(p, r[0], (xf1, *C1), 'reflector', .0012, .0085, n=22, exp=2.0)
    cuenco(p, r[1], (xf2, *C2), 'reflector', .0009, .0070, n=16, exp=1.8)
    cuenco(p, r[2], (r[2][:, 0].mean() - .030, .492, .648), 'reflector', 0, n=8)
    lampara(p, (xf1 + .004, *C1), (1, 0, 0), 'h4')
    # pantalla delante de la lámpara principal
    p.torno([(.0135, .058), (.0150, .060), (.0150, .068), (.0100, .072), (0, .073)], 'plata_mate', (xf1 + .004, *C1), (1, 0, 0), segs=32)
    for a in (90, 210, 330):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.cil((xf1 + .012, C1[0] + .017 * ca, C1[1] + .017 * sa), (xf1 + .066, C1[0] + .0145 * ca, C1[1] + .0145 * sa), .0010, 'plata_mate', segs=8)
    lampara(p, (xf2 + .004, *C2), (1, 0, 0), 'ambar')
    lampara(p, (r[2][:, 0].mean() - .028, .492, .648), (1, 0, 0), 'chica')
    # estrías finas de la lente lateral
    # carcasa trasera, tapas y ficha
    b = casco_atras(p, S.np.array(une(cont)), -.085, .80, 'plastico_negro', -.015)
    x = b[0]
    p.torno([(0, .020), (.020, .020), (.024, .014), (.034, .012), (.040, .004), (.041, -.012), (.036, -.014)][::-1], 'goma', (x - .004, *C1), (-1, 0, 0), segs=48)
    p.caja((x - .030, *C1), (.028, .032, .026), 'plastico_blanco', .003)
    p.torno([(.022, 0), (.022, .010), (.018, .014), (.018, .022), (0, .022)], 'plastico_gris', (x - .002, C2[0] - .01, C2[1] - .02), (-1, 0, 0), segs=6)
    p.torno([(.0085, 0), (.0085, .016), (.005, .018), (.005, .030), (0, .030)], 'plastico_blanco', (x, .50, .69), (-1, 0, 0), segs=24)   # regulador
    # orejas de fijación
    for c, eje in (((x - .010, .560, .812), (0, 0, 1)), ((x + .015, .688, .628), (0, 1, 0)), ((x + .06, .468, .605), (1, 0, 0))):
        p.caja(c, (.034, .030, .006) if eje[2] else (.034, .006, .030) if eje[1] else (.006, .030, .034), 'plastico_negro', .002)
        p.tornillo(V(*c) + V(*eje) * .003, eje, 6, .018, 'brida', nombre='Bulón del faro')
    return p.terminar()


def labio(p, pro, q):
    """Cordón de sellado del borde de la óptica."""
    c = correr(densificar(q, .011), .0035)
    S._cinta(p, [pro.sube(correr(c, -.0015), -.010), pro.sube(c, -.006), pro.sube(correr(c, .004), -.010), pro.sube(correr(c, .004), -.024)], 'plastico_negro')


def calavera():
    p = Pieza('calavera_izq')
    cont = une(cala_int, cala_inf, cala_ext[::-1])
    q = OB_CALA.a2d(cont)
    amb = [(.656, .871), (.680, .905), (.722, .905), (.737, .886), (.737, .862), (.726, .836), (.650, .836)]
    mar = [(.641, .829), (.725, .829), (.738, .806), (.738, .780), (.727, .757), (.618, .757)]
    amb, mar = [une(ATRAS.sube(densificar(np.array(redondear(x, .008, 4)), .008))) for x in (amb, mar)]
    borde = correr(ATRAS.a2d(cont), .007)                 # que ningún sector se salga de la calavera
    amb, mar = [ATRAS.sube(densificar(recorte(borde, ATRAS.a2d(x)), .008)) for x in (amb, mar)]
    ha, hm = OB_CALA.a2d(amb), OB_CALA.a2d(mar)

    def surco(p3, uv):                                  # líneas del moldeado
        return -.0010 * (np.abs(((p3[:, 2] - .742) % .0135) - .0067) < .0016) * (p3[:, 2] < .90)
    panel(p, OB_CALA, q, 'lente_roja', [ha, hm], h=.010, off=.0008, vuelta=.016, radio=.003)
    panel(p, OB_CALA, ha, 'lente_ambar', h=.010, luz=.0004, off=.0004, vuelta=.004)
    panel(p, OB_CALA, hm, 'lente', h=.010, luz=.0004, off=.0004, vuelta=.004)
    # interior: máscara y tres reflectores
    ev = [elipse((.690, .868), .036, .029, 44), elipse((.680, .792), .042, .030, 44), elipse((.655, .955), .030, .034, 44)]
    cl = correr(ATRAS.a2d(cont), .010)
    ev = [densificar(recorte(cl, e), .0065) for e in ev[:2]] + [densificar(ev[2], .0065)]
    r = [ATRAS.sube(e, -.022) for e in ev]
    panel(p, OB_CALA, q, 'plata_mate', [OB_CALA.a2d(ATRAS.sube(e)) for e in ev], h=.014, luz=.004, off=-.022, vuelta=.01, vuelta_huecos=False)
    labio(p, OB_CALA, q)
    for a, t, tip in zip(r, ev, ('ambar', 'clara', 'clara')):
        c = t.mean(0)
        xf = a[:, 0].mean() + .050
        cuenco(p, a, (xf, *c), 'reflector', -.0008, .006, n=14, exp=1.7)
        lampara(p, (xf - .003, *c), (-1, 0, 0), tip)
    # carcasa trasera
    a = np.asarray(cont)
    n = normal(a)
    c = a.mean(0)
    dirc = np.array([.075, -.055, 0])
    fil = [a - n * .015, a - n * .026]
    for t in (.4, .75, 1.0):
        fil.append(c + (a - n * .026 - c) * (1 - .30 * t) + dirc * t)
    S._cinta(p, fil, 'plastico_gris')
    p.agregar(fil[-1], [tuple(range(len(a)))], 'plastico_gris')
    for e in ev:
        m = e.mean(0)
        b = V(c[0] + .078, m[0] - .055, m[1])
        p.torno([(.021, 0), (.021, .008), (.017, .012), (.017, .020), (0, .020)], 'plastico_negro', b, (.8, -.6, 0), segs=6)
    for z, yy in ((.80, .575), (.93, .620)):
        x = punto(ATRAS, yy, z)[0]
        p.tornillo((x + .035, yy - .012, z), (.35, -.93, 0), 6, .02, 'tuerca_brida', nombre='Tuerca de la calavera')
    return p.terminar()


CA = (.592, .428)


def antiniebla():
    p = Pieza('antiniebla_izq')
    x0 = punto(FRENTE, *CA)[0]
    eje = V(1, .10, -.02).normalized()
    b = V(x0 - .036, *CA)
    F = marco(b, eje)
    with p.en(F):
        p.torno([(.0455, -.004), (.0475, 0), (.0475, .006), (.0440, .0085), (.0425, .006)], 'plastico_negro', segs=64)
        r = [(.0430 * math.sqrt(t), .002 - .034 * (1 - t)) for t in np.linspace(.06, 1, 12)]
        p.torno(r[::-1], 'reflector', segs=64)
        p.torno([(.0435, .004), (.0420, .0075), (.030, .0105), (.015, .0125), (0, .013)], 'lente', segs=64)
        p.torno([(0, -.062), (.018, -.062), (.022, -.058), (.024, -.040), (.040, -.024), (.0465, -.006), (.0455, -.002)], 'plastico_negro', segs=48)
        p.caja((0, -.026, -.056), (.022, .028, .020), 'plastico_gris', .003)
        lampara_h = V(0, 0, -.034)
        p.torno([(.0052, 0), (.0056, .004), (.0056, .022), (.003, .027), (0, .028)], 'vidrio', lampara_h, segs=24)
        p.torno([(.0060, .017), (.0066, .019), (.0060, .026), (.003, .0295), (0, .030)], 'plata_mate', lampara_h, segs=24)
        p.cil(lampara_h + V(-.002, 0, .010), lampara_h + V(.002, 0, .010), .0008, 'filamento', bisel=0, segs=8)
        for x, y in ((-.052, .030), (.052, -.030)):
            p.caja((x, y, -.008), (.026, .020, .005), 'plastico_negro', .002)
            p.tornillo((x * 1.08, y, -.005), (0, 0, 1), 5, .016, 'phillips', nombre='Tornillo del antiniebla')
    return p.terminar()
