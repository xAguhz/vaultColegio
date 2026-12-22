// Movimiento de los mecanismos. Los ejes, dientes y recorridos salen de movimientos.json (lo generan los guiones de Blender).
// Todo se calcula en ejes del modelo: X adelante, Y izquierda, Z arriba, en metros. Ángulos en radianes, regla de la mano derecha.
import * as V from './escena.js';
import { material } from './materiales.js';
const { E, THREE } = V;
const { sin, cos, asin, atan2, sqrt, abs, min, max, PI, sign } = Math;
const G = PI / 180, V3 = THREE.Vector3, M4 = THREE.Matrix4;
let K = null, act = null, S = {}, frenar = null, pintar = () => {}, ultimo = 0;
const nodos = new Map();                                   // clave → { p, o, M0, N0, inv }
const X = new V3(1, 0, 0), Y = new V3(0, 1, 0), Z = new V3(0, 0, 1);
const C = new M4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1), Ci = C.clone().invert();   // modelo → visor
const v3 = (a) => new V3(...a);

/* ------------------------------------------------- operadores */
const mover = (x, y, z) => new M4().makeTranslation(x, y, z);
const girar = (punto, eje, a) => { const p = Array.isArray(punto) ? v3(punto) : punto, d = (Array.isArray(eje) ? v3(eje) : eje).clone().normalize();
  return mover(p.x, p.y, p.z).multiply(new M4().makeRotationAxis(d, a)).multiply(mover(-p.x, -p.y, -p.z)); };
const girarY = (x, z, a) => girar(new V3(x, 0, z), Y, a);
const estirar = (punto, eje, k) => { const p = v3(punto), d = eje.clone().normalize(), t = k - 1;
  const R = new M4().set(1 + t * d.x * d.x, t * d.x * d.y, t * d.x * d.z, 0, t * d.x * d.y, 1 + t * d.y * d.y, t * d.y * d.z, 0, t * d.x * d.z, t * d.y * d.z, 1 + t * d.z * d.z, 0, 0, 0, 0, 1);
  return mover(p.x, p.y, p.z).multiply(R).multiply(mover(-p.x, -p.y, -p.z)); };
/** Lleva el segmento a→b sobre a2→b2 (sin estirar). */
const llevar = (a, b, a2, b2) => { const q = new THREE.Quaternion().setFromUnitVectors(b.clone().sub(a).normalize(), b2.clone().sub(a2).normalize());
  return mover(a2.x, a2.y, a2.z).multiply(new M4().makeRotationFromQuaternion(q)).multiply(mover(-a.x, -a.y, -a.z)); };
const lim = (x, a, b) => min(b, max(a, x));

/** Aplica la matriz m a una pieza ("ciguenal") o a una parte ("pistones#biela_1"). */
function poner(clave, m) {
  let n = nodos.get(clave);
  if (n === undefined) {
    const [pid, parte] = clave.split('#'), p = E.piezas.get(pid), o = p && (parte ? p.partes[parte] : p.nodo);
    if (!o) return;
    p.nodo.updateMatrix(); o.updateMatrix();
    const N0 = p.nodo.matrix.clone();
    n = { p, o, parte, M0: o.matrix.clone(), N0, inv: N0.clone().invert() };
    o.matrixAutoUpdate = false; nodos.set(clave, n);
  }
  if (n.parte) { n.o.matrix.copy(n.inv).multiply(m).multiply(n.N0).multiply(n.M0); (n.p.giros ||= {})[n.parte] = C.clone().multiply(m).multiply(Ci); } else { n.o.matrix.copy(m).multiply(n.M0); n.p.giro = C.clone().multiply(m).multiply(Ci); }
  n.o.matrixWorldNeedsUpdate = true; n.toco = true;
}
function soltarTodo() {
  const ps = new Set();
  for (const n of nodos.values()) { n.o.matrix.copy(n.M0); n.o.matrix.decompose(n.o.position, n.o.quaternion, n.o.scale); n.o.matrixAutoUpdate = true; n.p.giro = null; n.p.giros = null; ps.add(n.p); }
  nodos.clear(); for (const p of ps) { V.mover(p, p.desp.x, p.desp.y, p.desp.z); V.ubicarTornillos(p.pid); }
  cadena?.soltar(); destellos?.removeFromParent();
  for (const m of tenidas) m.material = material(m.userData.mat, 'normal', '', V.redibujar); tenidas.length = 0;
}
const tenidas = [];
function tenir(claves) {                                   // marca en azul las partes que transmiten la fuerza
  for (const m of tenidas) m.material = material(m.userData.mat, 'normal', '', V.redibujar); tenidas.length = 0;
  for (const k of claves) { const [pid, parte] = k.split('#'), p = E.piezas.get(pid), o = p && (parte ? p.partes[parte] : p.nodo); if (!o) continue;
    o.traverse((m) => { if (m.isMesh && (parte || m.parent === o)) { m.material = material(m.userData.mat, 'marcado', '', V.redibujar); tenidas.push(m); } }); }
  V.redibujar();
}

