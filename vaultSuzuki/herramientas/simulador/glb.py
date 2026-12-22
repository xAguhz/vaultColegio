"""Escritor GLB compacto: posiciones de 16 bits, normales de 8, oclusión de 8 y compresión Meshopt.
Cada primitiva lleva además un segundo juego de índices simplificado (nivel de detalle lejano).

Usa la biblioteca meshoptimizer que trae el Blender oficial (variable MESHOPT o las rutas de abajo)."""
import ctypes as C
import glob
import json
import os
import struct
import numpy as np

_r = [os.environ.get('MESHOPT', '')] + glob.glob('/home/*/Documents/blender-*/lib/libmeshoptimizer.so') + ['libmeshoptimizer.so']
MO = None
for _x in _r:
    if _x:
        try:
            MO = C.CDLL(_x)
            break
        except OSError:
            pass
if MO is None:
    raise SystemExit('Falta libmeshoptimizer.so (viene con el Blender oficial): indicá la ruta en MESHOPT')
SZ, P = C.c_size_t, C.c_void_p
for _n, _res, _a in (('generateVertexRemap', SZ, [P, P, SZ, P, SZ, SZ]), ('optimizeVertexCache', None, [P, P, SZ, SZ]),
                     ('optimizeVertexFetchRemap', SZ, [P, P, SZ, SZ]), ('encodeVertexBufferBound', SZ, [SZ, SZ]), ('encodeVertexBuffer', SZ, [P, SZ, P, SZ, SZ]),
                     ('encodeIndexBufferBound', SZ, [SZ, SZ]), ('encodeIndexBuffer', SZ, [P, SZ, P, SZ]), ('encodeFilterOct', None, [P, SZ, SZ, C.c_int, P]),
                     ('encodeVertexVersion', None, [C.c_int]), ('encodeIndexVersion', None, [C.c_int]),
                     ('simplify', SZ, [P, P, SZ, P, SZ, SZ, SZ, C.c_float, C.c_uint, P])):
    _f = getattr(MO, 'meshopt_' + _n)
    _f.restype, _f.argtypes = _res, _a
MO.meshopt_encodeVertexVersion(0)
MO.meshopt_encodeIndexVersion(1)


def _p(a):
    return a.ctypes.data_as(P)


def primitivas(me):
    """Malla de Blender → [(material, pos, nor, ao, indices)] sin vértices repetidos."""
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    lo = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get('loops', lo)
    mi = np.empty(nt, np.int32)
    me.loop_triangles.foreach_get('material_index', mi)
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    no = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get('vector', no)
    no = no.reshape(-1, 3)
    if 'Color' in me.color_attributes:
        c = np.empty(len(me.vertices) * 4, np.float32)
        me.color_attributes['Color'].data.foreach_get('color', c)
        ao = c.reshape(-1, 4)[:, 0]
    else:
        ao = np.ones(len(co), np.float32)
    for m in np.unique(mi):
        l = lo.reshape(-1, 3)[mi == m].ravel()
        v = vi[l]
        clave = np.empty((len(l), 4), np.int32)
        clave[:, 0] = v
        clave[:, 1:] = np.round(no[l] * 90)
        _, pr, inv = np.unique(clave, axis=0, return_index=True, return_inverse=True)
        yield int(m), co[v[pr]], no[l[pr]], ao[v[pr]], inv.astype(np.uint32).ravel()


FINAS = ('pintura', 'vidrio', 'vidrio_tint', 'espejo', 'cromo', 'negro_brillo')


