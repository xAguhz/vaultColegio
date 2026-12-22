"""Arma 3D/simulador/datos.json (público) con los datos del vaultSuzuki y los textos propios de contenido.py.
Uso: python3 datos_publicos.py"""
import json
import os
import contenido as C
from laminas import clave

AQUI = os.path.dirname(os.path.abspath(__file__))
VAULT = os.path.dirname(os.path.dirname(AQUI))
VIEJO = os.path.join(VAULT, '3D', 'visor')
lee = lambda *r: json.load(open(os.path.join(*r), encoding='utf-8'))
piezas = lee(AQUI, 'piezas.json')
fichas, tecnica, circuitos = lee(VIEJO, 'fichas.json'), lee(VIEJO, 'tecnica.json'), lee(VIEJO, 'circuitos.json')

RENOMBRE = {'accesorios': ['alternador', 'correas', 'compresor_ac']}      # antes era una sola pieza


def pids(ls):
    out = []
    for p in ls:
        out += RENOMBRE.get(p, [p])
    return list(dict.fromkeys(out))


sal = dict(conjuntos=fichas['conjuntos'], piezas={}, circuitos={}, flujos=C.FLUJOS, dtc=C.DTC, sinonimos=C.SINONIMOS, versiones=C.VERSIONES,
           mantenimiento=dict(km=C.KM, meses=C.MESES, nota=C.NOTA_PLAN, guias=C.GUIAS, plan=[dict(g=g, t=t, v=v.split(), pz=p, guia=q) for g, t, v, p, q in C.PLAN]))
for pid in piezas:
    d = dict(fichas['piezas'].get(pid) or C.FICHAS.get(pid) or {})
    t = dict(tecnica.get(pid) or {})
    if not d and pid in ('alternador', 'correas', 'compresor_ac'):
        d = dict(fichas['piezas'].get('accesorios') or {})
    if pid == 'alternador' and not t:
        t = {k: v for k, v in (tecnica.get('accesorios') or {}).items() if k != 'desmontaje'}
    if pid in C.DESMONTAJE:
        t['desmontaje'] = C.DESMONTAJE[pid]
    if 'desmontaje' in t:
        t['desmontaje'] = dict(t['desmontaje'], antes=[p for p in pids(t['desmontaje']['antes']) if p != pid])
    d.update(t)
    sal['piezas'][pid] = d
for k, c in circuitos.items():
    sal['circuitos'][k] = dict(c, piezas=pids(c['piezas']))



def a_la_izquierda(o):
    if isinstance(o, dict):
        return {k: a_la_izquierda(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        # las láminas que muestran el volante a la derecha o la caja automática no van
        return [a_la_izquierda(v) for v in o if not (isinstance(v, list) and len(v) == 2 and (v[1], None) in C.TEXTO_IZQ)]
    if isinstance(o, str):
        for a, b in C.TEXTO_IZQ:
            if b and a in o:
                return o.replace(a, b)
    return o


sal = a_la_izquierda(sal)
for c, x in sal['conjuntos'].items():                        # láminas propias, sacadas del visor con laminas.py
    x['laminas'] = [[f'{clave(c)}_{i}.jpg', f'{c}: {t}'] for i, t in ((1, 'armado'), (2, 'en despiece')) if os.path.exists(os.path.join(VAULT, '3D', 'simulador', 'laminas', f'{clave(c)}_{i}.jpg'))]
sal['piezas']['volante']['datos'] = [['Lado', 'izquierdo']] + [x for x in sal['piezas']['volante'].get('datos', []) if x[1] != 'derecho']
for k in C.NO_APLICA:
    sal['circuitos'].pop(k, None)
errores = []
for donde, ls in [(f"plan {x['t']}", x['pz']) for x in sal['mantenimiento']['plan']] + [(f"guía {k}", g['saca']) for k, g in C.GUIAS.items()] + \
        [(f"flujo {f['t']}", f['piezas'] + [z for s in f['pasos'] for z in s['pz']]) for f in C.FLUJOS] + [(k, v[1]) for k, v in C.DTC.items()] + \
        [(p, d['desmontaje']['antes']) for p, d in sal['piezas'].items() if 'desmontaje' in d] + [(k, c['piezas']) for k, c in sal['circuitos'].items()]:
    errores += [f'{donde}: {p}' for p in ls if p not in piezas]
for x in sal['mantenimiento']['plan']:
    if x['guia'] not in C.GUIAS or len(x['v']) != 6:
        errores.append('plan ' + x['t'])


def ciclo(p, camino=()):
    if p in camino:
        errores.append('ciclo ' + ' > '.join(camino + (p,)))
        return
    for q in sal['piezas'][p].get('desmontaje', {}).get('antes', []):
        ciclo(q, camino + (p,))


for p in piezas:
    ciclo(p)
print('errores:', errores or 'ninguno')
print('sin ficha:', [p for p, d in sal['piezas'].items() if not d.get('que')])
print('sin desmontaje:', [p for p, d in sal['piezas'].items() if 'desmontaje' not in d])
f = os.path.join(VAULT, '3D', 'simulador', 'datos.json')
json.dump(sal, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f, os.path.getsize(f))