/* ------------------------------------------------- motor */
const alza = (lado, b) => { b = ((((b + 180) % 360) + 360) % 360) - 180; const m = K.motor; return abs(b) >= m.semi ? 0 : (m.val[lado].alza / 2) * (1 + cos((PI * b) / m.semi)); };
const ciclo = (i, g) => (((g - K.motor.desfase[i]) % 720) + 720) % 720;           // 0 = explosión en ese cilindro
let cadena = null, destellos = null;
function prepararCadena() {
  const p = E.piezas.get('cadena'), o = p?.partes.eslabones; if (!o) return null;
  const pts = K.motor.cadena, n = pts.length, ms = [];
  o.traverse((m) => { if (!m.isMesh) return;
    m.updateMatrix(); const M = m === o ? m.matrix.clone() : o.matrix.clone().multiply(m.matrix), inv = M.clone().invert();
    const orig = m.geometry.attributes.position, c = orig.count, L = new Float32Array(c * 3), ix = new Uint16Array(c), q = new V3();
    const cen = pts.map((a, i) => { const b = pts[(i + 1) % n]; return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, b[0] - a[0], b[1] - a[1]]; }).map(([x, z, a, b]) => { const l = Math.hypot(a, b); return [x, z, a / l, b / l]; });
    for (let i = 0; i < c; i++) { q.fromBufferAttribute(orig, i).applyMatrix4(M); let k = 0, dm = 9; for (let j = 0; j < n; j++) { const d = (q.x - cen[j][0]) ** 2 + (q.z - cen[j][1]) ** 2; if (d < dm) { dm = d; k = j; } }
      const [x, z, a, b] = cen[k]; ix[i] = k; L[3 * i] = (q.x - x) * a + (q.z - z) * b; L[3 * i + 1] = q.y; L[3 * i + 2] = -(q.x - x) * b + (q.z - z) * a; }
    const at = new THREE.BufferAttribute(new Float32Array(c * 3), 3); at.setUsage(THREE.DynamicDrawUsage);
    ms.push({ m, orig, at, L, ix, c, inv, cen }); });
  return {
    poner(f) {                                             // f: eslabones avanzados (los pares e impares son distintos: período 2)
      f = ((f % 2) + 2) % 2;
      for (const h of ms) { const e = h.inv.elements, a = h.at.array, T = h.cen.map((_, k) => { const i0 = floorMod(k + Math.floor(f), n), i1 = (i0 + 1) % n, t = f % 1, A = h.cen[i0], B = h.cen[i1]; let u = A[2] * (1 - t) + B[2] * t, w = A[3] * (1 - t) + B[3] * t; const l = Math.hypot(u, w); return [A[0] * (1 - t) + B[0] * t, A[1] * (1 - t) + B[1] * t, u / l, w / l]; });
        for (let i = 0; i < h.c; i++) { const [x, z, u, w] = T[h.ix[i]], p = h.L[3 * i], q = h.L[3 * i + 2], gx = x + p * u - q * w, gz = z + p * w + q * u, gy = h.L[3 * i + 1];
          a[3 * i] = e[0] * gx + e[4] * gy + e[8] * gz + e[12]; a[3 * i + 1] = e[1] * gx + e[5] * gy + e[9] * gz + e[13]; a[3 * i + 2] = e[2] * gx + e[6] * gy + e[10] * gz + e[14]; }
        h.at.needsUpdate = true; if (h.m.geometry.attributes.position !== h.at) h.m.geometry.setAttribute('position', h.at); } },
    soltar() { for (const h of ms) h.m.geometry.setAttribute('position', h.orig); },
  };
}
const floorMod = (a, n) => ((a % n) + n) % n;
function prepararDestellos() {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,240,200,1)'); r.addColorStop(0.3, 'rgba(255,150,40,.8)'); r.addColorStop(1, 'rgba(255,60,0,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c), gr = new THREE.Group();
  K.motor.cil.forEach((y) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0 })); s.position.set(K.motor.eje[0], K.motor.eje[1] + K.motor.man + K.motor.biela + 0.045, -y); s.scale.setScalar(0.1); gr.add(s); });
  return gr;
}
/** Coloca todo el motor con el cigüeñal girado g grados desde el PMS de compresión del cilindro 1. */
function motor(g) {
  const m = K.motor, [cx, cz] = m.eje, a = g * G;
  poner('ciguenal', girarY(cx, cz, a));
  m.cil.forEach((y, i) => {
    const t = a + m.ang[i] * G, s = m.man * sin(t), h = sqrt(m.biela ** 2 - s * s), z = cz + m.man * cos(t) + h, z0 = cz + (m.ang[i] ? -m.man : m.man) + m.biela;
    poner(`pistones#piston_${i + 1}`, mover(0, 0, z - z0));
    poner(`pistones#biela_${i + 1}`, mover(0, 0, z - z0).multiply(girar([cx, 0, z0], Y, atan2(-s, h))));
  });
  poner('arboles_levas#leva_adm', girarY(m.val.adm.x, m.zl, a / 2));
  poner('arboles_levas#leva_esc', girarY(m.val.esc.x, m.zl, a / 2));
  for (const lado of ['adm', 'esc']) { const q = m.val[lado], d = v3(q.d);
    m.cil.forEach((y, i) => { const h = alza(lado, q.ang - q.nariz[i] - g / 2), h0 = alza(lado, q.ang - q.nariz[i]), tip = m.base + 0.0035;
      for (const s of [0, 1]) { const n = `${lado}_${2 * i + 1 + s}`, yy = y + (s ? m.dyv : -m.dyv);
        poner(`valvulas#val_${n}`, mover(d.x * (h - h0), 0, d.z * (h - h0)));
        const pie = [q.x + d.x * (tip + 0.0412), yy, m.zl + d.z * (tip + 0.0412)];
        poner(`valvulas#res_${n}`, estirar(pie, d, (0.0348 - h) / (0.0348 - h0))); } }); }
  cadena?.poner((g / 360) * 18);
  poner('bombas#rotor_int', girarY(cx, cz, a)); poner('bombas#rotor_ext', girarY(cx, cz - 0.0022, a * 0.9));
  correas(a);
  if (destellos) destellos.children.forEach((s, i) => { const c = ciclo(i, g), k = c < 70 ? 1 - c / 70 : c > 712 ? (c - 712) / 8 : 0; s.material.opacity = k; s.scale.setScalar(0.05 + 0.06 * k); });
}
function correas(a) {
  const m = K.motor, r = m.r;
  poner('correas#polea_ciguenal', girarY(...m.eje, a));
  poner('correas#polea_agua', girarY(...m.agua, (a * r.cig) / r.agua)); poner('bombas#impulsor', girarY(...m.agua, (a * r.cig) / r.agua));
  poner('alternador#polea_alternador', girarY(...m.gen, (a * r.cig) / r.gen)); poner('alternador#rotor', girarY(...m.gen, (a * r.cig) / r.gen));
  poner('compresor_ac#polea_ac', girarY(...m.comp, (a * r.cig) / r.comp)); poner('correas#polea_tensor', girarY(...m.loco, (a * r.cig) / r.loco));
}

