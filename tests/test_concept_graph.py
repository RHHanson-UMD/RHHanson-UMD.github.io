"""Concept graph: vertices, edges, determinism, paths and the text alternative."""
from html.parser import HTMLParser
from pathlib import Path
import json, math, re, shutil, subprocess, sys, unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_math import load_catalog
import build_graph as bg

SITE=ROOT/'site/math/graph'
PAIRS=(('orthogonal-projection','bayes-rule'),('derivative-rules','fourier-transform'),('complexity-analysis','expectation'))

def unit_distances(adj,source):
    """Independent check: Bellman-Ford with unit weights, not BFS."""
    inf=float('inf');dist={v:inf for v in adj};dist[source]=0
    for _ in range(len(adj)):
        changed=False
        for v,ns in adj.items():
            for n in ns:
                if dist[v]+1<dist[n]:dist[n]=dist[v]+1;changed=True
        if not changed:break
    return dist

class Ids(HTMLParser):
    def __init__(self):super().__init__();self.ids=[];self.hrefs=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'):self.ids.append(a['id'])
        if tag=='a' and a.get('href'):self.hrefs.append(a['href'])

class ConceptGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=load_catalog();cls.graph=bg.make_graph(cls.catalog)
        cls.published={c['id']:c for c in cls.catalog['concepts'] if c['publication_status']!='planned'}
        cls.adj=bg.neighbours([v['id'] for v in cls.graph['vertices']],cls.graph['edges'])

    def test_vertices_are_published_concepts_once_and_no_disciplines(self):
        ids=[v['id'] for v in self.graph['vertices']]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(set(ids),set(self.published))
        disciplines={d['id'] for d in json.loads((ROOT/'content/knowledge-map.json').read_text(encoding='utf-8'))['disciplines']}
        self.assertFalse(disciplines&set(ids))
        for v in self.graph['vertices']:
            c=self.published[v['id']]
            self.assertEqual((v['title'],v['category'],v['difficulty'],v['url']),(c['title'],c['category'],c['difficulty'],f'../{c["id"]}/'))
            self.assertEqual(v['degree'],sum(v['id'] in (e['from'],e['to']) for e in self.graph['edges']))

    def test_edges_match_the_catalog_in_type_and_direction(self):
        expected=set()
        for c in self.published.values():
            for r in c['relationships']:
                if r['target'] not in self.published or r['target']==c['id']:continue
                if r['type'] in ('strict_prerequisite','recommended_prerequisite'):expected.add((r['target'],c['id'],r['type']))
                else:expected.add((*sorted((r['target'],c['id'])),'related'))
        got=[(e['from'],e['to'],e['type']) for e in self.graph['edges']]
        self.assertEqual(len(got),len(set(got)))
        self.assertEqual(set(got),expected)
        self.assertEqual(len(got),len(expected))
        for a,b,t in got:
            if t=='related':self.assertLess(a,b)
        self.assertEqual({t for *_,t in got}<={'strict_prerequisite','recommended_prerequisite','related'},True)

    def test_build_is_deterministic_and_committed_output_is_current(self):
        again=bg.make_graph(load_catalog())
        dump=lambda g:json.dumps(g,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n'
        self.assertEqual(dump(self.graph),dump(again))
        self.assertEqual((SITE/'graph-data.json').read_text(encoding='utf-8'),dump(self.graph))
        body=bg.page_body(self.graph,self.catalog)
        self.assertEqual(body,bg.page_body(again,self.catalog))
        self.assertIn(body,(SITE/'index.html').read_text(encoding='utf-8'))
        _,_,w,h=self.graph['viewBox']
        for v in self.graph['vertices']:
            self.assertTrue(math.isfinite(v['x']) and math.isfinite(v['y']))
            self.assertTrue(0<=v['x']<=w and 0<=v['y']<=h,v['id'])

    def test_layout_keeps_circles_apart(self):
        # No two centres closer than MIN_SEPARATION radii of the larger circle, in the committed layout.
        vs=self.graph['vertices'];worst=None
        for i,a in enumerate(vs):
            for b in vs[i+1:]:
                d=math.hypot(a['x']-b['x'],a['y']-b['y']);need=bg.MIN_SEPARATION*max(bg.vertex_radius(a['degree']),bg.vertex_radius(b['degree']))
                if worst is None or d/need<worst[0]:worst=(d/need,a['id'],b['id'])
        self.assertGreaterEqual(worst[0],1,worst)
        self.assertEqual(self.graph['layout']['min_separation'],bg.MIN_SEPARATION)

    def test_shortest_paths_are_shortest_and_match_graph_core(self):
        for a,b in PAIRS:
            path=bg.shortest_path(self.adj,a,b)
            self.assertIsNotNone(path,(a,b))
            self.assertEqual((path[0],path[-1]),(a,b))
            for x,y in zip(path,path[1:]):self.assertIn(y,self.adj[x])
            self.assertEqual(len(path)-1,unit_distances(self.adj,a)[b])
        islands={'a':['b'],'b':['a'],'c':[]}
        self.assertIsNone(bg.shortest_path(islands,'a','c'))
        comps=bg.components(self.adj)
        if len(comps)>1:self.assertIsNone(bg.shortest_path(self.adj,comps[0][0],comps[1][0]))
        node=shutil.which('node')
        if not node:self.skipTest('node is not on PATH')
        script=("import {buildIndex,shortestPath} from './site/math/graph/graph-core.mjs';import {readFileSync} from 'node:fs';"
                "const d=JSON.parse(readFileSync('site/math/graph/graph-data.json','utf8')),i=buildIndex(d);"
                f"console.log(JSON.stringify({json.dumps(PAIRS)}.map(([a,b])=>shortestPath(i,a,b))));")
        out=subprocess.run([node,'--input-type=module','-e',script],cwd=ROOT,capture_output=True,text=True,check=True).stdout
        self.assertEqual(json.loads(out),[bg.shortest_path(self.adj,a,b) for a,b in PAIRS])

    def test_text_alternative_lists_every_concept_once_with_resolving_links(self):
        html=(SITE/'index.html').read_text(encoding='utf-8')
        section=html[html.index('<section id="concepts-by-subject"'):]
        section=section[:section.index('</section>')]
        listed=re.findall(r'<li data-concept="([^"]+)">',section)
        self.assertEqual(sorted(listed),sorted(self.published))
        for s in self.graph['subjects']:
            block=re.search(rf'<details data-subject="{s["id"]}">(.*?)</details>',section,re.S)
            if s['count']:self.assertEqual(set(re.findall(r'<li data-concept="([^"]+)">',block.group(1))),{v['id'] for v in self.graph['vertices'] if v['category']==s['id']})
        parser=Ids();parser.feed(html)
        self.assertEqual(len(parser.ids),len(set(parser.ids)))
        for href in parser.hrefs:
            if href.startswith(('http:','https:','#')):continue
            target=(SITE/href.split('?')[0].split('#')[0]).resolve()
            if target.is_dir():target=target/'index.html'
            self.assertTrue(target.is_file(),href)
        self.assertIn(bg.INTRO,html)

    def test_links_into_the_graph(self):
        self.assertIn('href="./graph/">Concept graph</a>',(ROOT/'site/math/index.html').read_text(encoding='utf-8'))
        self.assertIn('See every concept at once: <a href="../graph/">Concept graph</a>',(ROOT/'site/math/map/index.html').read_text(encoding='utf-8'))
        for slug in self.published:
            page=(ROOT/'site/math'/slug/'index.html').read_text(encoding='utf-8')
            self.assertIn(f'<a href="../graph/?concept={slug}">See it in the concept graph</a>',page)

    def test_subject_colours_meet_contrast_in_both_themes(self):
        css=(SITE/'graph.css').read_text(encoding='utf-8')
        def lum(h):
            c=[int(h[i:i+2],16)/255 for i in (1,3,5)];c=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c]
            return .2126*c[0]+.7152*c[1]+.0722*c[2]
        ratio=lambda a,b:(max(lum(a),lum(b))+.05)/(min(lum(a),lum(b))+.05)
        dark=re.findall(r'--g\d+:(#[0-9a-f]{6})',css.split('[data-theme="light"]')[0])
        light=re.findall(r'--g\d+:(#[0-9a-f]{6})',css.split('[data-theme="light"]')[1].split('}')[0])
        self.assertEqual((len(dark),len(light)),(16,16))
        for palette,backgrounds in ((dark,('#0d141f','#131d2c','#192537')),(light,('#f7f9fd','#ffffff','#edf2f8'))):
            for colour in palette:
                for bgc in backgrounds:self.assertGreaterEqual(ratio(colour,bgc),3,(colour,bgc))

if __name__=='__main__':unittest.main()
