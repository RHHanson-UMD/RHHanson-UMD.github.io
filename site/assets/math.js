import {project, bayes, convolve, quadraticDescent, complexOperation, unitPhasor} from './vendor/learning-core/foundations.js';
import {isClique} from './vendor/learning-core/graph.js';
import {evaluateSubsetSum, FORMULAS, NUMBERS, TARGET} from './vendor/learning-core/subset-sum.js';

const filters = document.getElementById('concept-filters');
if (filters) {
  const search = document.getElementById('concept-search');
  const category = document.getElementById('concept-category');
  const course = document.getElementById('concept-course');
  const interactive = document.getElementById('concept-interactive');
  const params = new URLSearchParams(location.search);
  search.value = params.get('q') || '';
  for (const [control, key] of [[category, 'category'], [course, 'course']]) {
    const value = params.get(key);
    if ([...control.options].some(o => o.value === value)) control.value = value;
  }
  interactive.checked = params.get('interactive') === '1';
  function update() {
    const terms = search.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let count = 0;
    document.querySelectorAll('[data-concept]').forEach(card => {
      const visible = terms.every(t => card.dataset.search.includes(t)) &&
        (category.value === 'all' || card.dataset.categories.split(' ').includes(category.value)) &&
        (course.value === 'all' || card.dataset.courses.split(' ').includes(course.value)) &&
        (!interactive.checked || card.dataset.demo === 'true');
      card.hidden = !visible;
      count += Number(visible);
    });
    document.getElementById('concept-count').textContent = `${count} concept${count === 1 ? '' : 's'}`;
    document.getElementById('concept-empty').hidden = count > 0;
    const state = new URLSearchParams();
    if (search.value) state.set('q', search.value);
    if (category.value !== 'all') state.set('category', category.value);
    if (course.value !== 'all') state.set('course', course.value);
    if (interactive.checked) state.set('interactive', '1');
    history.replaceState(null, '', location.pathname + (state.size ? '?' + state : '') + location.hash);
  }
  filters.addEventListener('submit', e => e.preventDefault());
  filters.addEventListener('input', update);
  filters.addEventListener('change', update);
  filters.addEventListener('reset', e => {
    e.preventDefault();
    // Reset is explicit: discard URL-provided initial values too.
    search.value = ''; category.value = 'all'; course.value = 'all'; interactive.checked = false;
    update();
  });
  update();
}

const relationshipSearch = document.getElementById('relationship-search');
relationshipSearch?.addEventListener('input', () => {
  let count = 0;
  const terms = relationshipSearch.value.toLowerCase().replaceAll('_', ' ').trim().split(/\s+/).filter(Boolean);
  document.querySelectorAll('[data-relationship]').forEach(row => {
    row.hidden = !terms.every(term => row.dataset.search.includes(term));
    count += Number(!row.hidden);
  });
  document.getElementById('relationship-empty').hidden = count > 0;
});

