// Interfaz del simulador: modos, fichas, desmontaje, mantenimiento, diagnóstico, buscador y ajustes.
import * as V from './escena.js';
import { E } from './escena.js';
import * as MEC from './mecanismos.js';

const $ = (i) => document.getElementById(i);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const norm = (s) => String(s ?? '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
const guardar = (k, v) => { try { localStorage.setItem('swiftsim.' + k, JSON.stringify(v)); } catch { /* sin guardado */ } };
const leer = (k, d) => { try { return JSON.parse(localStorage.getItem('swiftsim.' + k)) ?? d; } catch { return d; } };
const panel = $('panel');
const LOCAL = ['127.0.0.1', 'localhost'].includes(location.hostname);
const B = '../../../vaultSuzukiPablo/Simulador/visor/';           // datos ampliados, solo en esta computadora
let D = null, X = null, PDF = false;
let modo = 'explorar', ficha = 'resumen', capasOn = leer('capas', ['exterior', 'chasis', 'motor', 'interior', 'electrico']);
const nombre = (p) => E.info[p]?.nombre || p;
const color = (c) => D.conjuntos[c]?.color || '#888';

/* ================================================================ avisos y menús */
let tAviso;
function aviso(t) { $('aviso').textContent = t; $('aviso').hidden = false; clearTimeout(tAviso); tAviso = setTimeout(() => { $('aviso').hidden = true; }, 3800); }
function cargando(t, k, chica) { const c = $('carga'); c.hidden = t === null; if (t === null) return; c.classList.toggle('chica', !!chica); $('carga-t').textContent = t; $('carga-b').style.width = `${Math.round(k * 100)}%`; }

let flotaDe = null;
function flota(boton, html) {
  document.querySelectorAll('.grupo [aria-expanded]').forEach((b) => b.setAttribute('aria-expanded', 'false'));
  if (!boton || flotaDe === boton) { $('flota').hidden = true; flotaDe = null; return false; }
  flotaDe = boton; boton.setAttribute('aria-expanded', 'true'); $('flota').innerHTML = html; $('flota').hidden = false;
  $('flota').style.bottom = `${$('mandos').offsetHeight + 22}px`;
  return true;
}

/* ================================================================ capas */
async function pedirCapa(id, silencio) {
  if (E.capas.has(id)) { if (!E.capas.get(id).visible) V.capaVisible(id, true); return; }
  const c = E.manifiesto.find((x) => x.id === id); if (!c) return;
  try {
    await V.cargarCapa(id, (k) => { if (!silencio) cargando(`Cargando ${c.titulo.toLowerCase()}…`, k, E.capas.size > 0); });
    MEC.alCargar();
  } catch (e) { aviso(`No se pudo cargar ${c.titulo.toLowerCase()}. ¿Hay conexión?`); console.warn(e); }
  if (!silencio) cargando(null);
}
async function pedirPiezas(pids) {
  const caps = [...new Set(pids.map((p) => E.info[p]?.capa).filter(Boolean))].filter((c) => !E.capas.has(c) || !E.capas.get(c).visible);
  for (const c of caps) await pedirCapa(c);
  if (caps.length) { capasOn = [...new Set([...capasOn, ...caps])]; }
}

/* ================================================================ selección */
const interna = (pid) => {
  const p = E.piezas.get(pid); if (!p) return false;
  return E.info[pid].capa !== 'exterior' && !/^rueda/.test(pid);
};
async function elegir(pid, o = {}) {
  if (!pid || !E.info[pid]) return;
  if (DES.activo && !o.desdePasos) DES.salir(true);
  await pedirPiezas([pid]);
  E.elegida = pid;
  const p = E.piezas.get(pid);
  if (p?.oculta) p.oculta = false;
  if (o.rx !== false && interna(pid) && !E.aislada) { E.rayosX = true; E.foco = new Set([...(E.foco || []), pid]); E.foco = new Set([pid]); boton('b-rx', true); }
  else if (!E.aislada) E.foco = E.rayosX ? new Set([pid]) : null;
  V.refrescar(); todoVisible();
  if (!o.quieto) { if ($('b-anim').getAttribute('aria-pressed') === 'true') enfocar(pid); else V.encuadrar([pid], null, 2.1); }
  if (!o.sinPanel) { if (modo !== 'explorar') ponerModo('explorar', true); pintarFicha(); mostrarPanel(); }
  history.replaceState(null, '', '#' + pid);
}
function soltar() { E.elegida = null; if (!E.aislada) E.foco = null; V.refrescar(); if (modo === 'explorar') pintarArbol(); history.replaceState(null, '', location.pathname + location.search); }
function marcar(pids, encuadre = true) {
  E.elegida = null; E.marcadas = new Set(pids);
  return pedirPiezas(pids).then(() => {
    E.rayosX = true; boton('b-rx', true); E.foco = new Set(pids); V.refrescar(); todoVisible();
    if (encuadre) V.encuadrar(pids, null, 1.7);
  });
}
function limpiarMarcas() { if (!E.marcadas.size) return; E.marcadas = new Set(); E.foco = null; E.rayosX = false; boton('b-rx', false); V.refrescar(); }
const boton = (id, v) => $(id).setAttribute('aria-pressed', String(v));
function todoVisible() { $('b-todo').hidden = !(E.aislada || [...E.piezas.values()].some((p) => p.oculta) || E.marcadas.size || E.rayosX); }
function mostrarTodo() { salirFoco(); E.aislada = null; E.foco = null; E.marcadas = new Set(); E.rayosX = false; boton('b-rx', false); for (const p of E.piezas.values()) p.oculta = false; V.refrescar(); todoVisible(); }

/* ================================================================ modos */
const I = {
  explorar: '<path d="M3 14l2-6a2 2 0 0 1 2-1.4h9a2 2 0 0 1 1.6.8L21 12v5h-3M3 14v3h3m3 0h6"/><circle cx="7.5" cy="17" r="1.8"/><circle cx="16.5" cy="17" r="1.8"/>',
  desarmar: '<path d="M14.5 5.5a4 4 0 0 0-5.3 5.2L3.5 16.4a2 2 0 0 0 0 2.8l1.3 1.3a2 2 0 0 0 2.8 0l5.7-5.7a4 4 0 0 0 5.2-5.3l-2.7 2.7-3-1-1-3Z"/>',
  mecanismos: '<circle cx="9" cy="9" r="4"/><path d="M9 2.5V5M9 13v2.5M2.5 9H5M13 9h2.5M4.4 4.4l1.8 1.8M11.8 11.8l1.8 1.8M4.4 13.6l1.8-1.8M11.8 6.2l1.8-1.8"/><circle cx="17.5" cy="17.5" r="2.6"/><path d="M17.5 13v1.8M17.5 20.2V22M13 17.5h1.8M20.2 17.5H22"/>',
  mantenimiento: '<path d="M4 5h16v15H4zM4 9.5h16M8 3v4M16 3v4M8 14.5l2.5 2.5 5-5"/>',
  diagnostico: '<circle cx="6" cy="5" r="2.3"/><circle cx="6" cy="19" r="2.3"/><circle cx="18" cy="12" r="2.3"/><path d="M6 7.3v9.4M6 12h9.7"/>',
  sintomas: '<path d="M12 3 2.5 20h19L12 3ZM12 10v4.5M12 17.4v.1"/>',
  circuitos: '<path d="M3 7h6l2 5h10M3 17h5l3-5"/><circle cx="3" cy="7" r="1"/><circle cx="3" cy="17" r="1"/><circle cx="21" cy="12" r="1"/>',
  versiones: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.6v.1"/>',
};
const MODOS = { explorar: 'Explorar', desarmar: 'Desarmar y armar', mecanismos: 'Mecanismos', mantenimiento: 'Mantenimiento', diagnostico: 'Diagnóstico', sintomas: 'Síntomas', circuitos: 'Circuitos', versiones: 'El auto' };
function ponerModo(m, callado) {
  if (m !== modo) { if (DES.activo) DES.salir(true); if (modo === 'mecanismos') MEC.parar(); limpiarMarcas(); }
  modo = m;
  document.querySelectorAll('#modos button').forEach((b) => b.setAttribute('aria-current', String(b.dataset.m === m)));
  if (!callado) { ({ explorar: () => (E.elegida ? pintarFicha() : pintarArbol()), desarmar: pintarDesarmar, mecanismos: pintarMec, mantenimiento: pintarMant, diagnostico: pintarDiag, sintomas: pintarSint, circuitos: pintarCirc, versiones: pintarVers })[m](); mostrarPanel(); panel.scrollTop = 0; }
}
function mostrarPanel(v = true) { $('app').classList.toggle('sinpanel', !v); }

/* ================================================================ explorar */
const totalCapa = () => Object.keys(E.info).length;
let filtro = '';
function pintarArbol() {
  const grupos = {};
  for (const [k, p] of Object.entries(E.info)) (grupos[p.conjunto] ||= []).push(k);
  const f = norm(filtro);
  panel.innerHTML = `<h2>Suzuki Swift 1.5</h2><p class="sub">Año 2008, adaptado a Argentina: volante a la izquierda y caja manual de 5 marchas.</p>
    <p>Tocá una pieza del auto o elegila acá abajo.</p>
    <input class="campo" id="fil" type="search" placeholder="Filtrar ${totalCapa()} piezas" aria-label="Filtrar piezas" value="${esc(filtro)}"><div id="arb"></div>`;
  const dib = () => {
    const f2 = norm(filtro);
    $('arb').innerHTML = Object.entries(D.conjuntos).map(([c, dc]) => {
      const ls = (grupos[c] || []).filter((p) => !f2 || norm(nombre(p) + ' ' + c).includes(f2)); if (!ls.length) return '';
      return `<details class="cjt" ${f2 ? 'open' : ''}><summary><i class="pt" style="background:${dc.color}"></i>${esc(c)}<small>${ls.length}</small></summary>
        <p class="sub">${esc(dc.resumen)}</p>${ls.map((p) => `<button class="fila" data-pid="${p}">${esc(nombre(p))}</button>`).join('')}
        <div class="acc"><button class="b" data-ais="${esc(c)}">Aislar conjunto</button></div></details>`;
    }).join('') || '<p class="sub">No hay piezas con ese nombre. Probá en el buscador de arriba.</p>';
  };
  dib(); void f;
  $('fil').oninput = (e) => { filtro = e.target.value; dib(); };
}

const T = (pid) => D.piezas[pid] || {};
const compsDe = (pid) => (X ? (X.piezas[pid] || []).map((c) => [c, X.comps[c]]).filter((c) => c[1]) : []);
function pestanas(pid) {
  const t = T(pid);
  const ls = [['resumen', 'Resumen'], ['mant', 'Mantenimiento'], ['sint', 'Síntomas'], ['desm', 'Desmontaje'], ['pares', 'Pares y códigos'], ['circ', 'Circuitos']];
  if (compsDe(pid).length) ls.push(['manual', 'Manual']);
  void t; return ls;
}
const pdf = (n) => (PDF ? ` <a href="../../Manual de taller/PDF/Manual de taller Swift 2005-2010.pdf#page=${n}" target="_blank" rel="noopener">p. ${n}</a>` : ` <span class="sub">p. ${n}</span>`);
const nada = (t) => `<p class="sub">${t}</p>`;
const piezasDe = (ls) => ls.map((p) => `<button class="fila" data-pid="${p}"><i class="pt" style="background:${color(E.info[p]?.conjunto)}"></i>${esc(nombre(p))}</button>`).join('');
function nota(ver) {
  if (!ver) return '';
  const una = ver.split(' · ')[0].replace(/^Manual de taller › /, '');
  return `<p class="sub">Más en la nota ${LOCAL ? `<a href="obsidian://open?vault=vaultSuzuki&file=${encodeURIComponent(una)}">${esc(ver)}</a>` : `“${esc(ver)}”`}.</p>`;
}
function pintarFicha() {
  const pid = E.elegida; if (!pid) return pintarArbol();
  const t = T(pid), inf = E.info[pid], c = D.conjuntos[inf.conjunto] || {};
  if (!pestanas(pid).some((x) => x[0] === ficha)) ficha = 'resumen';
  const plan = D.mantenimiento.plan.filter((x) => x.pz.includes(pid));
  const cs = Object.entries(D.circuitos).filter(([, k]) => k.piezas.includes(pid));
  const cod = Object.entries(D.dtc).filter(([, v]) => v[1].includes(pid));
  const p = E.piezas.get(pid);
  const cuerpo = {
    resumen: () => `<p>${esc(t.que) || 'Pieza del modelo, sin descripción propia todavía.'}</p>
      ${t.datos?.length ? `<table class="dat">${t.datos.map(([a, b]) => `<tr><th>${esc(a)}</th><td>${esc(b)}</td></tr>`).join('')}</table>` : ''}
      ${MEC.de(pid).length ? `<h3>Cómo se mueve</h3><div class="acc">${MEC.de(pid).map((m) => `<button class="b" data-mec="${m.id}">${esc(m.nombre)}</button>`).join('')}</div>` : ''}
      ${c.laminas?.length ? `<h3>Láminas de ${esc(inf.conjunto.toLowerCase())}</h3><div class="lam">${c.laminas.map(([f, cap]) => `<button data-img="laminas/${esc(f)}" data-cap="${esc(cap)}" title="${esc(cap)}"><img loading="lazy" alt="${esc(cap)}" src="laminas/${esc(f)}"></button>`).join('')}</div>` : ''}${nota(t.ver)}`,
    mant: () => `${t.mant?.length ? `<ul>${t.mant.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}${plan.length ? `<h3>En el plan de mantenimiento</h3>${plan.map(filaPlan).join('')}` : ''}${!plan.length && !t.mant?.length ? nada('No tiene controles periódicos en el plan. Se revisa cuando aparece una falla.') : ''}`,
    sint: () => (t.fallas?.length ? `<table class="dat"><tr><th>Qué pasa</th><th>Causa y control</th></tr>${t.fallas.map(([a, b, d]) => `<tr><td>${esc(a)}</td><td><b>${esc(b)}</b><br>${esc(d)}</td></tr>`).join('')}</table>` : nada('No hay fallas típicas cargadas para esta pieza.')) +
      (D.flujos.filter((f) => f.piezas.includes(pid)).length ? `<h3>Diagnóstico guiado</h3>${D.flujos.map((f, i) => (f.piezas.includes(pid) ? `<button class="fila" data-flujo="${i}">${esc(f.t)}</button>` : '')).join('')}` : ''),
    desm: () => fichaDesm(pid),
    pares: () => `${t.pares?.length ? `<h3>Pares de apriete</h3><table class="dat">${t.pares.map(([a, b]) => `<tr><td>${esc(a)}</td><td class="n">${esc(b)} N·m</td></tr>`).join('')}</table>` : nada('No hay un par de apriete cargado para esta pieza.')}
      ${cod.length ? `<h3>Códigos de avería</h3><table class="dat">${cod.map(([k, v]) => `<tr><td class="n">${k}</td><td>${esc(v[0])}</td></tr>`).join('')}</table>` : ''}
      ${t.herramientas?.length ? `<h3>Herramientas especiales Suzuki</h3><p>${t.herramientas.map((h) => `<span class="fichita">${esc(h)}</span>`).join('')}</p>` : ''}
      ${t.procedimientos?.length ? `<h3>En el manual de taller</h3><ul>${t.procedimientos.map(([a, n]) => `<li>${esc(a)}${pdf(n)}</li>`).join('')}</ul>` : ''}`,
    circ: () => (cs.length ? cs.map(([k, v]) => `<button class="fila" data-circ="${k}">${esc(nomCirc(v))}<small>${k}</small></button>`).join('') : nada('No participa de ningún circuito eléctrico.')),
    manual: () => compsDe(pid).map(([, q]) => `<details class="cjt"><summary>${esc(q.nombre)}<small>${esc(q.sisn)}</small></summary>${q.desc_manual ? `<p>${esc(q.desc_manual)}</p>` : ''}
      ${q.fig ? `<div class="lam"><button data-img="${B}${esc(q.fig.file)}" data-cap="${esc(q.fig.de)}"><img loading="lazy" alt="" src="${B}${esc(q.fig.file)}"></button></div>` : ''}
      ${[...(q.desm || []), ...(q.mant || []), ...(q.diag || [])].map((m) => `<p>${esc(m.t)}${m.pdf ? pdf(m.pdf) : ''}</p>${(m.f || []).slice(0, 6).length ? `<div class="lam">${m.f.slice(0, 6).map((f) => `<button data-img="${B}${esc(f)}" data-cap="${esc(m.t)}"><img loading="lazy" alt="" src="${B}${esc(f)}"></button>`).join('')}</div>` : ''}`).join('')}</details>`).join('') + '<p class="sub">Estos datos salen de tu copia local del manual. No están en la versión pública.</p>',
  }[ficha];
  panel.innerHTML = `<button class="cj" data-conj><i class="pt" style="background:${c.color}"></i>${esc(inf.conjunto)}</button><h2>${esc(nombre(pid))}</h2>
    <div class="acc"><button class="b pri" data-des="${pid}" ${t.desmontaje ? '' : 'hidden'}>Desarmar paso a paso</button><button class="b" data-a="aislar">${E.aislada?.has(pid) && E.aislada.size === 1 ? 'Volver al auto' : 'Aislar'}</button><button class="b" data-a="ocultar">Ocultar</button><button class="b" data-a="ver">Ver en grande</button><button class="b" data-a="soltar">Lista de piezas</button></div>
    <div class="fichas" role="tablist">${pestanas(pid).map(([k, n]) => `<button role="tab" data-f="${k}" aria-selected="${k === ficha}">${n}</button>`).join('')}</div><div>${cuerpo()}</div>`;
  void p;
}

/* ================================================================ desarmar y armar */
const LLAVE = (m) => ({ 4: 7, 5: 8, 6: 10, 7: 10, 8: 12, 10: 14, 12: 17, 14: 19, 16: 22, 18: 24, 20: 27, 22: 30 }[Math.round(m)] || Math.round(m * 1.5));
function bulones(pid) {
  const g = {};
  for (const t of E.tornillos[pid] || []) { const k = `${t.n || (t.t.startsWith('tuerca') ? 'Tuerca' : 'Bulón')} M${t.M}|${t.llave || (t.t.includes('phillips') ? 'Phillips' : LLAVE(t.M))}|${t.par ?? ''}`; g[k] = (g[k] || 0) + 1; }
  return Object.entries(g).map(([k, n]) => { const [a, b, c] = k.split('|'); return { n, que: a, llave: b, par: c }; });
}
function orden(pid) {
  const ya = new Set(), ls = [];
  const v = (p) => { if (ya.has(p)) return; ya.add(p); for (const q of T(p).desmontaje?.antes || []) v(q); ls.push(p); };
  v(pid); return ls;
}
function fichaDesm(pid) {
  const d = T(pid).desmontaje; if (!d) return nada('Esta pieza no se desmonta como tarea normal de taller, así que no tiene pasos.');
  const ls = orden(pid), bl = bulones(pid);
  return `<div class="acc"><button class="b pri" data-des="${pid}">Desarmar en 3D</button><button class="b" data-arm="${pid}">Armar en 3D</button></div>
    ${ls.length > 1 ? `<h3>Antes hay que sacar</h3>${piezasDe(ls.slice(0, -1))}` : ''}<h3>Pasos</h3><ol>${d.pasos.map((x) => `<li>${esc(x)}</li>`).join('')}</ol>
    ${d.herr?.length ? `<h3>Herramientas</h3><p>${d.herr.map((h) => `<span class="fichita">${esc(h)}</span>`).join('')}</p>` : ''}
    ${bl.length ? `<h3>Fijaciones del modelo</h3><table class="dat">${bl.map((b) => `<tr><td>${b.n} × ${esc(b.que)}</td><td class="n">${/^\d/.test(b.llave) ? 'llave ' + b.llave : esc(b.llave)}</td><td class="n">${b.par ? esc(b.par) + ' N·m' : ''}</td></tr>`).join('')}</table><p class="sub">La cantidad y la medida de los bulones son aproximadas cuando el manual no las dice.</p>` : ''}`;
}
function pintarDesarmar() {
  const ls = Object.entries(D.piezas).filter(([, d]) => d.desmontaje);
  const g = {}; for (const [p] of ls) (g[E.info[p].conjunto] ||= []).push(p);
  panel.innerHTML = `<h2>Desarmar y armar</h2><p>Elegí qué querés sacar. El simulador te muestra primero lo que estorba, afloja los bulones y retira la pieza; después podés armar todo al revés.</p>
    <h3>Trabajos comunes</h3>${[['mordaza_izq', 'Pastillas de freno'], ['bujias', 'Bujías'], ['alternador', 'Alternador'], ['embrague', 'Embrague'], ['culata', 'Tapa de cilindros'], ['amortiguador_del_izq', 'Amortiguador delantero'], ['radiador', 'Radiador'], ['bloque', 'Sacar el motor']].map(([p, n]) => `<button class="fila" data-des="${p}">${n}<small>${orden(p).length > 1 ? `${orden(p).length} piezas` : '1 pieza'}</small></button>`).join('')}
    <h3>Todas las piezas</h3>${Object.entries(g).map(([c, ps]) => `<details class="cjt"><summary><i class="pt" style="background:${color(c)}"></i>${esc(c)}<small>${ps.length}</small></summary>${ps.map((p) => `<button class="fila" data-des="${p}">${esc(nombre(p))}<small>${orden(p).length}</small></button>`).join('')}</details>`).join('')}`;
}

const DES = {
  activo: false, pasos: [], i: 0, pid: null, auto: false, turno: 0, ocupado: false,
  async abrir(pid, armando) {
    if (this.activo) this.salir(true);
    salirFoco(); MEC.parar();
    const ls = orden(pid); await pedirPiezas(ls);
    if (E.explosion) { V.explotar(0); $('desp').value = 0; $('desp-o').value = '0 %'; }
    E.aislada = null; E.marcadas = new Set(); E.elegida = null;
    this.pid = pid; this.ls = ls; this.activo = true; this.pasos = [];
    for (const p of ls) {
      const d = T(p).desmontaje || { pasos: [] }, bl = bulones(p), ult = p === pid;
      const pas = d.pasos.filter((x) => !/^al armar|^al terminar/i.test(x)), arm = d.pasos.filter((x) => /^al armar|^al terminar|al armar/i.test(x));
      if (ult && pas.length > 1) pas.slice(0, -1).forEach((x, i) => this.pasos.push({ p, t: x, tipo: i === 0 ? 'mirar' : 'aflojar', de: (i) / Math.max(1, pas.length - 2), bl: i === 1 ? bl : [], herr: i === 0 ? d.herr : [] }));
      this.pasos.push({ p, tipo: 'sacar', t: ult ? pas.at(-1) || `Sacar ${nombre(p).toLowerCase()}.` : `Sacar: ${nombre(p)}.`, sub: ult ? [] : pas, bl: ult && pas.length > 2 ? [] : bl, herr: ult && pas.length > 1 ? [] : d.herr, arm });
    }
    E.elegida = null; E.foco = new Set(ls); E.rayosX = ls.some(interna); boton('b-rx', E.rayosX);
    if (!E.rayosX) E.foco = null;
    this.i = armando ? this.pasos.length : 0; this.armar = armando;
    for (const p of ls) this.pose(p, armando ? 1 : 0, armando ? 1 : 0);
    V.refrescar(); this.pintar(); this.mirar();
    $('mandos').hidden = false; todoVisible();
  },
  pose(p, flojo, fuera) {
    const o = E.piezas.get(p); if (!o) return;
    o.flojo = flojo; o.quitada = 0;
    V.mover(o, ...this.lejos(o).map((x) => x * fuera));
    o.nodo.visible = fuera < 0.999 || p === this.pid;
    V.ubicarTornillos(p);
  },
  lejos(o) { const e = o.info.explode, l = Math.hypot(...e) || 1, d = Math.min(l, 0.45 + o.radio * 1.3) / l; return e.map((x) => x * d); },
  estado() { return this.armar ? this.pasos.length - this.i : this.i; },
  mirar(seg = 0.8) {                                          // se mira desde el lado por el que sale la pieza
    const s = this.pasos[Math.max(0, Math.min(this.armar ? this.i - 1 : this.i, this.pasos.length - 1))], o = E.piezas.get(s.p); if (!o) return;
    const [x, y, z] = o.info.explode, l = Math.hypot(x, y, z) || 1, h = Math.hypot(x, z) / l < 0.35;
    const d = h ? [0.75, y < 0 ? -0.45 : 0.75, z / l < -0.05 || o.centro.z < 0 ? -0.75 : 0.75] : [x / l + (Math.abs(x) < Math.abs(z) ? 0.5 : 0), Math.max(0.28, Math.min(0.8, y / l + 0.3)), z / l + (Math.abs(x) >= Math.abs(z) ? (o.centro.z < 0 ? -0.6 : 0.6) : 0)];
    const sale = s.tipo === 'sacar' ? [o.caja.clone().translate(new V.THREE.Vector3(...this.lejos(o)))] : [];   // que entre también el lugar adonde va
    return V.encuadrar([s.p, o.caja, ...sale], d, sale.length ? 1.35 : 1.75, seg, 0.17);
  },
  async ir(d) {
    if (this.ocupado) return;
    const s = d > 0 ? this.pasos[this.i] : this.pasos[this.i - 1]; if (!s) return;
    const turno = ++this.turno, o = E.piezas.get(s.p); if (!o) { this.i += d; this.pintar(); return this.ir(d); }
    this.ocupado = true;
    E.elegida = s.p; V.refrescar(); this.ls.forEach((p) => { const q = E.piezas.get(p); if (q && this.fuera(p, this.i)) q.nodo.visible = p === this.pid; });
    this.mirar(0.7);
    const a = o.flojo || 0, hasta = s.tipo === 'mirar' ? 0 : s.tipo === 'aflojar' ? Math.max(0, s.de) : 1;
    const antes = s.tipo === 'sacar' ? (this.pasos.filter((x) => x.p === s.p && x.tipo === 'aflojar').length ? 1 : 0) : 0;
    if (d > 0) {
      if (s.tipo !== 'mirar') await V.transicion(a < 1 ? 1.1 : 0.05, (k) => { if (turno === this.turno) this.pose(s.p, a + (hasta - a) * k, 0); });
      if (s.tipo === 'sacar') await V.transicion(1.1, (k) => { if (turno === this.turno) this.pose(s.p, 1, k); });
    } else {
      if (s.tipo === 'sacar') { o.nodo.visible = true; await V.transicion(1.1, (k) => { if (turno === this.turno) this.pose(s.p, 1, 1 - k); }); }
      const b = o.flojo || 0; if (s.tipo !== 'mirar') await V.transicion(0.9, (k) => { if (turno === this.turno) this.pose(s.p, b + (antes - b) * k, 0); });
    }
    if (turno !== this.turno || !this.activo) return;
    this.i += d; this.ocupado = false; V.sombrear(); this.pintar();
    if (this.auto) { const fin = this.armar ? this.i === 0 : this.i === this.pasos.length; if (fin) { this.auto = false; this.pintar(); } else setTimeout(() => this.auto && this.activo && this.ir(this.armar ? -1 : 1), 1300); }
  },
  fuera(p, i) { const k = this.pasos.findIndex((s) => s.p === p && s.tipo === 'sacar'); return k >= 0 && k < i; },
  pintar() {
    const n = this.pasos.length, A = this.armar, hecho = this.estado(), s = A ? this.pasos[this.i - 1] : this.pasos[this.i];
    const caja = $('pasos'); caja.hidden = false; caja.style.bottom = `${innerWidth > 820 ? $('mandos').offsetHeight + 24 : 6}px`;
    let txt = 'Listo.', sub = [], bl = [], herr = [];
    if (s) {
      bl = s.bl; herr = s.herr || [];
      if (!A) { txt = s.t; sub = s.sub || []; }
      else if (s.tipo === 'sacar') { txt = `Poner en su lugar: ${nombre(s.p)}.`; sub = s.arm || []; }
      else { txt = `Rehacer: ${s.t}`; }
    } else txt = A ? 'Quedó armado. Revisá que no sobren piezas y probá antes de salir.' : `${nombre(this.pid)} afuera. Ahora podés armar todo al revés.`;
    caja.innerHTML = `<div class="cab"><b>${A ? 'Armar' : 'Desarmar'}: ${esc(nombre(this.pid))}</b><span>${s ? `Paso ${hecho + 1} de ${n}` : `${n} de ${n}`}</span></div><div class="txt">${esc(txt)}</div>
      ${sub.length ? `<ul>${sub.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
      ${bl.length || herr.length ? `<div>${herr.map((h) => `<span class="fichita">${esc(h)}</span>`).join('')}${bl.map((b) => `<span class="fichita par">${b.n} × ${esc(b.que)} · ${/^\d/.test(b.llave) ? 'llave ' + b.llave : esc(b.llave)}${b.par ? ` · ${esc(b.par)} N·m` : ''}</span>`).join('')}</div>` : ''}
      <div class="av"><i style="width:${(hecho / n) * 100}%"></i></div>
      <div class="bt"><button class="b" data-d="atras" ${hecho ? '' : 'disabled'}>Atrás</button><button class="b pri" data-d="sig" ${s ? '' : 'hidden'}>Siguiente</button><button class="b" data-d="auto" ${s ? '' : 'hidden'} aria-pressed="${this.auto}">${this.auto ? 'Pausar' : 'Ver todo seguido'}</button>
      ${s ? '' : `<button class="b pri" data-d="vuelta">${A ? 'Desarmar otra vez' : 'Armar'}</button>`}<button class="b" data-d="rep">Repetir</button><button class="b fin" data-d="salir">Salir</button></div>`;
  },
  salir(callado) {
    this.turno++; this.activo = false; this.auto = false; this.ocupado = false; $('pasos').hidden = true;
    for (const p of this.ls || []) { const o = E.piezas.get(p); if (o) { o.flojo = 0; V.mover(o, 0, 0, 0); } }
    E.elegida = callado ? E.elegida : null; E.foco = null; E.rayosX = false; boton('b-rx', false); V.refrescar(); todoVisible();
    if (!callado && modo === 'explorar') { E.elegida = this.pid; V.refrescar(); pintarFicha(); }
  },
};
$('pasos').addEventListener('click', (e) => {
  const d = e.target.closest('[data-d]')?.dataset.d; if (!d) return;
  const s = DES.armar ? -1 : 1;
  if (d === 'sig') DES.ir(s); if (d === 'atras') { DES.auto = false; DES.ir(-s); }
  if (d === 'auto') { DES.auto = !DES.auto; DES.pintar(); if (DES.auto) DES.ir(s); }
  if (d === 'rep') DES.abrir(DES.pid, DES.armar); if (d === 'salir') DES.salir();
  if (d === 'vuelta') { DES.armar = !DES.armar; DES.pintar(); }
});

/* ================================================================ mecanismos */
function pintarMec() {
  const act = MEC.activo();
  panel.innerHTML = `<h2>Mecanismos</h2><p>Poné en marcha una parte del auto y mirá cómo se mueve por dentro.</p>${MEC.lista().map((m) => `<button class="fila" data-mec="${m.id}" aria-current="${act?.id === m.id}">${esc(m.nombre)}</button>${act?.id === m.id ? `<div class="caja" id="mec-c">${MEC.controles()}</div>` : ''}`).join('')}`;
  MEC.enlazar($('mec-c'));
}
async function abrirMec(id) {
  if (MEC.activo()?.id === id) { MEC.parar(); mostrarTodo(); pintarMec(); return; }
  if (modo !== 'mecanismos') ponerModo('mecanismos', true);
  if (DES.activo) DES.salir(true); salirFoco();
  const m = MEC.lista().find((x) => x.id === id); if (!m) return;
  await pedirPiezas(m.piezas); if (E.explosion) { V.explotar(0); $('desp').value = 0; $('desp-o').value = '0 %'; }
  E.elegida = null; E.marcadas = new Set(); E.aislada = m.aislar ? new Set(m.piezas) : null;
  E.rayosX = !!m.rx; E.foco = m.rx ? new Set(m.piezas) : null; boton('b-rx', E.rayosX); V.refrescar(); todoVisible();
  MEC.iniciar(id); pintarMec(); mostrarPanel();
  V.encuadrar(m.mira || m.piezas, m.dir, m.aire || 1.15);
}

/* ================================================================ mantenimiento */
let km = 30, tarea = null;
const filaPlan = (x) => {
  const i = D.mantenimiento.plan.indexOf(x), v = D.mantenimiento.km.map((k, j) => (x.v[j] !== '-' ? `${k}` : '')).filter(Boolean);
  return `<button class="fila" data-tarea="${i}">${esc(x.t)}<small>${v.length ? v.join(' · ') + ' mil' : ''}</small></button>`;
};
function pintarMant() {
  const M = D.mantenimiento;
  if (tarea !== null) return pintarTarea();
  const i = M.km.indexOf(km), g = {}; M.plan.forEach((x, n) => { if (x.v[i] !== '-') (g[x.g] ||= []).push([n, x]); });
  const esp = M.plan.map((x, n) => [n, x]).filter(([, x]) => x.v.every((y) => y === '-'));
  panel.innerHTML = `<h2>Mantenimiento</h2><p>Elegí el service que toca. El auto ilumina lo que hay que tocar.</p>
    <div class="kms" role="group" aria-label="Kilómetros">${M.km.map((k, j) => `<button data-km="${k}" aria-pressed="${k === km}">${k}.000<small>${M.meses[j]} meses</small></button>`).join('')}</div>
    ${Object.entries(g).map(([n, ls]) => `<h3>${n}</h3>${ls.map(([j, x]) => `<button class="fila" data-tarea="${j}">${esc(x.t)}<span class="mk ${x.v[i]}">${x.v[i] === 'R' ? 'Cambiar' : 'Controlar'}</span></button>`).join('')}`).join('')}
    <h3>Con su propio intervalo</h3>${esp.map(([j, x]) => `<button class="fila" data-tarea="${j}">${esc(x.t)}</button>`).join('')}
    <div class="caja"><p>${esc(M.nota)}</p></div><h3>Datos a mano</h3><table class="dat"><tr><th>Aceite de motor</th><td>unos 4,2 L con filtro</td></tr><tr><th>Caja manual</th><td>API GL-4 75W-90</td></tr><tr><th>Frenos y embrague</th><td>DOT 3</td></tr><tr><th>Cubiertas</th><td>185/60R15</td></tr><tr><th>Tuercas de rueda</th><td>85 N·m</td></tr></table>`;
  marcar([...new Set(Object.values(g).flat().filter(([, x]) => x.v[i] === 'R').flatMap(([, x]) => x.pz))], false).then(() => V.vista('34d'));
}
function pintarTarea() {
  const x = D.mantenimiento.plan[tarea], gu = D.mantenimiento.guias[x.guia];
  panel.innerHTML = `<div class="acc"><button class="b" data-tarea="x">Volver al plan</button></div><h2>${esc(gu.t)}</h2><p class="sub">${esc(gu.dif)} · unos ${gu.min} minutos (estimado)</p>
    ${gu.saca.length ? `<div class="acc"><button class="b pri" data-des="${gu.saca.at(-1)}">Ver el desmontaje en 3D</button></div>` : ''}
    ${gu.ojo.length ? `<div class="caja ojo"><b>Cuidado</b><ul>${gu.ojo.map((o) => `<li>${esc(o)}</li>`).join('')}</ul></div>` : ''}
    <h3>Pasos</h3><ol>${gu.pasos.map((p) => `<li>${esc(p)}</li>`).join('')}</ol>
    <h3>Herramientas y materiales</h3><p>${[...gu.herr, ...gu.mat].map((h) => `<span class="fichita">${esc(h)}</span>`).join('')}</p>
    <h3>Cuándo</h3><table class="dat">${D.mantenimiento.km.map((k, j) => (x.v[j] !== '-' ? `<tr><td class="n">${k}.000 km</td><td>${D.mantenimiento.meses[j]} meses</td><td>${x.v[j] === 'R' ? 'Cambiar' : 'Controlar'}</td></tr>` : '')).join('') || `<tr><td>${esc(x.t)}</td></tr>`}</table><h3>Piezas</h3>${piezasDe(x.pz)}`;
  panel.scrollTop = 0; marcar(x.pz);
}

/* ================================================================ diagnóstico */
let flujo = null, fpaso = 0, camino = [], fin = null;
let filtroD = '';
function pintarDiag() {
  if (flujo) return pintarPaso();
  const sis = {}; D.flujos.forEach((f, i) => (sis[f.sis] ||= []).push([i, f]));
  panel.innerHTML = `<h2>Diagnóstico guiado</h2><p>Contestá sí o no y el simulador te lleva a la causa más probable, iluminando dónde mirar.</p>
    ${Object.entries(sis).map(([s, ls]) => `<h3>${esc(s)}</h3>${ls.map(([i, f]) => `<button class="fila" data-flujo="${i}">${esc(f.t)}<small>${f.pasos.length} preguntas</small></button>`).join('')}`).join('')}
    ${X ? `<h3>Flujos del manual, solo en esta compu</h3><input class="campo" id="fd" type="search" placeholder="Filtrar ${X.flujos.length} flujos o códigos" aria-label="Filtrar flujos" value="${esc(filtroD)}"><div id="fl"></div>` : ''}`;
  if (X) { const dib = () => { const f = norm(filtroD); $('fl').innerHTML = X.flujos.map((x, i) => [i, x]).filter(([, x]) => !f || norm(x.titulo).includes(f)).slice(0, 60).map(([i, x]) => `<button class="fila" data-fx="${i}">${esc(x.titulo)}<small>${esc(x.cap)}</small></button>`).join('') || nada('Ningún flujo coincide.'); }; dib(); $('fd').oninput = (e) => { filtroD = e.target.value; dib(); }; }
}
function abrirFlujo(f) { if (modo !== 'diagnostico') ponerModo('diagnostico', true); flujo = f; fpaso = 0; camino = []; fin = null; pintarPaso(); mostrarPanel(); }
const convertir = (f) => {                                        // flujo del manual (local) al mismo formato
  const pz = [...new Set(f.comps.flatMap((c) => X.comps[c]?.piezas || []))].filter((p) => E.info[p]);
  const idx = Object.fromEntries(f.pasos.map((p, i) => [p.n, i])), limpio = (s) => String(s || '').replace(/<br>/g, ' ');
  const dest = (o) => (o ? (o.go != null && idx[o.go] !== undefined ? idx[o.go] : limpio(o.t)) : 'Sin más datos en el manual.');
  return { t: f.titulo, piezas: pz, pdf: f.pdf, pasos: f.pasos.map((p) => ({ q: limpio(p.q || p.t), tit: limpio(p.t), ops: (p.ops || []).map(limpio), si: dest(p.si), no: dest(p.no), pz })) };
};
function pintarPaso() {
  const s = flujo.pasos[fpaso];
  panel.innerHTML = `<div class="acc"><button class="b" data-dg="lista">Todos los problemas</button><button class="b" data-dg="atras" ${camino.length ? '' : 'disabled'}>Atrás</button><button class="b" data-dg="cero" ${camino.length ? '' : 'disabled'}>Empezar de nuevo</button></div>
    <h2>${esc(flujo.t)}</h2>${flujo.pdf ? `<p class="sub">Manual de taller${pdf(flujo.pdf)}</p>` : ''}
    ${camino.map((c) => `<p class="miga">${esc(flujo.pasos[c[0]].q)} <b>${c[1] ? 'Sí' : 'No'}</b></p>`).join('')}
    ${fin !== null ? `<div class="caja ojo"><b>Qué hacer</b><p>${esc(fin)}</p></div>` : `${s.ops?.length ? `<p><b>${esc(s.tit)}</b></p><ul>${s.ops.map((o) => `<li>${esc(o)}</li>`).join('')}</ul>` : ''}<p class="preg">${esc(s.q)}</p><div class="sino"><button class="b" data-dg="si">Sí</button><button class="b" data-dg="no">No</button></div>`}
    ${s.pz.length ? `<h3>Dónde mirar</h3>${piezasDe(s.pz)}` : ''}`;
  if (s.pz.length) marcar(s.pz);
}

/* ================================================================ síntomas */
let sint = [], filtroS = '';
function armarSintomas() {
  const m = new Map();
  for (const [p, d] of Object.entries(D.piezas)) for (const [a, b, c] of d.fallas || []) { if (!m.has(norm(a))) m.set(norm(a), { t: a, causas: [] }); const s = m.get(norm(a)); const y = s.causas.find((x) => x.b === b); if (y) y.pz.push(p); else s.causas.push({ b, c, pz: [p] }); }
  if (X) for (const s of X.sintomas) { const k = norm(s.c); if (!m.has(k)) m.set(k, { t: s.c, causas: [], man: true }); m.get(k).causas.push({ b: s.k, c: s.r, pz: [...new Set(s.comps.flatMap((c) => X.comps[c]?.piezas || []))].filter((p) => E.info[p]) }); }
  sint = [...m.values()].sort((a, b) => !!a.man - !!b.man || a.t.localeCompare(b.t, 'es'));
}
function pintarSint(abierto) {
  panel.innerHTML = `<h2>Síntomas</h2><p>Buscá lo que notás en el auto. Al abrirlo se iluminan las piezas sospechosas.</p><input class="campo" id="fs" type="search" placeholder="Filtrar ${sint.length} síntomas" aria-label="Filtrar síntomas" value="${esc(filtroS)}"><div id="ls"></div>`;
  const dib = () => { const f = norm(filtroS).split(/\s+/).filter(Boolean); $('ls').innerHTML = sint.map((s, i) => [i, s]).filter(([, s]) => f.every((w) => norm(s.t + ' ' + s.causas.map((c) => c.b).join(' ')).includes(w))).slice(0, 120).map(([i, s]) => `<details class="cjt" data-si="${i}" ${abierto === i ? 'open' : ''}><summary>${esc(s.t)}<small>${s.causas.length}</small></summary>${s.causas.map((c) => `<p><b>${esc(c.b)}</b><br>${esc(c.c)}</p>${piezasDe(c.pz)}`).join('')}</details>`).join('') || nada('Ningún síntoma coincide. Probá con otra palabra o usá el diagnóstico guiado.'); };
  dib(); $('fs').oninput = (e) => { filtroS = e.target.value; dib(); };
  $('ls').addEventListener('toggle', (e) => { const i = e.target.dataset?.si; if (i !== undefined && e.target.open) { $('ls').querySelectorAll('details[open]').forEach((d) => d !== e.target && (d.open = false)); marcar([...new Set(sint[i].causas.flatMap((c) => c.pz))]); } }, true);
  if (abierto !== undefined) { $('ls').querySelector(`[data-si="${abierto}"]`)?.scrollIntoView({ block: 'center' }); marcar([...new Set(sint[abierto].causas.flatMap((c) => c.pz))]); }
}

/* ================================================================ circuitos */
const FAM = { A: 'Motor, carga y arranque', B: 'Comodidad y accesorios', C: 'Tablero', D: 'Luces', E: 'Clima', F: 'Seguridad, ABS y dirección', G: 'Sonido y tomas' };
const nomCirc = (c) => { const s = c.nombre.replace(/^Diagrama del? circuito (del? |de los |de las )?(la |las |los |el )?(sistema (de los |de las |del |de la |de )?)?/i, ''); return s[0].toUpperCase() + s.slice(1); };
const CABLES = [['B', 'Negro', '#1c1c1c'], ['W', 'Blanco', '#f5f5f5'], ['R', 'Rojo', '#d32222'], ['G', 'Verde', '#1f8a3f'], ['Y', 'Amarillo', '#f0c800'], ['BL', 'Azul', '#1d55c4'], ['BR', 'Marrón', '#7a4a24'], ['O', 'Naranja', '#ee7a12'], ['P', 'Rosa', '#ef8fb0'], ['V', 'Violeta', '#7a3fb0'], ['GR', 'Gris', '#8b9197'], ['LG', 'Verde claro', '#8ed04b'], ['LBL', 'Celeste', '#6cbdec']];
let circ = null;
function esquema(k) {
  const cols = [['Alimentación', []], ['Control', []], ['Sensores y mandos', []], ['Consumos', []]];
  for (const p of D.circuitos[k].piezas) {
    if (/^mazo_|^cable_eps/.test(p)) continue;
    const c = /^(bateria|fusibles|cable_bateria|bloque_empalmes|alternador|correas)$/.test(p) ? 0 : /^(ecu|modulo_|sdm|abs$|antena_|cuadro_)/.test(p) ? 1 : /^(sensor|sonda|interruptor|palanca$|volante$|pedalera$|sensores_abs|consola$|tablero$)/.test(p) ? 2 : 3;
    cols[c][1].push(p);
  }
  const u = cols.filter((c) => c[1].length), alto = Math.max(...u.map((c) => c[1].length)) * 30 + 30, w = 380 / u.length, bw = w - 16; let ls = '', cj = '';
  u.forEach(([t, ps], i) => {
    const y0 = (alto - 26 - ps.length * 30) / 2 + 24;
    cj += `<text class="h" x="${i * w + 8}" y="14">${t}</text>`;
    if (i) ls += `<path d="M${i * w - 1} ${Math.min(y0 + 13, alto / 2)}V${Math.max(y0 + ps.length * 30 - 17, alto / 2)}"/><path d="M${i * w - 8} ${alto / 2}H${i * w - 1}"/>`;
    ps.forEach((p, j) => { const y = y0 + j * 30, n = nombre(p), m = Math.floor(bw / 5.5); cj += `<g data-pid="${p}" role="button" tabindex="0"><title>${esc(n)}</title><rect x="${i * w + 8}" y="${y}" width="${bw}" height="25" rx="4"/><text x="${i * w + 13}" y="${y + 16}">${esc(n.length > m ? n.slice(0, m - 1) + '…' : n)}</text></g>`; if (i) ls += `<path d="M${i * w - 1} ${y + 12.5}H${i * w + 8}"/>`; if (i < u.length - 1) ls += `<path d="M${i * w + 8 + bw} ${y + 12.5}h2V${alto / 2}"/>`; });
  });
  return `<svg class="esq" viewBox="0 0 384 ${alto + 6}" role="img" aria-label="Esquema por bloques">${ls}${cj}</svg>`;
}
function pintarCirc() {
  if (circ) {
    const c = D.circuitos[circ], loc = X?.circuitos.find((x) => x.id === circ);
    panel.innerHTML = `<div class="acc"><button class="b" data-circ="x">Todos los circuitos</button></div><p class="sub">Circuito ${circ} · ${FAM[circ[0]]}</p><h2>${esc(nomCirc(c))}</h2><p>${esc(c.explicacion)}</p>
      <h3>Esquema por bloques</h3>${esquema(circ)}<p class="sub">Muestra qué se conecta con qué, no los pines. El diagrama completo está en el manual${pdf(c.pagina)}.</p>
      ${loc ? `<h3>Diagrama del manual</h3><div class="lam">${loc.imgs.map((f) => `<button data-img="${B}${esc(f)}" data-cap="${esc(loc.titulo)}"><img loading="lazy" alt="" src="${B}${esc(f)}"></button>`).join('')}</div>` : ''}
      <h3>Piezas y cables</h3>${piezasDe(c.piezas)}${LOCAL ? `<p class="sub"><a href="obsidian://open?vault=vaultSuzuki&file=${encodeURIComponent(c.nota)}">Abrir la nota del circuito</a></p>` : ''}`;
    marcar(c.piezas); return;
  }
  panel.innerHTML = `<h2>Circuitos eléctricos</h2><p>Elegí un circuito y se iluminan sus componentes y los cables que los unen.</p>${Object.entries(FAM).map(([f, n]) => `<h3>${n}</h3>${Object.entries(D.circuitos).filter(([k]) => k[0] === f).map(([k, c]) => `<button class="fila" data-circ="${k}">${esc(nomCirc(c))}<small>${k}</small></button>`).join('')}`).join('')}
    <h3>Colores de los cables</h3><table class="dat">${CABLES.map(([a, b, c]) => `<tr><td class="n">${a}</td><td><i class="pt" style="background:${c};outline:1px solid var(--linea)"></i> ${b}</td></tr>`).join('')}</table><p class="sub">Con dos letras, la primera es el color del cable y la segunda la raya: W/R es blanco con raya roja.</p>`;
}

/* ================================================================ el auto */
const PINTURAS = [['#9b9fa3', 'Gris plata'], ['#5d6267', 'Gris oscuro'], ['#e9eaea', 'Blanco'], ['#101214', 'Negro'], ['#a3121c', 'Rojo'], ['#1d4f9c', 'Azul']];
function pintarVers() {
  panel.innerHTML = `<h2>El auto</h2><p>Este simulador representa un Swift 1.5 de 2008 adaptado a Argentina, con volante a la izquierda y caja manual.</p><table class="dat">${D.versiones.map(([a, b, c]) => `<tr><th>${esc(a)}</th><td><b>${esc(b)}</b><br><span class="sub">${esc(c)}</span></td></tr>`).join('')}</table>
    <h3>Medidas y datos</h3><table class="dat">${[['Largo, ancho, alto', '3755 × 1690 × 1510 mm'], ['Distancia entre ejes', '2390 mm'], ['Motor', 'M15A, 1490 cm³, DOHC 16 válvulas con VVT'], ['Diámetro × carrera', '78 × 78 mm'], ['Tanque', '43 L'], ['Cubiertas', '185/60R15 en llanta 15 × 5½ J'], ['Frenos', 'Discos ventilados adelante, tambores atrás'], ['Suspensión', 'McPherson adelante, eje de torsión atrás']].map(([a, b]) => `<tr><th>${a}</th><td>${b}</td></tr>`).join('')}</table>
    <h3>Color de la carrocería</h3><div class="acc">${PINTURAS.map(([h, n]) => `<button class="b" data-pint="${h}"><i class="pt" style="background:${h};outline:1px solid var(--linea)"></i> ${n}</button>`).join('')}</div>
    <div class="caja"><b>Qué es exacto y qué no</b><p>Las medidas generales, pares e intervalos salen del manual y de la ficha técnica. La forma interna de muchas piezas, la cantidad de bulones y algunos recorridos están aproximados mirando referencias. El manual no trae las relaciones de la caja manual ni el largo de biela.</p></div>`;
}

/* ================================================================ foco con datos flotantes */
let focoAntes = null, pag = 0, paus = false, tPag = 0, pararFoco = null;
const PAGS = ['Identificación', 'Características', 'Mantenimiento', 'Fallas'];
async function enfocar(pid) {
  if (!focoAntes) { const c = V.interno(); focoAntes = { pos: c.camera.position.clone(), mira: c.controls.target.clone(), aislada: E.aislada, foco: E.foco, rx: E.rayosX }; }
  MEC.parar(); E.aislada = new Set([pid]); E.elegida = pid; E.sinResalte = true; E.foco = null; E.rayosX = false; $('aviso').hidden = true; V.refrescar(); todoVisible();
  $('escena').classList.add('enfocada'); $('foco').hidden = false; $('foco-n').textContent = nombre(pid); $('tarjetas').hidden = false; $('paginas').hidden = false; $('flota').hidden = true;
  pag = 0; paus = false; tPag = 0; tarjetas(); await V.encuadrar([pid], [0.9, 0.4, 0.8], innerWidth < 820 ? 2.1 : 1.75, 0.8);
  pararFoco?.(); const { controls } = V.interno();
  if (E.aislada?.has(pid) && !matchMedia('(prefers-reduced-motion: reduce)').matches) pararFoco = V.animar((dt) => { if (!E.sinResalte) return false; if (paus) return false; controls.autoRotate = true; controls.autoRotateSpeed = 1.6; tPag += dt; if (tPag > 9) { tPag = 0; pag = (pag + 1) % PAGS.length; tarjetas(); } return true; });
}
function tarjetas() {
  const pid = E.elegida, t = T(pid), inf = E.info[pid], cj = [];
  if (pag === 0) { cj.push(['', `<h5>${esc(nombre(pid))}</h5><p>${esc(inf.conjunto)}</p>`], ['', `<h5>Qué es</h5><p>${esc(t.que || 'Sin descripción.')}</p>`]); }
  if (pag === 1) { const d = t.datos || []; cj.push(['', `<h5>Datos</h5>${d.length ? d.map(([a, b]) => `<p>${esc(a)}: <b>${esc(b)}</b></p>`).join('') : '<p>Sin datos cargados.</p>'}`]); const m = E.info[pid]; if (m.lo) { const s = m.hi.map((v, i) => Math.round((v - m.lo[i]) * 1000)); cj.push(['', `<h5>Tamaño en el modelo</h5><p>${s[0]} × ${s[2]} × ${s[1]} mm</p>`]); } if (t.pares?.length) cj.push(['', `<h5>Aprietes</h5>${t.pares.map(([a, b]) => `<p>${esc(a)}: <b>${esc(b)} N·m</b></p>`).join('')}`]); }
  if (pag === 2) { const pl = D.mantenimiento.plan.filter((x) => x.pz.includes(pid)); cj.push(['', `<h5>Cuidados</h5><ul>${(t.mant || ['Sin controles periódicos.']).map((x) => `<li>${esc(x)}</li>`).join('')}</ul>`]); if (pl.length) cj.push(['', `<h5>Plan</h5>${pl.map((x) => `<p>${esc(x.t)}: <b>${D.mantenimiento.km.filter((_, j) => x.v[j] !== '-').join(', ') || 'intervalo propio'}${x.v.some((y) => y !== '-') ? ' mil km' : ''}</b></p>`).join('')}`]); }
  if (pag === 3) { const f = t.fallas || []; if (!f.length) cj.push(['', '<h5>Fallas</h5><p>Sin fallas típicas cargadas.</p>']); f.slice(0, 3).forEach(([a, b, c]) => cj.push(['', `<h5>${esc(a)}</h5><p><b>${esc(b)}</b></p><p>${esc(c)}</p>`])); }
  const pos = [['left:3%', 'top:16%'], ['right:3%', 'top:26%'], ['left:3%', 'bottom:15%'], ['right:3%', 'bottom:15%']];
  $('tar-c').innerHTML = cj.map(([, h], i) => `<div class="tarj" style="${pos[i].join(';')}">${h}</div>`).join('');
  $('paginas').innerHTML = PAGS.map((n, i) => `<button data-pag="${i}" aria-current="${i === pag}">${n}</button>`).join('') + `<button data-pag="p" aria-label="${paus ? 'Seguir' : 'Pausar'}">${paus ? 'Seguir' : 'Pausar'}</button>`;
}
V.on('cuadro', () => {
  if ($('tarjetas').hidden) return;
  const p = E.piezas.get(E.elegida); if (!p) return;
  const r = $('escena').getBoundingClientRect(), [x, y] = V.aPantalla(p.centro.clone().add(p.desp)); let s = `<circle cx="${x - r.left}" cy="${y - r.top}" r="4"/>`;
  for (const t of $('tar-c').children) { const b = t.getBoundingClientRect(), izq = b.left + b.width / 2 < x; s += `<line x1="${(izq ? b.right : b.left) - r.left}" y1="${b.top + 22 - r.top}" x2="${x - r.left}" y2="${y - r.top}"/>`; }
  $('lineas').innerHTML = s;
});
function salirFoco() {
  if ($('foco').hidden) return;
  pararFoco?.(); pararFoco = null; const { controls } = V.interno(); controls.autoRotate = false;
  $('escena').classList.remove('enfocada'); for (const i of ['foco', 'tarjetas', 'paginas']) $(i).hidden = true;
  E.sinResalte = false; const f = focoAntes; focoAntes = null; E.aislada = f.aislada; E.foco = f.foco; E.rayosX = f.rx; V.refrescar(); todoVisible(); V.volar(f.pos, f.mira, 0.7);
}
$('b-volver').onclick = salirFoco;
$('paginas').onclick = (e) => { const v = e.target.closest('[data-pag]')?.dataset.pag; if (v === undefined) return; tPag = 0; if (v === 'p') { paus = !paus; V.interno().controls.autoRotate = !paus; if (!paus) { const q = E.elegida; enfocar(q); return; } } else pag = +v; tarjetas(); };
$('b-anim').onclick = () => { const v = $('b-anim').getAttribute('aria-pressed') !== 'true'; boton('b-anim', v); guardar('anim', v); if (!v) salirFoco(); else if (E.elegida) enfocar(E.elegida); else aviso('Tocá una pieza para verla girando con sus datos.'); };

/* ================================================================ buscador */
let indice = [], res = [], sel = 0;
function armarIndice() {
  const a = (tipo, t, sub, claves, ir, pz = [], peso = 0) => indice.push({ tipo, t, sub, n: norm(t), c: norm(`${t} ${sub} ${claves}`), ir, pz, peso });
  for (const [p, i] of Object.entries(E.info)) a('Piezas', i.nombre, i.conjunto, `${p.replace(/_/g, ' ')} ${T(p).que || ''}`, () => elegir(p), [p], 6);
  for (const [k, v] of Object.entries(D.dtc)) a('Códigos', `${k}: ${v[0]}`, v[1].map(nombre).join(', '), '', () => { elegir(v[1][0]).then(() => { ficha = 'pares'; pintarFicha(); }); }, v[1], 3);
  D.mantenimiento.plan.forEach((x, i) => a('Mantenimiento', x.t, D.mantenimiento.guias[x.guia].t, 'service mantenimiento cambiar', () => { tarea = i; ponerModo('mantenimiento'); }, x.pz, 4));
  D.flujos.forEach((f) => a('Diagnóstico', f.t, f.sis, f.pasos.map((p) => p.q).join(' '), () => abrirFlujo(f), f.piezas, 4));
  sint.forEach((s, i) => a('Síntomas', s.t, s.causas.map((c) => c.b).join(', '), '', () => { ponerModo('sintomas', true); filtroS = ''; pintarSint(i); mostrarPanel(); }, [...new Set(s.causas.flatMap((c) => c.pz))], s.man ? 0 : 2));
  for (const [k, c] of Object.entries(D.circuitos)) a('Circuitos', nomCirc(c), k, c.explicacion, () => { circ = k; ponerModo('circuitos'); }, c.piezas, 2);
  for (const [p, d] of Object.entries(D.piezas)) if (d.desmontaje) a('Desarmar', `Desarmar ${nombre(p).toLowerCase()}`, `${orden(p).length} piezas`, 'sacar cambiar armar', () => { ponerModo('desarmar'); DES.abrir(p); }, [p], 1);
  for (const m of MEC.lista()) a('Mecanismos', m.nombre, 'Ver el movimiento', m.nota || '', () => abrirMec(m.id), m.piezas, 3);
  if (X) X.flujos.forEach((f) => a('Manual local', f.titulo, f.capn, '', () => abrirFlujo(convertir(f)), [], 0));
}
function buscar(q) {
  const s = norm(q).trim(); if (!s) return [];
  const pal = s.split(/\s+/); let sin = [];
  for (const [k, v] of Object.entries(D.sinonimos)) { const nk = norm(k); if ((` ${s} `).includes(` ${nk} `) || (s.length > 3 && nk.startsWith(s))) sin.push(norm(v).split(' ').filter((w) => w.length > 2)); }
  return indice.map((x) => {
    let p = 0;
    if (x.n === s) p = 100; else if (x.n.startsWith(s)) p = 70; else if (x.n.includes(s)) p = 55; else if (pal.every((w) => x.n.includes(w))) p = 45; else if (pal.every((w) => x.c.includes(w))) p = 18;
    for (const ws of sin) { if (ws.every((w) => x.n.includes(w))) p = Math.max(p, 60); else if (ws.some((w) => x.n.startsWith(w))) p = Math.max(p, 40); else if (ws.some((w) => x.n.includes(w))) p = Math.max(p, 22); }
    return [p ? p + x.peso : 0, x];
  }).filter((x) => x[0]).sort((a, b) => b[0] - a[0]).slice(0, 24).map((x) => x[1]);
}
let antesDeBuscar = null, tPrev;
function pintarRes() {
  const q = $('q').value; const c = $('q-res'); sel = 0;
  if (!q.trim()) { c.innerHTML = `<h6>Probá con</h6>${['burro de arranque', 'P0300', 'cambiar aceite', 'no carga la batería', 'embrague'].map((x) => `<button data-sug="${x}">${x}</button>`).join('')}`; res = []; }
  else { res = buscar(q); let u = ''; const g = {}; res.forEach((r) => (g[r.tipo] ||= []).push(r)); res = Object.values(g).flat(); c.innerHTML = res.map((r, i) => `${r.tipo !== u ? `<h6>${(u = r.tipo)}</h6>` : ''}<button role="option" data-r="${i}" aria-selected="${i === 0}">${esc(r.t)}<small>${esc(r.sub)}</small></button>`).join('') || '<p>No encontré nada. Probá con otra palabra o con el nombre de la pieza.</p>'; }
  c.hidden = false; $('q').setAttribute('aria-expanded', 'true'); previa();
}
function previa() { clearTimeout(tPrev); tPrev = setTimeout(() => { const r = res[sel]; if ($('q-res').hidden || DES.activo) return; if (!antesDeBuscar) antesDeBuscar = { m: E.marcadas }; E.marcadas = new Set((r?.pz || []).filter((p) => E.piezas.has(p))); V.refrescar(); }, 160); }
function cerrarRes() { clearTimeout(tPrev); $('q-res').hidden = true; $('q').setAttribute('aria-expanded', 'false'); if (antesDeBuscar) { E.marcadas = antesDeBuscar.m; antesDeBuscar = null; V.refrescar(); } }
function usar(i) { const r = res[i]; if (!r) return; cerrarRes(); $('q').blur(); $('q').value = ''; salirFoco(); r.ir(); }
$('q').oninput = pintarRes; $('q').onfocus = pintarRes; $('q').onblur = () => setTimeout(cerrarRes, 160);
$('q').onkeydown = (e) => {
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); const b = [...$('q-res').querySelectorAll('[data-r]')]; if (!b.length) return; sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + b.length) % b.length; b.forEach((x, i) => x.setAttribute('aria-selected', String(i === sel))); b[sel].scrollIntoView({ block: 'nearest' }); previa(); }
  if (e.key === 'Enter') usar(sel); if (e.key === 'Escape') { e.stopPropagation(); $('q').value = ''; $('q').blur(); }
};
$('q-res').onmousedown = (e) => { e.preventDefault(); const s = e.target.closest('[data-sug]'); if (s) { $('q').value = s.dataset.sug; pintarRes(); return; } const r = e.target.closest('[data-r]'); if (r) usar(+r.dataset.r); };

