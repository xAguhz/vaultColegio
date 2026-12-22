// Escena 3D: carga de capas, luces, cámara, selección, corte, despiece y rendimiento.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { MeshBVH, acceleratedRaycast } from 'three-mesh-bvh';
import * as MAT from './materiales.js';

export const E = {
  piezas: new Map(), capas: new Map(), info: {}, manifiesto: null, tornillos: {}, conjuntos: {},
  explosion: 0, elegida: null, marcadas: new Set(), rayosX: false, porColor: false, aislada: null,
  calidad: 'alta', fps: 0, llamadas: 0, triangulos: 0,
};
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;
let renderer, scene, camera, controls, raiz, sol, suelo, sombra, contenedor;
let sucio = true, sombraSucia = true, ultimoMov = 0, escalaRes = 1, camVieja = new THREE.Matrix4();
const animaciones = new Set();
const oyentes = {};
export const on = (ev, f) => ((oyentes[ev] ||= []).push(f));
export const emitir = (ev, ...a) => (oyentes[ev] || []).forEach((f) => f(...a));
export const redibujar = () => { sucio = true; };
export const sombrear = () => { sombraSucia = true; sucio = true; };

/* ---------------------------------------------------------------- arranque */
function estudio() {
  // Entorno propio (sin fotos de terceros): cielo claro, piso gris y paneles de luz como un estudio.
  const s = new THREE.Scene();
  const cielo = new THREE.Mesh(new THREE.SphereGeometry(20, 48, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide,
    vertexShader: 'varying vec3 p; void main(){ p = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `varying vec3 p; void main(){ float h = p.y;
      vec3 c = h > 0. ? mix(vec3(.62,.66,.70), vec3(1.05,1.12,1.22), pow(h,.6)) : mix(vec3(.30,.30,.30), vec3(.10,.10,.11), pow(-h,.45));
      c *= mix(.55, 1.05, smoothstep(-.02,.10,h) );
      c += vec3(.35) * smoothstep(.02,.0,abs(h-.03));           // horizonte: la línea que da forma a la chapa
      gl_FragColor = vec4(c, 1.); }`,
  }));
  s.add(cielo);
  const luz = (w, h, x, y, z, i, col = '#ffffff') => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(i), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0.5, 0); s.add(m);
  };
  luz(9, 2.2, 0, 9, 0, 7);
  luz(7, 1.6, 6, 6.5, 6, 6, '#fff4e6');
  luz(7, 1.4, -6, 6, -6, 5, '#e8f1ff');
  luz(3, 5, 10, 3, -4, 2.2);
  luz(3, 5, -10, 3, 5, 1.8);
  return s;
}

function manchaSuelo() {
  // Sombra de contacto suave, dibujada una sola vez.
  const c = document.createElement('canvas'); c.width = 512; c.height = 256;
  const g = c.getContext('2d');
  g.filter = 'blur(16px)'; g.fillStyle = 'rgba(0,0,0,.78)'; g.beginPath(); g.roundRect(58, 58, 396, 140, 40); g.fill();
  g.filter = 'blur(7px)'; g.fillStyle = 'rgba(0,0,0,.85)';
  for (const x of [1.195, -1.195]) for (const z of [0.735, -0.735]) { g.beginPath(); g.ellipse(256 + (x / 4.6) * 512, 128 + (z / 2.3) * 256, 22, 14, 0, 0, 7); g.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 2.3), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, toneMapped: false }));
  m.rotation.x = -Math.PI / 2; m.position.y = 0.0015; m.renderOrder = -1;
  return m;
}

export function iniciar(el) {
  contenedor = el;
  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: false });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.86;
  renderer.localClippingEnabled = true;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  el.appendChild(renderer.domElement);
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(32, 1, 0.03, 60);
  camera.position.set(4.6, 1.75, 4.1);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0.05, 0.62, 0);
  controls.enableDamping = !reducido; controls.dampingFactor = 0.09;
  controls.minDistance = 0.12; controls.maxDistance = 14; controls.maxPolarAngle = Math.PI * 0.94;
  controls.zoomToCursor = true;
  controls.addEventListener('change', redibujar);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(estudio(), 0.015).texture;
  luzBaja = new THREE.HemisphereLight('#000000', '#dfe6ee', 0); scene.add(luzBaja);      // fosa: se prende al mirar los bajos
  sol = new THREE.DirectionalLight('#fff6ea', 1.7);
  sol.position.set(2.6, 6.2, 3.2); sol.castShadow = true;
  Object.assign(sol.shadow.camera, { left: -3, right: 3, top: 3, bottom: -3, near: 1, far: 14 });
  sol.shadow.bias = -0.0004; sol.shadow.normalBias = 0.012; sol.shadow.radius = 5;
  scene.add(sol, sol.target);
  suelo = new THREE.Mesh(new THREE.CircleGeometry(9, 64), new THREE.ShadowMaterial({ opacity: 0.28 }));
  suelo.rotation.x = -Math.PI / 2; suelo.receiveShadow = true; scene.add(suelo);
  sombra = manchaSuelo(); scene.add(sombra);
  raiz = new THREE.Group(); scene.add(raiz);
  new ResizeObserver(medir).observe(el);
  medir(); tema();
  requestAnimationFrame(cuadro);
  return { scene, camera, controls, renderer, raiz };
}

export function tema() {
  const c = getComputedStyle(document.documentElement).getPropertyValue('--lienzo').trim() || '#c9ced3';
  scene.background = new THREE.Color(c);
  scene.fog = new THREE.Fog(c, 11, 24);
  redibujar();
}

function medir() {
  const w = contenedor.clientWidth || 1, h = contenedor.clientHeight || 1;
  camera.aspect = w / h; camera.fov = w < h ? 46 : 32; camera.updateProjectionMatrix();
  const tope = { alta: 2, media: 1, baja: 0.75 }[E.calidad];
  renderer.setPixelRatio(Math.min(devicePixelRatio, tope) * escalaRes);
  renderer.setSize(w, h);
  redibujar();
}

/* ---------------------------------------------------------------- ciclo de dibujo */
let luzBaja;
let t0 = 0, cuadros = 0, tFps = 0, lentos = 0;
function cuadro(t) {
  requestAnimationFrame(cuadro);
  const dt = Math.min(0.05, (t - t0) / 1000 || 0.016); t0 = t;
  for (const a of [...animaciones]) if (a(dt, t) === false) animaciones.delete(a);
  if (animaciones.size) sucio = true;
  controls.update(dt);
  camera.updateMatrixWorld();
  const seMueve = !camera.matrixWorld.equals(camVieja) || animaciones.size > 0;
  if (seMueve) { ultimoMov = t; camVieja.copy(camera.matrixWorld); }
  // resolución dinámica: si no llega a ~50 fps en movimiento, baja; al quedar quieta, vuelve al máximo
  cuadros++;
  if (t - tFps > 400) {
    E.fps = seMueve ? Math.round((cuadros * 1000) / (t - tFps)) : E.fps; cuadros = 0; tFps = t;
    if (seMueve && document.visibilityState === 'visible') {
      lentos = E.fps < 48 && (E.fps > 12 || document.hasFocus()) ? lentos + 1 : 0;      // en segundo plano el navegador frena solo: no cuenta
      if (lentos >= 2 && escalaRes > 0.55) { escalaRes *= 0.82; lentos = 0; medir(); }
    }
    emitir('fps', E);
  }
  if (!seMueve && escalaRes < 1 && t - ultimoMov > 220) { escalaRes = 1; medir(); }
  if (!sucio) return;
  sucio = false;
  nivelDeDetalle(seMueve);
  if (sombraSucia && E.calidad !== 'baja') { renderer.shadowMap.needsUpdate = true; sombraSucia = false; }
  luzBaja.intensity = 2.6 * Math.max(0, Math.min(1, (0.35 - camera.position.y) / 0.5));
  renderer.render(scene, camera);
  E.llamadas = renderer.info.render.calls; E.triangulos = renderer.info.render.triangles;
  emitir('cuadro');
}

export function animar(f) { animaciones.add(f); redibujar(); return () => animaciones.delete(f); }
export const suave = (k) => k * k * (3 - 2 * k);
export function transicion(seg, f) {
  if (reducido || document.hidden) { f(1); redibujar(); return Promise.resolve(); }
  return new Promise((ok) => { let s = 0; animar((dt) => { s = Math.min(1, s + dt / seg); f(suave(s), s); if (s >= 1) { ok(); return false; } }); });
}

const _v = new THREE.Vector3();
let eraEntero = false;
function nivelDeDetalle(mov) {
  const alto = renderer.domElement.height;
  const k = alto / (2 * Math.tan((camera.fov * Math.PI) / 360));
  // con el auto cerrado y entero, lo de adentro del motor y de la caja no se ve desde ningún lado: no se dibuja
  const entero = !E.aislada && !E.foco && !E.rayosX && E.explosion < 0.001 && !cortando && !!E.capas.get('motor')?.visible && [...E.piezas.values()].every((p) => p.nodo.visible && !p.giro && !p.giros && !p.desp.lengthSq());
  if (entero !== eraEntero) { eraEntero = entero; for (const p of E.piezas.values()) if (p.capa === 'mecanismos') for (const m of p.mallas) m.visible = !entero; }
  const lim = { alta: mov ? 300 : 150, media: 330, baja: 1e9 }[E.calidad];
  for (const p of E.piezas.values()) {
    if (!p.nodo.visible) continue;
    const d = Math.max(0.05, _v.copy(p.centro).add(p.desp).distanceTo(camera.position) - p.radio);
    const px = (p.radio * k) / d;
    const lejos = px < lim;
    if (p.lejos === lejos) continue;
    p.lejos = lejos;
    for (const m of p.mallas) if (m.userData.lod) m.geometry.setIndex(lejos ? m.userData.lod : m.userData.fino);
  }
}

/* ---------------------------------------------------------------- carga */
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const espera = new Map();

export async function preparar() {
  const j = (u) => fetch(u).then((r) => { if (!r.ok) throw new Error(`${u}: ${r.status}`); return r.json(); });
  const [cap, inf, mat, tor] = await Promise.all([j('capas.json'), j('piezas.json'), j('materiales.json'), j('tornillos.json')]);
  E.manifiesto = cap.capas; E.info = inf; E.tornillos = tor; MAT.definir(mat);
  for (const c of cap.capas) for (const [k, d] of Object.entries(c.piezas)) Object.assign(E.info[k], { lo: d.lo, hi: d.hi, tri: d.tri, partes: d.partes });
}

async function bajar(url, total, progreso) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`No se pudo leer ${url}`);
  if (!r.body) return r.arrayBuffer();
  const lector = r.body.getReader(); const partes = []; let n = 0;
  for (;;) { const { done, value } = await lector.read(); if (done) break; partes.push(value); n += value.length; progreso?.(Math.min(1, n / total)); }
  const b = new Uint8Array(n); let i = 0; for (const p of partes) { b.set(p, i); i += p.length; }
  return b.buffer;
}

export function cargarCapa(id, progreso) {
  if (!espera.has(id)) espera.set(id, _cargar(id, progreso).catch((e) => { espera.delete(id); throw e; }));
  return espera.get(id);
}
async function _cargar(id, progreso) {
  const c = E.manifiesto.find((x) => x.id === id);
  if (!c) return;
  const g = await loader.parseAsync(await bajar(`capas/${id}.glb`, c.glb, progreso), '');
  const tareas = [];
  const nodos = [];
  g.scene.traverse((o) => { const n = o.userData.name || o.name; if (E.info[n]) nodos.push([n, o]); });
  const raizCapa = g.scene;
  const lods = new Map();
  g.scene.traverse((m) => {
    if (!m.isMesh) return;
    const l = m.geometry.userData.lod;
    if (l !== undefined && !lods.has(m.geometry)) lods.set(m.geometry, g.parser.getDependency('accessor', l));
  });
  const lista = await Promise.all([...lods.values()]);
  [...lods.keys()].forEach((k, i) => lods.set(k, lista[i]));
  raizCapa.updateMatrixWorld(true);
  for (const [pid, nodo] of nodos) {
    const inf = E.info[pid];
    const p = { pid, nodo, info: inf, capa: id, mallas: [], partes: {}, base: nodo.position.clone(), desp: new THREE.Vector3(), centro: new THREE.Vector3(), radio: 0.1, oculta: false, estado: '' };
    p.caja = new THREE.Box3(new THREE.Vector3(...inf.lo), new THREE.Vector3(...inf.hi));
    p.caja.getCenter(p.centro); p.radio = p.caja.getSize(_v).length() / 2;
    nodo.traverse((o) => {
      const n = o.userData.name || o.name;
      if (n.startsWith(pid + '#')) { p.partes[n.slice(pid.length + 1)] = o; }
      if (!o.isMesh) return;
      o.userData.pid = pid; o.userData.mat = o.material.name;
      // cada pieza usa su propia geometría liviana (mismos datos) para poder cambiar de detalle por separado
      const orig = o.geometry, lod = lods.get(orig);
      const geo = new THREE.BufferGeometry(); for (const k in orig.attributes) geo.setAttribute(k, orig.attributes[k]);
      geo.setIndex(orig.index);
      // la esfera que calcula el cargador sale mal con posiciones cuantizadas (radio ≈ 0) y el recorte por cámara borraba piezas
      if (!orig.userData.esfera) { orig.boundingSphere = null; orig.computeBoundingSphere(); orig.userData.esfera = true; }
      geo.boundingSphere = orig.boundingSphere;
      o.userData.fino = orig.index; o.userData.lod = lod || null; o.userData.orig = orig;
      o.geometry = geo; o.raycast = rayo;
      const v = MAT.esVidrio(o.userData.mat);
      o.castShadow = !v; o.receiveShadow = !v; o.renderOrder = v ? 2 : 0;
      p.mallas.push(o);
    });
    E.piezas.set(pid, p);
  }
  raiz.add(raizCapa);
  E.capas.set(id, { nodo: raizCapa, visible: true }); eraEntero = false;
  for (const [pid] of nodos) { aplicarEstado(E.piezas.get(pid)); }
  if (E.explosion) explotar(E.explosion);
  await cargarTornillos();
  armarTornillos(); refrescar();
  // precompila los materiales para que el primer giro no se trabe
  try { await renderer.compileAsync(scene, camera); } catch { /* sigue igual */ }
  tareas.length = 0;
  sombrear(); emitir('capa', id);
}

// Árbol de búsqueda para el puntero: se arma la primera vez que hace falta, sobre la malla liviana.
function rayo(rc, hits) {
  const o = this.userData.orig;
  if (!o.userData.bvh) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', o.attributes.position);
    const ix = this.userData.lod || this.userData.fino;
    g.setIndex(new THREE.BufferAttribute(ix.array.slice(), 1));
    g.boundsTree = new MeshBVH(g, { maxLeafTris: 12 });
    o.userData.bvh = g;
  }
  const g = this.geometry; this.geometry = o.userData.bvh;
  acceleratedRaycast.call(this, rc, hits);
  this.geometry = g;
}

/* ---------------------------------------------------------------- tornillos (instancias) */
let bibl = null; const grupos = new Map(); const porPieza = new Map();
async function cargarTornillos() {
  if (bibl) return;
  bibl = {};
  const g = await loader.loadAsync('capas/tornillos.glb');
  g.scene.updateMatrixWorld(true);
  for (const n of g.scene.children) {
    let m = n.isMesh ? n : null; n.traverse((o) => { if (o.isMesh && !m) m = o; });
    if (!m) continue;
    // vuelve a coma flotante para poder aplicar la escala propia de cada tipo
    const pos = m.geometry.attributes.position, a = new Float32Array(pos.count * 3), v = new THREE.Vector3();
    for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld); a.set([v.x, v.y, v.z], i * 3); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(a, 3)); geo.setAttribute('normal', m.geometry.attributes.normal);
    if (m.geometry.attributes.color) geo.setAttribute('color', m.geometry.attributes.color);
    geo.setIndex(m.geometry.index); bibl[n.userData.name || n.name] = geo;
  }
}
const _M = new THREE.Matrix4(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _Z = new THREE.Vector3(0, 0, 1), _p = new THREE.Vector3(), _s = new THREE.Vector3(), _e = new THREE.Vector3();
function armarTornillos() {
  for (const g of grupos.values()) { scene.remove(g); g.dispose(); }
  grupos.clear(); porPieza.clear();
  const cuenta = new Map(); const pend = [];
  for (const [pid, p] of E.piezas) for (const [i, t] of (E.tornillos[pid] || []).entries()) {
    const partes = [[t.t, 0]]; if (!t.t.startsWith('tuerca') && bibl.vastago) partes.push(['vastago', 1]);
    for (const [k, vas] of partes) {
      if (!bibl[k]) continue;
      const id = `${k}|${t.mat || 'zincado'}`; const n = cuenta.get(id) || 0; cuenta.set(id, n + 1);
      pend.push([pid, i, id, n, vas]);
    }
  }
  for (const [id, n] of cuenta) {
    const [k, mat] = id.split('|');
    const im = new THREE.InstancedMesh(bibl[k], MAT.material(mat, 'normal', '', redibujar), n);
    im.frustumCulled = false; im.castShadow = false; im.receiveShadow = true; im.raycast = () => {};
    grupos.set(id, im); scene.add(im);
  }
  for (const [pid, i, id, n, vas] of pend) { if (!porPieza.has(pid)) porPieza.set(pid, []); porPieza.get(pid).push([i, id, n, vas]); }
  for (const pid of porPieza.keys()) ubicarTornillos(pid);
}
export function ubicarTornillos(pid) {
  const p = E.piezas.get(pid), ls = porPieza.get(pid); if (!ls) return;
  const T = E.tornillos[pid], vis = p.nodo.visible && p.estado !== 'tenue';
  const f = p.flojo || 0;                                     // 0 = apretado, 1 = afuera
  for (const [i, id, n, vas] of ls) {
    const t = T[i], e = t.M / 1000;
    _e.set(...t.e); _q.setFromUnitVectors(_Z, _e);
    const k = Math.min(1, Math.max(0, f * 1.6 - (0.6 * i) / Math.max(1, T.length)));   // salen de a uno
    if (k > 0) { _q2.setFromAxisAngle(_Z, k * 16); _q.multiply(_q2); }
    _p.set(...t.p).add(p.desp).addScaledVector(_e, k * (t.L + 0.05));
    _s.set(e, e, vas ? t.L : e); if (!vis) _s.setScalar(0);
    _M.compose(_p, _q, _s);
    if (t.g && p.giros?.[t.g]) _M.premultiply(p.giros[t.g]);
    if (p.giro) _M.premultiply(p.giro);
    grupos.get(id).setMatrixAt(n, _M); grupos.get(id).instanceMatrix.needsUpdate = true;
  }
}

/* ---------------------------------------------------------------- estado de las piezas */
function aplicarEstado(p) {
  const e = estadoDe(p);
  const col = E.conjuntos[p.info.conjunto]?.color || '#889';
  p.estado = e;
  for (const m of p.mallas) {
    m.material = MAT.material(m.userData.mat, e, col, redibujar);
    if (!MAT.esVidrio(m.userData.mat)) { m.castShadow = e !== 'tenue'; m.renderOrder = e === 'tenue' ? 1 : 0; }
  }
}
function estadoDe(p) {
  if (p.pid === E.elegida && !E.sinResalte && !(E.aislada?.size === 1)) return 'elegido';   // sola en pantalla se ve con sus colores
  if (E.marcadas.has(p.pid)) return 'marcado';
  if ((E.rayosX || E.foco) && !(E.foco && E.foco.has(p.pid))) return 'tenue';
  return E.porColor ? 'color' : 'normal';
}
export function refrescar() {
  for (const p of E.piezas.values()) {
    const capa = E.capas.get(p.capa);
    let v = capa.visible && !p.oculta;
    if (E.aislada) v = E.aislada.has(p.pid);
    p.nodo.visible = v;
    const e = estadoDe(p); if (e !== p.estado) aplicarEstado(p);
    ubicarTornillos(p.pid);
  }
  const suelta = E.aislada || E.foco;
  sombra.visible = !suelta && E.explosion < 0.02 && !!E.capas.get('exterior')?.visible && !E.giroRampa;
  suelo.visible = !suelta;
  sombrear(); emitir('estado');
}
export function reMaterial() { for (const p of E.piezas.values()) aplicarEstado(p); armarTornillos(); refrescar(); }

export function mover(p, x, y, z) {
  // x, y, z en ejes del visor; el nodo vive en ejes del modelo (X adelante, Y izquierda, Z arriba)
  p.desp.set(x, y, z);
  p.nodo.position.set(p.base.x + x, p.base.y - z, p.base.z + y);
}
export function explotar(k) {
  E.explosion = k;
  for (const p of E.piezas.values()) {
    const e = p.info.explode; const q = (p.quitada || 0);
    mover(p, e[0] * k + e[0] * q * 1.2, e[1] * k + e[1] * q * 1.2, e[2] * k + e[2] * q * 1.2);
    ubicarTornillos(p.pid);
  }
  sombra.visible = k < 0.02 && !E.aislada && !E.foco;
  sombrear();
}
export function capaVisible(id, v) { const c = E.capas.get(id); if (c) { c.visible = v; refrescar(); } }

/* ---------------------------------------------------------------- cámara */
let cancelarVuelo = null;
export function volar(pos, mira, seg = 0.8) {
  cancelarVuelo?.();
  const a = camera.position.clone(), b = controls.target.clone(); let vivo = true;
  cancelarVuelo = () => { vivo = false; };
  if (reducido || document.hidden) { camera.position.copy(pos); controls.target.copy(mira); redibujar(); return Promise.resolve(); }
  return new Promise((ok) => { let s = 0; animar((dt) => {
    if (!vivo) { ok(); return false; }
    s = Math.min(1, s + dt / seg); const k = suave(s);
    camera.position.lerpVectors(a, pos, k); controls.target.lerpVectors(b, mira, k);
    if (s >= 1) { ok(); return false; } }); });
}
export function cajaDe(pids) {
  const c = new THREE.Box3();
  for (const id of pids) { if (id.isBox3) { c.union(id); continue; } const p = E.piezas.get(id); if (p) c.union(_b.copy(p.caja).translate(p.desp)); }
  return c;
}
const _b = new THREE.Box3();
export function encuadrar(pids, dir, aire = 1.25, seg, baja = 0) {      // baja: corre la mirada para abajo (fracción del alto) si un panel tapa la parte inferior
  const c = cajaDe(pids); if (c.isEmpty()) return Promise.resolve();
  const m = c.getCenter(new THREE.Vector3()), r = Math.max(0.05, c.getSize(new THREE.Vector3()).length() / 2);
  const d = dir ? new THREE.Vector3(...dir).normalize() : camera.position.clone().sub(controls.target).normalize();
  if (!dir && d.y < 0.12) d.y = 0.25;
  const f = Math.min(camera.fov, 2 * Math.atan(Math.tan((camera.fov * Math.PI) / 360) * camera.aspect) * 180 / Math.PI);
  const dist = (r * aire) / Math.sin((f * Math.PI) / 360);
  const alto = 2 * dist * Math.tan((camera.fov * Math.PI) / 360); d.normalize();
  if (baja) { const u = new THREE.Vector3(0, 1, 0).addScaledVector(d, -d.y).normalize(); m.addScaledVector(u, -baja * alto); }
  return volar(m.clone().addScaledVector(d, dist), m, seg);
}
export const VISTAS = { '34d': [1, 0.36, 0.88], frente: [1, 0.12, 0], cola: [-1, 0.14, 0], izq: [0, 0.1, -1], der: [0, 0.1, 1], '34t': [-1, 0.4, -0.85], arriba: [0.001, 1, 0], abajo: [0.3, -1, 0.3] };
export function vista(n, seg) {
  if (n === 'interior') return volar(new THREE.Vector3(-0.10, 1.17, -0.34), new THREE.Vector3(0.62, 0.90, -0.16), seg);
  if (n === 'asientos') return volar(new THREE.Vector3(0.52, 1.22, 0.0), new THREE.Vector3(-0.6, 0.78, 0), seg);
  return encuadrar(E.aislada ? [...E.aislada] : [...E.piezas.values()].filter((p) => p.nodo.visible).map((p) => p.pid), VISTAS[n], E.aislada ? 1.2 : 0.86, seg);
}

/* ---------------------------------------------------------------- puntero */
const rc = new THREE.Raycaster(); rc.firstHitOnly = true; const _m = new THREE.Vector2();
export function tocar(cx, cy, conPunto) {
  const r = renderer.domElement.getBoundingClientRect();
  _m.set(((cx - r.left) / r.width) * 2 - 1, -((cy - r.top) / r.height) * 2 + 1);
  rc.setFromCamera(_m, camera);
  const mallas = [];
  for (const p of E.piezas.values()) if (p.nodo.visible && p.estado !== 'tenue') mallas.push(...p.mallas);
  const hits = rc.intersectObjects(mallas, false).filter((h) => !corta(h.point));
  if (!hits.length) return null;
  // a través del vidrio se elige lo que está atrás, si está cerca y se ve
  let h = hits[0];
  if (/^vidrio/.test(h.object.userData.mat)) { const o = hits.find((x) => !/^vidrio|^lente/.test(x.object.userData.mat)); if (o && o.object.userData.pid !== h.object.userData.pid && E.info[o.object.userData.pid].capa === 'interior') h = o; }
  return conPunto ? { pid: h.object.userData.pid, punto: h.point } : h.object.userData.pid;
}
export function aPantalla(v) { const r = renderer.domElement.getBoundingClientRect(); _p.copy(v).project(camera); return [r.left + ((_p.x + 1) / 2) * r.width, r.top + ((1 - _p.y) / 2) * r.height, _p.z < 1]; }

/* ---------------------------------------------------------------- corte */
const plano = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);
let cortando = false;
function corta(pt) { return cortando && plano.distanceToPoint(pt) < 0; }
export function corte(eje, valor, inverso) {
  cortando = !!eje;
  if (!eje) { MAT.fijarCorte([]); redibujar(); return; }
  const s = inverso ? 1 : -1;
  plano.normal.set(eje === 'x' ? s : 0, eje === 'y' ? s : 0, eje === 'z' ? s : 0); plano.constant = -s * valor;
  MAT.fijarCorte([plano]); redibujar();
}

/* ---------------------------------------------------------------- calidad */
export function calidad(q) {
  E.calidad = q; escalaRes = 1;
  MAT.fijarCalidad(q);
  sol.castShadow = q !== 'baja'; const t = q === 'alta' ? 2048 : 1024;
  if (sol.shadow.mapSize.x !== t) { sol.shadow.mapSize.set(t, t); sol.shadow.map?.dispose(); sol.shadow.map = null; }
  suelo.visible = q !== 'baja';
  for (const p of E.piezas.values()) p.lejos = undefined;
  medir(); if (E.piezas.size) reMaterial();
}
export function pintar(hex) { MAT.pintar(hex); redibujar(); }
export function placa() { const g = renderer.getContext(); const x = g.getExtension('WEBGL_debug_renderer_info'); return x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : 'sin datos'; }
export function foto() { renderer.render(scene, camera); return renderer.domElement.toDataURL('image/jpeg', 0.92); }
export const interno = () => ({ renderer, scene, camera, controls, sol });
export { THREE };