/* ------------------------------------------------- transmisión */
const DESP = { 1: ['12', -0.012], 2: ['12', 0.011], 3: ['34', -0.012], 4: ['34', 0.011], 5: ['5', -0.0105], R: ['r', 0.024] };
const SEL = { 12: -0.015, 34: 0, 5: 0.013, r: 0.013 };
const LIBRE = { 1: ['contraeje#libre_1a', 0], 2: ['contraeje#libre_2a', 0], 3: ['eje_entrada#libre_3a', 1], 4: ['eje_entrada#libre_4a', 1], 5: ['eje_entrada#libre_5a', 1] };
const RADIO = 0.29;                                        // radio de rodadura aproximado de la 185/60R15
const relacion = (g) => { const c = K.caja; return !g || g === 'N' ? 0 : g === 'R' ? c.rc / c.ri : c.pares[g][1] / c.pares[g][0]; };
const kmh = (rpm, g) => (rpm / (relacion(g) * (K.caja.cf / K.caja.pf))) * 2 * PI * RADIO * 0.06;
function embrague(pisado, aMotor, aDisco) {
  const c = K.caja, k = pisado; const F = girarY(...c.ei, aMotor);
  poner('embrague#tapa', F); poner('embrague#placa', mover(0, 0.0015 * k, 0).multiply(F)); poner('embrague#disco', girarY(...c.ei, aDisco));
  poner('embrague#rodamiento', mover(0, -0.008 * k, 0).multiply(girarY(...c.ei, k > 0.05 ? aMotor : 0)));
  poner('embrague#horquilla', girar(c.des, Z, 10 * G * k));
  poner('bomba_embrague#varilla_receptor', mover(-0.009 * k, 0, 0)); poner('pedalera#embrague', girar([0.8, 0.52, 0.735], Y, -20 * G * k));
}
function caja(st) {
  const c = K.caja, ai = st.ai, ac = st.ac, ad = -ac * (c.pf / c.cf);
  poner('eje_entrada', girarY(...c.ei, ai)); poner('contraeje', girarY(...c.ec, ac));
  for (const [g, [clave, enEntrada]] of Object.entries(LIBRE)) { const [zi, zc] = c.pares[g];
    poner(clave, enEntrada ? girarY(...c.ei, (-ac * zc) / zi - ai) : girarY(...c.ec, (-ai * zi) / zc - ac)); }
  const o = st.off; poner('contraeje#desplazable_12', mover(0, o[12], 0)); poner('eje_entrada#desplazable_34', mover(0, o[34], 0)); poner('eje_entrada#desplazable_5', mover(0, o[5], 0));
  poner('horquillas#horquilla_12', mover(0, o[12], 0)); poner('horquillas#horquilla_34', mover(0, o[34], 0)); poner('horquillas#horquilla_5', mover(0, o[5], 0));
  poner('eje_marcha_atras#loco_r', mover(0, o.r, 0).multiply(girarY(...c.eg, st.ar)));
  poner('horquillas#palanca_r', girar([1.385, 0.222, 0.444], X, asin(o.r / 0.077)));
  const mov = o[12] + o[34] + o[5] - o.r * 0.45, giro = asin(lim(mov / 0.045, -1, 1));
  poner('horquillas#eje_mando', mover(0, 0, st.sel).multiply(girar(c.torre, Z, giro))); poner('caja_5mt#palanca_cambio', girar(c.torre, Z, giro));
  poner('caja_5mt#palanca_selec', girar([1.225, 0, 0.556], Y, -asin(lim(st.sel / 0.03, -1, 1))));
  poner('palanca#pomo', girar([0.425, 0, 0.44], Y, -giro * 0.75).multiply(girar([0.425, 0, 0.44], X, -(st.sel / -0.015) * 6 * G)));
  diferencial(ad, st.curva || 0);
  return ad;
}
function diferencial(ad, dif) {
  const c = K.caja, F = girarY(...c.ed, ad), [x, z] = c.ed;
  poner('caja_diferencial#corona', F);
  poner('caja_diferencial#satelite_1', F.clone().multiply(girar([x, c.dif_y, z], Z, (dif * 16) / 10))); poner('caja_diferencial#satelite_2', F.clone().multiply(girar([x, c.dif_y, z], Z, (-dif * 16) / 10)));
  const I = girarY(x, z, ad + dif), D = girarY(x, z, ad - dif);
  poner('caja_diferencial#planetario_izq', I); poner('caja_diferencial#planetario_der', D);
  poner('semieje_izq#giro_izq', ejeMovil(1, ad + dif)); poner('semieje_der#giro_der', ejeMovil(-1, ad - dif));
  ruedaGira(1, ad + dif); ruedaGira(-1, ad - dif);
}
const lados = { 1: 'izq', '-1': 'der' };
const ejeMovil = (s, a) => girarY(...K.caja.ed, a);
function ruedaGira(s, a) { const q = K.chasis; for (const n of ['disco', 'rueda_del']) poner(`${n}_${lados[s]}`, girarY(q.xf, q.za, a)); }

/* ------------------------------------------------- dirección */
const espejo = (p, s) => new V3(p[0], p[1] * s, p[2]);
function direccion(t) {                                    // t: −1 (todo a la derecha) a 1 (todo a la izquierda)
  const q = K.chasis, rec = -0.07 * t, av = -rec / 0.0075, eje = new V3(-0.898, 0, 0.439);
  poner('volante', girar([0.36, 0.37, 0.985], eje, av)); poner('columna_eps#eje_sup', girar([0.36, 0.37, 0.985], eje, av));
  const a = new V3(0.802, 0.37, 0.769), b = new V3(1.035, 0.25, 0.5), d = new V3(1.0225, 0.205, 0.36);
  poner('columna_eps#eje_medio', girar(a, a.clone().sub(b), av)); poner('columna_eps#eje_inf', girar(b, b.clone().sub(d), av));
  poner('cremallera#pinon', girar(d, b.clone().sub(d), av)); poner('cremallera#cremallera', mover(0, rec, 0));
  const ang = {};
  for (const s of [1, -1]) {
    const arr = espejo(q.puntal[1], s), aba = espejo(q.rotula, s), pd = espejo(q.dir, s), k = arr.clone().sub(aba).normalize();
    let g = 0; const en = (x) => pd.clone().applyMatrix4(girar(aba, k, x));
    for (let i = 0; i < 7; i++) { const f = en(g).y - pd.y - rec, h = (en(g + 1e-4).y - en(g).y) / 1e-4; g -= f / h; }
    ang[s] = g; const F = girar(aba, k, g), l = lados[s];
    for (const n of ['rueda_del', 'disco', 'mordaza', 'amortiguador_del']) poner(`${n}_${l}`, F);
    poner(`amortiguador_del_${l}#arriba`, F.clone().invert());
    const ri = new V3(q.crem[0], 0.3 * s, q.crem[1]), re = new V3(pd.x, pd.y - 0.03 * s, 0.374), re2 = re.clone().add(en(g).sub(pd));
    poner(`cremallera#extremo_${l}`, llevar(ri, re, ri.clone().setY(ri.y + rec), re2));
    const fi = new V3(q.crem[0], 0.266 * s, q.crem[1]), fe = new V3(1.053, 0.422 * s, 0.366), le = fe.distanceTo(fi), fe2 = fe.clone(); fe2.y += rec;
    poner(`cremallera#fuelle_${l}`, llevar(fi, fe, fi, fe2).multiply(estirar(fi.toArray(), fe.clone().sub(fi), fe2.distanceTo(fi) / le)));
  }
  return { av: av / G, izq: ang[1] / G, der: ang[-1] / G, rec };
}

