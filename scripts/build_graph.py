"""Math concept graph: data and page. One vertex per published concept, one edge per concept
relationship, and a deterministic force-directed layout (Fruchterman-Reingold, fixed seed and
iteration count, with a weak pull toward a per-subject anchor). Python 3 standard library only."""
from collections import deque
import math

W,H=1800,1000          # layout view box: the shape of the full-width graph area
MARGIN=40
SEED=20261206
ITERATIONS=200
PREREQ=('strict_prerequisite','recommended_prerequisite')
MIN_SEPARATION=2.5     # no two centres closer than this many radii of the larger circle


def vertex_radius(degree):
    """Circle radius in layout units, as drawn in the static picture."""
    return 5+1.8*math.sqrt(degree)

def graph_edges(catalog):
    """Edges between published concepts. Prerequisites point from the concept learned first
    (the relationship's target) to the dependent concept; related and application links
    become one undirected related edge per pair."""
    ids={c['id'] for c in catalog['concepts'] if c['publication_status']!='planned'}
    edges={}
    for c in catalog['concepts']:
        if c['id'] not in ids:continue
        for r in c['relationships']:
            t=r['target']
            if t not in ids or t==c['id']:continue
            if r['type'] in PREREQ:key=(t,c['id'],r['type'])
            elif r['type'] in ('related','application'):a,b=sorted((t,c['id']));key=(a,b,'related')
            else:raise ValueError('Unknown relationship type: '+r['type'])
            edges[key]={'from':key[0],'to':key[1],'type':key[2]}
    return [edges[k] for k in sorted(edges)]

def neighbours(vertex_ids,edges):
    adj={v:set() for v in vertex_ids}
    for e in edges:adj[e['from']].add(e['to']);adj[e['to']].add(e['from'])
    return {v:sorted(n) for v,n in adj.items()}

def shortest_path(adj,start,goal):
    """Shortest path ignoring direction; neighbours visited in id order, so ties break the same way
    as graph-core.mjs. Returns the list of ids, or None when the two are not connected."""
    if start not in adj or goal not in adj:return None
    prev={start:None};queue=deque([start])
    while queue:
        v=queue.popleft()
        if v==goal:
            path=[]
            while v is not None:path.append(v);v=prev[v]
            return path[::-1]
        for n in adj[v]:
            if n not in prev:prev[n]=v;queue.append(n)
    return None

def components(adj):
    seen=set();out=[]
    for v in sorted(adj):
        if v in seen:continue
        comp=[];stack=[v];seen.add(v)
        while stack:
            x=stack.pop();comp.append(x)
            for n in adj[x]:
                if n not in seen:seen.add(n);stack.append(n)
        out.append(sorted(comp))
    return out

def _rng(seed):
    state=seed&0xffffffff
    def nxt():
        nonlocal state
        state=(1664525*state+1013904223)&0xffffffff
        return state/4294967296
    return nxt

