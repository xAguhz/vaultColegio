// Materiales compartidos: se arman por nombre con materiales.json. Cada material tiene variantes por estado
// (normal, elegido, tenue, pintado por conjunto) para no crear uno por pieza.
import * as THREE from 'three';

const cache = new Map();
const texturas = new Map();
let DEF = {};
const compartido = { corte: [], calidad: 'alta' };
export const cargarTexturas = new THREE.TextureLoader();

export function definir(d) { DEF = d; }
export function esVidrio(n) { return (DEF[n]?.alfa ?? 1) < 1; }

function textura(n, alListo) {
  if (!texturas.has(n)) {
    const t = cargarTexturas.load(`texturas/${n}.png`, alListo);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = 8;
    texturas.set(n, t);
  }
  return texturas.get(n);
}

// Relieve sin coordenadas de textura: se proyecta en metros según hacia dónde mira cada cara.
function relieve(m, escala) {
  m.onBeforeCompile = (s) => {
    s.uniforms.uRep = { value: 1 / escala };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMet;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n vMet = position * length(modelMatrix[0].xyz);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vMet; uniform float uRep;')
      .replace('#include <normal_fragment_begin>', `
        vec3 gN = abs(cross(dFdx(vMet), dFdy(vMet)));
        vec2 vUvM = (gN.x > gN.y && gN.x > gN.z ? vMet.yz : (gN.y > gN.z ? vMet.xz : vMet.xy)) * uRep;
        #include <normal_fragment_begin>`)
      .replaceAll('vNormalMapUv', 'vUvM').replace('#include <normal_pars_fragment>', '#include <normal_pars_fragment>')
      .replace('#include <normal_fragment_maps>', THREE.ShaderChunk.normal_fragment_maps.replaceAll('vNormalMapUv', 'vUvM'))
      .replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replaceAll('vNormalMapUv', 'vUvM'));
  };
  m.customProgramCacheKey = () => 'relieve' + escala;
}

function crear(n, estado, color, redibujar) {
  const d = DEF[n] || { color: '#8d9298', metal: 0, rug: 0.6 };
  const baja = compartido.calidad === 'baja';
  const barniz = d.barniz && !baja;
  const m = new (barniz ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial)({
    name: n, color: new THREE.Color(d.color), metalness: d.metal, roughness: d.rug, vertexColors: true,
    envMapIntensity: d.amb ?? 1, side: THREE.DoubleSide,
  });
  if (barniz) { m.clearcoat = d.barniz; m.clearcoatRoughness = 0.04; }
  if (d.luz) { m.emissive = new THREE.Color(d.luz); m.emissiveIntensity = 0.8; }
  if (d.alfa < 1) {
    m.transparent = true; m.opacity = d.alfa; m.depthWrite = false; m.vertexColors = false; m.envMapIntensity = d.amb ?? 1.5;
  }
  if (d.textura && !baja) {
    m.normalMap = textura(d.textura, redibujar);
    m.normalScale.setScalar(d.relieve ?? 0.5);
    relieve(m, d.escala || 0.05);
  }
  if (estado === 'color' && !(d.alfa < 1)) { m.color.set(color).lerp(new THREE.Color('#ffffff'), 0.08); m.metalness = Math.min(m.metalness, 0.25); m.roughness = Math.max(m.roughness, 0.45); }
  if (estado === 'elegido') { m.emissive = new THREE.Color('#ff6a1a'); m.emissiveIntensity = 0.32; if (d.alfa < 1) m.opacity = Math.max(m.opacity, 0.5); }
  if (estado === 'marcado') { m.emissive = new THREE.Color('#1f8fff'); m.emissiveIntensity = 0.42; }
  if (estado === 'tenue') {
    m.transparent = true; m.opacity = d.alfa < 1 ? 0.03 : 0.085; m.depthWrite = false; m.metalness = 0; m.roughness = 0.9; m.normalMap = null;
    m.color.lerp(new THREE.Color('#9fb0bf'), 0.6); m.clearcoat = 0; m.onBeforeCompile = () => {}; m.customProgramCacheKey = () => 'tenue';
  }
  m.clippingPlanes = compartido.corte;
  return m;
}

export function material(n, estado = 'normal', color = '', redibujar = () => {}) {
  const k = `${n}|${estado}|${estado === 'color' ? color : ''}`;
  let m = cache.get(k);
  if (!m) { m = crear(n, estado, color, redibujar); cache.set(k, m); }
  return m;
}

export function fijarCorte(planos) {
  const cambia = (planos.length > 0) !== (compartido.corte.length > 0);
  compartido.corte = planos;
  for (const m of cache.values()) { m.clippingPlanes = planos; if (cambia) m.needsUpdate = true; }
}
export function fijarCalidad(q) { compartido.calidad = q; for (const m of cache.values()) m.dispose(); cache.clear(); }
export function pintar(hex) {
  DEF.pintura.color = hex;
  for (const [k, m] of cache) if (k.startsWith('pintura|') && !k.includes('|color') && !k.includes('|tenue')) m.color.set(hex);
}