/* ------------------------------------------------- suspensión */
function suspension(u) {                                   // u: subida de cada rueda en metros {di, dd, ti, td}
  const q = K.chasis;
  for (const [s, h] of [[1, u.di], [-1, u.dd]]) {
    const l = lados[s], a = espejo(q.puntal[0], s), b = espejo(q.puntal[1], s), e = b.clone().sub(a).normalize(), sub = e.clone().multiplyScalar(h / e.z), T = mover(sub.x, sub.y, sub.z), am = `amortiguador_del_${l}`;
    for (const n of ['rueda_del', 'disco', 'mordaza']) poner(`${n}_${l}`, T);
    const d = h / e.z, ar = a.clone().addScaledVector(e, 0.429).toArray(), af = a.clone().addScaledVector(e, 0.44).toArray();
    poner(am, T); const Ti = T.clone().invert(); poner(`${am}#arriba`, Ti);
    poner(`${am}#resorte`, Ti.clone().multiply(estirar(ar, e, (0.218 - d) / 0.218))); poner(`${am}#fuelle`, Ti.clone().multiply(estirar(af, e, max(0.2, (0.168 - d) / 0.168))));
    const bd = espejo(q.brazo[0], s), bt = espejo(q.brazo[1], s), br = abs(q.rotula[1]) - abs(bd.y); poner(`brazo_${l}`, girar(bd, bd.clone().sub(bt), s * asin(h / br)));
    const ri = new V3(q.crem[0], 0.3 * s, q.crem[1]), re = new V3(q.dir[0], (q.dir[1] - 0.03) * s, 0.374); poner(`cremallera#extremo_${l}`, llevar(ri, re, ri, re.clone().add(sub)));
    const ji = new V3(K.caja.ed[0], 0.28 * s, K.caja.ed[1]), jr = new V3(q.xf, 0.6 * s, q.za); poner(`semieje_${l}#giro_${l}`, llevar(ji, jr, ji, jr.clone().add(sub)));
  }
  const md = (u.di + u.dd) / 2; poner('estabilizadora', girar([q.xf - 0.19, 0, 0.256], Y, -asin(md / 0.145)));
  const [ex, ez] = q.viga, br = ex - q.xr, mt = (u.ti + u.td) / 2, R = girar([ex, 0, ez], Y, asin(mt / br)), ro = atan2(u.ti - u.td, 2 * q.yr);
  const F = girar([q.xr, 0, q.za], X, ro).multiply(R); poner('eje_torsion', F);
  for (const s of [1, -1]) { const l = lados[s]; poner(`tambor_${l}`, F); poner(`rueda_tra_${l}`, F);
    const c0 = new V3(q.res[0], q.res[1] * s, 0.334), c1 = new V3(q.res[0], q.res[1] * s, 0.591), sube = c0.clone().applyMatrix4(F).z - c0.z, i0 = espejo(q.at[0], s), i1 = espejo(q.at[1], s), am = `amortiguador_tra_${l}`;
    poner(`${am}#resorte`, estirar(c1.toArray(), Z, (0.257 - sube) / 0.257)); poner(`${am}#cuerpo`, llevar(i0, i1, i0.clone().applyMatrix4(F), i1)); }
}

/* ------------------------------------------------- frenos */
function frenos(ped, mano, giro) {
  const q = K.chasis;
  poner('pedalera#freno', girar([0.8, 0.4, 0.74], Y, -13 * G * ped)); poner('freno_mano#palanca', girar([-0.085, 0, 0.432], Y, -26 * G * mano));
  const z = 1.6 * G * max(ped, mano);
  for (const s of [1, -1]) { const l = lados[s];
    poner(`disco_${l}`, girarY(q.xf, q.za, giro)); poner(`tambor_${l}#tambor`, girarY(q.xr, q.za, giro));
    poner(`mordaza_${l}#piston`, mover(0, s * 0.0012 * ped, 0)); poner(`mordaza_${l}#pastilla_int`, mover(0, s * 0.0012 * ped, 0)); poner(`mordaza_${l}#pastilla_ext`, mover(0, -s * 0.0012 * ped, 0));
    poner(`tambor_${l}#zapata_1`, girarY(q.xr, q.za - 0.083, z)); poner(`tambor_${l}#zapata_2`, girarY(q.xr, q.za - 0.083, -z)); }
}

/* ------------------------------------------------- carrocería */
const PUERTAS = { del_izq: [0.8, 0.79, 1], tra_izq: [-0.232, 0.79, 1], del_der: [0.8, -0.79, -1], tra_der: [-0.232, -0.79, -1] };
/** Levantavidrios de tijera: con el vidrio en v (0 arriba, 1 abajo) el brazo gira de +a a −a sobre su pivote. */
function elevador(l, eje, s, v, F) {
  const k = K.carro.elev[eje], M = new M4().set(...k.M.flat()), e = s > 0 ? new M4() : new M4().makeScale(1, -1, 1);
  const P = (x, y) => new V3(x, y, 0).applyMatrix4(M).applyMatrix4(e), o = P(0, 0), n = new V3(0, 0, 1).transformDirection(M).applyMatrix4(e).multiplyScalar(s);
  const L = k.L, y0 = L * sin(k.a), y = y0 * (1 - 2 * v), a = asin(y / L), x = -L * cos(a), id = `levantavidrios_${l}#`, pon = (q, m) => poner(id + q, F.clone().multiply(m));
  pon(`${eje}_brazo`, girar(o, n, k.a - a)); pon(`${eje}_pinon`, girar(P(...k.pin), n, -(k.a - a) * k.i));
  if (eje === 'del') pon('del_comp', llevar(P(0, y0), P(-L * cos(k.a), 0), P(0, y), P(x, 0)));
  const d = P(0, y).sub(P(0, y0)); pon(`carro_${eje}`, mover(d.x, d.y, d.z));
}
function carroceria(st) {
  for (const [n, [x, y, s]] of Object.entries(PUERTAS)) { const F = girar([x, y, 0], Z, -s * 62 * G * st[n]), [eje, l] = n.split('_'), v = st['v_' + n], B = mover(-0.012 * v, s * 0.03 * v, -0.37 * v), FB = F.clone().multiply(B);
    poner(`puerta_${n}`, F); poner(`puerta_${n}#vidrio`, B); poner(`tapizado_${l}#${eje}`, F);
    poner(`levantavidrios_${l}#${eje}`, F); elevador(l, eje, s, v, F); poner(`cerraduras#${n}`, F); poner(`mazo_puertas#${n}`, F); }
  poner('capo', girar([0.985, 0, 0.905], Y, -48 * G * st.capo));
  const P = girar([-1.232, 0, 1.462], Y, 82 * G * st.porton); poner('porton', P); for (const n of ['motor_limpialuneta', 'desempanador', 'cerraduras#porton', 'mazo_porton#porton']) poner(n, P);
}
/** Varillaje del limpiaparabrisas: la manivela da vueltas (t) y las palancas solo van y vienen. b: barrido 0..1 de la luneta. */
function limpia(t, b) {
  const q = K.carro.var, n = v3(q.n), p = Object.fromEntries(['A', 'B', 'C', 'man', 'pin', 'pin2'].map((k) => [k, v3(q[k])])), W = Y.clone().cross(n);
  const D = (a, c) => [c.y - a.y, c.clone().sub(a).dot(W)], ang = ([y, w]) => atan2(w, y);
  const L = p.man.distanceTo(p.pin), R = p.A.distanceTo(p.pin), Rm = girar(p.C, n, t), m = p.man.clone().applyMatrix4(Rm), pala = 'motor_limpiaparabrisas#';
  const abre = (mm) => { const d = D(p.A, mm), l = Math.hypot(...d); return [ang(d), Math.acos(lim((R * R + l * l - L * L) / (2 * R * l), -1, 1))]; };
  const [b0, g0] = abre(p.man), a0 = ang(D(p.A, p.pin)), lado = abs(girN(a0 - b0 - g0)) < abs(girN(a0 - b0 + g0)) ? 1 : -1, [b1, g1] = abre(m), da = girN(b1 + lado * g1 - a0);
  const RA = girar(p.A, n, da), pin = p.pin.clone().applyMatrix4(RA), dp = pin.clone().sub(p.pin);
  poner(pala + 'manivela', Rm); poner(pala + 'biela_1', llevar(p.man, p.pin, m, pin)); poner(pala + 'biela_2', mover(dp.x, dp.y, dp.z));
  poner(pala + 'brazo_1', RA); poner(pala + 'brazo_2', girar(p.B, n, da));
  K.carro.limpia.forEach(([o, e], i) => poner(`limpiaparabrisas#brazo_${i + 1}`, girar(o, e, da)));
  poner('porton#limpialuneta', girar(...K.carro.luneta, 150 * G * b));
  return da;
}
const girN = (a) => atan2(sin(a), cos(a));