def layout(vertices,edges,subject_ids):
    """Deterministic Fruchterman-Reingold layout with a weak pull toward each subject's anchor, scaled to the view box,
    then separated so no two centres are closer than MIN_SEPARATION radii of the larger circle."""
    n=len(vertices);index={v['id']:i for i,v in enumerate(vertices)};rand=_rng(SEED)
    cx,cy=W/2,H/2;rx,ry=W*0.36,H*0.36
    anchors={s:(cx+rx*math.cos(2*math.pi*i/len(subject_ids)-math.pi/2),cy+ry*math.sin(2*math.pi*i/len(subject_ids)-math.pi/2)) for i,s in enumerate(subject_ids)}
    xs=[0.0]*n;ys=[0.0]*n;ax=[0.0]*n;ay=[0.0]*n
    for i,v in enumerate(vertices):
        a=anchors[v['category']];ax[i],ay[i]=a;xs[i]=a[0]+(rand()-0.5)*120;ys[i]=a[1]+(rand()-0.5)*120
    pairs=sorted({tuple(sorted((index[e['from']],index[e['to']]))) for e in edges})
    k=math.sqrt(W*H/n)*0.85;k2=k*k;t0=W/12;pull=0.035
    for it in range(ITERATIONS):
        dx_=[0.0]*n;dy_=[0.0]*n
        for i in range(n):
            xi=xs[i];yi=ys[i];sx=0.0;sy=0.0
            for j in range(i+1,n):
                dx=xi-xs[j];dy=yi-ys[j];d2=dx*dx+dy*dy
                if d2<0.01:dx=0.1;dy=0.1;d2=0.02
                f=k2/d2;fx=dx*f;fy=dy*f
                sx+=fx;sy+=fy;dx_[j]-=fx;dy_[j]-=fy
            dx_[i]+=sx;dy_[i]+=sy
        for i,j in pairs:
            dx=xs[i]-xs[j];dy=ys[i]-ys[j];d=math.sqrt(dx*dx+dy*dy) or 0.01
            f=d/k;fx=dx*f;fy=dy*f
            dx_[i]-=fx;dy_[i]-=fy;dx_[j]+=fx;dy_[j]+=fy
        t=t0*(1-it/ITERATIONS)+1
        for i in range(n):
            gx=dx_[i]+(ax[i]-xs[i])*pull*k/10;gy=dy_[i]+(ay[i]-ys[i])*pull*k/10
            d=math.sqrt(gx*gx+gy*gy)
            if d>0:s=min(d,t)/d;xs[i]+=gx*s;ys[i]+=gy*s
    minx,maxx,miny,maxy=min(xs),max(xs),min(ys),max(ys)
    # Stretch each axis to the view box, so the layout fills the wide graph area instead of a narrow middle band.
    sx=(W-2*MARGIN)/((maxx-minx) or 1);sy=(H-2*MARGIN)/((maxy-miny) or 1)
    xs=[MARGIN+(x-minx)*sx for x in xs];ys=[MARGIN+(y-miny)*sy for y in ys]
    separate(xs,ys,[vertex_radius(v['degree']) for v in vertices])
    return {v['id']:(round(xs[i],1),round(ys[i],1)) for i,v in enumerate(vertices)}

def separate(xs,ys,radii,rounds=400):
    """Push overlapping pairs apart, half each way, until every pair of centres is at least MIN_SEPARATION radii of
    the larger circle apart (plus 0.2 for rounding to one decimal), keeping centres inside the margins."""
    n=len(xs)
    for _ in range(rounds):
        moved=False
        for i in range(n):
            for j in range(i+1,n):
                need=MIN_SEPARATION*max(radii[i],radii[j])+0.2
                dx=xs[j]-xs[i];dy=ys[j]-ys[i];d=math.hypot(dx,dy)
                if d>=need-1e-6:continue
                if d<1e-6:dx,dy,d=1.0,0.0,1.0
                push=(need-d)/2+0.005;ux=dx/d;uy=dy/d   # a small overshoot, so settled pairs stay settled
                xs[i]-=ux*push;ys[i]-=uy*push;xs[j]+=ux*push;ys[j]+=uy*push;moved=True
        for i in range(n):
            xs[i]=min(W-MARGIN,max(MARGIN,xs[i]));ys[i]=min(H-MARGIN,max(MARGIN,ys[i]))
        if not moved:return
    raise RuntimeError('layout: overlapping circles remain after separation')

def make_graph(catalog):
    concepts=sorted((c for c in catalog['concepts'] if c['publication_status']!='planned'),key=lambda c:c['id'])
    subjects=catalog['categories'];slot={s['id']:i for i,s in enumerate(subjects)}
    if len(subjects)>16:raise ValueError('The concept graph has 16 subject colours')
    edges=graph_edges(catalog);degree={c['id']:0 for c in concepts}
    for e in edges:degree[e['from']]+=1;degree[e['to']]+=1
    vertices=[{'id':c['id'],'title':c['title'],'summary':c['summary'],'category':c['category'],'difficulty':c['difficulty'],
               'url':'../'+c['id']+'/','degree':degree[c['id']],'alt':sorted(set(c.get('alternative_names',[])+c.get('abbreviations',[])))} for c in concepts]
    pos=layout(vertices,edges,[s['id'] for s in subjects])
    for v in vertices:v['x'],v['y']=pos[v['id']]
    counts={s['id']:0 for s in subjects}
    for c in concepts:counts[c['category']]+=1
    return {'viewBox':[0,0,W,H],'layout':{'algorithm':'fruchterman-reingold','seed':SEED,'iterations':ITERATIONS,'min_separation':MIN_SEPARATION},
            'subjects':[{'id':s['id'],'name':s['name'],'slot':slot[s['id']],'count':counts[s['id']]} for s in subjects],
            'vertices':vertices,'edges':edges}

