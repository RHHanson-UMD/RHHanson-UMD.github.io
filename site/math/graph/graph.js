// Interactive concept graph. Pure graph logic lives in graph-core.mjs; this file owns the DOM.
// No idle animation: frames are requested only while a drag relaxes or labels need placing.
import {buildIndex, createFilter, vertexVisible, edgeVisible, neighbourhood, shortestPath, search,
  parseQuery, toQuery, neighbourInDirection, relaxStep, countOf, labelStart, PREREQ} from './graph-core.mjs';

const $ = id => document.getElementById(id);
const NS = 'http://www.w3.org/2000/svg';
const svg = $('graph-svg');
if (svg) init().catch(() => { $('graph-status').textContent = 'The interactive graph could not load. Every concept is listed under Concepts by subject.'; });

async function init() {
  const data = await (await fetch(new URL('graph-data.json', import.meta.url))).json();
  const index = buildIndex(data), subjects = new Map(data.subjects.map(s => [s.id, s]));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const [, , VW, VH] = data.viewBox;
  // A container taller than wide (phones) gets the layout transposed, so the graph fills it instead of a flat band.
  // Transposing keeps every distance, so the build's minimum spacing still holds.
  let portrait = false;
  const oriented = () => new Map(data.vertices.map(v => [v.id, portrait ? {x: v.y, y: v.x} : {x: v.x, y: v.y}]));
  let base = oriented();
  let positions = new Map([...base].map(([id, p]) => [id, {...p}]));
  const filter = createFilter(data);
  const state = {selected: null, focus: null, path: null, hood: 0};
  let view = {x: 0, y: 0, k: 1};
  // The SVG's coordinate box follows the shape of its container, so fitting and zooming use the whole area. Returns
  // true when the orientation flipped (the caller then refits).
  const vb = {w: VW, h: VH};
  function syncBox() {
    const r = svg.getBoundingClientRect();
    let flipped = false;
    if (r.width > 0 && r.height > 0) {
      const tall = r.height > r.width;
      if (tall !== portrait) { portrait = tall; base = oriented(); positions = new Map([...base].map(([id, p]) => [id, {...p}])); flipped = true; }
      vb.w = portrait ? VH : VW; vb.h = vb.w * r.height / r.width;
    }
    svg.setAttribute('viewBox', `0 0 ${vb.w} ${vb.h}`);
    return flipped;
  }

  // ---- build the interactive SVG in place of the static one ----
  const arrow = $('graph-arrow'), viewGroup = $('graph-view'), edgeLayer = $('graph-edges'), vertexLayer = $('graph-vertices'), labelLayer = $('graph-labels');
  edgeLayer.replaceChildren(); vertexLayer.replaceChildren(); labelLayer.replaceChildren();
  const edgeEls = data.edges.map(e => {
    const line = document.createElementNS(NS, 'line');
    line.setAttribute('class', PREREQ.has(e.type) ? 'edge edge-pre' : 'edge edge-rel');
    if (PREREQ.has(e.type)) line.setAttribute('marker-end', 'url(#graph-arrow)');
    edgeLayer.append(line);
    return line;
  });
  const incident = new Map(data.vertices.map(v => [v.id, []]));
  data.edges.forEach((e, i) => { incident.get(e.from).push(i); incident.get(e.to).push(i); });
  const vertexEls = new Map(), labelEls = new Map();
  for (const v of data.vertices) {
    const c = document.createElementNS(NS, 'circle');
    c.setAttribute('class', `vertex s${subjects.get(v.category).slot}`);
    c.dataset.id = v.id;
    vertexLayer.append(c); vertexEls.set(v.id, c);
    const t = document.createElementNS(NS, 'text');
    t.setAttribute('class', 'vertex-label'); t.dataset.id = v.id; t.textContent = v.title;
    labelLayer.append(t); labelEls.set(v.id, t);
  }
  svg.setAttribute('tabindex', '0');
  svg.setAttribute('role', 'application');
  svg.setAttribute('aria-roledescription', 'concept graph');
  svg.setAttribute('aria-label', 'Concept graph. Arrow keys move between connected concepts, Enter selects, Escape clears.');
  $('graph-tools').hidden = false;
  document.querySelector('.graph-zoom').hidden = false;
  for (const b of document.querySelectorAll('#graph-legend button')) b.disabled = false;

  // ---- geometry ----
  const pxPerUnit = () => (svg.getBoundingClientRect().width / vb.w) * view.k || 1;
  const radius = v => (3 + 1.25 * Math.sqrt(v.degree)) / pxPerUnit();
  function placeEdge(i) {
    const e = data.edges[i], a = positions.get(e.from), b = positions.get(e.to), line = edgeEls[i];
    const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, cut = radius(index.byId.get(e.to)) + (PREREQ.has(e.type) ? 1.5 / pxPerUnit() : 0);
    line.setAttribute('x1', a.x); line.setAttribute('y1', a.y);
    line.setAttribute('x2', b.x - dx / d * cut); line.setAttribute('y2', b.y - dy / d * cut);
  }
  function placeVertex(id) {
    const p = positions.get(id), c = vertexEls.get(id), t = labelEls.get(id), r = radius(index.byId.get(id));
    c.setAttribute('cx', p.x); c.setAttribute('cy', p.y); c.setAttribute('r', r);
    t.setAttribute('x', p.x + r + 3 / pxPerUnit()); t.setAttribute('y', p.y + 4 / pxPerUnit());
  }
  function placeAll() {
    for (const id of positions.keys()) placeVertex(id);
    edgeEls.forEach((_, i) => placeEdge(i));
    labelLayer.style.fontSize = `${12 / pxPerUnit()}px`;
    arrow.setAttribute('markerWidth', 8 / pxPerUnit()); arrow.setAttribute('markerHeight', 8 / pxPerUnit());
    scheduleLabels();
  }
  function placeAround(id) { placeVertex(id); for (const i of incident.get(id)) placeEdge(i); }
  function applyView() { viewGroup.setAttribute('transform', `translate(${view.x} ${view.y}) scale(${view.k})`); placeAll(); }

  // ---- visibility, highlight and labels ----
  let visible = new Set();
  function applyVisibility() {
    const hood = state.selected && state.hood ? neighbourhood(index, state.selected, state.hood, filter) : null;
    const onPath = new Set(state.path ?? []);
    visible = new Set(data.vertices.filter(v => onPath.has(v.id) || (vertexVisible(filter, v) && (!hood || hood.has(v.id)))).map(v => v.id));
    for (const [id, c] of vertexEls) { const hide = !visible.has(id); c.classList.toggle('is-hidden', hide); labelEls.get(id).classList.toggle('is-hidden', hide); }
    const pathEdges = pathEdgeSet();
    data.edges.forEach((e, i) => {
      const show = pathEdges.has(i) || (visible.has(e.from) && visible.has(e.to) && edgeVisible(index, filter, e));
      edgeEls[i].classList.toggle('is-hidden', !show);
      edgeEls[i].classList.toggle('on-path', pathEdges.has(i));
    });
    for (const [id, c] of vertexEls) { c.classList.toggle('on-path', onPath.has(id)); c.classList.toggle('is-selected', id === state.selected); }
    svg.classList.toggle('has-path', !!state.path);
    highlight(state.focus ?? state.selected);
    scheduleLabels();
  }
  function pathEdgeSet() {
    const out = new Set(), p = state.path;
    if (!p) return out;
    for (let j = 1; j < p.length; j++) { const a = p[j - 1], b = p[j]; const i = data.edges.findIndex(e => (e.from === a && e.to === b) || (e.from === b && e.to === a)); if (i >= 0) out.add(i); }
    return out;
  }
  function highlight(id) {
    for (const el of svg.querySelectorAll('.is-near,.is-focus')) el.classList.remove('is-near', 'is-focus');
    svg.classList.toggle('has-focus', !!id);
    if (!id) return;
    vertexEls.get(id).classList.add('is-focus'); labelEls.get(id).classList.add('is-focus');
    for (const i of incident.get(id)) {
      if (edgeEls[i].classList.contains('is-hidden')) continue;
      const e = data.edges[i], other = e.from === id ? e.to : e.from;
      edgeEls[i].classList.add('is-near'); vertexEls.get(other).classList.add('is-near'); labelEls.get(other).classList.add('is-near');
    }
    scheduleLabels();
  }
  let labelFrame = 0;
  function scheduleLabels() { if (!labelFrame) labelFrame = requestAnimationFrame(() => { labelFrame = 0; placeLabels(); }); }
  function placeLabels() {
    // Labels in priority order: the selection, the path, the hovered or focused concept, their neighbours, then the
    // best-connected concepts (15, or 7 on screens under 600 px; all once zoomed past 1.5x). With a selection or path
    // active, only those concepts and their neighbours are labelled, at any zoom. A label whose box would overlap one
    // already placed is left out. Runs after every zoom, pan, selection and filter change.
    const unit = pxPerUnit(), gap = 3 / unit, pad = 4 / unit, zoomed = view.k >= 1.5;
    const left = -view.x / view.k + pad, right = (vb.w - view.x) / view.k - pad;
    const narrow = svg.getBoundingClientRect().width < 600, degree = id => index.byId.get(id).degree;
    const tier = new Map(), add = (id, t) => { if (id && visible.has(id) && !(tier.get(id) <= t)) tier.set(id, t); };
    add(state.selected, 0); for (const id of state.path ?? []) add(id, 1); add(state.focus, 2);
    for (const [hub, t] of [[state.selected, 3], [state.focus, 4]]) if (hub) for (const i of incident.get(hub)) { const e = data.edges[i]; add(e.from === hub ? e.to : e.from, t); }
    const first = [...tier.keys()].sort((a, b) => tier.get(a) - tier.get(b) || degree(b) - degree(a) || (a < b ? -1 : 1));
    const restricted = !!(state.selected || state.path);
    const rest = restricted ? [] : [...visible].filter(id => !tier.has(id)).sort((a, b) => degree(b) - degree(a) || (a < b ? -1 : 1));
    const limit = zoomed ? Infinity : narrow ? 7 : 15;
    for (const label of labelEls.values()) label.classList.remove('is-shown');
    const placed = [];
    const place = id => {
      const p = positions.get(id), r = radius(index.byId.get(id)), label = labelEls.get(id);
      label.classList.add('is-shown');
      const start = labelStart(p.x, r, label.getComputedTextLength(), gap, left, right);
      label.setAttribute('x', start);
      const b = label.getBBox(), box = {x: b.x - 1 / unit, y: b.y, w: b.width + 2 / unit, h: b.height};
      if (placed.some(q => box.x < q.x + q.w && q.x < box.x + box.w && box.y < q.y + q.h && q.y < box.y + box.h)) { label.classList.remove('is-shown'); return false; }
      placed.push(box); return true;
    };
    for (const id of first) place(id);
    let count = 0;
    for (const id of rest) { if (count >= limit) break; if (place(id)) count++; }
  }

  // ---- tooltip, announcements and panel ----
  const tip = $('graph-tooltip'), status = $('graph-status'), panel = $('graph-panel');
  const subjectName = v => subjects.get(v.category).name;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  function showTip(id) {
    if (!id) { tip.hidden = true; return; }
    const v = index.byId.get(id), p = positions.get(id), m = viewGroup.getScreenCTM(), box = svg.parentElement.getBoundingClientRect();
    const sx = m.a * p.x + m.c * p.y + m.e - box.left, sy = m.b * p.x + m.d * p.y + m.f - box.top;
    tip.innerHTML = `<strong>${esc(v.title)}</strong><span>${esc(subjectName(v))}</span><span>${esc(v.summary)}</span>`;
    tip.hidden = false;
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = `${Math.max(4, Math.min(box.width - w - 4, sx + 12))}px`;
    tip.style.top = `${sy + 14 + h > box.height ? Math.max(4, sy - h - 12) : sy + 14}px`;
  }
  function setFocus(id, announce = false) {
    state.focus = id; highlight(id ?? state.selected); showTip(id);
    if (announce && id) { const v = index.byId.get(id); status.textContent = `${v.title}, ${subjectName(v)}, ${countOf(v.degree, 'connection')}. Enter selects.`; }
  }
  const LISTS = [['needs', 'Needs first'], ['helps', 'Helps to know first'], ['leads', 'Leads to'], ['related', 'Related']];
  function renderPanel() {
    const id = state.selected;
    const close = '<button type="button" class="graph-panel-close" aria-label="Close details">×</button>';
    if (!id) {
      panel.hidden = !state.pathEnds;
      panel.innerHTML = state.pathEnds ? `${close}<h2 id="graph-panel-title">Path</h2>` : '<h2 id="graph-panel-title">Selected concept</h2>';
      renderPath(); return;
    }
    panel.hidden = false;
    const v = index.byId.get(id), lists = index.lists.get(id);
    const block = ([key, label]) => lists[key].length ? `<h3>${label}</h3><ul>${lists[key].map(n => `<li><button type="button" data-select="${n}">${esc(index.byId.get(n).title)}</button></li>`).join('')}</ul>` : '';
    panel.innerHTML = `${close}<h2 id="graph-panel-title">${esc(v.title)}</h2><p class="graph-meta">${esc(subjectName(v))} · ${esc(v.difficulty[0].toUpperCase() + v.difficulty.slice(1))}</p><p>${esc(v.summary)}</p>${LISTS.map(block).join('')}<p><a class="graph-open" href="${esc(v.url)}">Open concept page</a></p><div id="graph-path-result"></div>`;
    renderPath();
  }
  function renderPath() {
    let out = panel.querySelector('#graph-path-result');
    if (!out) { out = document.createElement('div'); out.id = 'graph-path-result'; panel.append(out); }
    if (!state.pathEnds) { out.innerHTML = ''; return; }
    const [a, b] = state.pathEnds.map(x => index.byId.get(x).title);
    out.innerHTML = state.path
      ? `<h3>Path from ${esc(a)} to ${esc(b)}</h3><ol>${state.path.map(n => `<li><button type="button" data-select="${n}">${esc(index.byId.get(n).title)}</button></li>`).join('')}</ol>`
      : `<h3>Path from ${esc(a)} to ${esc(b)}</h3><p>No connection in the catalog yet.</p>`;
  }
  function updateUrl() {
    const q = toQuery({concept: state.selected, from: state.path || state.pathEnds ? state.pathEnds?.[0] : null, to: state.pathEnds?.[1]});
    history.replaceState(null, '', location.pathname + q + location.hash);
  }
  function select(id, {centre = false} = {}) {
    state.selected = id;
    if (id) { state.pathEnds = null; state.path = null; }
    renderPanel(); applyVisibility(); updateUrl();
    if (id) { const v = index.byId.get(id); status.textContent = `Selected ${v.title}, ${subjectName(v)}.`; if (centre) centreOn(id); }
    else status.textContent = 'Selection cleared.';
  }
  function findPath(from, to) {
    state.selected = null; state.pathEnds = [from, to];
    state.path = shortestPath(index, from, to);
    renderPanel(); applyVisibility(); updateUrl();
    const [a, b] = [from, to].map(x => index.byId.get(x).title);
    status.textContent = state.path ? `Path from ${a} to ${b}: ${countOf(state.path.length - 1, 'step')}.` : `No connection in the catalog yet between ${a} and ${b}.`;
    if (state.path) fitTo(state.path);
  }
  panel.addEventListener('click', ev => {
    if (ev.target.closest('.graph-panel-close')) { panel.hidden = true; status.textContent = 'Details closed.'; svg.focus(); return; }
    const b = ev.target.closest('[data-select]'); if (b) select(b.dataset.select, {centre: true});
  });

  // ---- view: zoom, pan, fit ----
  function zoomAt(factor, cx, cy) {
    const k = Math.min(12, Math.max(0.4, view.k * factor)), f = k / view.k;
    view = {k, x: cx - (cx - view.x) * f, y: cy - (cy - view.y) * f};
    applyView();
  }
  function toUser(clientX, clientY) { const pt = new DOMPoint(clientX, clientY).matrixTransform(svg.getScreenCTM().inverse()); return {x: pt.x, y: pt.y}; }
  // Width of the graph not covered by the details card, in graph units (the card overlays the right side when wide).
  function usableWidth() {
    if (panel.hidden || getComputedStyle(panel).position !== 'absolute') return vb.w;
    return vb.w * Math.max(0.45, 1 - (panel.offsetWidth + 16) / svg.getBoundingClientRect().width);
  }
  function fitTo(ids) {
    const pts = ids.map(id => positions.get(id));
    if (!pts.length) return;
    const minx = Math.min(...pts.map(p => p.x)), maxx = Math.max(...pts.map(p => p.x)), miny = Math.min(...pts.map(p => p.y)), maxy = Math.max(...pts.map(p => p.y));
    const uw = usableWidth(), k = Math.min(6, Math.max(0.4, Math.min((uw - 80) / ((maxx - minx) || 1), (vb.h - 80) / ((maxy - miny) || 1))));
    view = {k, x: uw / 2 - k * (minx + maxx) / 2, y: vb.h / 2 - k * (miny + maxy) / 2};
    applyView();
  }
  function centreOn(id) { const p = positions.get(id), k = Math.max(view.k, 1.8); view = {k, x: usableWidth() / 2 - k * p.x, y: vb.h / 2 - k * p.y}; applyView(); }
  $('zoom-in').addEventListener('click', () => zoomAt(1.3, vb.w / 2, vb.h / 2));
  $('zoom-out').addEventListener('click', () => zoomAt(1 / 1.3, vb.w / 2, vb.h / 2));
  $('zoom-fit').addEventListener('click', () => fitTo([...visible]));
  $('layout-reset').addEventListener('click', () => { positions = new Map([...base].map(([id, p]) => [id, {...p}])); fitTo([...visible]); status.textContent = 'Layout reset.'; });
  svg.addEventListener('wheel', ev => { ev.preventDefault(); const p = toUser(ev.clientX, ev.clientY); zoomAt(Math.exp(-ev.deltaY * 0.0015), p.x, p.y); }, {passive: false});

  // Pointer events: one pointer pans (or drags a vertex), two pointers pinch-zoom.
  const pointers = new Map(); let gesture = null;
  svg.addEventListener('pointerdown', ev => {
    svg.setPointerCapture(ev.pointerId);
    pointers.set(ev.pointerId, {x: ev.clientX, y: ev.clientY});
    const id = ev.target.closest?.('.vertex')?.dataset.id;
    if (pointers.size === 2) { const [a, b] = [...pointers.values()]; gesture = {type: 'pinch', d: Math.hypot(a.x - b.x, a.y - b.y)}; return; }
    gesture = {type: id ? 'vertex' : 'pan', id, start: {x: ev.clientX, y: ev.clientY}, last: toUser(ev.clientX, ev.clientY), moved: 0};
  });
  svg.addEventListener('pointermove', ev => {
    if (!pointers.has(ev.pointerId)) {
      if (ev.pointerType === 'mouse') { const id = ev.target.closest?.('.vertex')?.dataset.id ?? null; if (id !== state.focus) setFocus(id); }
      return;
    }
    pointers.set(ev.pointerId, {x: ev.clientX, y: ev.clientY});
    if (gesture?.type === 'pinch' && pointers.size === 2) {
      const [a, b] = [...pointers.values()], d = Math.hypot(a.x - b.x, a.y - b.y), mid = toUser((a.x + b.x) / 2, (a.y + b.y) / 2);
      zoomAt(d / gesture.d, mid.x, mid.y); gesture.d = d; return;
    }
    if (!gesture) return;
    gesture.moved = Math.max(gesture.moved, Math.hypot(ev.clientX - gesture.start.x, ev.clientY - gesture.start.y));
    const p = toUser(ev.clientX, ev.clientY);
    if (gesture.type === 'pan') { view.x += (p.x - gesture.last.x) * view.k; view.y += (p.y - gesture.last.y) * view.k; viewGroup.setAttribute('transform', `translate(${view.x} ${view.y}) scale(${view.k})`); gesture.last = toUser(ev.clientX, ev.clientY); }
    else if (gesture.type === 'vertex' && gesture.moved > 3) {
      const q = positions.get(gesture.id); positions.set(gesture.id, {x: q.x + (p.x - gesture.last.x), y: q.y + (p.y - gesture.last.y)}); gesture.last = p;
      placeAround(gesture.id); if (state.focus === gesture.id) showTip(gesture.id);
    }
  });
  function endPointer(ev) {
    if (!pointers.delete(ev.pointerId)) return;
    const g = gesture; if (pointers.size === 0) gesture = null; else if (g?.type === 'pinch') { gesture = null; return; }
    if (!g || g.type === 'pinch') return;
    if (g.moved <= 3) { if (g.type === 'vertex') select(g.id); else if (state.selected || state.path) { state.pathEnds = null; state.path = null; select(null); } }
    else if (g.type === 'vertex') relax(g.id);
    else scheduleLabels();
  }
  svg.addEventListener('pointerup', endPointer);
  svg.addEventListener('pointercancel', endPointer);
  svg.addEventListener('pointerleave', ev => { if (ev.pointerType === 'mouse' && !pointers.size) setFocus(null); });

  // After a drag, nearby vertices relax a little and stop once settled.
  let relaxing = 0;
  function relax(id) {
    cancelAnimationFrame(relaxing);
    const active = neighbourhood(index, id, 2), pinned = new Set([id]);
    const step = () => { const moved = relaxStep(index, positions, active, pinned); for (const v of active) placeAround(v); return moved; };
    if (reduced.matches) { for (let i = 0; i < 120 && step() > 0.3; i++); scheduleLabels(); return; }
    let frames = 0;
    const frame = () => { if (step() > 0.3 && ++frames < 120) relaxing = requestAnimationFrame(frame); else scheduleLabels(); };
    relaxing = requestAnimationFrame(frame);
  }

  // ---- keyboard ----
  svg.addEventListener('focus', () => { if (!state.focus) { const start = state.selected ?? [...visible].sort((a, b) => index.byId.get(b).degree - index.byId.get(a).degree)[0]; setFocus(start, true); } });
  svg.addEventListener('blur', () => { tip.hidden = true; });
  const DIRS = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]};
  svg.addEventListener('keydown', ev => {
    if (DIRS[ev.key]) {
      ev.preventDefault();
      if (!state.focus) return;
      const next = neighbourInDirection(index, positions, state.focus, ...DIRS[ev.key], visible);
      if (next) setFocus(next, true); else status.textContent = 'No connected concept in that direction.';
    } else if ((ev.key === 'Enter' || ev.key === ' ') && state.focus) { ev.preventDefault(); select(state.focus); }
    else if (ev.key === 'Escape') { state.pathEnds = null; state.path = null; setFocus(null); select(null); }
    else if (ev.key === '+' || ev.key === '=') zoomAt(1.3, vb.w / 2, vb.h / 2);
    else if (ev.key === '-') zoomAt(1 / 1.3, vb.w / 2, vb.h / 2);
  });

  // ---- search ----
  const input = $('graph-search'), results = $('graph-results');
  let matches = [], active = -1;
  function showResults() {
    results.innerHTML = matches.map((v, i) => `<li role="option" id="graph-opt-${i}" data-select="${v.id}" aria-selected="${i === active}">${esc(v.title)} <span>${esc(subjectName(v))}</span></li>`).join('');
    results.hidden = !matches.length; input.setAttribute('aria-expanded', String(!!matches.length));
    if (active >= 0) input.setAttribute('aria-activedescendant', `graph-opt-${active}`); else input.removeAttribute('aria-activedescendant');
  }
  function choose(v) { matches = []; active = -1; showResults(); input.value = v.title; select(v.id, {centre: true}); }
  input.addEventListener('input', () => { matches = search(data, input.value); active = matches.length ? 0 : -1; showResults(); });
  input.addEventListener('keydown', ev => {
    if (ev.key === 'ArrowDown' && matches.length) { ev.preventDefault(); active = (active + 1) % matches.length; showResults(); }
    else if (ev.key === 'ArrowUp' && matches.length) { ev.preventDefault(); active = (active - 1 + matches.length) % matches.length; showResults(); }
    else if (ev.key === 'Enter') { ev.preventDefault(); if (matches[active]) choose(matches[active]); }
    else if (ev.key === 'Escape') { matches = []; active = -1; showResults(); }
  });
  results.addEventListener('pointerdown', ev => { const li = ev.target.closest('[data-select]'); if (li) { ev.preventDefault(); choose(index.byId.get(li.dataset.select)); } });

  // ---- filters, neighbourhood and path ----
  for (const b of document.querySelectorAll('#graph-legend button')) b.addEventListener('click', () => {
    const on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', String(on));
    if (on) filter.subjects.add(b.dataset.subject); else filter.subjects.delete(b.dataset.subject);
    applyVisibility();
  });
  $('graph-difficulty').addEventListener('change', ev => { filter.difficulty = ev.target.value; applyVisibility(); });
  $('graph-edgetype').addEventListener('change', ev => { filter.edges = ev.target.value; applyVisibility(); });
  $('graph-hood').addEventListener('change', ev => { state.hood = Number(ev.target.value); applyVisibility(); if (state.selected && state.hood) fitTo([...visible]); });
  const byName = name => { const n = name.trim().toLowerCase(); return data.vertices.find(v => v.title.toLowerCase() === n || (v.alt ?? []).some(a => a.toLowerCase() === n))?.id ?? search(data, name, 1)[0]?.id; };
  $('graph-path-form').addEventListener('submit', ev => {
    ev.preventDefault();
    const a = byName($('graph-from').value), b = byName($('graph-to').value);
    if (!a || !b) { status.textContent = 'Choose two concepts from the list to find a path.'; return; }
    $('graph-from').value = index.byId.get(a).title; $('graph-to').value = index.byId.get(b).title;
    findPath(a, b);
  });
  $('graph-path-clear').addEventListener('click', () => { $('graph-from').value = ''; $('graph-to').value = ''; state.pathEnds = null; state.path = null; renderPanel(); applyVisibility(); updateUrl(); status.textContent = 'Path cleared.'; });

  // ---- full screen: the graph and its controls; Escape leaves (browser default) ----
  const figure = $('graph-figure'), full = $('graph-fullscreen');
  if (document.fullscreenEnabled && figure.requestFullscreen) {
    full.hidden = false;
    full.addEventListener('click', () => { if (document.fullscreenElement) document.exitFullscreen(); else figure.requestFullscreen().catch(() => { status.textContent = 'Full screen is not available here.'; }); });
    document.addEventListener('fullscreenchange', () => {
      const on = document.fullscreenElement === figure;
      full.textContent = on ? 'Exit full screen' : 'Full screen'; full.setAttribute('aria-pressed', String(on));
      syncBox(); fitTo([...visible]);
    });
  }

  // ---- start: deep link or whole graph ----
  addEventListener('resize', () => { if (syncBox()) fitTo([...visible]); else applyView(); });
  syncBox(); renderPanel(); applyVisibility(); fitTo([...visible]);
  const q = parseQuery(location.search, index);
  if (q.from && q.to) { $('graph-from').value = index.byId.get(q.from).title; $('graph-to').value = index.byId.get(q.to).title; findPath(q.from, q.to); }
  else if (q.concept) select(q.concept, {centre: true});
  else status.textContent = `${data.vertices.length} concepts and ${data.edges.length} connections loaded.`;
}
