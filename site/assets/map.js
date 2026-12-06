// Pure graph helpers also run under Node; DOM enhancement is guarded below.
export function neighborhood(data, id) {
  const groups = {strict: [], recommended: [], leads: [], related: [], applications: [], uses: []};
  const seen = new Set();
  function add(group, edge, target) {
    const key = `${group}:${target}`;
    if (!seen.has(key)) { groups[group].push({id: target, type: edge.type, why: edge.why}); seen.add(key); }
  }
  for (const edge of data.edges) {
    if (edge.from === id) {
      const key = {strict_prerequisite: 'strict', recommended_prerequisite: 'recommended', related: 'related', application: 'applications'}[edge.type];
      if (key) add(key, edge, edge.to);
    }
    if (edge.to === id) {
      if (edge.type === 'strict_prerequisite' || edge.type === 'recommended_prerequisite') add('leads', edge, edge.from);
      if (edge.type === 'related') add('related', edge, edge.from);
      if (edge.type === 'application') add('uses', edge, edge.from);
    }
  }
  for (const list of Object.values(groups)) list.sort((a,b) => a.id.localeCompare(b.id));
  return groups;
}

export function learningPath(data, id) {
  const needs = new Map(data.nodes.map(n => [n.id, []]));
  for (const e of data.edges) if (e.type === 'strict_prerequisite') needs.get(e.from)?.push(e.to);
  if (!needs.has(id)) return [];
  const active = new Set(), done = new Set(), order = [];
  function visit(key) {
    if (active.has(key)) throw new Error('Strict prerequisite cycle');
    if (done.has(key)) return;
    active.add(key);
    for (const target of [...(needs.get(key) || [])].sort()) visit(target);
    active.delete(key); done.add(key); order.push(key);
  }
  visit(id); return order;
}

export function filterNodes(data, query, filter) {
  const terms = query.toLocaleLowerCase().trim().split(/\s+/).filter(Boolean);
  const [kind, value] = filter.split(':');
  const fieldConcepts = new Set(data.edges.filter(e => e.type === 'application' && e.to === value).map(e => e.from));
  return data.nodes.filter(n => terms.every(t => `${n.title} ${n.summary}`.toLocaleLowerCase().includes(t)) &&
    (filter === 'all' || kind === 'category' && n.category === value || kind === 'discipline' && (n.id === value || fieldConcepts.has(n.id))))
    .sort((a,b) => a.title.localeCompare(b.title));
}

if (typeof document !== 'undefined') {
  const status = document.getElementById('map-status');
  fetch(new URL('../math/map/map-data.json', import.meta.url))
    .then(response => { if (!response.ok) throw new Error('Map data unavailable'); return response.json(); })
    .then(data => {
      const byId = new Map(data.nodes.map(n => [n.id, n]));
      const form = document.getElementById('map-form'), search = document.getElementById('map-search');
      const filter = document.getElementById('map-filter'), results = document.getElementById('map-results');
      const selection = document.getElementById('map-selection'), neighbours = document.getElementById('map-neighbours');
      const path = document.getElementById('map-path');
      let selected = '';
      function item(id, why = '') {
        const node = byId.get(id), li = document.createElement('li');
        if (!node) return li;
        const link = document.createElement('a'); link.href = node.url; link.textContent = node.title;
        const explore = document.createElement('button'); explore.type = 'button'; explore.textContent = 'Explore connections';
        explore.setAttribute('aria-label', `Explore connections for ${node.title}`);
        explore.addEventListener('click', () => { selected = id; renderSelection(); save(); selection.focus(); });
        li.append(link, ' ', explore);
        if (why) { const reason = document.createElement('p'); reason.textContent = why; li.append(reason); }
        return li;
      }
      function renderSelection() {
        neighbours.replaceChildren(); path.replaceChildren();
        const node = byId.get(selected);
        selection.textContent = node ? node.title : 'Choose an idea';
        if (!node) return;
        const summary = document.createElement('p'); summary.textContent = node.summary; neighbours.append(summary);
        const groups = neighborhood(data, selected);
        const labels = {strict:'Needs first', recommended:'Helps to know first', leads:'Leads to', related:'Related', applications:'Used in', uses:'Uses these ideas'};
        for (const [key, label] of Object.entries(labels)) {
          const heading = document.createElement('h3'); heading.textContent = label;
          const list = document.createElement('ul');
          for (const edge of groups[key]) list.append(item(edge.id, edge.why || (key === 'leads' ? (edge.type === 'strict_prerequisite' ? 'Needs this idea first.' : 'This idea helps as background.') : '')));
          if (!groups[key].length) { const empty = document.createElement('li'); empty.textContent = 'No connections of this type recorded.'; list.append(empty); }
          neighbours.append(heading,list);
        }
        if (node.kind === 'concept') for (const id of learningPath(data, selected)) path.append(item(id));
        else { const li = document.createElement('li'); li.textContent = 'Choose a concept for a prerequisite path.'; path.append(li); }
      }
      function renderResults() {
        const nodes = filterNodes(data, search.value, filter.value); results.replaceChildren(...nodes.map(n => item(n.id)));
        status.textContent = `${nodes.length} matching ${nodes.length === 1 ? 'idea' : 'ideas'}. ${selected && byId.has(selected) ? `Selected: ${byId.get(selected).title}.` : 'Choose an idea to explore.'}`;
      }
      function save() {
        const url = new URL(location.href); url.searchParams.delete('c'); url.searchParams.delete('q'); url.searchParams.delete('f');
        if (selected) url.searchParams.set('c', selected);
        if (search.value) url.searchParams.set('q', search.value);
        if (filter.value !== 'all') url.searchParams.set('f', filter.value);
        history.replaceState(null, '', url); renderResults();
      }
      function restore() {
        const params = new URLSearchParams(location.search), id = params.get('c'); selected = byId.has(id) ? id : '';
        search.value = params.get('q') || '';
        filter.value = [...filter.options].some(o => o.value === params.get('f')) ? params.get('f') : 'all';
        renderResults(); renderSelection();
      }
      form.addEventListener('submit', event => event.preventDefault());
      search.addEventListener('input', save); filter.addEventListener('change', save);
      form.addEventListener('reset', event => { event.preventDefault(); search.value = ''; filter.value = 'all'; save(); });
      addEventListener('popstate', restore);
      restore(); document.getElementById('map-tools').hidden = false;
      document.getElementById('map-fallback').hidden = true;
    })
    .catch(() => { status.textContent = 'Interactive map unavailable. All direct connections remain in the list below.'; });
}