/* ================================================================ imagen ampliada */
let zi = { k: 1, x: 0, y: 0 };
const ponerZ = () => { $('vi-i').style.transform = `translate(${zi.x}px,${zi.y}px) scale(${zi.k})`; };
function abrirImagen(src, t) { $('vi-t').textContent = t; $('visor-img').hidden = false; const i = $('vi-i'); i.alt = t; i.onload = () => { const m = $('vi-m'); zi.k = Math.min(m.clientWidth / i.naturalWidth, m.clientHeight / i.naturalHeight); zi.x = (m.clientWidth - i.naturalWidth * zi.k) / 2; zi.y = (m.clientHeight - i.naturalHeight * zi.k) / 2; ponerZ(); }; i.src = src; $('vi-c').focus(); }
$('vi-c').onclick = () => { $('visor-img').hidden = true; };
$('vi-m').addEventListener('wheel', (e) => { e.preventDefault(); const r = $('vi-m').getBoundingClientRect(), f = Math.exp(-e.deltaY * 0.0015), px = e.clientX - r.left, py = e.clientY - r.top; zi.x = px - (px - zi.x) * f; zi.y = py - (py - zi.y) * f; zi.k *= f; ponerZ(); }, { passive: false });
$('vi-m').onpointermove = (e) => { if (e.buttons) { zi.x += e.movementX; zi.y += e.movementY; ponerZ(); } };
$('vi-m').onpointerdown = (e) => $('vi-m').setPointerCapture(e.pointerId);