/* ------------------------------------------------- lista de mecanismos y controles */
const des = (id, t, a, b, u = '', paso = 1) => `<div class="ctl"><label for="mec-${id}">${t}<output data-o="${id}">${S[id]}${u}</output></label><input type="range" id="mec-${id}" data-p="${id}" min="${a}" max="${b}" step="${paso}" value="${S[id]}"></div>`;
const bot = (id, t) => `<button class="b" data-t="${id}" aria-pressed="${!!S[id]}">${t}</button>`;
const lados2 = (x) => [`${x}_izq`, `${x}_der`];
const FASES = [['Explosión', '#e2631b'], ['Escape', '#7d8590'], ['Admisión', '#2d87d9'], ['Compresión', '#b8860b']];
const suavizar = (k) => k * k * (3 - 2 * k);
const acercar = (x, a, paso) => (abs(a - x) <= paso ? a : x + sign(a - x) * paso);

const LISTA = [
  { id: 'motor', nombre: 'Motor: los cuatro tiempos', aislar: true, dir: [0.75, 0.32, 0.95], aire: 1.05, nota: 'Orden de encendido 1-3-4-2',
    piezas: ['ciguenal', 'pistones', 'arboles_levas', 'valvulas', 'cadena', 'bombas', 'correas', 'bujias', 'alternador', 'compresor_ac'], extra: ['bloque', 'culata', 'distribucion', 'tapa_valvulas'],
    ini: { rpm: 800, anda: true, g: 0, carcasa: false },
    ui: () => `${des('rpm', 'Régimen', 0, 6000, ' rpm', 50)}${des('g', 'Cigüeñal', 0, 719, '°')}<div class="acc">${bot('anda', 'En marcha')}${bot('carcasa', 'Ver el bloque')}</div><table class="dat" data-fases></table><p data-txt></p>`,
    cuadro(dt) { if (S.anda) S.g = (S.g + dt * (S.rpm ? 60 + S.rpm * 0.11 : 0)) % 720; motor(S.g);
      return { g: `${Math.round(S.g)}°`, fases: K.motor.cil.map((_, i) => { const c = ciclo(i, S.g), f = FASES[Math.floor(c / 180)]; return `<tr><th>Cilindro ${i + 1}</th><td style="color:${f[1]}">${f[0]}</td></tr>`; }).join(''),
        txt: `Se ve en cámara lenta. A ${S.rpm} rpm cada cilindro explota ${Math.round(S.rpm / 120)} veces por segundo. El árbol de levas gira a la mitad que el cigüeñal. El largo de la biela y los ángulos de apertura son aproximados.` }; } },
  { id: 'caja', nombre: 'Caja manual de 5 marchas', aislar: true, dir: [0.8, 0.5, -0.9], aire: 1.0, nota: 'Cómo pasa la fuerza en cada marcha',
    piezas: ['eje_entrada', 'contraeje', 'eje_marcha_atras', 'horquillas', 'caja_diferencial', 'embrague', 'palanca', 'semieje_izq', 'semieje_der'], extra: ['caja_5mt'], mira: ['eje_entrada', 'contraeje', 'horquillas', 'caja_diferencial'],
    ini: () => ({ rpm: 1500, marcha: 'N', real: 'N', off: { 12: 0, 34: 0, 5: 0, r: 0 }, sel: 0, am: 0, ai: 0, ac: 0, ar: 0, curva: 0, dif: 0, pie: 0, carcasa: false }),
    ui: () => `<div class="kms" role="group" aria-label="Marcha">${['N', 1, 2, 3, 4, 5, 'R'].map((g) => `<button data-g="${g}" aria-pressed="${String(S.marcha) === String(g)}">${g}</button>`).join('')}</div>${des('rpm', 'Motor', 0, 6000, ' rpm', 50)}${des('dif', 'Curva', -100, 100, ' %')}<div class="acc">${bot('carcasa', 'Ver la carcasa')}</div><table class="dat" data-fases></table><p data-txt></p>`,
    cuadro(dt) {
      const o = S.off, m = S.marcha, q = DESP[m], w = -0 + (S.rpm * 0.0022); let ok = true;
      for (const k of ['12', '34', '5', 'r']) if (!q || q[0] !== k) { o[k] = acercar(o[k], 0, dt * 0.03); if (o[k]) ok = false; }
      const sel = q ? SEL[q[0]] : 0; if (ok) S.sel = acercar(S.sel, sel, dt * 0.05);
      if (q && ok && S.sel === sel) o[q[0]] = acercar(o[q[0]], q[1], dt * 0.03);
      const puesta = q && abs(o[q[0]] - q[1]) < 1e-6; S.pie = acercar(S.pie, puesta || (!q && ok) ? 0 : 1, dt * 4);
      const era = S.real; S.real = puesta ? m : 'N'; if (era !== S.real) camino(S.real);
      S.am += w * dt * 2 * PI; const wi = w * (1 - S.pie) * dt * 2 * PI; S.ai += wi;
      if (S.real !== 'N') { const r = relacion(S.real), d = (S.real === 'R' ? 1 : -1) * wi / r; S.ac += d; if (S.real === 'R') S.ar -= (wi * K.caja.ri) / K.caja.rl; S.curva += (abs(d) * (K.caja.pf / K.caja.cf)) * (S.dif / 100) * 0.35; }
      embrague(S.pie, S.am, S.ai); caja(S);
      const it = relacion(S.real) * (K.caja.cf / K.caja.pf), v = S.real === 'N' ? 0 : kmh(S.rpm, S.real);
      return { fases: `<tr><th>Relación</th><td>${S.real === 'N' ? 'sin conexión' : `≈ ${relacion(S.real).toFixed(2)} : 1`}</td></tr><tr><th>Total con el diferencial</th><td>${S.real === 'N' ? '–' : `≈ ${it.toFixed(2)} : 1`}</td></tr><tr><th>Velocidad</th><td>${v ? `≈ ${Math.round(v)} km/h` : 'quieto'}</td></tr>`,
        txt: S.real === 'N' ? 'En punto muerto los engranajes giran libres: ningún desplazable los une al eje.' : S.real === 'R' ? 'El piñón loco se mete entre los dos ejes y hace girar las ruedas al revés.' : `En azul, el camino de la fuerza en ${S.real}.ª. Las cantidades de dientes son aproximadas: el manual no trae las de la caja manual.` }; } },
  { id: 'embrague', nombre: 'Embrague', aislar: true, dir: [0.9, 0.35, -0.9], aire: 1.05, nota: 'Qué pasa cuando pisás el pedal', piezas: ['embrague', 'ciguenal', 'eje_entrada', 'bomba_embrague', 'pedalera'], mira: ['embrague', 'bomba_embrague'],
    ini: () => ({ pie: 0, rpm: 900, am: 0, ai: 0, wi: null }), ui: () => `${des('pie', 'Pedal', 0, 100, ' %')}${des('rpm', 'Motor', 0, 6000, ' rpm', 50)}<p data-txt></p>`,
    cuadro(dt) { const w = S.rpm * 0.0022, k = S.pie / 100, agarre = lim((0.75 - k) / 0.35, 0, 1); S.wi ??= w; S.wi += (w - S.wi) * min(1, dt * 9 * agarre) - S.wi * min(1, dt * 0.8 * (1 - agarre)); S.am += w * dt * 2 * PI; S.ai += S.wi * dt * 2 * PI;
      poner('ciguenal', girarY(...K.motor.eje, S.am)); embrague(k, S.am, S.ai); poner('eje_entrada', girarY(...K.caja.ei, S.ai));
      return { txt: `El motor gira a ${S.rpm} rpm y el eje de la caja a unas ${Math.round(S.wi / 0.0022)}. ${agarre === 1 ? 'El disco está apretado contra el volante: gira todo junto.' : agarre ? 'El disco patina: es el punto donde el auto empieza a moverse.' : 'El rodamiento empuja el diafragma y la placa suelta el disco: podés pasar el cambio.'} Recorridos aproximados.` }; } },
  { id: 'direccion', nombre: 'Dirección', aislar: true, dir: [1, 0.55, -0.55], aire: 1.0, nota: 'Del volante a las ruedas', piezas: ['volante', 'columna_eps', 'cremallera', ...['rueda_del', 'disco', 'mordaza', 'amortiguador_del', 'brazo'].flatMap(lados2), 'bastidor'],
    ini: { giro: 0, anda: true, t: 0, ruedas: true }, ui: () => `${des('giro', 'Volante', -100, 100, ' %')}<div class="acc">${bot('anda', 'Mover solo')}${bot('ruedas', 'Ver las ruedas')}</div><table class="dat" data-fases></table><p data-txt></p>`,
    cuadro(dt) { if (S.anda) { S.t += dt; S.giro = Math.round(100 * sin(S.t * 0.9)); } const r = direccion(S.giro / 100); const f = (x) => `${abs(x).toFixed(0)}° ${abs(x) < 0.5 ? '' : x > 0 ? 'a la izquierda' : 'a la derecha'}`;
      return { giro: `${S.giro} %`, fases: `<tr><th>Volante</th><td>${f(r.av)}</td></tr><tr><th>Cremallera</th><td>${abs(r.rec * 1000).toFixed(0)} mm</td></tr><tr><th>Rueda izquierda</th><td>${f(r.izq)}</td></tr><tr><th>Rueda derecha</th><td>${f(r.der)}</td></tr>`, txt: 'El motor eléctrico de la dirección ayuda al piñón. La cremallera se mueve hacia el lado contrario al giro porque empuja los brazos desde atrás del eje. Ángulos calculados sobre este modelo.' }; } },
  { id: 'suspension', nombre: 'Suspensión', aislar: true, dir: [0.75, 0.3, -1], aire: 0.95, nota: 'McPherson adelante, eje de torsión atrás', piezas: [...['rueda_del', 'disco', 'mordaza', 'amortiguador_del', 'brazo', 'rueda_tra', 'tambor', 'amortiguador_tra', 'semieje'].flatMap(lados2), 'estabilizadora', 'eje_torsion', 'bastidor', 'cremallera'],
    ini: { alt: 0, anda: true, modo: 0, t: 0, ruedas: true }, ui: () => `${des('alt', 'Altura', -50, 60, ' mm')}<div class="acc">${bot('anda', 'Mover sola')}${bot('modo', 'Un lado por vez')}${bot('ruedas', 'Ver las ruedas')}</div><p data-txt></p>`,
    cuadro(dt) { if (S.anda) { S.t += dt; S.alt = Math.round(5 + 45 * sin(S.t * 2.4)); } const h = S.alt / 1000, o = S.modo ? -h * 0.8 : h; suspension({ di: h, dd: o, ti: h, td: o }); return { alt: `${S.alt} mm`, txt: 'Adelante, el brazo guía la rueda y el amortiguador con resorte la frena. Atrás, la viga se tuerce cuando sube una sola rueda. Recorrido aproximado.' }; } },
  { id: 'frenos', nombre: 'Frenos', aislar: true, dir: [0.7, 0.35, -1], aire: 0.95, nota: 'Discos adelante, campanas atrás', piezas: ['pedalera', 'servofreno', 'canerias_freno', 'abs', 'freno_mano', ...['disco', 'mordaza', 'tambor'].flatMap(lados2)],
    ini: { ped: 0, mano: false, k: 0, a: 0, w: 6 }, ui: () => `${des('ped', 'Pedal', 0, 100, ' %')}<div class="acc">${bot('mano', 'Freno de mano')}<button class="b" data-ver="mordaza_izq">Ver la pinza</button><button class="b" data-ver="tambor_izq">Ver la campana</button></div><p data-txt></p>`,
    cuadro(dt) { S.k = acercar(S.k, S.mano ? 1 : 0, dt * 3); const f = max(S.ped / 100, S.k * 0.8); S.w = max(0, S.w + dt * (f > 0.03 ? -f * 6 : 2)); S.w = min(6, S.w); S.a += S.w * dt; frenos(S.ped / 100, S.k, S.a);
      return { txt: S.w < 0.05 ? 'Ruedas frenadas.' : f > 0.03 ? 'El líquido empuja el pistón y las pastillas aprietan el disco; atrás, las zapatas se abren contra la campana.' : 'Ruedas girando. El recorrido de las pastillas está agrandado para que se note.' }; } },
  { id: 'carroceria', nombre: 'Puertas, capó, portón y vidrios', dir: [0.9, 0.42, -0.95], aire: 0.95, nota: 'Abrir y cerrar', piezas: ['puerta_del_izq', 'puerta_del_der', 'puerta_tra_izq', 'puerta_tra_der', 'capo', 'porton'], capas: ['interior', 'electrico', 'motor'],
    ini: () => ({ quiere: {}, st: Object.fromEntries([...Object.keys(PUERTAS), ...Object.keys(PUERTAS).map((x) => 'v_' + x), 'capo', 'porton'].map((k) => [k, 0])) }),
    ui: () => { const n = { del_izq: 'Conductor', del_der: 'Acompañante', tra_izq: 'Trasera izquierda', tra_der: 'Trasera derecha' }, b = (k, t) => `<button class="b" data-q="${k}" aria-pressed="${!!S.quiere[k]}">${t}</button>`;
      return `<h3>Puertas</h3><div class="acc">${Object.entries(n).map(([k, t]) => b(k, t)).join('')}</div><div class="acc">${b('capo', 'Capó')}${b('porton', 'Portón')}<button class="b" data-todas>Abrir todo</button></div><h3>Vidrios</h3><div class="acc">${Object.entries(n).map(([k, t]) => b('v_' + k, t)).join('')}</div>`; },
    cuadro(dt) { let q = false; for (const k in S.st) { const a = S.quiere[k] ? 1 : 0; if (S.st[k] !== a) { S.st[k] = acercar(S.st[k], a, dt * 0.95); q = true; } } if (q || !S.listo) { S.listo = true; const e = Object.fromEntries(Object.entries(S.st).map(([k, x]) => [k, suavizar(x)])); carroceria(e); V.sombrear(); } return q ? {} : null; } },
  { id: 'limpia', nombre: 'Limpiaparabrisas y limpialuneta', dir: [0.9, 0.55, -0.45], aire: 1.25, nota: 'Barrido de las escobillas', piezas: ['limpiaparabrisas', 'motor_limpiaparabrisas', 'porton'], mira: ['parabrisas'],
    ini: { vel: 1, t: 0, atras: false, tl: 0 }, ui: () => `<div class="kms" role="group" aria-label="Velocidad">${['Parado', 'Lento', 'Rápido'].map((t, i) => `<button data-v="${i}" aria-pressed="${S.vel === i}">${t}</button>`).join('')}</div><div class="acc">${bot('atras', 'Limpialuneta')}</div><button class="b" data-ver="motor_limpiaparabrisas">Ver el mecanismo</button><p>El motor gira siempre para el mismo lado; la manivela y las bielas lo convierten en un vaivén. El barrido es aproximado.</p>`,
    cuadro(dt) { const paso = (t, w) => { if (w) return (t + dt * w) % (2 * PI); return t ? (t + dt * 4 >= 2 * PI ? 0 : t + dt * 4) : 0; }; S.t = paso(S.t, [0, 4, 6.5][S.vel]); S.tl = paso(S.tl, S.atras ? 4 : 0); limpia(S.t, (1 - cos(S.tl)) / 2); return S.t || S.tl || S.vel || S.atras ? {} : null; } },
  { id: 'acelerador', nombre: 'Acelerador', aislar: true, dir: [-0.75, 0.55, -0.9], aire: 1.2, nota: 'Del pedal a la mariposa', piezas: ['pedalera', 'admision', 'sensor_tps', 'valvula_iac'], mira: ['admision', 'pedalera'],
    ini: { ped: 0, k: 0, n: 0 }, ui: () => `${des('ped', 'Pedal', 0, 100, ' %')}<div class="acc"><button class="b" data-ver="admision">Ver la mariposa</button></div><p data-txt></p>`,
    cuadro(dt) { const a = S.ped / 100, q = S.k !== a || S.n++ < 4; S.k = acercar(S.k, a, dt * 2.5); poner('pedalera#acelerador', girar([0.91, 0.27, 0.63], Y, -17 * G * S.k)); poner('admision#mariposa', girar(K.motor.mar, X, 80 * G * S.k));
      return q ? { txt: S.ped < 3 ? 'Mariposa casi cerrada: en ralentí el aire pasa por la válvula de aire de ralentí.' : `El cable abre la mariposa ${Math.round(S.ped * 0.8)}° y entra más aire; la computadora agrega la nafta que corresponde.` } : null; } },
  { id: 'accesorios', nombre: 'Correas, alternador y ventilador', aislar: true, dir: [0.7, 0.3, 1], aire: 1.05, nota: 'Qué mueve el motor por afuera', piezas: ['correas', 'alternador', 'compresor_ac', 'bombas', 'electroventilador', 'radiador', 'ciguenal'], mira: ['correas', 'alternador', 'electroventilador'],
    ini: { rpm: 900, vent: true, a: 0, f: 0 }, ui: () => `${des('rpm', 'Motor', 0, 6000, ' rpm', 50)}<div class="acc">${bot('vent', 'Ventilador')}</div><p data-txt></p>`,
    cuadro(dt) { S.a += S.rpm * 0.0022 * dt * 2 * PI; if (S.vent) S.f += dt * 9; correas(S.a); poner('ciguenal', girarY(...K.motor.eje, S.a)); poner('electroventilador#aspas', girar(K.motor.vent, X, S.f)); const r = K.motor.r; return { txt: `El alternador gira a unas ${Math.round((S.rpm * r.cig) / r.gen / 10) * 10} rpm: su polea es más chica. El ventilador es eléctrico y lo prende la computadora. Relaciones medidas sobre este modelo.` }; } },
  { id: 'tablero', nombre: 'Instrumentos y asientos', dir: [-0.9, 0.35, -0.12], aire: 1.6, nota: 'Agujas, respaldos y freno de mano', piezas: ['cuadro_instrumentos', 'asiento_izq', 'asiento_der', 'asiento_trasero', 'freno_mano', 'volante'], mira: ['cuadro_instrumentos'], adentro: true,
    ini: () => ({ vel: 0, rpm: 0, quiere: {}, st: { resp: 0, atras: 0, mano: 0 } }), ui: () => { const b = (k, t) => `<button class="b" data-q="${k}" aria-pressed="${!!S.quiere[k]}">${t}</button>`; return `${des('vel', 'Velocidad', 0, 180, ' km/h')}${des('rpm', 'Motor', 0, 8000, ' rpm', 100)}<div class="acc">${b('resp', 'Reclinar asientos')}${b('atras', 'Plegar el de atrás')}${b('mano', 'Freno de mano')}</div>`; },
    cuadro(dt) { let q = false; for (const k in S.st) { const a = S.quiere[k] ? 1 : 0; if (S.st[k] !== a) { S.st[k] = acercar(S.st[k], a, dt); q = true; } } const N = new V3(-0.971, 0, 0.24), s = S.st;
      poner('cuadro_instrumentos#aguja_vel', girar([0.6, 0.37, 0.982], N, (-264 * G * S.vel) / 180)); poner('cuadro_instrumentos#aguja_rpm', girar([0.596, 0.4685, 0.966], N, (-250 * G * S.rpm) / 8000));
      for (const [l, y] of [['izq', 0.38], ['der', -0.38]]) { poner(`asiento_${l}#respaldo`, girar([-0.112, y, 0.4655], Y, -28 * G * suavizar(s.resp))); poner(`asiento_trasero#respaldo_${l}`, girar([-1.052, 0, 0.49], Y, 78 * G * suavizar(s.atras))); }
      poner('freno_mano#palanca', girar([-0.085, 0, 0.432], Y, -26 * G * suavizar(s.mano))); return q ? {} : null; } },
];
function camino(g) {
  const c = { 1: ['eje_entrada', 'contraeje', 'contraeje#libre_1a', 'contraeje#desplazable_12'], 2: ['eje_entrada', 'contraeje', 'contraeje#libre_2a', 'contraeje#desplazable_12'], 3: ['eje_entrada', 'eje_entrada#libre_3a', 'eje_entrada#desplazable_34', 'contraeje'], 4: ['eje_entrada', 'eje_entrada#libre_4a', 'eje_entrada#desplazable_34', 'contraeje'], 5: ['eje_entrada', 'eje_entrada#libre_5a', 'eje_entrada#desplazable_5', 'contraeje'], R: ['eje_entrada', 'eje_marcha_atras#loco_r', 'contraeje', 'contraeje#desplazable_12'] }[g];
  tenir(c ? [...c, 'caja_diferencial#corona'] : []);
}

