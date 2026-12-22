"""Exporta las capas del simulador (GLB comprimido, ver glb.py), la tornillería y el índice capas.json.

    blender -b --factory-startup --python exportar.py -- [capa ...]      (sin capas: todas)

Toma los .blend que dejó armar.py. Por cada malla hornea la oclusión ambiental de la pieza en colores de
vértice (así las cavidades se ven oscuras sin costo en el visor) y separa las partes móviles en nodos pid#parte.
"""
import json
import os
import sys
import time

import bmesh
import bpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun  # noqa: E402
import glb  # noqa: E402

GRUPOS = ['carroceria', 'rodado', 'chasis', 'motor', 'tren', 'interior', 'electrico', 'sensores']
TITULOS = [('exterior', 'Exterior'), ('chasis', 'Chasis'), ('motor', 'Motor y caja'), ('interior', 'Interior'),
           ('electrico', 'Electricidad'), ('mecanismos', 'Por dentro')]
CAPAS = os.path.join(comun.SALIDA, 'capas')
GPU = True


def cargar(capa):
    """Trae a la escena las piezas de esa capa desde todos los grupos construidos."""
    obs = []
    quiero = {k for k, v in comun.PIEZAS.items() if v['capa'] == capa}
    for g in GRUPOS:
        r = os.path.join(comun.OBRA, g + '.blend')
        if not os.path.exists(r):
            continue
        with bpy.data.libraries.load(r) as (src, dst):
            dst.objects = [n for n in src.objects if n.split('.')[0] in quiero]
        for o in dst.objects:
            if o is not None and 'pid' in o and o['pid'] not in {x['pid'] for x in obs}:
                bpy.context.scene.collection.objects.link(o)
                obs.append(o)
    return obs


def cycles():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = t
            pr.refresh_devices()
            if any(d.type == t for d in pr.devices):
                for d in pr.devices:
                    d.use = d.type == t
                sc.cycles.device = 'GPU'
                break
        except TypeError:
            pass
    sc.cycles.samples = 24
    sc.world = bpy.data.worlds.new('w')
    sc.world.light_settings.distance = 0.22          # alcance de la oclusión, en metros
    sc.render.bake.target = 'VERTEX_COLORS'


def oclusion(obs):
    """Oclusión de cada malla única, con las demás piezas ocultas (si no, al desarmar quedarían manchas)."""
    vistas = {}
    for o in obs:
        vistas.setdefault(o.data.name, o)
    for o in obs:
        o.hide_render = True
    for o in vistas.values():
        me = o.data
        for c in list(me.color_attributes):
            me.color_attributes.remove(c)
        me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
        me.color_attributes.active_color_index = 0
        me.color_attributes.render_color_index = 0
        o.hide_render = False
        with bpy.context.temp_override(active_object=o, object=o, selected_objects=[o], selected_editable_objects=[o]):
            bpy.context.view_layer.objects.active = o
            for x in bpy.context.selected_objects:
                x.select_set(False)
            o.select_set(True)
            bpy.ops.object.bake(type='AO')
        o.hide_render = True
        d = me.color_attributes['Color'].data
        c = np.empty(len(d) * 4)
        d.foreach_get('color', c)
        c = c.reshape(-1, 4)
        c[:, :3] = np.clip(0.18 + 0.82 * c[:, :3] ** 0.9 * 1.06, 0, 1)      # nunca negro del todo
        c[:, 3] = 1
        d.foreach_set('color', c.ravel())


def separar(o):
    """Mallas de una pieza: {'' : lo fijo, 'parte': lo que se mueve}."""
    if 'partes' not in o:
        return {'': o.data}
    ns = json.loads(o['partes'])
    me = o.data
    at = np.empty(len(me.polygons), int)
    me.attributes['parte'].data.foreach_get('value', at)
    out = {}
    for i, n in enumerate(ns):
        nombre = f'{me.name}~{n}'
        m = bpy.data.meshes.get(nombre)
        if m is None and (at == i).any():
            m = me.copy()
            m.name = nombre
            bm = bmesh.new()
            bm.from_mesh(m)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[f for f, a in zip(bm.faces, at) if a != i], context='FACES')
            bm.to_mesh(m)
            bm.free()
        if m is not None:
            out[n] = m
    return out


A_YUP = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])


