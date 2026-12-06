"""Independent editorial, navigation, and reproducibility checks for learning tracks."""
import copy
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_tracks import load_tracks


class TrackLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.links = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'p' and attrs.get('class') == 'concept-tracks': self.active = True
        if self.active and tag == 'a': self.links.append(attrs)
    def handle_endtag(self, tag):
        if tag == 'p': self.active = False


class MathTracksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((ROOT / 'content/math-concepts.json').read_text(encoding='utf-8'))
        cls.concepts = {c['id']: c for c in cls.catalog['concepts']}
        cls.tracks = json.loads((ROOT / 'content/math-tracks.json').read_text(encoding='utf-8'))['tracks']

    def test_schema(self):
        ids = [t['id'] for t in self.tracks]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 14)
        for t in self.tracks:
            self.assertRegex(t['id'], r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
            self.assertIn(t['stage'], ('foundations', 'core undergraduate', 'advanced undergraduate', 'graduate'))
            self.assertTrue(t['title'].strip()); self.assertTrue(t['summary'].strip())
            steps = [s['id'] for s in t['steps']]
            self.assertTrue(steps); self.assertEqual(len(steps), len(set(steps)))
            for s in t['steps']:
                self.assertIn(s['id'], self.concepts)
                self.assertNotEqual(self.concepts[s['id']]['publication_status'], 'planned')
                self.assertIsInstance(s.get('note', ''), str)
                self.assertLessEqual(len(s.get('note', '')), 120)

    def test_prerequisite_order(self):
        for t in self.tracks:
            positions = {s['id']: n for n, s in enumerate(t['steps'])}
            for slug, n in positions.items():
                for r in self.concepts[slug]['relationships']:
                    if r['type'] == 'strict_prerequisite' and r['target'] in positions:
                        self.assertLess(positions[r['target']], n, (t['id'], slug, r['target']))

    def test_graduate_topological_ties(self):
        for t in self.tracks:
            if t['stage'] != 'graduate': continue
            ids = [s['id'] for s in t['steps']]
            self.assertGreaterEqual(len(ids), 12); self.assertLessEqual(len(ids), 25)
            completed = set()
            for slug in ids:
                eligible = [i for i, c in self.concepts.items() if i in ids and i not in completed and all(r['target'] not in ids or r['target'] in completed for r in c['relationships'] if r['type'] in ('strict_prerequisite', 'recommended_prerequisite'))]
                self.assertTrue(eligible)
                self.assertEqual(slug, eligible[0])
                completed.add(slug)

    def test_introductory_coverage(self):
        included = {s['id'] for t in self.tracks for s in t['steps']}
        self.assertFalse([i for i, c in self.concepts.items() if c['difficulty'] == 'introductory' and i not in included])
        print('\nConcepts in no learning track (informational):', ', '.join(i for i in self.concepts if i not in included) or 'none')

    def test_previous_next_links(self):
        for slug in self.concepts:
            parser = TrackLinks()
            parser.feed((ROOT / f'site/math/{slug}/index.html').read_text(encoding='utf-8'))
            expected = []
            for t in self.tracks:
                ids = [s['id'] for s in t['steps']]
                if slug not in ids: continue
                n = ids.index(slug)
                expected.append({'href': f'../tracks/{t["id"]}/#step-{slug}'})
                if n: expected.append({'href': f'../{ids[n-1]}/', 'aria-label': f'Previous in {t["title"]}'})
                if n + 1 < len(ids): expected.append({'href': f'../{ids[n+1]}/', 'aria-label': f'Next in {t["title"]}'})
            self.assertEqual(parser.links, expected, slug)

    def test_pages_and_external_prerequisites(self):
        earlier = {}
        directory = (ROOT / 'site/math/tracks/index.html').read_text(encoding='utf-8')
        for t in self.tracks:
            html = (ROOT / f'site/math/tracks/{t["id"]}/index.html').read_text(encoding='utf-8')
            self.assertIn(f'href="./{t["id"]}/"', directory)
            current = {s['id'] for s in t['steps']}
            for step in t['steps']:
                slug = step['id']; c = self.concepts[slug]
                self.assertIn(f'id="step-{slug}"', html)
                self.assertIn(f'href="../../{slug}/"', html)
                self.assertIn(c['difficulty'].title(), html)
                row = re.search(fr'<li id="step-{slug}">(.*?)</li>', html, re.S).group(1)
                required = [r['target'] for r in c['relationships'] if r['type'] == 'strict_prerequisite' and r['target'] not in current and r['target'] in earlier]
                self.assertEqual('Needs first from other tracks:' in row, bool(required))
                for target in required:
                    self.assertIn(f'href="../{earlier[target]}/#step-{target}"', row)
            for step in t['steps']: earlier.setdefault(step['id'], t['id'])
        sample = (ROOT / 'site/math/variance/index.html').read_text(encoding='utf-8')
        # Exact shared primary navigation, normalizing only depth to the root.
        expected = re.search(r'<nav\b.*?</nav>', sample, re.S).group().replace('../../', 'ROOT/')
        for path in (ROOT / 'site/math/tracks').rglob('index.html'):
            html = path.read_text(encoding='utf-8')
            self.assertIn('data-theme="dark"', html); self.assertIn('id="theme-toggle"', html)
            self.assertIn('<footer>', html); self.assertIn('assets/app.js', html)
            depth = len(path.relative_to(ROOT / 'site').parts) - 1
            nav = re.search(r'<nav\b.*?</nav>', html, re.S).group().replace('../' * depth, 'ROOT/')
            self.assertEqual(nav, expected)
            main = re.search(r'<main\b.*?</main>', html, re.S).group()
            text = unescape(re.sub('<[^>]+>', ' ', main))
            self.assertNotRegex(text.lower(), r'\b(?:lecture|homework|exam|instructor|syllabus)\b')
            self.assertFalse(re.search(r'\b[A-Z]{3,4}[- ]\d{3}\b', text))

    def test_rebuild_is_idempotent(self):
        paths = list((ROOT / 'site/math').rglob('*.html'))
        before = {p: p.read_bytes() for p in paths}
        subprocess.run([sys.executable, 'scripts/build.py'], cwd=ROOT, check=True, capture_output=True)
        self.assertEqual(set(paths), set((ROOT / 'site/math').rglob('*.html')))
        for p, content in before.items():
            self.assertEqual(p.read_bytes(), content, p)
            self.assertTrue(content.endswith(b'\n')); self.assertNotIn(b'\r\n', content)

    def test_generator_rejects_invalid_editorial_data(self):
        for mutation in ('path', 'duplicate', 'stage', 'unknown', 'step-duplicate', 'note', 'order'):
            tracks = copy.deepcopy(self.tracks)
            if mutation == 'path': tracks[0]['id'] = '../escape'
            if mutation == 'duplicate': tracks[1]['id'] = tracks[0]['id']
            if mutation == 'stage': tracks[0]['stage'] = 'unknown'
            if mutation == 'unknown': tracks[0]['steps'][0]['id'] = 'missing'
            if mutation == 'step-duplicate': tracks[0]['steps'].append(tracks[0]['steps'][0])
            if mutation == 'note': tracks[0]['steps'][0]['note'] = 'x' * 121
            if mutation == 'order': tracks[0]['steps'].reverse()
            with patch('build_tracks.json.loads', return_value={'tracks': tracks}):
                with self.assertRaises(ValueError, msg=mutation): load_tracks(self.catalog)
