from pathlib import Path
from html import escape
import json, re
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site/index.html'
resources=json.loads((ROOT/'content/resources.json').read_text())
courses=json.loads((ROOT/'content/courses.json').read_text())

def replace_block(html, marker, text):
    pattern=fr'(<!-- {marker}_BEGIN -->)(.*?)(<!-- {marker}_END -->)'
    result,n=re.subn(pattern,lambda m:m.group(1)+'\n'+text+'\n'+m.group(3),html,flags=re.DOTALL)
    if n!=1: raise RuntimeError(f'Expected one {marker} block, got {n}')
    return result

def course_card(c):
    code=escape(c['id'])
    tags=''.join(f'<span class="course-tag">{escape(t)}</span>' for t in c['features'])
    return f'<a class="course-card {escape(c["class"])}" href="https://rhhanson-umd.github.io/{code}/"><div class="course-card-top"><span class="course-number">{code.replace("-"," ")}</span><span class="course-arrow" aria-hidden="true">&nearr;</span></div><h3>{escape(c["name"])}</h3><p>{escape(c["description"])}</p><div class="course-tags">{tags}</div></a>'

def card(r):
    search=(r['name']+' '+r['desc']+' '+' '.join(r['tags'])).lower()
    return f'<a class="resource-card" href="{escape(r["url"])}" target="_blank" rel="noopener noreferrer" data-category="{escape(r["category"])}" data-search="{escape(search,quote=True)}"><span class="resource-meta">{escape(r["url"].split("/")[2])} <span aria-hidden="true">&nearr;</span></span><strong>{escape(r["name"])}</strong><span class="resource-description">{escape(r["desc"])}</span><span class="tagline">{escape(" / ".join(r["tags"][:2]))}</span></a>'

def group(g):
    cards='\n'.join(card(r) for r in resources['resources'] if r['category']==g['id'])
    return f'<section class="resource-group" data-category-group="{escape(g["id"])}" aria-labelledby="heading-{escape(g["id"])}"><div class="resource-group-head"><span class="group-number">{escape(g["code"])}</span><div><h3 id="heading-{escape(g["id"])}">{escape(g["name"])}</h3><p>{escape(g["description"])}</p></div></div><div class="resource-grid">{cards}</div></section>'

known={g['id'] for g in resources['categories']}
for r in resources['resources']:
    if r['category'] not in known: raise ValueError(f'Unknown category: {r["category"]}')
PAGES=ROOT/'content/pages'

def fill_count(html, marker, value):
    result,n=re.subn(fr'(<!-- {marker} -->)[^<]*(<!-- /{marker} -->)',lambda m:m.group(1)+str(value)+m.group(2),html)
    if n<1: raise RuntimeError(f'Missing {marker} placeholder')
    return result

def make_page(home, filename, title, description, body):
    """Wrap a content/pages fragment in the homepage's head, header and footer."""
    top=home[:home.index(' <main id="main">')]
    bottom=home[home.index(' </main>')+len(' </main>'):]
    top=re.sub(r'<title>[^<]*</title>',f'<title>{escape(title)} | Learning Lab</title>',top)
    top=re.sub(r'<meta name="description" content="[^"]*">',f'<meta name="description" content="{escape(description,quote=True)}">',top)
    top=top.replace(f'<a href="./{filename}">',f'<a href="./{filename}" aria-current="page">',1)
    page=top+' <main id="main">\n'+body+' </main>'+bottom
    (ROOT/'site'/filename).write_text(page,encoding='utf-8',newline='\n')

import build_open_sources as bos
library=json.loads(bos.DATA.read_text(encoding='utf-8'))
topic_titles=bos.topic_ids()
library_errors=bos.validate(library,topic_titles)
if library_errors: raise ValueError('Open-source index invalid: '+'; '.join(library_errors))
area_titles={a['id']:a['title'] for a in library['engineering_areas']}
REUSE_BADGE={'adapt':'Figures: adapt','adapt-share-alike':'Figures: adapt (same license)','per-item':'Figures: check each item','link-only':'Figures: link only'}

def library_item(s):
    labels=[topic_titles[t] for t in s['topics']]+[area_titles[a] for a in s['areas']]
    search=' '.join([s['name'],s['notes'],bos.KINDS[s['kind']],s['license'],*labels,*s['courses']]).lower()
    meta=[s['license']]+(['peer reviewed'] if s['peer_reviewed']=='yes' else [])+[c.replace('-',' ') for c in s['courses']]
    return (f'<li class="library-item" data-courses="{escape(" ".join(s["courses"]))}" data-search="{escape(search,quote=True)}">'
            f'<a href="{escape(s["url"])}" target="_blank" rel="noopener noreferrer"><strong>{escape(s["name"])}</strong> <span aria-hidden="true">&nearr;</span></a>'
            f'<span class="library-desc">{escape(s["notes"])}</span>'
            f'<span class="library-meta"><span class="reuse reuse-{escape(s["figure_reuse"])}">{escape(REUSE_BADGE[s["figure_reuse"]])}</span>{escape(" | ".join(meta))}</span></li>')