def exportar_capa(capa, indice, tornillos):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    comun._MATS.clear()
    obs = cargar(capa)
    if not obs:
        print('sin piezas:', capa)
        return
    cycles()
    oclusion(obs)
    tri = {}
    piezas = {}
    for o in obs:
        pid = o['pid']
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        tri[o.data.name] = n
        v = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get('co', v)
        M = np.array(o.matrix_world)
        v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        lo, hi = v.min(0), v.max(0)
        # caja en ejes del visor (x, z, -y)
        piezas[pid] = dict(tri=n, lo=[round(float(q), 4) for q in (lo[0], lo[2], -hi[1])], hi=[round(float(q), 4) for q in (hi[0], hi[2], -lo[1])],
                           partes=[q for q in json.loads(o['partes']) if q] if 'partes' in o else [])
        t = json.loads(o.get('tornillos', '[]'))
        if t:
            tornillos[pid] = [dict(p=[round(q['p'][0], 5), round(q['p'][2], 5), round(-q['p'][1], 5)],
                                   e=[round(q['e'][0], 4), round(q['e'][2], 4), round(-q['e'][1], 4)],
                                   **{k: q[k] for k in ('M', 'L', 't', 'mat', 'par', 'llave', 'n') if q.get(k) is not None},
                                   **({'g': q.get('parte') or q.get('g')} if q.get('parte') or q.get('g') else {})) for q in t]
    g = glb.GLB()
    raiz = g.nodo(name=capa, matrix=A_YUP.T.ravel().tolist())
    hechas = {}
    for o in obs:
        k = dict(name=o['pid'])
        M = np.array(o.matrix_world)
        if not np.allclose(M, np.eye(4)):
            k['matrix'] = [float(x) for x in M.T.ravel()]
        n0 = g.nodo(raiz, **k)
        for parte, me in separar(o).items():
            if me.name not in hechas:
                hechas[me.name] = g.malla(me, [m.name.split('.')[0] for m in me.materials])
            i, c, h = hechas[me.name]
            pad = n0 if not parte else g.nodo(n0, name=f"{o['pid']}#{parte}")
            g.nodo(pad, mesh=i, translation=[float(x) for x in c], scale=[h] * 3)
    os.makedirs(CAPAS, exist_ok=True)
    f = os.path.join(CAPAS, capa + '.glb')
    g.guardar(f)
    indice[capa] = dict(piezas=piezas, triangulos=sum(tri.values()), glb=os.path.getsize(f))
    print(f'CAPA {capa}: {len(obs)} piezas, {sum(tri.values())} triángulos, {os.path.getsize(f) / 1e6:.2f} MB, {time.time() - t0:.0f} s')


def exportar_tornillos():
    """Biblioteca de tornillos: una malla por tipo, con M = 1 (el visor la escala e instancia)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    comun._MATS.clear()
    g = glb.GLB()
    for k, p in comun.biblioteca_tornillos().items():
        ob = p._objeto(k)
        comun._acabar_malla(ob, 35)
        i, c, h = g.malla(ob.data, [m.name.split('.')[0] for m in ob.data.materials])
        g.nodo(name=k, mesh=i, translation=[float(x) for x in c], scale=[h] * 3)
    print('tornillos', g.guardar(os.path.join(CAPAS, 'tornillos.glb')))


def main():
    pedidas = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    fi, ft = os.path.join(comun.SALIDA, 'capas.json'), os.path.join(comun.SALIDA, 'tornillos.json')
    viejo = {c['id']: c for c in json.load(open(fi))['capas']} if os.path.exists(fi) else {}
    tornillos = json.load(open(ft)) if os.path.exists(ft) else {}
    os.makedirs(CAPAS, exist_ok=True)
    exportar_tornillos()
    nuevo = {}
    for c, _ in TITULOS:
        if not pedidas or c in pedidas:
            exportar_capa(c, nuevo, tornillos)
    # se relee por si otra exportación (en paralelo) escribió recién
    viejo = {c['id']: c for c in json.load(open(fi))['capas']} if os.path.exists(fi) else viejo
    tj = json.load(open(ft)) if os.path.exists(ft) else {}
    tj.update({k: v for k, v in tornillos.items() if not pedidas or comun.PIEZAS[k]['capa'] in pedidas})
    sal = []
    for c, tit in TITULOS:
        d = nuevo.get(c) or viejo.get(c)
        if d:
            conj = list(dict.fromkeys(v['conjunto'] for v in comun.PIEZAS.values() if v['capa'] == c))
            sal.append(dict(id=c, titulo=tit, conjuntos=conj, triangulos=d['triangulos'], glb=d['glb'], piezas=d['piezas']))
    json.dump(dict(capas=sal), open(fi, 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(tj, open(ft, 'w'), ensure_ascii=False, separators=(',', ':'))
    info = {k: dict(nombre=v['nombre'], conjunto=v['conjunto'], capa=v['capa'], explode=[round(v['explode'][0], 3), round(v['explode'][2], 3), round(-v['explode'][1], 3)])
            for k, v in comun.PIEZAS.items()}
    json.dump(info, open(os.path.join(comun.SALIDA, 'piezas.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(comun.MATERIALES, open(os.path.join(comun.SALIDA, 'materiales.json'), 'w'), ensure_ascii=False, separators=(',', ':'))


main()