/* ================================================================ clics del panel */
panel.addEventListener('click', (e) => {
  const q = (s) => e.target.closest(s); let b;
  if ((b = q('[data-img]'))) return abrirImagen(b.dataset.img, b.dataset.cap || '');
  if ((b = q('[data-pid]'))) return void elegir(b.dataset.pid);
  if ((b = q('[data-des]'))) return void DES.abrir(b.dataset.des);
  if ((b = q('[data-arm]'))) return void DES.abrir(b.dataset.arm, true);
  if ((b = q('[data-mec]'))) return void abrirMec(b.dataset.mec);
  if ((b = q('[data-f]'))) { ficha = b.dataset.f; const y = panel.querySelector('.fichas').scrollLeft; pintarFicha(); panel.querySelector('.fichas').scrollLeft = y; return; }
  if ((b = q('[data-ais]'))) { const ps = Object.keys(E.info).filter((p) => E.info[p].conjunto === b.dataset.ais); return void pedirPiezas(ps).then(() => { E.elegida = null; E.rayosX = false; boton('b-rx', false); E.foco = null; E.aislada = new Set(ps); V.refrescar(); todoVisible(); V.encuadrar(ps); }); }
  if (q('[data-conj]')) { filtro = E.info[E.elegida].conjunto; soltar(); return; }
  if ((b = q('[data-a]'))) {
    const pid = E.elegida, a = b.dataset.a, p = E.piezas.get(pid);
    if (a === 'aislar') { if (E.aislada?.has(pid)) { mostrarTodo(); V.encuadrar([pid], null, 2.1); } else { E.aislada = new Set([pid]); V.refrescar(); V.encuadrar([pid]); } }
    if (a === 'ocultar') { p.oculta = true; E.elegida = null; E.foco = null; E.aislada = null; E.rayosX = false; boton('b-rx', false); V.refrescar(); pintarArbol(); aviso(`${nombre(pid)}: oculta. “Mostrar todo” la trae de vuelta.`); }
    if (a === 'ver') { enfocar(pid); return; } if (a === 'soltar') { filtro = ''; soltar(); }
    todoVisible(); if (E.elegida && a !== 'soltar') pintarFicha(); return;
  }
  if ((b = q('[data-km]'))) { km = +b.dataset.km; pintarMant(); return; }
  if ((b = q('[data-tarea]'))) { const era = modo; tarea = b.dataset.tarea === 'x' ? null : +b.dataset.tarea; if (era !== 'mantenimiento') ponerModo('mantenimiento', true); pintarMant(); return; }
  if ((b = q('[data-flujo]'))) return abrirFlujo(D.flujos[+b.dataset.flujo]);
  if ((b = q('[data-fx]'))) return abrirFlujo(convertir(X.flujos[+b.dataset.fx]));
  if ((b = q('[data-dg]'))) {
    const a = b.dataset.dg;
    if (a === 'lista') { flujo = null; limpiarMarcas(); pintarDiag(); return; }
    if (a === 'cero') { camino = []; fpaso = 0; fin = null; } if (a === 'atras') { fpaso = camino.pop()[0]; fin = null; }
    if (a === 'si' || a === 'no') { const d = flujo.pasos[fpaso][a]; camino.push([fpaso, a === 'si']); if (typeof d === 'number' && camino.length < 60) fpaso = d; else fin = String(d); }
    pintarPaso(); return;
  }
  if ((b = q('[data-circ]'))) { circ = b.dataset.circ === 'x' ? null : b.dataset.circ; if (modo !== 'circuitos') ponerModo('circuitos', true); if (!circ) limpiarMarcas(); pintarCirc(); panel.scrollTop = 0; return; }
  if ((b = q('[data-pint]'))) { V.pintar(b.dataset.pint); guardar('pintura', b.dataset.pint); }
});
panel.addEventListener('keydown', (e) => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('g[data-pid]')) { e.preventDefault(); elegir(e.target.dataset.pid); } });