const demo = document.querySelector('section[data-demo]');
if (demo) {
  const controls = document.getElementById('demo-controls');
  const visual = document.getElementById('demo-visual');
  const result = document.getElementById('demo-result');
  const kind = demo.dataset.demo;
  const fmt = n => Number(n.toFixed(6)).toString();
  const list = values => `[${values.map(fmt).join(', ')}]`;
  const number = (id, label, value, min, max, step = 1) => `<label>${label}<input id="${id}" type="number" value="${value}" min="${min}" max="${max}" step="${step}" required></label>`;
  const read = id => {
    const input = document.getElementById(id);
    if (!input.checkValidity() || input.value.trim() === '') throw new Error('Enter values within the labelled input limits.');
    return input.valueAsNumber;
  };
  const plot = (points, label) => {
    const bound = Math.max(1, ...points.flat().map(Math.abs));
    const xy = ([x, y]) => `${250 + 210 * x / bound},${155 - 125 * y / bound}`;
    return `<svg viewBox="0 0 500 310" role="img" aria-label="${label}"><path d="M20 155H480M250 15V295" stroke="var(--line)"/><polyline points="${points.map(xy).join(' ')}" stroke="var(--mint)" fill="none" stroke-width="3"/>${points.map((p, i) => { const [x,y] = xy(p).split(','); return `<circle cx="${x}" cy="${y}" r="5" fill="var(--mint)"/><text x="${Number(x)+9}" y="${Number(y)-9}">${i}</text>`; }).join('')}</svg>`;
  };
  const table = (head, rows) => `<div class="demo-table"><table><thead><tr>${head.map(x => `<th scope="col">${x}</th>`).join('')}</tr></thead><tbody>${rows.map(row => `<tr>${row.map(x => `<td>${x}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  const complex = ([re, im]) => `${fmt(re)} ${im < 0 && Number(fmt(im)) ? '−' : '+'} ${fmt(Math.abs(im))}i`;
  const complexControls = () => `<fieldset><legend>Euler’s formula</legend>
    ${number('angle', 'Angle (degrees)', 90, -360, 360, 1)}
    </fieldset><fieldset><legend>Rectangular arithmetic (component values −10 to 10)</legend>
    ${number('z-real', 'z real', 2, -10, 10, 0.1)}
    ${number('z-imaginary', 'z imaginary', 3, -10, 10, 0.1)}
    ${number('w-real', 'w real', 1, -10, 10, 0.1)}
    ${number('w-imaginary', 'w imaginary', -2, -10, 10, 0.1)}
    <label>Operation<select id="complex-operation">
      <option value="add">z + w</option><option value="subtract">z − w</option>
      <option value="multiply" selected>z × w</option><option value="divide">z ÷ w</option>
    </select></label></fieldset>`;

  function renderComplex() {
    const degrees = read('angle');
    const radians = degrees * Math.PI / 180;
    const [real, imaginary] = unitPhasor(radians);
    const x = 160 + 100 * real;
    const y = 145 - 100 * imaginary;
    visual.innerHTML = `<svg viewBox="0 0 320 290" role="img" aria-label="Unit circle, with the radius and its projections onto the real and imaginary axes">
      <circle cx="160" cy="145" r="100" fill="none" stroke="var(--muted)"/>
      <path d="M40 145H280M160 265V25" stroke="var(--muted)"/>
      <path d="M${x} 145V${y}H160" fill="none" stroke="var(--muted)" stroke-dasharray="5 4"/>
      <line x1="160" y1="145" x2="${x}" y2="${y}" stroke="var(--mint)" stroke-width="3"/>
      <circle cx="${x}" cy="${y}" r="5" fill="var(--mint)"/>
      <text x="249" y="173">Real</text><text x="171" y="24">Imaginary</text>
    </svg>`;
    const euler = `${degrees}° × π/180 ≈ ${fmt(radians)} rad. cos θ = ${fmt(real)}, sin θ = ${fmt(imaginary)}. exp(iθ) ≈ ${complex([real, imaginary])}, magnitude ≈ ${fmt(Math.hypot(real, imaginary))}.`;
    result.textContent = euler;
    const z = [read('z-real'), read('z-imaginary')];
    const w = [read('w-real'), read('w-imaginary')];
    const operation = document.getElementById('complex-operation');
    const value = complexOperation(operation.value, z, w);
    const [a, b] = z;
    const [c, d] = w;
    const steps = {
      add: `Real: ${fmt(a)} + (${fmt(c)}). Imaginary: ${fmt(b)} + (${fmt(d)}).`,
      subtract: `Real: ${fmt(a)} − (${fmt(c)}). Imaginary: ${fmt(b)} − (${fmt(d)}).`,
      multiply: `ac = ${fmt(a*c)}, bd = ${fmt(b*d)}, ad = ${fmt(a*d)}, bc = ${fmt(b*c)}. Combine as (ac − bd) + (ad + bc)i.`,
      divide: `Multiply by the conjugate ${complex([c, -d])}. Real numerator: ${fmt(a*c+b*d)}. Imaginary numerator: ${fmt(b*c-a*d)}. Denominator: ${fmt(c*c+d*d)}.`,
    };
    result.textContent = `${euler} ${operation.selectedOptions[0].text} ≈ ${complex(value)}. ${steps[operation.value]}`;
  }

  const initial = {
    'complex-euler': complexControls,
    projection: () => `<fieldset><legend>Real vectors in two dimensions (−10 to 10)</legend>${number('ux','u x',5,-10,10,0.1)}${number('uy','u y',0,-10,10,0.1)}${number('vx','v x',3,-10,10,0.1)}${number('vy','v y',4,-10,10,0.1)}</fieldset>`,
    bayes: () => `<fieldset><legend>Probabilities (0 to 1)</legend>${number('prior','Prior P(A)',0.1,0,1,0.01)}${number('likelihood','P(B | A)',0.9,0,1,0.01)}${number('false-positive','P(B | not A)',0.2,0,1,0.01)}</fieldset>`,
    convolution: () => '<p>Enter 1–12 comma-separated real samples per sequence, each between −100 and 100. Indices begin at zero.</p><label>x<input type="text" id="sequence-x" value="1,2,3"></label><label>h<input type="text" id="sequence-h" value="1,-1"></label>',
    descent: () => `<p>Model: f(x) = x²/2. Observe 12 updates. The plot is normalized to the largest magnitude; the table preserves actual values.</p>${number('initial','Starting x',8,-10,10,0.1)}${number('rate','Step size α',0.5,0,3,0.1)}`,
    clique: () => '<fieldset><legend>Select vertices (edges: AB, AC, BC, CD)</legend>'+['A','B','C','D'].map(v => `<label><input type="checkbox" value="${v}" ${v !== 'D' ? 'checked' : ''}>${v}</label>`).join('')+'</fieldset>',
    'subset-sum': () => '<p>Fixed formula: '+FORMULAS.map((f,i) => `C${i+1}: (${f})`).join('; ')+'</p><fieldset><legend>Assignment (checked = true)</legend>'+[1,2,3].map(i => `<label><input type="checkbox" id="x${i}" ${i===3?'checked':''}>x${i}</label>`).join('')+'</fieldset>'
  };
  function render() {
    visual.replaceChildren();
    result.classList.remove('error');
    result.textContent = '';
    try {
      if (kind === 'complex-euler') {
        renderComplex();
      } else if (kind === 'projection') {
        const u = [read('ux'), read('uy')], v = [read('vx'), read('vy')];
        const r = project(u,v);
        visual.innerHTML = plot([[0,0], u, r.projection, [0,0], v], 'Vector construction: 0 origin, 1 input u, 2 projection, 3 origin, 4 direction v');
        result.textContent = `Coefficient = ${fmt(r.coefficient)}. Projection = ${list(r.projection)}. Residual = ${list(r.residual)}. Residual · v = ${fmt(r.residual.reduce((s,x,i)=>s+x*v[i],0))}.`;
      } else if (kind === 'bayes') {
        const r = bayes(read('prior'), read('likelihood'), read('false-positive'));
        result.textContent = `P(A ∩ B) = ${fmt(r.joint)}; P(B) = ${fmt(r.evidence)}; posterior P(A | B) = ${fmt(r.posterior)}. Expected counts per 1000: ${fmt(1000*r.joint)} with both A and B, ${fmt(1000*r.evidence)} with B.`;
      } else if (kind === 'convolution') {
        const sequence = id => {
          const parts = document.getElementById(id).value.split(',');
          if (parts.length > 12 || parts.some(p => !p.trim() || !Number.isFinite(Number(p)) || Math.abs(Number(p)) > 100)) throw new Error('Use 1–12 comma-separated finite samples between −100 and 100.');
          return parts.map(Number);
        };
        const x = sequence('sequence-x'), h = sequence('sequence-h'), y = convolve(x,h);
        visual.innerHTML = table(['n','Nonzero-support products x[k] · h[n−k]','y[n]'], y.map((value,n)=>[n, x.map((a,k)=>n-k>=0&&n-k<h.length?`${fmt(a)} × ${fmt(h[n-k])}`:null).filter(Boolean).join(' + '),fmt(value)]));
        result.textContent = `Full convolution y = ${list(y)}. Output length = ${y.length}.`;
      } else if (kind === 'descent') {
        const rate = read('rate');
        const values = quadraticDescent(read('initial'),rate,12);
        visual.innerHTML = plot(values.map((v,k)=>[k,v]), 'Iterate trajectory: horizontal iteration index, vertical x value; exact values in the table') + table(['k','x_k','f(x_k)'], values.map((x,k)=>[k,fmt(x),fmt(x*x/2)]));
        result.textContent = `Multiplier 1 − α = ${fmt(1-rate)}. ` + (rate===0?'No update.':rate<2?'Converges to zero.':rate===2?'Nonzero starting points oscillate without shrinking.':'Nonzero starting points diverge in magnitude.');
      } else if (kind === 'clique') {
        const vertices = ['A','B','C','D'], edges = [['A','B'],['A','C'],['B','C'],['C','D']];
        const selected = [...controls.querySelectorAll('input:checked')].map(x=>x.value);
        const pairs = selected.flatMap((a,i)=>selected.slice(i+1).map(b=>[a,b]));
        const has = (a,b)=>edges.some(([u,v])=>(a===u&&b===v)||(a===v&&b===u));
        const positions = {A:[90,70],B:[300,70],C:[195,220],D:[420,220]};
        visual.innerHTML = `<svg viewBox="0 0 500 290" role="img" aria-label="Graph with edges AB, AC, BC, CD">${edges.map(([a,b])=>`<line x1="${positions[a][0]}" y1="${positions[a][1]}" x2="${positions[b][0]}" y2="${positions[b][1]}" stroke="var(--muted)" stroke-width="2"/>`).join('')}${vertices.map(v=>`<circle cx="${positions[v][0]}" cy="${positions[v][1]}" r="24" fill="${selected.includes(v)?'var(--mint)':'var(--surface2)'}"/><text x="${positions[v][0]+30}" y="${positions[v][1]+5}">${v}</text>`).join('')}</svg>` + table(['Pair','Edge present?'], pairs.map(([a,b])=>[a+b,has(a,b)?'Yes':'No']));
        result.textContent = `{${selected.join(', ')}} ${isClique(vertices,edges,selected)?'is':'is not'} a clique. ${pairs.length} unordered pairs checked.${pairs.length===0?' The condition is vacuously true.':''}`;
      } else if (kind === 'subset-sum') {
        const r = evaluateSubsetSum([1,2,3].map(i=>Number(document.getElementById(`x${i}`).checked)));
        visual.innerHTML = table(['Row','Digits','Selected?'], NUMBERS.map(row=>[row.label,row.digits,r.selectedLabels.includes(row.label)?'Yes':'No']));
        result.textContent = `Clause counts: ${list(r.clauseCounts)}. Clause truth values: ${r.clauses.join(', ')}. Digit sum: ${r.digits.join('')}; target: ${TARGET}. Formula ${r.formulaSatisfied?'satisfied':'not satisfied'}; target ${r.matchesTarget?'reached':'not reached'}.`;
      }
    } catch (error) {
      result.classList.add('error');
      result.append(result.textContent ? ` ${error.message}` : error.message);
    }
  }
  function reset() { controls.innerHTML = initial[kind](); render(); }
  controls.addEventListener('input', render);
  document.getElementById('demo-reset').addEventListener('click', reset);
  reset();
}