class GLB:
    def __init__(self):
        self.bin = bytearray()
        self.j = dict(asset=dict(version='2.0', generator='simulador swift'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[],
                      extensionsUsed=['EXT_meshopt_compression', 'KHR_mesh_quantization'], extensionsRequired=['EXT_meshopt_compression', 'KHR_mesh_quantization'])
        self.fb = 0
        self.mats = {}

    def material(self, k):
        if k not in self.mats:
            self.mats[k] = len(self.mats)
            self.j['materials'].append(dict(name=k))
        return self.mats[k]

    def _vista(self, datos, n, stride, modo, filtro=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        e = dict(buffer=0, byteOffset=len(self.bin), byteLength=len(datos), byteStride=stride, count=n, mode=modo)
        if filtro:
            e['filter'] = filtro
        self.bin += datos
        largo = n * stride
        v = dict(buffer=1, byteOffset=self.fb, byteLength=largo, extensions=dict(EXT_meshopt_compression=e))
        if modo == 'ATTRIBUTES':
            v['byteStride'] = stride
        self.fb += (largo + 3) // 4 * 4
        self.j['bufferViews'].append(v)
        return len(self.j['bufferViews']) - 1

    def _atributo(self, a, tipo, comp, norm=True, filtro=None, **k):
        a = np.ascontiguousarray(a)
        n, st = len(a), a.strides[0]
        buf = np.empty(MO.meshopt_encodeVertexBufferBound(n, st), np.uint8)
        L = MO.meshopt_encodeVertexBuffer(_p(buf), len(buf), _p(a), n, st)
        v = self._vista(buf[:L].tobytes(), n, st, 'ATTRIBUTES', filtro)
        self.j['accessors'].append(dict(bufferView=v, componentType=comp, count=n, type=tipo, normalized=norm, **k))
        return len(self.j['accessors']) - 1

    def _indices(self, ix, nv):
        ix = np.ascontiguousarray(ix, np.uint32)
        buf = np.empty(MO.meshopt_encodeIndexBufferBound(len(ix), nv), np.uint8)
        L = MO.meshopt_encodeIndexBuffer(_p(buf), len(buf), _p(ix), len(ix))
        st = 2 if nv < 65536 else 4
        v = self._vista(buf[:L].tobytes(), len(ix), st, 'TRIANGLES')
        self.j['accessors'].append(dict(bufferView=v, componentType=5123 if st == 2 else 5125, count=len(ix), type='SCALAR'))
        return len(self.j['accessors']) - 1

    def malla(self, me, nombres, cerca=0.22, error=0.0025):
        """Agrega la malla. Devuelve (índice, centro, semilado): el nodo tiene que deshacer la escala."""
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        lo, hi = co.min(0), co.max(0)
        c, h = (lo + hi) / 2, float(max((hi - lo).max() / 2, 1e-6))
        prims = []
        for m, p, n, ao, ix in primitivas(me):
            nv = len(p)
            sal = np.empty_like(ix)
            MO.meshopt_optimizeVertexCache(_p(sal), _p(ix), len(ix), nv)
            re = np.empty(nv, np.uint32)
            MO.meshopt_optimizeVertexFetchRemap(_p(re), _p(sal), len(sal), nv)
            ix = re[sal].astype(np.uint32)
            q = np.empty(nv, np.int64)
            q[re] = np.arange(nv)
            p, n, ao = p[q], n[q], ao[q]
            pq = np.zeros((nv, 4), np.int16)
            pq[:, :3] = np.round(np.clip((p - c) / h, -1, 1) * 32767)
            n4 = np.zeros((nv, 4), np.float32)
            n4[:, :3] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
            fina = nombres[m] in FINAS                      # chapa brillante: con 8 bits el reflejo sale dentado
            nq = np.empty((nv, 4), np.int16 if fina else np.int8)
            MO.meshopt_encodeFilterOct(_p(nq), nv, 8 if fina else 4, 14 if fina else 8, _p(np.ascontiguousarray(n4)))
            cq = np.full((nv, 4), 255, np.uint8)
            cq[:, :3] = np.round(np.clip(ao, 0, 1) * 255).astype(np.uint8)[:, None]
            at = dict(POSITION=self._atributo(pq, 'VEC3', 5122, min=[float(x) / 32767 for x in pq[:, :3].min(0)], max=[float(x) / 32767 for x in pq[:, :3].max(0)]),
                      NORMAL=self._atributo(nq, 'VEC3', 5122 if fina else 5120, filtro='OCTAHEDRAL'), COLOR_0=self._atributo(cq, 'VEC4', 5121))
            pr = dict(attributes=at, indices=self._indices(ix, nv), material=self.material(nombres[m]))
            if len(ix) > 900:
                # simplificado: vértices de posición única para que no lo frenen los cortes de normales
                f = np.ascontiguousarray(p, np.float32)
                _, pri, inv = np.unique(np.round(f / 2e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
                iu = pri[inv.ravel()][ix].astype(np.uint32)
                d = np.empty(len(ix), np.uint32)
                er = C.c_float()
                L = MO.meshopt_simplify(_p(d), _p(iu), len(iu), _p(f), nv, 12, int(len(ix) * cerca) // 3 * 3, max(error / (2 * h), 1e-4), 0, C.byref(er))
                if 0 < L < len(ix) * .7:
                    s2 = np.empty(L, np.uint32)
                    MO.meshopt_optimizeVertexCache(_p(s2), _p(d[:L].copy()), L, nv)
                    pr['extras'] = dict(lod=self._indices(s2, nv))
            prims.append(pr)
        self.j['meshes'].append(dict(primitives=prims))
        return len(self.j['meshes']) - 1, c, h

    def nodo(self, padre=None, **k):
        self.j['nodes'].append(k)
        i = len(self.j['nodes']) - 1
        if padre is None:
            self.j['scenes'][0]['nodes'].append(i)
        else:
            self.j['nodes'][padre].setdefault('children', []).append(i)
        return i

    def guardar(self, ruta):
        while len(self.bin) % 4:
            self.bin.append(0)
        self.j['buffers'] = [dict(byteLength=len(self.bin)), dict(byteLength=self.fb, extensions=dict(EXT_meshopt_compression=dict(fallback=True)))]
        t = json.dumps(self.j, separators=(',', ':')).encode()
        t += b' ' * (-len(t) % 4)
        with open(ruta, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(t) + 8 + len(self.bin)))
            f.write(struct.pack('<II', len(t), 0x4E4F534A) + t)
            f.write(struct.pack('<II', len(self.bin), 0x004E4942) + bytes(self.bin))
        return os.path.getsize(ruta)