/* ================================================================ mandos de la escena */
let pararDesp = null;
const ponerDesp = (k) => { V.explotar(k); $('desp').value = Math.round(k * 100); $('desp-o').value = `${Math.round(k * 100)} %`; $('b-desp').textContent = k > 0.5 ? 'Armar' : 'Despiezar'; };
$('desp').oninput = (e) => { if (DES.activo) DES.salir(true); MEC.parar(); pararDesp = null; ponerDesp(e.target.value / 100); };
$('b-desp').onclick = () => { if (DES.activo) DES.salir(true); MEC.parar(); const a = E.explosion, b = a > 0.5 ? 0 : 1, yo = (pararDesp = {}); V.transicion(2.2, (k) => { if (pararDesp === yo) ponerDesp(a + (b - a) * k); }); if (b) V.volar(V.interno().camera.position.clone().sub(V.interno().controls.target).normalize().multiplyScalar(9.5).add(V.interno().controls.target), V.interno().controls.target.clone(), 2); else V.vista('34d', 2); };
$('b-rx').onclick = () => { E.rayosX = !E.rayosX; boton('b-rx', E.rayosX); if (!E.rayosX) { E.foco = null; } else { const ext = new Set([...E.piezas.keys()].filter((p) => !['exterior', 'interior'].includes(E.info[p].capa) || /^rueda/.test(p))); E.foco = E.elegida ? new Set([E.elegida]) : ext; } V.refrescar(); todoVisible(); };
$('b-color').onclick = () => { E.porColor = !E.porColor; boton('b-color', E.porColor); V.refrescar(); };
$('b-todo').onclick = () => { if (DES.activo) DES.salir(true); if (E.explosion) ponerDesp(0); mostrarTodo(); if (E.elegida) E.elegida = null; V.refrescar(); V.vista('34d'); if (modo === 'explorar') pintarArbol(); };
const RANGO = { x: [-1.9, 1.9], y: [0.05, 1.55], z: [-0.86, 0.86] }; const CORTE = { eje: '', v: 0, inv: false };
$('b-corte').onclick = () => { if (!flota($('b-corte'), `<h4>Corte</h4><div class="rej">${[['', 'Sin corte'], ['z', 'A lo largo'], ['x', 'De frente'], ['y', 'Horizontal']].map(([k, n]) => `<label><input type="radio" name="eje" value="${k}" ${CORTE.eje === k ? 'checked' : ''}>${n}</label>`).join('')}</div><input type="range" id="cv" min="0" max="1000" aria-label="Posición del corte"><label><input type="checkbox" id="ci" ${CORTE.inv ? 'checked' : ''}>Ver el otro lado</label>`)) return;
  const ap = () => { const r = RANGO[CORTE.eje]; if (r) V.corte(CORTE.eje, CORTE.v, CORTE.inv); else V.corte(null); };
  const pon = () => { const r = RANGO[CORTE.eje]; $('cv').disabled = !r; if (r) $('cv').value = ((CORTE.v - r[0]) / (r[1] - r[0])) * 1000; }; pon();
  $('flota').onchange = (e) => { if (e.target.name === 'eje') { CORTE.eje = e.target.value; CORTE.v = CORTE.eje === 'y' ? 0.9 : CORTE.eje === 'x' ? 0.9 : 0.02; pon(); ap(); } if (e.target.id === 'ci') { CORTE.inv = e.target.checked; ap(); } }; $('cv').oninput = (e) => { const r = RANGO[CORTE.eje]; if (r) { CORTE.v = r[0] + (e.target.value / 1000) * (r[1] - r[0]); ap(); } }; };
