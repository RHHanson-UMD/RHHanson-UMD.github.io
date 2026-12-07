"""Catalog integrity, generated navigation, and independent consumer math checks."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_math import load_catalog
from verify_site import check_local_links, LocalLinks


class MathTests(unittest.TestCase):
    def test_all_math_pages_and_local_links(self):
        data = load_catalog()
        expected = {'math/index.html', 'math/conventions/index.html', 'math/relationships/index.html', 'math/map/index.html', 'math/graph/index.html'}
        expected.update(f'math/{c["id"]}/index.html' for c in data['concepts'] if c['publication_status'] != 'planned')
        expected.update(f'math/categories/{c["id"]}/index.html' for c in data['categories'])
        tracks = json.loads((ROOT / 'content/math-tracks.json').read_text(encoding='utf-8'))['tracks']
        expected.add('math/tracks/index.html')
        expected.update(f'math/tracks/{t["id"]}/index.html' for t in tracks)
        actual = {p.relative_to(ROOT / 'site').as_posix() for p in (ROOT / 'site/math').rglob('*.html')}
        self.assertEqual(actual, expected)
        for name in sorted(expected):
            page = ROOT / 'site' / name
            html = page.read_text(encoding='utf-8')
            check_local_links(page, html)
            self.assertIn('data-theme="dark"', html)
            self.assertIn('id="theme-toggle"', html)
            self.assertIn('Math Concepts', html)
            parser = LocalLinks()
            parser.feed(html)
            # Also check in-page section anchors; site verifier checks file paths.
            for _, _, link in parser.links:
                if link.startswith('#'):
                    self.assertIn(f'id="{link[1:]}"', html)

    def test_catalog_rejects_unknown_references_cycles_and_unsafe_paths(self):
        original = load_catalog()
        for mutation in ('unknown', 'cycle', 'path', 'duplicate', 'category', 'relation', 'status', 'url', 'engine', 'date', 'reference'):
            data = copy.deepcopy(original)
            if mutation == 'unknown': data['concepts'][0]['relationships'] = [{'type':'related','target':'missing'}]
            if mutation == 'cycle':
                data['concepts'][0]['relationships'] = [{'type':'strict_prerequisite','target':data['concepts'][1]['id']}]
                data['concepts'][1]['relationships'] = [{'type':'strict_prerequisite','target':data['concepts'][0]['id']}]
            if mutation == 'path': data['concepts'][0]['id'] = '../outside'
            if mutation == 'duplicate': data['concepts'].append(data['concepts'][0])
            if mutation == 'category': data['concepts'][0]['secondary_categories'] = ['missing']
            if mutation == 'relation': data['concepts'][0]['relationships'][0]['type'] = 'unknown'
            if mutation == 'status': data['concepts'][0]['publication_status'] = 'complete-ish'
            if mutation == 'url': data['concepts'][0]['url'] = '/elsewhere/'
            if mutation == 'engine': data['concepts'][0]['engine'] = 'missing'
            if mutation == 'date': data['concepts'][0]['last_verified'] = None
            if mutation == 'reference': data['concepts'][0]['references'] = []
            real_loads = json.loads
            def read_json(payload):
                parsed = real_loads(payload)
                return data if isinstance(parsed, dict) and 'concepts' in parsed else parsed
            with patch('build_math.json.loads', side_effect=read_json):
                with self.assertRaises(ValueError): load_catalog()

    def test_consumer_mathematics(self):
        subprocess.run(['node', '--test', 'tests/math.test.mjs'], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
