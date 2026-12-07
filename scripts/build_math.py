"""Generate the mathematical reference section within the existing Pages artifact."""
from html import escape as e
import json
from pathlib import Path
import posixpath
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
DEMOS = {'projection', 'bayes', 'convolution', 'clique', 'subset-sum', 'descent', 'complex-euler'}
RELATIONS = {'strict_prerequisite', 'recommended_prerequisite', 'related', 'generalization',
             'special_case', 'equivalent', 'application', 'computational_method'}


def prerequisites(concept):
    return [r['target'] for r in concept['relationships'] if r['type'] == 'strict_prerequisite']


def load_catalog():
    data = json.loads((ROOT / 'content/math-concepts.json').read_text(encoding='utf-8'))
    categories = {c['id']: c for c in data['categories']}
    concepts = {c['id']: c for c in data['concepts']}
    courses = {c['id'] for c in json.loads((ROOT / 'content/courses.json').read_text())}
    for key in ('categories', 'concepts'):
        if len({c['id'] for c in data[key]}) != len(data[key]):
            raise ValueError(f'Duplicate {key} identifier')
        for item in data[key]:
            if not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', item['id']):
                raise ValueError('Unsafe math path')
    for c in concepts.values():
        for field in ('secondary_categories', 'alternative_names', 'abbreviations', 'notation', 'tags', 'courses', 'demonstrations'):
            if not isinstance(c[field], list) or any(not isinstance(x, str) or not x for x in c[field]):
                raise ValueError(f'{c["id"]}: invalid {field}')
        if c['url'] != f'/math/{c["id"]}/' or c['difficulty'] not in {'introductory', 'intermediate', 'advanced'}:
            raise ValueError('Invalid canonical URL or difficulty')
        if c['publication_status'] not in {'planned', 'draft', 'published'} or c['verification_status'] not in {'unverified', 'cross_checked', 'verified', 'disputed'}:
            raise ValueError('Invalid publication or verification status')
        if c['category'] not in categories or not set(c['secondary_categories']) <= categories.keys():
            raise ValueError('Invalid category association')
        if not isinstance(c['relationships'], list):
            raise ValueError('Invalid relationships')
        for relation in c['relationships']:
            if relation['type'] not in RELATIONS or relation['target'] not in concepts or relation['target'] == c['id']:
                raise ValueError('Invalid typed relationship')
        if not set(c['courses']) <= courses or c['demonstrations'] != ([c['demo']] if c['demo'] else []):
            raise ValueError('Invalid course or demonstration metadata')
        if c['engine'] is not None and c['engine'] not in {'project','bayes','convolve','quadraticDescent','isClique','evaluateSubsetSum','unitPhasor'}:
            raise ValueError('Unknown engine')
        for ref in c['references']:
            if not ref['title'] or not ref['url'].startswith('https://') or not ref['role']:
                raise ValueError('Invalid reference')
        if c['publication_status'] == 'planned':
            if c['last_verified'] is not None or c['verification_status'] != 'unverified':
                raise ValueError('Planned concepts must not claim verification')
            continue
        if not c['references'] or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', c['last_verified'] or ''):
            raise ValueError('Implemented concepts need references and a verification date')
        for field in ('title', 'summary', 'definition', 'formula', 'example', 'pitfall', 'question', 'answer', 'verification'):
            if not isinstance(c[field], str) or not c[field].strip():
                raise ValueError(f'{c["id"]}: missing {field}')
        if c['category'] not in categories or c['demo'] not in DEMOS | {None}:
            raise ValueError(f'{c["id"]}: unknown category or demonstration')
        for field in ('assumptions', 'derivation'):
            if not isinstance(c[field], list) or any(not isinstance(v, str) or not v for v in c[field]):
                raise ValueError(f'{c["id"]}: invalid {field}')
        if not c['assumptions'] or not c['derivation']:
            raise ValueError('Assumptions and reasoning are required')
        if not set(c['courses']) <= courses:
            raise ValueError('Unknown course')
    def visit(slug, path):
        if slug in path:
            raise ValueError('Cyclic prerequisites')
        for target in prerequisites(concepts[slug]):
            visit(target, path | {slug})
    for slug in concepts:
        visit(slug, set())
    return data


