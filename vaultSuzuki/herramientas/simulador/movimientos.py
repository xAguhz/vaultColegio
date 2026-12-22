"""Exporta 3D/simulador/movimientos.json: ejes, recorridos y cotas que usa el visor para mover los mecanismos.
Todo en ejes del modelo (X adelante, Y izquierda, Z arriba, metros). Salen de los mismos guiones que arman las piezas.
Uso: blender -b --factory-startup --python movimientos.py"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c        # noqa: E402
import g_tren as t       # noqa: E402
import g_motor as m      # noqa: E402
import g_rodado as g     # noqa: E402
import g_chasis as h     # noqa: E402
import g_carroceria as k # noqa: E402
from mathutils import Vector as V  # noqa: E402

r = lambda v, n=5: [round(float(x), n) for x in v]
val = {}
for lado in ('adm', 'esc'):
    d, L = t.eje_valvula(lado)
    val[lado] = dict(d=r(d), L=round(L, 5), x=t.X_LEVA[lado], alza=t.ALZA[lado], ang=round(math.degrees(math.atan2(d.x, d.z)), 3), nariz=[round(t.nariz(lado, i), 3) for i in range(4)])
sal = dict(
    motor=dict(eje=[c.CIG_X, c.CIG_Z], man=t.MAN, biela=c.BIELA, cil=list(c.CIL_Y), ang=list(t.ANG), desfase=list(t.DESFASE), zl=t.ZL, semi=t.SEMI, base=t.R_BASE, dyv=t.DYV, val=val,
               cadena=[r(p) for p in t.ESL], paso=float(t.PASO), agua=[t.WX, t.WZ], gen=list(m.GEN), comp=list(m.COMP), loco=list(m.LOCO),
               r=dict(cig=m.R_CIG, agua=m.R_BOMBA, gen=m.R_GEN, comp=m.R_COMP, loco=m.R_LOCO), vent=r(m.C_VENT), mar=r(m.MAR)),
    caja=dict(ei=[t.EI.x, t.EI.z], ec=[t.EC.x, t.EC.z], ed=[t.ED.x, t.ED.z], eg=[round(t.EG.x, 5), round(t.EG.z, 5)], pares={k: list(v[:2]) for k, v in t.PARES.items()},
              pf=t.Z_PF, cf=t.Z_CF, ri=t.Z_RI, rl=t.Z_RL, rc=t.Z_RC, torre=r(t.TORRE), des=r(t.E_DES), rec=[t.Y_REC, t.Z_REC], cambio=r(t.P_CAMBIO), selec=r(t.P_SELEC), dif_y=0.128),
    carro=dict(limpia=[[r(k.punto(k.ARRIBA, 1.050 - .37 * y * y, y)), r(k.marco_sup(k.punto(k.ARRIBA, 1.050 - .37 * y * y, y), (1, 0, 0)).to_3x3() @ V((0, 0, 1)))] for y in (.470, -.030)],
               luneta=[r(k.punto(k.ATRAS, 0, 1.088)), r(k.marco_sup(k.punto(k.ATRAS, 0, 1.088), off=0).to_3x3() @ V((0, 0, 1)))]),
    chasis=dict(puntal=[r(g.P_BASE), r(g.P_TOPE)], rotula=r(g.P_ROT), dir=r(g.P_DIR), brazo=[r(g.B_DEL), r(g.B_TRA)], disco_y=g.Y_DISCO, crem=[1.003, 0.360], viga=[round(h.B_EJE.x, 5), round(h.B_EJE.z, 5)], res=[h.C_RES.x, h.C_RES.y], at=[r(h.A_INF), r(h.A_SUP)], xf=c.XF, xr=c.XR, yf=c.YF, yr=c.YR, za=c.ZA),
)
import g_electrico as e  # noqa: E402
gv = e._varillaje()
sal['carro']['var'] = dict(n=r(e.N_LIM), **{k: r(e._3d(gv[k], 0)) for k in ('A', 'B', 'C', 'man', 'pin', 'pin2')})
sal['carro']['elev'] = {k: dict(M=[r(w) for w in M], L=L, a=round(A, 5), pin=[(e.R_SECTOR + .0085) * math.cos(e.A_PINON), (e.R_SECTOR + .0085) * math.sin(e.A_PINON)], i=e.R_SECTOR / .0085)
                        for k, M, L, A in (('del', e.M_DEL, e.L_DEL, e.A_DEL), ('tra', e.M_TRA, e.L_TRA, e.A_TRA))}
f = os.path.join(c.SALIDA, 'movimientos.json')
json.dump(sal, open(f, 'w'), separators=(',', ':'))
print(f, os.path.getsize(f), len(sal['motor']['cadena']))