/* ------------------------------------------------- interfaz con la aplicación */
export async function preparar(cb) { pintar = cb || pintar; K = await fetch('movimientos.json').then((r) => { if (!r.ok) throw new Error('movimientos.json'); return r.json(); }); }
export const lista = () => (K ? LISTA : []);
export const de = (pid) => lista().filter((m) => m.piezas.includes(pid) || m.extra?.includes(pid));
export const activo = () => act;
export const estado = () => S;
export const controles = () => (act ? act.ui() : '');
let caja_ = null, viejo = {};
export function enlazar(el) {
  caja_ = el; viejo = {}; if (!el || !act) return;
  el.oninput = (e) => { const p = e.target.dataset.p; if (!p) return; S[p] = +e.target.value; if (['g', 'giro', 'alt'].includes(p)) { S.anda = false; el.querySelector('[data-t="anda"]')?.setAttribute('aria-pressed', 'false'); } const o = el.querySelector(`[data-o="${p}"]`); if (o) o.textContent = o.textContent.replace(/^-?\d+/, S[p]); vivo(); };
  el.onclick = (e) => { const b = e.target.closest('button'); if (!b) return; const d = b.dataset; e.stopPropagation();
    if (d.t) { S[d.t] = !S[d.t]; b.setAttribute('aria-pressed', String(!!S[d.t])); if (d.t === 'carcasa') carcasa(S.carcasa); if (d.t === 'ruedas') verRuedas(S.ruedas); }
    if (d.g) { S.marcha = d.g === 'N' || d.g === 'R' ? d.g : +d.g; marcarGrupo(b); } if (d.v) { S.vel = +d.v; marcarGrupo(b); }
    if (d.q) { S.quiere[d.q] = !S.quiere[d.q]; b.setAttribute('aria-pressed', String(S.quiere[d.q])); if (d.q === 'porton' && S.quiere.porton) V.vista('34t', 1); if (d.q === 'capo' && S.quiere.capo) V.vista('34d', 1); if (act.adentro && d.q !== 'mano') V.vista(d.q === 'atras' || d.q === 'resp' ? 'asientos' : 'interior', 0.8); }
    if ('todas' in d) { const a = !S.quiere.capo; for (const k in S.st) if (!k.startsWith('v_')) S.quiere[k] = a; el.querySelectorAll('[data-q]').forEach((x) => { if (!x.dataset.q.startsWith('v_')) x.setAttribute('aria-pressed', String(a)); }); b.textContent = a ? 'Cerrar todo' : 'Abrir todo'; }
    if (d.ver === 'motor_limpiaparabrisas') { const a = !E.aislada; E.aislada = a ? new Set([d.ver, 'limpiaparabrisas']) : null; V.refrescar(); b.textContent = a ? 'Ver en el auto' : 'Ver el mecanismo'; if (a) V.encuadrar([d.ver], [0.55, 0.9, 0.25], 1.1); else V.encuadrar(act.mira, act.dir, act.aire); }
    else if (d.ver) V.encuadrar([d.ver], d.ver.startsWith('tambor') ? [-0.5, 0.2, 1] : [-0.75, 0.35, -0.8], 1.1);
    vivo(); };
}
const marcarGrupo = (b) => b.parentNode.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
async function carcasa(si) {
  const yo = act; if (si) { for (const p of act.extra) if (!E.piezas.has(p)) await V.cargarCapa(E.info[p].capa); if (act !== yo) return; }
  E.aislada = new Set([...act.piezas, ...(si ? act.extra : [])]); E.foco = si ? new Set(act.piezas) : null; V.refrescar(); }