# The Math Concepts sub-menu, under the header on every page in math/ (and nowhere else): the same bar as the course
# sites' study tools. A link is current only on its own page, so concept, category and track pages mark nothing.
MATH_MENU = [('All concepts', 'math/'), ('Knowledge map', 'math/map/'), ('Concept graph', 'math/graph/'),
             ('Learning tracks', 'math/tracks/'), ('Mathematical conventions', 'math/conventions/'),
             ('Concept relationships', 'math/relationships/')]


def math_menu(path):
    here = posixpath.dirname(path)
    def link(label, target):
        rel = posixpath.relpath(target.rstrip('/'), here)
        href = './' if rel == '.' else (rel if rel.startswith('..') else './' + rel) + '/'
        current = ' aria-current="page"' if path == target + 'index.html' else ''
        return f'<a href="{href}"{current}>{e(label)}</a>'
    return '<nav class="study-tools container" aria-label="Math Concepts">' + ''.join(link(*x) for x in MATH_MENU) + '</nav>'


def build_math(home):
    data = load_catalog()
    from build_tracks import load_tracks, concept_tracks, build_tracks
    tracks = load_tracks(data)
    all_concepts = {c['id']: c for c in data['concepts']}
    concepts = {slug:c for slug,c in all_concepts.items() if c['publication_status'] != 'planned'}
    categories = {c['id']: c for c in data['categories']}
    header = re.search(r'<header\b.*?</header>', home, re.S).group()
    footer = re.search(r'<footer>.*?</footer>', home, re.S).group()

    def page(path, title, description, body, extra_head=""):
        depth = len(Path(path).parts) - 1
        menu = math_menu(path)
        base = '../' * depth
        shared = lambda text: re.sub(r'(href=")[#]', rf'\g<1>{base}#', text.replace('href="./', f'href="{base}'))
        html = f'''<!doctype html>
<html lang="en" data-theme="dark"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | Math Concepts | Learning Lab</title>
<meta name="description" content="{e(description, quote=True)}">
<link rel="icon" href="{base}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{base}assets/styles.css">
<link rel="stylesheet" href="{base}assets/math.css">
<script src="{base}assets/app.js" defer></script>
<script type="module" src="{base}assets/math.js"></script>
{extra_head}</head><body class="math-page"><a class="skip-link" href="#main">Skip to content</a>
{shared(header)}
{menu}
<main id="main" class="container math-main">{body}</main>
{shared(footer)}</body></html>
'''
        target = SITE / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding='utf-8', newline='\n')

    def card(c, prefix):
        search = ' '.join([c['title'], c['summary'], categories[c['category']]['name']] + c['tags'] + c['alternative_names'] + c['abbreviations'] + c['notation']).lower()
        return f'''<a class="concept-card" href="{prefix}{c['id']}/" data-concept data-search="{e(search, quote=True)}" data-categories="{' '.join([c['category']]+c['secondary_categories'])}" data-courses="{' '.join(c['courses'])}" data-demo="{str(bool(c['demo'])).lower()}">
<span class="concept-meta">{e(categories[c['category']]['name'])}{' · Interactive' if c['demo'] else ''} · {e(c['publication_status'].title())}</span>
<h2>{e(c['title'])}</h2><p>{e(c['summary'])}</p><span class="concept-meta">{e(' / '.join(c['tags']))}</span></a>'''

    category_links = ''.join(f'<a href="./categories/{c["id"]}/">{e(c["name"])}</a>' for c in data['categories'])
    options = ''.join(f'<option value="{c["id"]}">{e(c["name"])}</option>' for c in data['categories'])
    courses = ''.join(f'<option value="{c}">{c.replace("-", " ")}</option>' for c in sorted({x for c in concepts.values() for x in c['courses']}))
    planned = ''.join(f'<li>{e(c["title"])} — Phase {e(c["phase"])}, planned</li>' for c in all_concepts.values() if c['publication_status'] == 'planned')
    body = f'''<div class="math-intro"><p class="section-label">MATHEMATICAL REFERENCE LIBRARY</p><h1>Math Concepts<span class="period">.</span></h1>
<p>Follow the reasoning. Change an input. Check what holds.</p><p>Original explanations with assumptions, worked examples, counterexamples, and experiments. Course relevance is a general topic connection, not a claim about lecture coverage or examination scope.</p></div>
<nav class="math-taxonomy" aria-label="Mathematical categories">{category_links}</nav>
<form class="math-filters" id="concept-filters" role="search"><label>Search concepts<input type="search" id="concept-search" placeholder="Try orthogonality, Bayes, or SAT" autocomplete="off"></label>
<label>Category<select id="concept-category"><option value="all">All categories</option>{options}</select></label>
<label>Course relevance<select id="concept-course"><option value="all">All courses</option>{courses}</select></label>
<label class="math-checkbox"><input type="checkbox" id="concept-interactive"> Interactive only</label><button type="reset">Clear filters</button></form>
<p id="concept-count" role="status">{len(concepts)} concepts</p>
<div class="concept-grid">{''.join(card(c, './') for c in concepts.values())}</div>
<p class="empty-state" id="concept-empty" hidden>No matching concepts. Clear the filters or try another keyword.</p>
<details class="math-backlog"><summary>Planned concepts — explanations are not yet available</summary><ul>{planned}</ul></details>
<noscript><p>All implemented concepts and category pages remain available without JavaScript. Search and demonstrations require JavaScript.</p></noscript>'''
    page('math/index.html', 'Directory', 'Search mathematical concepts by topic, category, and course relevance.', body)

    for cat in categories.values():
        cards = ''.join(card(c, '../../') for c in concepts.values() if cat['id'] in [c['category']] + c['secondary_categories'])
        pending = ', '.join(c['title'] for c in all_concepts.values() if c['category'] == cat['id'] and c['publication_status'] == 'planned')
        body = f'<p class="math-breadcrumb"><a href="../../">Math Concepts</a> / {e(cat["name"])}</p><div class="math-intro"><h1>{e(cat["name"])}</h1><p>{e(cat["description"])}</p></div><div class="concept-grid">' + (cards or '<p>No implemented concepts in this category yet.</p>') + '</div>' + (f'<p>Planned, not yet available: {e(pending)}.</p>' if pending else '')
        page(f'math/categories/{cat["id"]}/index.html', cat['name'], cat['description'], body)

    for c in concepts.values():
        links = lambda ids: ', '.join(f'<a href="../{slug}/">{e(concepts[slug]["title"])}</a>' if slug in concepts else f'{e(all_concepts[slug]["title"])} (planned)' for slug in ids) or 'No prerequisite concept pages required.'
        assumptions = ''.join(f'<li>{e(x)}</li>' for x in c['assumptions'])
        steps = ''.join(f'<li>{e(x)}</li>' for x in c['derivation'])
        course_links = ', '.join(f'<a href="https://rhhanson-umd.github.io/{course}/">{course.replace("-", " ")}</a>' for course in c['courses'])
        course_section = (
            f'<h3>Course relevance</h3><p>{course_links}</p>'
            '<p>These are general mathematical connections. Consult each independent course site for its actual syllabus and covered material.</p>'
            f'<p><a href="../?course={c["courses"][0]}">Browse concepts relevant to {c["courses"][0].replace("-", " ")}</a></p>'
        ) if course_links else ''
        relationships = ''.join(f'<li>{e(r["type"].replace("_", " ").title())}: {links([r["target"]])}</li>' for r in c['relationships'] if r['type'] != 'strict_prerequisite')
        references = ''.join(f'<li><a href="{e(r["url"], quote=True)}">{e(r["title"])}</a>. {e(r["role"])}</li>' for r in c['references'])
        demo = f'''<section id="explore" class="math-demo" data-demo="{c['demo']}"><h2>Explore the idea</h2><div id="demo-controls"></div><div id="demo-visual"></div><div id="demo-result" role="status"></div><button type="button" id="demo-reset">Reset experiment</button><noscript><p>Enable JavaScript to use this experiment. The worked example above is available without it.</p></noscript></section>''' if c['demo'] else ''
        body = f'''<p class="math-breadcrumb"><a href="../">Math Concepts</a> / <a href="../categories/{c['category']}/">{e(categories[c['category']]['name'])}</a></p>
<article class="concept-article"><header class="math-intro"><p class="section-label">{e(categories[c['category']]['name'])}</p><h1>{e(c['title'])}</h1><p>{e(c['summary'])}</p></header>
<nav class="concept-toc" aria-label="On this page"><a href="#definition">Definition</a><a href="#reasoning">Reasoning</a><a href="#example">Example</a>{'<a href="#explore">Experiment</a>' if c['demo'] else ''}<a href="#check">Self-check</a></nav>
<p class="concept-meta">{e(c['difficulty'].title())} · {e(c['publication_status'].title())} · Mathematics: {e(c['verification_status'].replace('_',' '))} · Last checked {c['last_verified']}</p>
{concept_tracks(c["id"], tracks)}
<p class="math-prerequisites"><strong>Prerequisites:</strong> {links(prerequisites(c))}</p><p><a href="../conventions/">Shared mathematical conventions</a></p>
<section id="definition"><h2>Definition</h2><p>{e(c['definition'])}</p><p class="math-formula">{e(c['formula'])}</p><h3>Assumptions and conventions</h3><ul>{assumptions}</ul></section>
<section id="reasoning"><h2>Reasoning</h2><details><summary>Study the derivation step by step</summary><ol>{steps}</ol></details></section>
<section id="example"><h2>Worked example</h2><p>{e(c['example'])}</p><aside class="math-caution"><h3>Common mistake or counterexample</h3><p>{e(c['pitfall'])}</p></aside></section>{demo}
<section id="check"><h2>Check your understanding</h2><p>{e(c['question'])}</p><details><summary>Show reasoning</summary><p>{e(c['answer'])}</p></details></section>
<section id="verification"><h2>Mathematical verification</h2><p>{e(c['verification'])}</p><p>The derivation and examples on this page are independently authored. Automated checks cover the stated fixtures; they are not a formal proof of every possible input.</p></section>
<section id="connections"><h2>Connections</h2>{f'<ul>{relationships}</ul>' if relationships else '<p>Explore more ideas in the category directory.</p>'}<p><a href="../graph/?concept={c['id']}">See it in the concept graph</a></p>{course_section}</section>
<section id="references"><h2>References</h2><ul>{references}</ul></section></article>'''
        page(f'math/{c["id"]}/index.html', c['title'], c['summary'], body)
    conventions = (ROOT / 'content/math-conventions.html').read_text(encoding='utf-8')
    page('math/conventions/index.html', 'Mathematical conventions', 'Notation, indexing, transforms, probability, and numerical conventions.', conventions)
    relation_rows = ''.join(f'<li data-relationship data-search="{e((c["title"] + " " + r["type"].replace("_", " ") + " " + all_concepts[r["target"]]["title"]).lower(),quote=True)}"><a href="../{c["id"]}/">{e(c["title"])}</a> — {e(r["type"].replace("_", " "))}: ' + (f'<a href="../{r["target"]}/">{e(concepts[r["target"]]["title"])}</a>' if r['target'] in concepts else f'{e(all_concepts[r["target"]]["title"])} (planned)') + '</li>' for c in concepts.values() for r in c['relationships'])
    page('math/relationships/index.html', 'Concept relationships', 'Explore typed mathematical connections.', f'<div class="math-intro"><h1>Concept relationships</h1><p>A strict prerequisite is required background. Recommended prerequisites are helpful background. Related ideas are connections, not requirements. Generalization, special case, equivalent, application, and computational method describe distinct mathematical relationships.</p></div><p><a href="../">Math Concepts directory</a></p><label>Find a connection <input type="search" id="relationship-search"></label><ul id="relationship-list">{relation_rows}</ul><p id="relationship-empty" hidden>No matching connections.</p>')
    from build_map import build_map
    build_map(data, page)
    build_tracks(data, tracks, page)
    print(f'Built Math Concepts: {len(categories)} categories, {len(concepts)} implemented concepts, {len(all_concepts)-len(concepts)} planned.')
    return page, data