$('b-vistas').onclick = () => { if (flota($('b-vistas'), `<h4>Vistas</h4><div class="rej">${[['34d', 'Tres cuartos'], ['34t', 'Tres cuartos atrás'], ['frente', 'Frente'], ['cola', 'Atrás'], ['izq', 'Izquierda'], ['der', 'Derecha'], ['arriba', 'Arriba'], ['abajo', 'Abajo'], ['interior', 'Interior']].map(([k, n]) => `<button class="b" data-v="${k}">${n}</button>`).join('')}</div>`)) $('flota').onclick = (e) => { const v = e.target.dataset?.v; if (v) V.vista(v); }; };
$('b-capas').onclick = () => { if (flota($('b-capas'), `<h4>Capas</h4>${E.manifiesto.map((c) => `<label><input type="checkbox" value="${c.id}" ${E.capas.get(c.id)?.visible ? 'checked' : ''}>${esc(c.titulo)}<small>${(c.glb / 1e6).toFixed(1).replace('.', ',')} MB</small></label>`).join('')}<p>Lo que no está marcado no se descarga.</p>`)) $('flota').onchange = async (e) => { const id = e.target.value; if (e.target.checked) { capasOn = [...new Set([...capasOn, id])]; await pedirCapa(id); } else { capasOn = capasOn.filter((x) => x !== id); V.capaVisible(id, false); } guardar('capas', capasOn); }; };
let verFps = leer('fps', false);
$('b-cal').onclick = () => { if (flota($('b-cal'), `<h4>Calidad de imagen</h4>${[['alta', 'Alta'], ['media', 'Media'], ['baja', 'Baja, para compus lentas']].map(([k, n]) => `<label><input type="radio" name="cal" value="${k}" ${E.calidad === k ? 'checked' : ''}>${n}</label>`).join('')}<label><input type="checkbox" id="cf" ${verFps ? 'checked' : ''}>Mostrar cuadros por segundo</label><p>Si el giro se pone lento, la resolución baja sola mientras se mueve y vuelve al parar.</p><p>${esc(V.placa())}</p>`)) $('flota').onchange = (e) => { if (e.target.name === 'cal') { V.calidad(e.target.value); guardar('calidad', e.target.value); } if (e.target.id === 'cf') { verFps = e.target.checked; guardar('fps', verFps); $('medidor').hidden = !verFps; } }; };
V.on('fps', () => { if (verFps) { $('medidor').hidden = false; $('medidor').textContent = `${E.fps} cuadros/s\n${(E.triangulos / 1e6).toFixed(2)} M triángulos\n${E.llamadas} dibujos`; } });
$('b-panel').onclick = () => mostrarPanel($('app').classList.contains('sinpanel'));
$('b-tema').onclick = () => { const osc = getComputedStyle(document.documentElement).colorScheme.includes('dark'); document.documentElement.dataset.tema = osc ? 'claro' : 'oscuro'; guardar('tema', osc ? 'claro' : 'oscuro'); V.tema(); };
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => V.tema());

