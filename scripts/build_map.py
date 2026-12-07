"""Deterministic knowledge-map data and list-first HTML generation."""
from collections import defaultdict
from html import escape as e
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
LABELS={'strict_prerequisite':'Needs first','recommended_prerequisite':'Helps to know first','related':'Related','application':'Used in'}

def learning_path(nodes,edges,selected):
    """Kahn order on the selected node's strict ancestors, selected last."""
    needs=defaultdict(set)
    for edge in edges:
        if edge['type']=='strict_prerequisite':needs[edge['from']].add(edge['to'])
    ancestors=set();pending=[selected]
    while pending:
        node=pending.pop()
        if node not in ancestors:ancestors.add(node);pending.extend(needs[node])
    ordered=[]
    while ancestors:
        ready=sorted(n for n in ancestors if not (needs[n]&ancestors))
        if not ready:raise ValueError('Strict prerequisite cycle')
        ordered.extend(ready);ancestors.difference_update(ready)
    return ordered

def make_data(catalog,curated):
    concepts={r['id']:r for r in catalog['concepts'] if r['publication_status']!='planned'}
    fields=curated['disciplines'];field_ids=[r['id'] for r in fields]
    if len(field_ids)!=len(set(field_ids)) or set(field_ids)&concepts.keys():raise ValueError('Duplicate/colliding discipline id')
    nodes=[{'id':r['id'],'title':r['title'],'summary':r['summary'],'kind':'concept','category':r['category'],'url':'../'+r['id']+'/'} for r in concepts.values()]
    for r in fields:
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',r['id']) or not r['summary'].strip() or not 1<=len(r['references'])<=3:raise ValueError('Invalid discipline')
        if any(not ref.get('title') or not re.fullmatch(r'https://[^/\s]+(?:/[^\s]*)?',ref.get('url','')) for ref in r['references']):raise ValueError('Invalid discipline reference')
        nodes.append({**r,'kind':'discipline','category':'disciplines','url':'#'+r['id']})
    edges=[{'from':r['id'],'to':edge['target'],'type':edge['type'],'why':''} for r in concepts.values() for edge in r['relationships'] if edge['target'] in concepts]
    all_ids=set(concepts)|set(field_ids);seen=set()
    for edge in curated['edges']:
        source,target,typ=edge['from'],edge['to'],edge['type'];key=(source,target,typ)
        if source not in all_ids or target not in all_ids or source==target or key in seen:raise ValueError('Invalid curated endpoint/duplicate')
        if not (source in concepts and target in field_ids and typ=='application' or source in field_ids and target in field_ids and typ=='related'):raise ValueError('Invalid curated relationship type/direction')
        if not edge['why'].strip() or len(edge['why'])>200:raise ValueError('Invalid why sentence')
        seen.add(key);edges.append(dict(edge))
    if any(edge['type'] not in LABELS for edge in edges):raise ValueError('Unknown relationship type')
    nodes.sort(key=lambda n:n['id']);edges.sort(key=lambda x:(x['from'],x['type'],x['to']))
    return {'nodes':nodes,'edges':edges,'categories':sorted(catalog['categories'],key=lambda c:c['id']),'learning_paths':{slug:learning_path(nodes,edges,slug) for slug in sorted(concepts)}}

def build_map(catalog,page):
    curated=json.loads((ROOT/'content/knowledge-map.json').read_text(encoding='utf-8'));data=make_data(catalog,curated);by={n['id']:n for n in data['nodes']}
    outgoing=defaultdict(list)
    for edge in data['edges']:outgoing[edge['from']].append(edge)
    entries=[]
    for node in sorted(data['nodes'],key=lambda n:n['title'].casefold()):
        links=''.join(f'<li>{LABELS[edge["type"]]}: <a href="{e(by[edge["to"]]["url"],quote=True)}">{e(by[edge["to"]]["title"])}</a>'+ (f' — {e(edge["why"])}' if edge['why'] else '')+'</li>' for edge in outgoing[node['id']])
        refs=''.join(f'<li><a href="{e(r["url"],quote=True)}">{e(r["title"])}</a></li>' for r in node.get('references',[]))
        # Discipline entries remain visible with JS; fragment links always
        # have a real, reachable target instead of a hidden fallback anchor.
        if node['kind']=='discipline':entries.append(f'<article id="{node["id"]}" class="map-discipline"><h3>{e(node["title"])}</h3><p>{e(node["summary"])}</p><ul>{refs}</ul></article>')
    fallback=''.join(f'<details data-map-fallback="{n["id"]}"><summary>{e(n["title"])}</summary><p>{e(n["summary"])}</p><p><a href="{e(n["url"],quote=True)}">Open {e(n["title"])}</a></p><ul>'+''.join(f'<li>{LABELS[x["type"]]}: <a href="{e(by[x["to"]]["url"],quote=True)}">{e(by[x["to"]]["title"])}</a>'+(' — '+e(x['why']) if x['why'] else '')+'</li>' for x in outgoing[n['id']])+'</ul></details>' for n in data['nodes'])
    category_options=''.join(f'<option value="category:{c["id"]}">{e(c["name"])}</option>' for c in data['categories'])
    field_options=''.join(f'<option value="discipline:{n["id"]}">{e(n["title"])}</option>' for n in data['nodes'] if n['kind']=='discipline')
    body=f'''<p><a href="../">Math Concepts</a> / Knowledge map</p><h1>Knowledge map</h1>
<p>See every concept at once: <a href="../graph/">Concept graph</a></p>
<p>Explore useful connections across mathematics and engineering. A connection is not an equivalence; prerequisites and applications have different meanings.</p>
<p class="map-legend">Needs first · Helps to know first · Related · Used in</p>
<p id="map-status" role="status">All connections are available in the list below. Interactive search is loading.</p>
<section id="map-tools" hidden><h2>Find an idea</h2><form id="map-form" role="search"><label for="map-search">Search concepts and disciplines</label><input id="map-search" type="search" autocomplete="off"><label for="map-filter">Category or discipline</label><select id="map-filter"><option value="all">All ideas</option><optgroup label="Categories">{category_options}</optgroup><optgroup label="Disciplines">{field_options}</optgroup></select><button type="reset">Clear filters</button></form><div class="map-layout"><section aria-labelledby="map-results-heading"><h2 id="map-results-heading">Matching ideas</h2><ul id="map-results"></ul></section><section aria-labelledby="map-selection"><h2 id="map-selection" tabindex="-1">Choose an idea</h2><div id="map-neighbours"></div><section><h3>Learning path</h3><p>Strict prerequisites appear before the ideas that need them; the selected concept is last.</p><ol id="map-path"></ol></section></section></div></section>
<section><h2>Engineering disciplines</h2>{''.join(entries)}</section>
<section id="map-fallback"><h2>All direct connections</h2><p>Every idea and its direct outgoing connections are available here, including without JavaScript.</p>{fallback}</section>'''
    page('math/map/index.html','Knowledge map','Concept prerequisites, discipline connections and learning paths.',body,extra_head='<link rel="stylesheet" href="../../assets/map.css">\n<script type="module" src="../../assets/map.js"></script>')
    output=ROOT/'site/math/map/map-data.json';output.write_text(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8',newline='\n')
