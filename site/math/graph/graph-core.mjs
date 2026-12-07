// Pure helpers for the concept graph: no DOM, importable under Node for tests.
export const PREREQ = new Set(['strict_prerequisite', 'recommended_prerequisite']);
export const EDGE_MODES = ['all', 'prerequisites', 'related'];

/** Index vertices and edges: adjacency ignoring direction, plus the typed lists for the panel. */
/** "1 step", "2 steps": a count with its noun, singular only for exactly one. */
export function countOf(n, one, many = `${one}s`) {
  return `${n} ${n === 1 ? one : many}`;
}

/**
 * Where a label of width `w` should start so it stays inside [min, max]: to the right of a dot at
 * `cx` with radius `r` if it fits, otherwise to the left, and clamped into the range as a last resort.
 */
export function labelStart(cx, r, w, gap, min, max) {
  let start = cx + r + gap;
  if (start + w > max) start = cx - r - gap - w;
  return Math.max(min, Math.min(start, max - w));
}

export function buildIndex(data) {
  const byId = new Map(data.vertices.map(v => [v.id, v]));
  const adjacent = new Map(data.vertices.map(v => [v.id, []]));
  const lists = new Map(data.vertices.map(v => [v.id, {needs: [], helps: [], leads: [], related: []}]));
  for (const e of data.edges) {
    if (!byId.has(e.from) || !byId.has(e.to)) throw new Error(`Edge endpoint missing: ${e.from} ${e.to}`);
    adjacent.get(e.from).push({id: e.to, edge: e});
    adjacent.get(e.to).push({id: e.from, edge: e});
    if (e.type === 'strict_prerequisite') { lists.get(e.to).needs.push(e.from); lists.get(e.from).leads.push(e.to); }
    else if (e.type === 'recommended_prerequisite') { lists.get(e.to).helps.push(e.from); lists.get(e.from).leads.push(e.to); }
    else { lists.get(e.from).related.push(e.to); lists.get(e.to).related.push(e.from); }
  }
  const byTitle = (a, b) => byId.get(a).title.localeCompare(byId.get(b).title) || a.localeCompare(b);
  for (const list of adjacent.values()) list.sort((a, b) => a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
  for (const l of lists.values()) for (const key of Object.keys(l)) l[key] = [...new Set(l[key])].sort(byTitle);
  return {byId, adjacent, lists};
}

/** Filter state: subjects shown, difficulty ('all' or one level) and edge mode. */
export function createFilter(data, state = {}) {
  return {
    subjects: new Set(state.subjects ?? data.subjects.map(s => s.id)),
    difficulty: state.difficulty ?? 'all',
    edges: EDGE_MODES.includes(state.edges) ? state.edges : 'all',
  };
}
export function vertexVisible(filter, v) {
  return filter.subjects.has(v.category) && (filter.difficulty === 'all' || v.difficulty === filter.difficulty);
}
export function edgeTypeVisible(filter, edge) {
  return filter.edges === 'all' || (filter.edges === 'prerequisites') === PREREQ.has(edge.type);
}
export function edgeVisible(index, filter, edge) {
  return edgeTypeVisible(filter, edge) && vertexVisible(filter, index.byId.get(edge.from)) && vertexVisible(filter, index.byId.get(edge.to));
}

/** Vertices within `steps` edges of `id`, ignoring direction, using only edges allowed by `filter`. */
export function neighbourhood(index, id, steps, filter = null) {
  const seen = new Set([id]);
  if (!index.byId.has(id)) return new Set();
  let frontier = [id];
  for (let s = 0; s < steps; s++) {
    const next = [];
    for (const v of frontier) for (const n of index.adjacent.get(v)) {
      if (seen.has(n.id) || (filter && !edgeVisible(index, filter, n.edge))) continue;
      seen.add(n.id); next.push(n.id);
    }
    frontier = next;
  }
  return seen;
}

/** Shortest path ignoring direction (BFS, neighbours in id order); null when not connected. */
export function shortestPath(index, from, to, filter = null) {
  if (!index.byId.has(from) || !index.byId.has(to)) return null;
  const prev = new Map([[from, null]]), queue = [from];
  for (let head = 0; head < queue.length; head++) {
    const v = queue[head];
    if (v === to) { const path = []; for (let x = v; x !== null; x = prev.get(x)) path.push(x); return path.reverse(); }
    for (const n of index.adjacent.get(v)) {
      if (prev.has(n.id) || (filter && !edgeVisible(index, filter, n.edge))) continue;
      prev.set(n.id, v); queue.push(n.id);
    }
  }
  return null;
}

const fold = s => s.normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
/** Search titles and alternative names: exact title, then title prefix, then word prefix, then substring. */
export function search(data, query, limit = 8) {
  const q = fold(query.trim());
  if (!q) return [];
  const scored = [];
  for (const v of data.vertices) {
    let best = Infinity;
    for (const [i, name] of [v.title, ...(v.alt ?? [])].entries()) {
      const n = fold(name), penalty = i ? 0.5 : 0;
      const score = n === q ? 0 : n.startsWith(q) ? 1 : n.split(/[\s\-–(),]+/).some(w => w.startsWith(q)) ? 2 : n.includes(q) ? 3 : Infinity;
      best = Math.min(best, score + penalty);
    }
    if (best < Infinity) scored.push([best, v]);
  }
  scored.sort((a, b) => a[0] - b[0] || a[1].title.localeCompare(b[1].title));
  return scored.slice(0, limit).map(([, v]) => v);
}

/** Deep-link state from a query string: ?concept=<id> or ?from=<id>&to=<id>. Unknown ids are dropped. */
export function parseQuery(search, index) {
  const p = new URLSearchParams(search), ok = id => id && index.byId.has(id) ? id : null;
  const from = ok(p.get('from')), to = ok(p.get('to'));
  if (from && to) return {from, to, concept: null};
  return {concept: ok(p.get('concept')), from: null, to: null};
}
export function toQuery(state) {
  const p = new URLSearchParams();
  if (state.from && state.to) { p.set('from', state.from); p.set('to', state.to); }
  else if (state.concept) p.set('concept', state.concept);
  const s = p.toString();
  return s ? '?' + s : '';
}

/** The neighbour of `id` best matching an arrow direction (dx, dy), among `allowed` ids. */
export function neighbourInDirection(index, positions, id, dx, dy, allowed = null) {
  const here = positions.get(id); let best = null, bestScore = -Infinity;
  for (const n of index.adjacent.get(id) ?? []) {
    if (allowed && !allowed.has(n.id)) continue;
    const p = positions.get(n.id), vx = p.x - here.x, vy = p.y - here.y, len = Math.hypot(vx, vy) || 1;
    const cos = (vx * dx + vy * dy) / len;
    if (cos > 0.2 && cos - len / 5000 > bestScore) { bestScore = cos - len / 5000; best = n.id; }
  }
  return best;
}

/**
 * Light local relaxation after a drag: springs along edges toward `rest` length and short-range
 * repulsion, for vertices near the moved one. Returns the largest move this step, so callers
 * stop when it settles. `pinned` vertices do not move.
 */
export function relaxStep(index, positions, active, pinned, rest = 60) {
  const force = new Map([...active].map(id => [id, {x: 0, y: 0}]));
  for (const id of active) {
    const p = positions.get(id), f = force.get(id);
    for (const n of index.adjacent.get(id)) {
      const q = positions.get(n.id), dx = q.x - p.x, dy = q.y - p.y, d = Math.hypot(dx, dy) || 0.01;
      const k = 0.08 * (d - rest) / d; f.x += dx * k; f.y += dy * k;
    }
    for (const other of active) {
      if (other === id) continue;
      const q = positions.get(other), dx = p.x - q.x, dy = p.y - q.y, d2 = dx * dx + dy * dy || 0.01;
      if (d2 < rest * rest) { const k = 0.6 * rest / d2; f.x += dx * k; f.y += dy * k; }
    }
  }
  let largest = 0;
  for (const [id, f] of force) {
    if (pinned.has(id)) continue;
    const len = Math.hypot(f.x, f.y), s = len > 8 ? 8 / len : 1, p = positions.get(id);
    positions.set(id, {x: p.x + f.x * s, y: p.y + f.y * s});
    largest = Math.max(largest, len * s);
  }
  return largest;
}