# ---- page ----
from html import escape as e
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
INTRO=('Every circle is a mathematical idea; every line is a link between two ideas. Solid arrows mean one '
       'idea is usually learned first; dashed lines mean the two are related. Drag, zoom, or pick two ideas '
       'to see how they connect.')
STATIC_LABELS=15
LISTS=(('needs','Needs first'),('helps','Helps to know first'),('leads','Leads to'),('related','Related'))

def relation_lists(graph):
    """Per concept: Needs first, Helps to know first, Leads to and Related, sorted by title."""
    title={v['id']:v['title'] for v in graph['vertices']}
    out={v['id']:{k:set() for k,_ in LISTS} for v in graph['vertices']}
    for x in graph['edges']:
        if x['type']=='strict_prerequisite':out[x['to']]['needs'].add(x['from']);out[x['from']]['leads'].add(x['to'])
        elif x['type']=='recommended_prerequisite':out[x['to']]['helps'].add(x['from']);out[x['from']]['leads'].add(x['to'])
        else:out[x['from']]['related'].add(x['to']);out[x['to']]['related'].add(x['from'])
    return {v:{k:sorted(ids,key=lambda i:(title[i].casefold(),i)) for k,ids in lists.items()} for v,lists in out.items()}

def static_svg(graph):
    """The build-time layout as a plain SVG, readable without JavaScript."""
    by={v['id']:v for v in graph['vertices']};slot={s['id']:s['slot'] for s in graph['subjects']}
    r=lambda v:round(vertex_radius(v['degree']),1)
    lines=[]
    for x in graph['edges']:
        a,b=by[x['from']],by[x['to']];dx,dy=b['x']-a['x'],b['y']-a['y'];d=math.hypot(dx,dy) or 1
        pre=x['type'] in PREREQ;cut=r(b)+(2 if pre else 0)
        lines.append(f'<line class="edge {"edge-pre" if pre else "edge-rel"}" x1="{a["x"]}" y1="{a["y"]}" x2="{round(b["x"]-dx/d*cut,1)}" y2="{round(b["y"]-dy/d*cut,1)}"'+(' marker-end="url(#graph-arrow)"' if pre else '')+'/>')
    circles=''.join(f'<circle class="vertex s{slot[v["category"]]}" cx="{v["x"]}" cy="{v["y"]}" r="{r(v)}"><title>{e(v["title"])}</title></circle>' for v in graph['vertices'])
    top=sorted(graph['vertices'],key=lambda v:(-v['degree'],v['id']))[:STATIC_LABELS]
    labels=''.join(f'<text class="static-label" x="{round(v["x"]+r(v)+4,1)}" y="{round(v["y"]+6,1)}">{e(v["title"])}</text>' for v in top)
    w,h=graph['viewBox'][2],graph['viewBox'][3]
    return (f'<svg id="graph-svg" viewBox="0 0 {w} {h}" aria-labelledby="graph-svg-title"><title id="graph-svg-title">Concept graph: '
            f'{len(graph["vertices"])} concepts and {len(graph["edges"])} connections</title>'
            '<defs><marker id="graph-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="14" markerHeight="14" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z"/></marker></defs>'
            f'<g id="graph-view"><g id="graph-edges">{"".join(lines)}</g><g id="graph-vertices">{circles}</g><g id="graph-labels">{labels}</g></g></svg>')

def text_alternative(graph,catalog):
    lists=relation_lists(graph);by={v['id']:v for v in graph['vertices']}
    link=lambda i:f'<a href="../{i}/">{e(by[i]["title"])}</a>'
    parts=[]
    for s in graph['subjects']:
        members=sorted((v for v in graph['vertices'] if v['category']==s['id']),key=lambda v:(v['title'].casefold(),v['id']))
        if not members:continue
        items=[]
        for v in members:
            rel=''.join(f'<p>{label}: {", ".join(link(i) for i in lists[v["id"]][k])}</p>' for k,label in LISTS if lists[v['id']][k])
            items.append(f'<li data-concept="{v["id"]}"><a href="../{v["id"]}/"><strong>{e(v["title"])}</strong></a>{rel}</li>')
        parts.append(f'<details data-subject="{s["id"]}"><summary>{e(s["name"])} ({len(members)})</summary><ul>{"".join(items)}</ul></details>')
    return ('<section id="concepts-by-subject" aria-labelledby="concepts-by-subject-title"><h2 id="concepts-by-subject-title">Concepts by subject</h2>'
            '<p>The same concepts and connections as the graph, as a list. Each concept links to its page.</p>'+''.join(parts)+'</section>')

