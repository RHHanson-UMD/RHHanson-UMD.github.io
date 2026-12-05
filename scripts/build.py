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
    return f'<a class="course-card {escape(c["class"])}" href="https://rhhanson-umd.github.io/{code}/" aria-label="Open {code} site"><div class="course-card-top"><span class="course-number">{code.replace("-"," ")}</span><span class="course-arrow" aria-hidden="true">&nearr;</span></div><h3>{escape(c["name"])}</h3><p>{escape(c["description"])}</p><div class="course-tags">{tags}</div></a>'

def card(r):
    search=(r['name']+' '+r['desc']+' '+' '.join(r['tags'])).lower()
    return f'<a class="resource-card" href="{escape(r["url"])}" target="_blank" rel="noopener noreferrer" data-category="{escape(r["category"])}" data-search="{escape(search,quote=True)}"><span class="resource-meta">{escape(r["url"].split("/")[2])} <span aria-hidden="true">&nearr;</span></span><strong>{escape(r["name"])}</strong><span class="resource-description">{escape(r["desc"])}</span><span class="tagline">{escape(" / ".join(r["tags"][:2]))}</span></a>'

def group(g):
    cards='\n'.join(card(r) for r in resources['resources'] if r['category']==g['id'])
    return f'<section class="resource-group" data-category-group="{escape(g["id"])}" aria-labelledby="heading-{escape(g["id"])}"><div class="resource-group-head"><span class="group-number">{escape(g["code"])}</span><div><h3 id="heading-{escape(g["id"])}">{escape(g["name"])}</h3><p>{escape(g["description"])}</p></div></div><div class="resource-grid">{cards}</div></section>'

known={g['id'] for g in resources['categories']}
for r in resources['resources']:
    if r['category'] not in known: raise ValueError(f'Unknown category: {r["category"]}')
html=SITE.read_text()
html=replace_block(html,'COURSES','\n'.join(map(course_card,courses)))
filters='<button class="filter-chip is-active" data-filter="all" aria-pressed="true">All resources</button>'+'\n'.join(f'<button class="filter-chip" data-filter="{escape(g["id"])}" aria-pressed="false">{escape(g["name"])}</button>' for g in resources['categories'])
html=replace_block(html,'FILTERS',filters)
html=replace_block(html,'RESOURCES','\n'.join(map(group,resources['categories'])))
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

library_filters='<button class="filter-chip is-active" data-library-filter="all" aria-pressed="true">All courses</button>'+''.join(f'<button class="filter-chip" data-library-filter="{c}" aria-pressed="false">{c.replace("-"," ")}</button>' for c in sorted(bos.COURSES))
html=replace_block(html,'LIBRARY_FILTERS',library_filters)
html=replace_block(html,'LIBRARY','\n'.join(filter(None,(library_group(k,v) for k,v in bos.KINDS.items()))))
html=re.sub(r'<div class="resource-counter" id="library-counter" aria-live="polite">[^<]*</div>',f'<div class="resource-counter" id="library-counter" aria-live="polite">{len(library["sources"])} sources</div>',html)
html=re.sub(r'<div class="resource-counter" id="resource-counter" aria-live="polite">[^<]*</div>',f'<div class="resource-counter" id="resource-counter" aria-live="polite">{len(resources["resources"])} resources</div>',html)
SITE.write_text(html)
from build_math import build_math
build_math(html)
print(f'Built portal: {len(courses)} course cards, {len(resources["resources"])} reference links, {len(library["sources"])} open sources.')
