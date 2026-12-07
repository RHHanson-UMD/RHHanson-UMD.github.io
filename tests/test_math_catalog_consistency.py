"""Catalog audit extends generator validation with record/field diagnostics.
Reporting helpers expose asymmetric related edges and cross-record aliases;
structural checks here additionally prevent duplicates, orphans and stale pages.
"""
from collections import Counter,defaultdict
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import re
import tempfile
import unittest
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
TYPES={'strict_prerequisite','recommended_prerequisite','related','application'}
# Values currently used by this audited catalog. Publication of a new status
# requires an explicit editorial update here as well as generator validation.
PUBLICATION={'draft'}
VERIFICATION={'cross_checked'}
RESERVED={'categories','conventions','relationships','map','graph','tracks'}

def asymmetric(data):
    rows={r['id']:r for r in data['concepts']}
    return sorted((r['id'],e['target']) for r in rows.values() for e in r['relationships'] if e['type']=='related' and e['target'] in rows and not any(x=={'type':'related','target':r['id']} for x in rows[e['target']]['relationships']))

def shared_aliases(data):
    aliases=defaultdict(set)
    for r in data['concepts']:
        for a in r['alternative_names']+r['abbreviations']:aliases[a.strip().casefold()].add(r['id'])
    return {a:sorted(ids) for a,ids in sorted(aliases.items()) if len(ids)>1}

def https_reference(url):
    try:
        parts=urlsplit(url)
        return parts.scheme=='https' and bool(parts.hostname) and not re.search(r'\s',url)
    except (ValueError,TypeError):return False

def problems(rule,data,site=None,today=None):
    today=today or date.today();rows=data['concepts'];ids={r['id'] for r in rows};cats={c['id'] for c in data['categories']};out=[]
    def error(r,field,detail):out.append(f'{r}: {field}: {detail}')
    if rule==1:
        counts=Counter(r['id'] for r in rows)
        for r in rows:
            key=r['id']
            if counts[key]>1 or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',key):error(key,'id','duplicate or not kebab-case')
            if r['url']!=f'/math/{key}/':error(key,'url','not canonical')
            if r['category'] not in cats:error(key,'category','unknown')
            if not set(r['secondary_categories'])<=cats:error(key,'secondary_categories','unknown')
    if rule==2:
        graph={r['id']:[e['target'] for e in r['relationships'] if e['type']=='strict_prerequisite'] for r in rows}
        for r in rows:
            edges=[(e['type'],e['target']) for e in r['relationships']]
            for typ,target in edges:
                if typ not in TYPES or target not in ids or target==r['id']:error(r['id'],'relationships',f'invalid {typ} -> {target}')
            if len(edges)!=len(set(edges)):error(r['id'],'relationships','duplicate pair')
        active=set();done=set()
        def visit(key):
            if key in active:error(key,'relationships','strict prerequisite cycle');return
            if key in done or key not in graph:return
            active.add(key)
            for target in graph[key]:visit(target)
            active.remove(key);done.add(key)
        for key in sorted(graph):visit(key)
    if rule==3:
        incoming={e['target'] for r in rows for e in r['relationships']}
        for r in rows:
            if not r['relationships'] and r['id'] not in incoming:error(r['id'],'relationships','orphan')
        for source,target in asymmetric(data):error(source,'relationships',f'nonreciprocal related -> {target}')
    if rule==4:
        for r in rows:
            for field,allowed in [('publication_status',PUBLICATION),('verification_status',VERIFICATION)]:
                if r[field] not in allowed:error(r['id'],field,'unknown current value')
            try:
                day=date.fromisoformat(r['last_verified'])
                if day.isoformat()!=r['last_verified'] or day>today:raise ValueError()
            except (ValueError,TypeError):error(r['id'],'last_verified','invalid or future ISO date')
            if r['verification_status']=='verified' and not re.search(r'test[\w/.-]*\.(?:py|js)',r['verification']):error(r['id'],'verification','verified record must name its test')
    if rule==5:
        for r in rows:
            urls=[]
            for ref in r['references']:
                url=ref.get('url','');urls.append(url)
                if not ref.get('title','').strip() or not https_reference(url):error(r['id'],'references','title or https URL missing')
            if len(urls)!=len(set(urls)):error(r['id'],'references','duplicate URL')
    if rule==6:
        for r in rows:
            for field in ('alternative_names','abbreviations'):
                names=[a.strip().casefold() for a in r[field]]
                if len(names)!=len(set(names)):error(r['id'],field,'duplicate alias')
            alternatives={a.strip().casefold() for a in r['alternative_names']}
            abbreviations={a.strip().casefold() for a in r['abbreviations']}
            if alternatives & abbreviations:error(r['id'],'alternative_names/abbreviations','duplicate alias across fields')
    if rule==7:
        for r in rows:
            if not set(r['courses'])<={'ENEE-620','ENEE-630','ENEE-641'}:error(r['id'],'courses','unknown course')
    if rule==8:
        math=Path(site)/'math'
        actual={p.parent.name for p in math.glob('*/index.html') if p.parent.name not in RESERVED}
        for key in sorted(ids-actual):error(key,'page','missing site/math/<id>/index.html')
        for key in sorted(actual-ids):error(key,'page','stale concept page')
    if rule==9:
        by_id={r['id']:r for r in rows}
        rank={'introductory':0,'intermediate':1,'advanced':2}
        for r in rows:
            for e in r['relationships']:
                if e['type'] in ('strict_prerequisite','recommended_prerequisite') and e['target'] in by_id:
                    target=by_id[e['target']]
                    if rank[target['difficulty']]>rank[r['difficulty']]:error(r['id'],'difficulty',f"prerequisite {target['id']} is harder ({target['difficulty']})")
    if rule==10:
        for r in rows:
            prerequisites={e['target'] for e in r['relationships'] if e['type'] in ('strict_prerequisite','recommended_prerequisite')}
            related={e['target'] for e in r['relationships'] if e['type']=='related'}
            for target in sorted(prerequisites & related):error(r['id'],'relationships',f'related and prerequisite -> {target}')
    return out

class CatalogConsistencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=json.loads((ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))
    def check(self,rule,mutate):
        self.assertEqual(problems(rule,self.data,ROOT/'site'),[])
        # Small independent in-memory catalog, no production file mutations.
        fixture={'categories':deepcopy(self.data['categories']),'concepts':deepcopy(self.data['concepts'][:2])}
        a,b=fixture['concepts'];a['relationships']=[{'type':'related','target':b['id']}];b['relationships']=[{'type':'related','target':a['id']}]
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp)
            for r in fixture['concepts']:
                p=site/'math'/r['id']/'index.html';p.parent.mkdir(parents=True);p.write_text('fixture',encoding='utf-8')
            self.assertEqual(problems(rule,fixture,site),[])
            mutate(fixture,site)
            issues=problems(rule,fixture,site);self.assertTrue(issues,f'Rule {rule} did not catch fixture')
            self.assertTrue(all(':' in message for message in issues),issues)
    def test_1_ids(self):self.check(1,lambda d,s:d['concepts'][0].update(url='/bad/'))
    def test_2_relationships(self):self.check(2,lambda d,s:d['concepts'][0]['relationships'].append({'type':'related','target':'missing'}))
    def test_3_symmetry_orphans(self):self.check(3,lambda d,s:d['concepts'][0].update(relationships=[]))
    def test_4_status(self):self.check(4,lambda d,s:d['concepts'][0].update(last_verified='2999-01-01'))
    def test_5_references(self):self.check(5,lambda d,s:d['concepts'][0]['references'].append(deepcopy(d['concepts'][0]['references'][0])))
    def test_6_aliases(self):self.check(6,lambda d,s:d['concepts'][0].update(alternative_names=['same','Same']))
    def test_7_courses(self):self.check(7,lambda d,s:d['concepts'][0].update(courses=['UNKNOWN']))
    def test_8_generated_pages(self):self.check(8,lambda d,s:(s/'math'/d['concepts'][0]['id']/'index.html').unlink())
    def test_9_difficulty_order(self):
        for typ in ('strict_prerequisite','recommended_prerequisite'):
            for easy,hard in (('introductory','intermediate'),('intermediate','advanced'),('introductory','advanced')):
                with self.subTest(type=typ,easy=easy,hard=hard):
                    def mutate(d,s):
                        a,b=d['concepts'];a['difficulty']=easy;b['difficulty']=hard
                        a['relationships']=[{'type':typ,'target':b['id']}]
                    self.check(9,mutate)
    def test_10_no_overlapping_types(self):
        for typ in ('strict_prerequisite','recommended_prerequisite'):
            with self.subTest(type=typ):
                self.check(10,lambda d,s:d['concepts'][0]['relationships'].append({'type':typ,'target':d['concepts'][1]['id']}))
    def test_cross_field_aliases_and_reference_hosts(self):
        d=deepcopy(self.data);record=d['concepts'][0]
        record.update(alternative_names=['shared'],abbreviations=['SHARED'])
        self.assertTrue(any('alternative_names/abbreviations' in p for p in problems(6,d)))
        record['references'][0]['url']='https://?missing-host'
        self.assertTrue(any(': references:' in p for p in problems(5,d)))
        self.assertTrue(https_reference('https://example.org/path?query=value#part'))
        self.assertFalse(https_reference('https://[broken'))
    def test_cycle_and_additional_metadata_failures(self):
        d=deepcopy(self.data);a,b=d['concepts'][:2]
        a['relationships']=[{'type':'strict_prerequisite','target':b['id']}];b['relationships']=[{'type':'strict_prerequisite','target':a['id']}]
        self.assertTrue(any('cycle' in p for p in problems(2,d)))
        a.update(verification_status='verified',verification='No named check')
        self.assertTrue(any(': verification:' in p for p in problems(4,d)))
        self.assertIsInstance(shared_aliases(self.data),dict)

if __name__=='__main__':unittest.main()