def page_body(graph,catalog):
    difficulties=sorted({v['difficulty'] for v in graph['vertices']},key=['introductory','intermediate','advanced'].index)
    legend=''.join(f'<li><button type="button" class="s{s["slot"]}" data-subject="{s["id"]}" aria-pressed="true" disabled>{e(s["name"])}</button></li>' for s in graph['subjects'] if s['count'])
    titles=''.join(f'<option value="{e(v["title"],quote=True)}"></option>' for v in sorted(graph['vertices'],key=lambda v:v['title'].casefold()))
    return f'''<p class="math-breadcrumb"><a href="../">Math Concepts</a> / Concept graph</p>
<div class="math-intro"><h1>Math concept graph</h1><p>{e(INTRO)}</p></div>
<p><a href="#concepts-by-subject">Concepts by subject</a></p>
<section id="graph-tools" class="graph-tools" aria-label="Graph controls" hidden>
<div class="graph-row">
<div class="graph-search graph-field"><label for="graph-search">Find a concept</label><input id="graph-search" type="search" autocomplete="off" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="graph-results"><ul id="graph-results" role="listbox" aria-label="Matching concepts" hidden></ul></div>
<div class="graph-field"><label for="graph-difficulty">Difficulty</label><select id="graph-difficulty"><option value="all">All levels</option>{''.join(f'<option value="{d}">{d.title()}</option>' for d in difficulties)}</select></div>
<div class="graph-field"><label for="graph-edgetype">Lines</label><select id="graph-edgetype"><option value="all">All</option><option value="prerequisites">Prerequisites</option><option value="related">Related</option></select></div>
<div class="graph-field"><label for="graph-hood">Show</label><select id="graph-hood"><option value="0">Whole graph</option><option value="1">1 step from the selection</option><option value="2">2 steps from the selection</option></select></div>
</div>
<form id="graph-path-form" class="graph-row" aria-label="Path between two concepts"><div class="graph-field"><label for="graph-from">Path from</label><input id="graph-from" list="graph-titles" autocomplete="off"></div><div class="graph-field"><label for="graph-to">to</label><input id="graph-to" list="graph-titles" autocomplete="off"></div><button type="submit">Find path</button><button type="button" id="graph-path-clear">Clear</button></form>
<datalist id="graph-titles">{titles}</datalist>
</section>
<p id="graph-status" class="graph-status" role="status" aria-live="polite"></p>
<figure id="graph-figure" class="graph-figure"><div class="graph-stage">{static_svg(graph)}
<div class="graph-zoom" role="group" aria-label="Zoom and view" hidden><button type="button" id="zoom-in" aria-label="Zoom in">+</button><button type="button" id="zoom-out" aria-label="Zoom out">−</button><button type="button" id="zoom-fit">Fit</button><button type="button" id="layout-reset">Reset layout</button><button type="button" id="graph-fullscreen" aria-pressed="false" hidden>Full screen</button></div>
<div id="graph-tooltip" role="tooltip" hidden></div>
<aside id="graph-panel" class="graph-panel" aria-labelledby="graph-panel-title" hidden><h2 id="graph-panel-title">Selected concept</h2></aside></div>
<figcaption><ul id="graph-legend" class="graph-legend" aria-label="Subjects: select to show or hide">{legend}</ul><p class="graph-key">Solid arrow: usually learned first, pointing to the idea that builds on it. Dashed line: related ideas. Larger circles have more connections. Select a circle, search, or choose two concepts to find a path; details open in a card over the graph.</p></figcaption></figure>
<noscript><p>The interactive graph needs JavaScript. The picture above shows the same layout, and every concept and connection is listed below.</p></noscript>
{text_alternative(graph,catalog)}'''

def build_graph(catalog,page):
    graph=make_graph(catalog)
    out=ROOT/'site/math/graph';out.mkdir(parents=True,exist_ok=True)
    (out/'graph-data.json').write_text(json.dumps(graph,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8',newline='\n')
    page('math/graph/index.html','Math concept graph','Every published concept and how the ideas connect, as an interactive graph.',page_body(graph,catalog),
         extra_head='<link rel="stylesheet" href="graph.css">\n<script type="module" src="graph.js"></script>\n')
    return graph
