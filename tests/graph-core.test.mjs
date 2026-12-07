import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {buildIndex, createFilter, vertexVisible, edgeVisible, neighbourhood, shortestPath, search, parseQuery, toQuery,
  neighbourInDirection, relaxStep, countOf, labelStart} from '../site/math/graph/graph-core.mjs';

// a -> b -> c (prerequisites), c ~ d (related), e isolated
const fixture = {
  subjects: [{id: 'alg', name: 'Algebra', slot: 0, count: 3}, {id: 'cal', name: 'Calculus', slot: 1, count: 2}],
  vertices: [
    {id: 'a', title: 'Alpha', category: 'alg', difficulty: 'introductory', degree: 1, alt: ['First letter'], x: 0, y: 0},
    {id: 'b', title: 'Beta', category: 'alg', difficulty: 'introductory', degree: 2, alt: [], x: 100, y: 0},
    {id: 'c', title: 'Gamma', category: 'cal', difficulty: 'intermediate', degree: 2, alt: [], x: 200, y: 0},
    {id: 'd', title: 'Delta', category: 'cal', difficulty: 'intermediate', degree: 1, alt: [], x: 200, y: 100},
    {id: 'e', title: 'Epsilon', category: 'alg', difficulty: 'advanced', degree: 0, alt: [], x: 400, y: 400},
  ],
  edges: [
    {from: 'a', to: 'b', type: 'strict_prerequisite'},
    {from: 'b', to: 'c', type: 'recommended_prerequisite'},
    {from: 'c', to: 'd', type: 'related'},
  ],
};
const index = buildIndex(fixture);

test('index builds typed lists for the panel', () => {
  assert.deepEqual(index.lists.get('b'), {needs: ['a'], helps: [], leads: ['c'], related: []});
  assert.deepEqual(index.lists.get('c'), {needs: [], helps: ['b'], leads: [], related: ['d']});
  assert.deepEqual(index.lists.get('d').related, ['c']);
  assert.throws(() => buildIndex({...fixture, edges: [{from: 'a', to: 'zz', type: 'related'}]}));
});

test('neighbourhood: steps and edge-type filtering, ignoring direction', () => {
  assert.deepEqual([...neighbourhood(index, 'b', 1)].sort(), ['a', 'b', 'c']);
  assert.deepEqual([...neighbourhood(index, 'b', 2)].sort(), ['a', 'b', 'c', 'd']);
  const prereqOnly = createFilter(fixture, {edges: 'prerequisites'});
  assert.deepEqual([...neighbourhood(index, 'b', 2, prereqOnly)].sort(), ['a', 'b', 'c']);
  const relatedOnly = createFilter(fixture, {edges: 'related'});
  assert.deepEqual([...neighbourhood(index, 'c', 2, relatedOnly)].sort(), ['c', 'd']);
  assert.equal(neighbourhood(index, 'missing', 1).size, 0);
});

test('BFS path ignores direction, respects filters and reports no connection', () => {
  assert.deepEqual(shortestPath(index, 'd', 'a'), ['d', 'c', 'b', 'a']);
  assert.deepEqual(shortestPath(index, 'a', 'a'), ['a']);
  assert.equal(shortestPath(index, 'a', 'e'), null);
  assert.equal(shortestPath(index, 'a', 'd', createFilter(fixture, {edges: 'prerequisites'})), null);
  assert.equal(shortestPath(index, 'a', 'nope'), null);
});

test('filter state: subjects, difficulty and edge mode', () => {
  const f = createFilter(fixture);
  assert.deepEqual([...f.subjects], ['alg', 'cal']);
  assert.equal(f.difficulty, 'all'); assert.equal(f.edges, 'all');
  assert.equal(createFilter(fixture, {edges: 'bogus'}).edges, 'all');
  f.subjects.delete('cal');
  assert.equal(vertexVisible(f, index.byId.get('c')), false);
  assert.equal(edgeVisible(index, f, fixture.edges[1]), false);
  assert.equal(edgeVisible(index, f, fixture.edges[0]), true);
  const g = createFilter(fixture, {difficulty: 'introductory', edges: 'related'});
  assert.equal(vertexVisible(g, index.byId.get('e')), false);
  assert.equal(edgeVisible(index, g, fixture.edges[0]), false);
});