def library_group(kind,heading):
    rows=sorted((s for s in library['sources'] if s['kind']==kind),key=lambda s:s['name'].lower())
    if not rows: return ''
    return (f'<details class="library-group" data-library-group="{escape(kind)}"><summary><span>{escape(heading)}</span><span class="library-count">{len(rows)}</span></summary>'
            f'<ul class="library-items">{"".join(map(library_item,rows))}</ul></details>')

catalog=json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))
math_count=sum(c.get('publication_status')!='planned' for c in catalog['concepts'])

html=SITE.read_text(encoding='utf-8')
html=replace_block(html,'COURSES','\n'.join(map(course_card,courses)))
html=fill_count(html,'COURSE_COUNT',f'{len(courses):02d}')
html=fill_count(html,'MATH_COUNT',math_count)
html=fill_count(html,'LIBRARY_COUNT',len(library['sources']))
SITE.write_text(html,encoding='utf-8',newline='\n')

resources_page=(PAGES/'resources.html').read_text(encoding='utf-8')
filters='<button class="filter-chip is-active" data-filter="all" aria-pressed="true">All resources</button>'+'\n'.join(f'<button class="filter-chip" data-filter="{escape(g["id"])}" aria-pressed="false">{escape(g["name"])}</button>' for g in resources['categories'])
resources_page=replace_block(resources_page,'FILTERS',filters)
resources_page=replace_block(resources_page,'RESOURCES','\n'.join(map(group,resources['categories'])))
resources_page=re.sub(r'<div class="resource-counter" id="resource-counter" aria-live="polite">[^<]*</div>',f'<div class="resource-counter" id="resource-counter" aria-live="polite">{len(resources["resources"])} resources</div>',resources_page)
make_page(html,'resources.html','Learning Resources','Curated links across math, programming, machine learning, academic writing and University of Maryland resources.',resources_page)

library_page=(PAGES/'open-library.html').read_text(encoding='utf-8')
library_filters='<button class="filter-chip is-active" data-library-filter="all" aria-pressed="true">All courses</button>'+''.join(f'<button class="filter-chip" data-library-filter="{c}" aria-pressed="false">{c.replace("-"," ")}</button>' for c in sorted(bos.COURSES))
library_page=replace_block(library_page,'LIBRARY_FILTERS',library_filters)
library_page=replace_block(library_page,'LIBRARY','\n'.join(filter(None,(library_group(k,v) for k,v in bos.KINDS.items()))))
library_page=re.sub(r'<div class="resource-counter" id="library-counter" aria-live="polite">[^<]*</div>',f'<div class="resource-counter" id="library-counter" aria-live="polite">{len(library["sources"])} sources</div>',library_page)
make_page(html,'open-library.html','Open Library','Open textbooks, courseware, peer-reviewed journals, software and datasets, with license and figure-reuse ratings.',library_page)

make_page(html,'about.html','About','What the RHHanson-UMD Learning Lab is, how it is built, and how sources are used.',(PAGES/'about.html').read_text(encoding='utf-8'))

from build_math import build_math
math_page,math_data=build_math(html)
from build_graph import build_graph
concept_graph=build_graph(math_data,math_page)
print(f'Built concept graph: {len(concept_graph["vertices"])} concepts, {len(concept_graph["edges"])} connections.')
# Hand-written pages keep their own body but take the brand mark from the homepage, so the mark has one source.
MARK=re.compile(r'<span class="brand-mark">[^<]*<span>\.</span></span>')
home_mark=MARK.search(html).group(0)
BRAND=re.compile(r'<a class="brand" href="\./"[^>]*>');THEME=re.compile(r'<button class="theme-button" id="theme-toggle"[^>]*>')
home_brand=BRAND.search(html).group(0);home_theme=THEME.search(html).group(0)
for name in ('quick-reference.html',):
    path=ROOT/'site'/name;text=path.read_text(encoding='utf-8')
    synced,n=MARK.subn(home_mark,text)
    if n<1: raise RuntimeError(f'{name}: no brand mark to sync')
    # The brand link and theme button tags (their accessible names) come from the homepage too.
    synced,b=BRAND.subn(home_brand,synced);synced,t=THEME.subn(home_theme,synced)
    if b!=1 or t!=1: raise RuntimeError(f'{name}: brand link or theme button not found')
    path.write_text(synced,encoding='utf-8',newline='\n')

print(f'Built portal: {len(courses)} course cards, {len(resources["resources"])} reference links, {len(library["sources"])} open sources, {math_count} math concepts, 3 standalone pages.')