/* ---------------- puntero ---------------- */
const esce = $('escena'); let bajo = null, tHov = 0;
esce.addEventListener('pointerdown', (e) => { if (e.target.tagName === 'CANVAS') { bajo = [e.clientX, e.clientY, performance.now()]; if (flotaDe) flota(null); } });
esce.addEventListener('pointerup', (e) => { if (!bajo || e.target.tagName !== 'CANVAS') return; const m = Math.hypot(e.clientX - bajo[0], e.clientY - bajo[1]); bajo = null; if (m > 5 || e.button) return; if (!$('foco').hidden || DES.activo) return; const pid = V.tocar(e.clientX, e.clientY); if (pid) elegir(pid); else if (E.elegida) soltar(); });
esce.addEventListener('pointermove', (e) => {
  if (e.pointerType === 'touch' || e.buttons || e.target.tagName !== 'CANVAS') { $('tip').hidden = true; return; }
  const t = performance.now(); if (t - tHov < 60) return; tHov = t;
  const pid = V.tocar(e.clientX, e.clientY), r = esce.getBoundingClientRect(); $('tip').hidden = !pid; esce.style.cursor = pid ? 'pointer' : '';
  if (pid) { $('tip').textContent = nombre(pid); $('tip').style.left = `${Math.min(e.clientX - r.left + 14, r.width - $('tip').offsetWidth - 6)}px`; $('tip').style.top = `${e.clientY - r.top + 14}px`; }
});
esce.addEventListener('pointerleave', () => { $('tip').hidden = true; });
addEventListener('keydown', (e) => {
  const esc2 = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName);
  if ((e.key === '/' && !esc2) || (e.key.toLowerCase() === 'k' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); $('q').focus(); return; }
  if (e.key === 'Escape') { if (!$('visor-img').hidden) $('visor-img').hidden = true; else if (flotaDe) flota(null); else if (!$('foco').hidden) salirFoco(); else if (DES.activo) DES.salir(); else if (E.elegida) soltar(); return; }
  if (DES.activo && !esc2) { if (e.key === 'ArrowRight') DES.ir(DES.armar ? -1 : 1); if (e.key === 'ArrowLeft') DES.ir(DES.armar ? 1 : -1); }
});
addEventListener('hashchange', () => { const h = decodeURIComponent(location.hash.slice(1)); if (E.info[h] && h !== E.elegida) elegir(h); else if (MODOS[h]) ponerModo(h); });