test('search matches titles and alternative names, best first', () => {
  assert.deepEqual(search(fixture, 'gam').map(v => v.id), ['c']);
  assert.deepEqual(search(fixture, 'first').map(v => v.id), ['a']);
  assert.deepEqual(search(fixture, 'ta').map(v => v.id), ['b', 'd']);
  assert.deepEqual(search(fixture, '  '), []);
});

test('deep-link state round-trips and drops unknown ids', () => {
  assert.deepEqual(parseQuery('?concept=b', index), {concept: 'b', from: null, to: null});
  assert.deepEqual(parseQuery('?from=a&to=d', index), {from: 'a', to: 'd', concept: null});
  assert.deepEqual(parseQuery('?concept=zzz', index), {concept: null, from: null, to: null});
  assert.equal(toQuery({from: 'a', to: 'd'}), '?from=a&to=d');
  assert.equal(toQuery({concept: 'b'}), '?concept=b');
  assert.equal(toQuery({}), '');
});

test('arrow keys pick the neighbour in that direction', () => {
  const pos = new Map(fixture.vertices.map(v => [v.id, {x: v.x, y: v.y}]));
  assert.equal(neighbourInDirection(index, pos, 'b', 1, 0), 'c');
  assert.equal(neighbourInDirection(index, pos, 'b', -1, 0), 'a');
  assert.equal(neighbourInDirection(index, pos, 'c', 0, 1), 'd');
  assert.equal(neighbourInDirection(index, pos, 'b', 0, -1), null);
});

test('relaxation settles and never moves pinned vertices', () => {
  const pos = new Map(fixture.vertices.map(v => [v.id, {x: v.x, y: v.y}]));
  pos.set('b', {x: 600, y: 600});
  const active = new Set(['a', 'b', 'c', 'd']), pinned = new Set(['b']);
  let moved = Infinity, steps = 0;
  while (moved > 0.3 && steps < 500) { moved = relaxStep(index, pos, active, pinned); steps++; }
  assert.ok(steps < 500, 'relaxation settles');
  assert.deepEqual(pos.get('b'), {x: 600, y: 600});
  assert.ok(Math.hypot(pos.get('a').x - 600, pos.get('a').y - 600) < 200);
});

test('generated graph data is consistent', () => {
  const data = JSON.parse(readFileSync(new URL('../site/math/graph/graph-data.json', import.meta.url), 'utf8'));
  const i = buildIndex(data);
  assert.equal(i.byId.size, data.vertices.length);
  assert.equal(data.subjects.length, 16);
  for (const v of data.vertices) assert.equal(i.adjacent.get(v.id).length, v.degree, v.id);
});

test('counts are pluralised properly', () => {
  assert.equal(countOf(1, 'step'), '1 step');
  assert.equal(countOf(0, 'step'), '0 steps');
  assert.equal(countOf(2, 'step'), '2 steps');
  assert.equal(countOf(1, 'match', 'matches'), '1 match');
  assert.equal(countOf(3, 'match', 'matches'), '3 matches');
});

test('labels stay inside the view: right of the dot, flipped left, or clamped', () => {
  // room on the right: starts just right of the dot
  assert.equal(labelStart(100, 5, 50, 3, 0, 1000), 108);
  // near the right edge: flips to end just left of the dot
  assert.equal(labelStart(980, 5, 50, 3, 0, 1000), 922);
  // dot partly off the left edge: the label is pulled inside rather than cut off
  assert.equal(labelStart(-20, 5, 50, 3, 0, 1000), 0);
  // too wide for either side: clamped so it starts at the left edge of the view
  assert.equal(labelStart(500, 5, 2000, 3, 0, 1000), 0);
  for (const cx of [-50, 0, 10, 500, 990, 1050]) {
    const s = labelStart(cx, 6, 120, 3, 4, 996);
    assert.ok(s >= 4 && s + 120 <= 996, `cx ${cx}`);
  }
});
