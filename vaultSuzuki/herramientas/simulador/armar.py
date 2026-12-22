"""Construye un grupo del modelo y, si se pide, le saca fotos de control.

    blender -b --factory-startup --python armar.py -- GRUPO [--foto vista[,vista]] [--piezas pid,pid]
            [--con otro_grupo,otro] [--sin-guardar] [--ancho 1400] [--muestras 48] [--explotar 0.5]

GRUPO es el nombre del script g_GRUPO.py (tiene construir()). Guarda OBRA/GRUPO.blend
(OBRA = $SWIFT_OBRA o ~/.cache/swift_simulador). Las fotos van a OBRA/fotos/GRUPO_vista.png.

Vistas: 34d, 34t, frente, cola, izq, der, planta, abajo, o una cámara propia 'az:elev[:zoom[:x:y:z]]' en
grados (az 0 = desde adelante, 90 = desde la izquierda del auto), encuadrada a las piezas visibles;
zoom > 1 acerca; x:y:z cambia el punto de mira. --solo-foto usa el .blend ya guardado.
--con agrega otros grupos ya construidos (para ver si calzan).
"""
import importlib
import math
import os
import sys
import time

import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun  # noqa: E402
from mathutils import Vector  # noqa: E402

VISTAS = {'34d': (40, 18), '34t': (140, 18), 'frente': (0, 4), 'cola': (180, 4), 'izq': (90, 3), 'der': (270, 3),
          'planta': (0, 89.9), 'abajo': (0, -89.9)}


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    comun._MATS.clear()
    comun._BIB.clear()


def ruta(grupo):
    return os.path.join(comun.OBRA, f'{grupo}.blend')


def traer(grupo):
    """Agrega a la escena las piezas de un grupo ya construido."""
    with bpy.data.libraries.load(ruta(grupo)) as (src, dst):
        dst.objects = list(src.objects)
    n = 0
    for o in dst.objects:
        if o is not None and 'pid' in o:
            bpy.context.scene.collection.objects.link(o)
            n += 1
    return n


def estudio(ancho, muestras):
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
    sc.cycles.samples = muestras
    sc.cycles.use_denoising = True
    if sc.cycles.device == 'GPU':
        try:
            sc.cycles.denoiser = 'OPTIX'        # el limpiador por CPU tardaba más que la foto
        except TypeError:
            pass
    sc.render.use_persistent_data = True        # varias vistas: no recarga la escena
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 3
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 12
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.resolution_x = ancho
    sc.render.resolution_y = int(ancho * 0.66)
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    # cielo de estudio: gris claro arriba, piso apenas más oscuro, con dos franjas de luz
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ra = nt.nodes.new('ShaderNodeValToRGB')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -1
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ra.inputs['Fac'])
    el = ra.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.16, 0.17, 0.18, 1)
    el[1].position, el[1].color = 1.0, (1.0, 1.0, 1.0, 1)
    for p, c in ((0.49, 0.32), (0.52, 0.75), (0.62, 0.5), (0.8, 0.85)):
        e = el.new(p)
        e.color = (c, c * 1.01, c * 1.03, 1)
    nt.links.new(ra.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.25
    for loc, tam, pot in (((3, 4, 5), 3, 260), ((-4, -3, 4), 3, 130), ((4, -4, 1.5), 1.5, 90)):
        li = bpy.data.lights.new('l', 'AREA')
        li.size, li.energy = tam, pot
        o = bpy.data.objects.new('l', li)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(o)


def foto(nombre, vista, objetos, lente=60):
    sc = bpy.context.scene
    b = vista.split(':')
    zoom, mira = 1.0, None
    if b[0] in VISTAS:
        az, el = VISTAS[b[0]]
        b = [0, 0] + b[1:]
    else:
        az, el = float(b[0]), float(b[1])
    if len(b) > 2:
        zoom = float(b[2])
    if len(b) > 5:
        mira = Vector([float(x) for x in b[3:6]])
    pts = []
    for o in objetos:
        paso = max(1, len(o.data.vertices) // 400)
        pts += [o.matrix_world @ o.data.vertices[i].co for i in range(0, len(o.data.vertices), paso)]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    c = mira or (lo + hi) / 2
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.lens = lente
    cam.data.clip_start = 0.01
    sc.collection.objects.link(cam)
    sc.camera = cam
    q = (-d).to_track_quat('-Z', 'Y')
    cam.rotation_euler = q.to_euler()
    # distancia para que entren todas las esquinas
    R = q.to_matrix().transposed()
    tx = 36 / lente / 2 * 0.93
    ty = tx * sc.render.resolution_y / sc.render.resolution_x
    dist = 0.05
    for p in pts:
        l = R @ (p - (lo + hi) / 2)
        dist = max(dist, abs(l.x) / tx + l.z, abs(l.y) / ty + l.z)
    cam.location = c + d * dist / zoom
    os.makedirs(os.path.join(comun.OBRA, 'fotos'), exist_ok=True)
    f = os.path.join(comun.OBRA, 'fotos', nombre + '.png')
    sc.render.filepath = f
    bpy.ops.render.render(write_still=True)
    print('foto', f)
    return f


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    op = {'ancho': '1400', 'muestras': '48'}
    pos = []
    i = 0
    while i < len(args):
        if args[i].startswith('--'):
            k = args[i][2:]
            if k in ('sin-guardar', 'solo-foto', 'sin-tornillos'):
                op[k] = True
            else:
                i += 1
                op[k] = args[i]
        else:
            pos.append(args[i])
        i += 1
    grupo = pos[0]
    t0 = time.time()
    limpiar()
    if op.get('solo-foto'):
        traer(grupo)
    else:
        importlib.import_module('g_' + grupo).construir()
        for o in [o for o in bpy.data.objects if 'pid' not in o]:
            bpy.data.objects.remove(o)
        for col in (bpy.data.meshes, bpy.data.curves):
            for d in [d for d in col if d.users == 0]:
                col.remove(d)
        obs = [o for o in bpy.data.objects if 'pid' in o]
        tri = sum(sum(len(p.vertices) - 2 for p in m.polygons) for m in {o.data for o in obs})
        print(f'{grupo}: {len(obs)} piezas, {tri} triángulos únicos, {time.time() - t0:.0f} s')
        if not op.get('sin-guardar'):
            bpy.ops.wm.save_as_mainfile(filepath=ruta(grupo), compress=True)
    if op.get('foto'):
        for g in filter(None, op.get('con', '').split(',')):
            traer(g)
        obs = [o for o in bpy.data.objects if 'pid' in o]
        if op.get('piezas'):
            q = set(op['piezas'].split(','))
            for o in [o for o in obs if o['pid'] not in q]:
                bpy.data.objects.remove(o)
            obs = [o for o in bpy.data.objects if 'pid' in o]
        if op.get('explotar'):
            k = float(op['explotar'])
            for o in obs:
                o.location += Vector(o['explode']) * k
        bpy.context.view_layer.update()
        if not op.get('sin-tornillos') and not op.get('explotar'):
            print('tornillos:', comun.tornillos_visibles())
        estudio(int(op['ancho']), int(op['muestras']))
        for k, v in enumerate(op['foto'].split(',')):
            foto(f"{op.get('nombre', grupo)}_{v.replace(':', '_').replace('.', 'p').replace('-', 'm')}", v, obs)


main()