function verRuedas(si) { E.aislada = new Set(act.piezas.filter((p) => si || !p.startsWith('rueda_'))); V.refrescar(); }
export function alCargar() { if (act) { vivo(); } }
function vivo() { if (act && !frenar) { frenar = V.animar(paso); } }
let nSombra = 0;
function paso(dt) {
  if (!act) return false;
  const r = act.cuadro(dt); for (const n of nodos.values()) if (n.toco) { n.toco = false; tocadas.add(n.p.pid); }
  for (const p of tocadas) if (E.tornillos[p]) V.ubicarTornillos(p); tocadas.clear();
  if (act.aislar ? ++nSombra % 4 === 0 : false) V.sombrear();
  if (!r) { frenar = null; V.redibujar(); return false; }
  const t = performance.now(); if (caja_ && t - ultimo > 90) { ultimo = t; for (const [k, x] of Object.entries(r)) { if (viejo[k] === x) continue; viejo[k] = x;
    if (k === 'txt') caja_.querySelector('[data-txt]').textContent = x; else if (k === 'fases') caja_.querySelector('[data-fases]').innerHTML = x;
    else { const o = caja_.querySelector(`[data-o="${k}"]`), i = caja_.querySelector(`[data-p="${k}"]`); if (o) o.textContent = x; if (i && document.activeElement !== i) i.value = S[k]; else if (i && S.anda) i.value = S[k]; } } }
}
const tocadas = new Set();
export function iniciar(id) {
  parar(); act = LISTA.find((m) => m.id === id); if (!act) return;
  S = typeof act.ini === 'function' ? act.ini() : { ...act.ini };
  if (matchMedia('(prefers-reduced-motion: reduce)').matches && 'anda' in S) S.anda = false;
  if (id === 'motor') { cadena = prepararCadena(); destellos ||= prepararDestellos(); V.interno().scene.add(destellos); }
  for (const c of act.capas || []) V.cargarCapa(c).then(alCargar);
  vivo();
}
export function parar() { if (!act) return; act = null; frenar?.(); frenar = null; soltarTodo(); cadena = null; caja_ = null; V.sombrear(); }