/* ================================================================ arranque */
async function inicio() {
  const tema = leer('tema', null); if (tema) document.documentElement.dataset.tema = tema;
  V.iniciar($('escena')); boton('b-anim', leer('anim', false));
  $('modos').innerHTML = Object.entries(MODOS).map(([k, n]) => `<button type="button" data-m="${k}" title="${n}"><svg viewBox="0 0 24 24" aria-hidden="true">${I[k]}</svg>${n}</button>`).join('');
  $('modos').onclick = (e) => { const b = e.target.closest('[data-m]'); if (!b) return; const m = b.dataset.m; if (m === modo) { tarea = null; flujo = null; circ = null; if (m === 'explorar') E.elegida = null; if (m !== 'mecanismos') limpiarMarcas(); } salirFoco(); ponerModo(m); };
  const [, d] = await Promise.all([V.preparar(), fetch('datos.json').then((r) => r.json())]);
  D = d; E.conjuntos = D.conjuntos;
  const p = leer('pintura', null); if (p) V.pintar(p);
  V.calidad(leer('calidad', innerWidth < 820 ? 'media' : 'alta'));
  await MEC.preparar(pintarMec);
  armarSintomas(); armarIndice();
  const h = decodeURIComponent(location.hash.slice(1)); ponerModo(MODOS[h] && h !== 'explorar' ? 'explorar' : 'explorar');
  if (innerWidth <= 820 && innerHeight > innerWidth) mostrarPanel(true);
  const lista = E.manifiesto.map((c) => c.id).filter((c) => capasOn.includes(c)).sort((a, b) => (b === 'exterior') - (a === 'exterior'));
  for (const c of lista) await pedirCapa(c);
  cargando(null);
  if (E.info[h]) elegir(h); else if (MODOS[h] && h !== 'explorar') ponerModo(h);
  if (LOCAL) {
    try { const r = await fetch('../../Manual de taller/PDF/disponible.txt', { method: 'HEAD' }); PDF = r.ok; } catch { /* sin PDF */ }
    try { const r = await fetch(B + 'datos.json'); if (r.ok) { X = await r.json(); indice = []; armarSintomas(); armarIndice(); if (E.elegida && modo === 'explorar') pintarFicha(); } } catch { /* sin datos ampliados */ }
  }
  if ('serviceWorker' in navigator && !new URLSearchParams(location.search).has('debug')) {
    navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready).then((r) => {
      // lo que se bajó antes de que el service worker tomara el control también queda guardado
      if (!navigator.serviceWorker.controller || !localStorage.getItem('swiftsim.guardado')) {
        r.active.postMessage([...new Set(performance.getEntriesByType('resource').map((e) => e.name))]);
        localStorage.setItem('swiftsim.guardado', '1');
      }
    }).catch(() => {});
  }
  if (new URLSearchParams(location.search).has('debug')) window.sim = { V, E, D, X: () => X, DES, MEC, elegir, ponerModo, abrirMec, buscar, enfocar, mostrarTodo, ponerDesp };
  document.documentElement.dataset.listo = '1';
}
inicio().catch((e) => { console.error(e); cargando('No se pudo abrir el simulador. Recargá la página y revisá la conexión.', 0); });
