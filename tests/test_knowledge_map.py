"""Independent schema, graph, artifact and JS checks for the knowledge map."""
from copy import deepcopy
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_map

ROOT=Path(__file__).resolve().parents[1]
class Markup(HTMLParser):
    def __init__(self,text):
        super().__init__();self.nodes=[];self.feed(text)
    def handle_starttag(self,tag,attrs):self.nodes.append((tag,dict(attrs)))

class KnowledgeMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))
        cls.curated=json.loads((ROOT/'content/knowledge-map.json').read_text(encoding='utf-8'))
        cls.data=build_map.make_data(cls.catalog,cls.curated)
        cls.html=(ROOT/'site/math/map/index.html').read_text(encoding='utf-8')
    def test_schema(self):
        c=self.curated;ids={r['id'] for r in self.catalog['concepts']};fields={r['id'] for r in c['disciplines']}
        self.assertEqual(len(fields),len(c['disciplines']));self.assertFalse(ids&fields);self.assertEqual(len(fields),10)
        pairs=set()
        for field in c['disciplines']:
            self.assertTrue(field['title'] and field['summary']);self.assertTrue(1<=len(field['references'])<=3)
            for ref in field['references']:self.assertRegex(ref['url'],r'^https://[^/\s]+');self.assertTrue(ref['title'])
        for e in c['edges']:
            self.assertIn(e['from'],ids|fields);self.assertIn(e['to'],ids|fields);self.assertNotEqual(e['from'],e['to'])
            self.assertTrue(e['why'].strip());self.assertLessEqual(len(e['why']),200)
            if e['from'] in ids:self.assertIn(e['to'],fields);self.assertEqual(e['type'],'application')
            else:self.assertIn(e['to'],fields);self.assertEqual(e['type'],'related')
            key=e['from'],e['to'],e['type'];self.assertNotIn(key,pairs);pairs.add(key)
    def test_invalid_schema(self):
        for mutation in ('collision','endpoint','type','why','reference'):
            bad=deepcopy(self.curated)
            if mutation=='collision':bad['disciplines'][0]['id']=self.catalog['concepts'][0]['id']
            if mutation=='endpoint':bad['edges'][0]['to']='missing'
            if mutation=='type':bad['edges'][0]['type']='equivalent'
            if mutation=='why':bad['edges'][0]['why']=' '
            if mutation=='reference':bad['disciplines'][0]['references'][0]['url']='http://example.org'
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):build_map.make_data(self.catalog,bad)
    def test_independent_dfs_and_paths(self):
        graph={r['id']:[e['target'] for e in r['relationships'] if e['type']=='strict_prerequisite'] for r in self.catalog['concepts']}
        active=set();done=set()
        def visit(node):
            self.assertNotIn(node,active,f'cycle at {node}')
            if node in done:return
            active.add(node)
            for p in graph[node]:visit(p)
            active.remove(node);done.add(node)
        for node in graph:visit(node)
        for selected in ('kalman-filter','spectral-factorization','feedback-stability','dynamic-programming','newton-method'):
            order=self.data['learning_paths'][selected];closure=set();queue=[selected]
            while queue:
                current=queue.pop()
                if current not in closure:closure.add(current);queue.extend(graph[current])
            self.assertEqual(set(order),closure);self.assertEqual(len(order),len(set(order)));self.assertEqual(order[-1],selected)
            for node in closure:
                for needed in graph[node]:self.assertLess(order.index(needed),order.index(node))
    def test_data_and_idempotent_build(self):
        expected=(json.dumps(self.data,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
        target=ROOT/'site/math/map/map-data.json';self.assertEqual(target.read_bytes(),expected)
        before={p.relative_to(ROOT/'site'):p.read_bytes() for p in (ROOT/'site').rglob('*') if p.is_file()}
        subprocess.run([sys.executable,'scripts/build.py'],cwd=ROOT,check=True,capture_output=True)
        after={p.relative_to(ROOT/'site'):p.read_bytes() for p in (ROOT/'site').rglob('*') if p.is_file()}
        self.assertEqual(before,after)
    def test_generated_page(self):
        parsed=Markup(self.html);attrs={a['id']:a for _,a in parsed.nodes if 'id' in a}
        self.assertIn('theme-toggle',attrs);self.assertIn('data-theme="dark"',self.html)
        self.assertTrue(any(tag=='link' and a.get('href')=='../../assets/styles.css' for tag,a in parsed.nodes))
        self.assertTrue(any(tag=='label' and a.get('for')=='map-search' for tag,a in parsed.nodes))
        fallback={a['data-map-fallback'] for _,a in parsed.nodes if 'data-map-fallback' in a};self.assertEqual(fallback,{n['id'] for n in self.data['nodes']})
        directory=(ROOT/'site/math/index.html').read_text(encoding='utf-8')
        # Normalize depth, comparing the entire primary navigation markup.
        nav=lambda s:re.search(r'<nav class="site-nav".*?</nav>',s,re.S).group() if 'class="site-nav"' in s else re.search(r'<nav.*?</nav>',s,re.S).group()
        self.assertEqual(nav(self.html).replace('../../','./'),nav(directory).replace('../','./'))
        self.assertIn('href="./map/">Knowledge map</a>',directory)
    @unittest.skipUnless(shutil.which('node'),'Node missing: pure graph-function test skipped')
    def test_pure_javascript(self):
        # Import as a data module so Node package detection is irrelevant.
        script=r'''
import fs from 'node:fs'; import assert from 'node:assert/strict';
const source=fs.readFileSync('site/assets/map.js','utf8');
const {neighborhood,learningPath,filterNodes}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
const data={nodes:[{id:'a',title:'Alpha',summary:'base',category:'x'},{id:'b',title:'Beta',summary:'next',category:'x'},{id:'c',title:'Gamma',summary:'other',category:'y'},{id:'field',title:'Field',summary:'use',category:'disciplines'}],edges:[{from:'b',to:'a',type:'strict_prerequisite',why:''},{from:'b',to:'c',type:'recommended_prerequisite',why:''},{from:'a',to:'c',type:'related',why:''},{from:'c',to:'a',type:'related',why:''},{from:'b',to:'field',type:'application',why:'Used here.'}]};
assert.deepEqual(learningPath(data,'b'),['a','b']); assert.deepEqual(learningPath(data,'absent'),[]);
assert.deepEqual(neighborhood(data,'a').leads.map(x=>x.id),['b']);
assert.deepEqual(neighborhood(data,'a').related.map(x=>x.id),['c']);
assert.deepEqual(neighborhood(data,'b').strict.map(x=>x.id),['a']);
assert.deepEqual(neighborhood(data,'b').recommended.map(x=>x.id),['c']);
assert.equal(neighborhood(data,'b').applications[0].why,'Used here.');
assert.deepEqual(neighborhood(data,'field').uses.map(x=>x.id),['b']);
assert.deepEqual(filterNodes(data,'alp','all').map(x=>x.id),['a']);
assert.deepEqual(filterNodes(data,'','category:y').map(x=>x.id),['c']);
assert.deepEqual(filterNodes(data,'','discipline:field').map(x=>x.id),['b','field']);
assert.deepEqual(filterNodes(data,'no match','all'),[]);
data.edges.push({from:'a',to:'b',type:'strict_prerequisite'});assert.throws(()=>learningPath(data,'b'),/cycle/);
'''
        subprocess.run(['node','--input-type=module','-e',script],cwd=ROOT,check=True,capture_output=True,text=True)
    def test_wording(self):
        for text in (self.html,json.dumps(self.curated)):
            self.assertIsNone(re.search(r'\b(?:lecture|homework|exam|instructor|syllabus)\b',text,re.I))
        self.assertNotIn('ENEE-',json.dumps(self.data))

if __name__=='__main__':unittest.main()
