"""Discover portal figures and require one current provenance record each.

Matching key: (site-relative file path, figure_id). A raster/SVG asset gets
figure_id='asset-'+slug(path). An HTML occurrence gets slug(page)+'-'+slug(
'demo-'+data-demo, or '<svg|img|canvas>-id-'+id, or '<tag>-<ordinal>').
Ordinals count top-level occurrences of that tag on that page. Explicit IDs
are preferred when supplied by the page. Keys are derived from the site, not
from a hard-coded list of today's figures. Duplicate occurrences stay visible.

Image assets are inventoried once at their own site-relative path, including
favicon.svg; rel=icon links do not create one duplicate per page. HTML img/svg/
canvas occurrences are also inventoried on their containing page. Descendant
SVG components and graphics within a declared demo belong to that logical
figure. Runtime SVGs/tables/text results are covered by their data-demo root,
including demos that currently render numbers rather than an SVG. true/false
are directory-card filter flags, not demos. The homepage root SVG includes
its surrounding decorative CSS hero-art treatment. This scans local markup
and the declared runtime-demo entry points; it is not a browser or rights audit.
"""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from validate_figures import validate

IMAGE_SUFFIXES = {'.svg', '.png', '.jpg', '.jpeg', '.gif', '.webp'}
VOID_TAGS = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
             'meta', 'param', 'source', 'track', 'wbr'}


def slug(value):
    value = re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')
    if not value:
        raise ValueError('figure locator needs an alphanumeric stable key')
    return value


def page_key(page, locator):
    return page, slug(page)+'-'+slug(locator)


class PageFigures(HTMLParser):
    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.page = page
        self.figures = []
        self.stack = []
        self.ordinals = Counter()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        inside_demo, inside_svg = self.stack[-1][1:] if self.stack else (False, False)
        is_demo = 'data-demo' in attrs and attrs['data-demo'] not in ('true', 'false')
        if is_demo:
            name = attrs['data-demo']
            if not name:
                raise ValueError(f'{self.page}: empty data-demo name')
            self.figures.append(page_key(self.page, 'demo-'+name))
        if tag in ('svg', 'img', 'canvas') and not (inside_demo or is_demo or inside_svg):
            self.ordinals[tag] += 1
            locator = (f'{tag}-id-{attrs["id"]}' if attrs.get('id')
                       else f'{tag}-{self.ordinals[tag]}')
            self.figures.append(page_key(self.page, locator))
        if tag not in VOID_TAGS:
            self.stack.append((tag, inside_demo or is_demo, inside_svg or tag == 'svg'))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break


def scan_figures(site):
    figures = []
    vendor = site/'assets/vendor'
    for path in sorted(site.rglob('*')):
        if not path.is_file() or path.is_relative_to(vendor):
            continue
        page = path.relative_to(site).as_posix()
        if path.suffix.lower() in IMAGE_SUFFIXES:
            figures.append((page, 'asset-'+slug(page)))
        if path.suffix.lower() == '.html':
            parser = PageFigures(page)
            parser.feed(path.read_text(encoding='utf-8'))
            parser.close()
            figures.extend(parser.figures)
    return figures


def inventory_errors(document, site):
    errors = [f'invalid metadata: {key}: {message}' for key, message in validate(document)]
    if errors:
        return errors
    found = Counter(scan_figures(site))
    recorded = Counter((r['page'], r['figure_id']) for r in document['records'])
    missing = found.keys()-recorded.keys()
    orphaned = recorded.keys()-found.keys()
    if missing:
        errors.append('missing provenance records: '+repr(sorted(missing)))
    if orphaned:
        errors.append('orphaned provenance records: '+repr(sorted(orphaned)))
    for key in sorted(found.keys() | recorded.keys()):
        if found[key] > 1 or recorded[key] > 1:
            errors.append(f'expected exactly one figure and record: {key}')
    return errors


class FigureInventoryTests(unittest.TestCase):
    def load_records(self):
        return json.loads((ROOT/'content/figures.json').read_text(encoding='utf-8'))

    def test_metadata_valid(self):
        self.assertEqual(validate(self.load_records()), [])

    def test_inventory_complete(self):
        self.assertEqual(inventory_errors(self.load_records(), ROOT/'site'), [])

    def test_generator_paths_exist(self):
        # Multiple drawing/engine paths are separated by '; ', as documented
        # beside the inventory. This is existence checking, not rights approval.
        for record in self.load_records()['records']:
            if record['basis'] != 'original-computed':
                continue
            for name in record['generator'].split('; '):
                with self.subTest(figure=record['figure_id'], generator=name):
                    path = (ROOT/name).resolve()
                    self.assertTrue(path.is_relative_to(ROOT))
                    self.assertTrue(path.is_file())

    def test_scan_assets_markup_demos_and_flags(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            (site/'assets/vendor').mkdir(parents=True)
            (site/'assets/vendor/excluded.svg').write_text('<svg/>', encoding='utf-8')
            (site/'assets/vendor/excluded.html').write_text('<svg/>', encoding='utf-8')
            suffixes = ('.svg', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.PNG')
            for i, suffix in enumerate(suffixes):
                (site/f'asset{i}{suffix}').write_bytes(b'fixture')
            (site/'example.html').write_text('''<html><head><link rel="icon" href="asset0.svg"></head><body>
                <a data-demo="true">Interactive filter flag</a><a data-demo="false">Text-only flag</a>
                <svg id="hero"><g><svg><circle/></svg></g></svg>
                <img src="asset1.png"><canvas id="plot"></canvas><svg/>
                <section data-demo="new-demo"><svg/><table><tr><td>Output</td></tr></table></section>
                </body></html>''', encoding='utf-8')
            expected = [(f'asset{i}{s}', 'asset-'+slug(f'asset{i}{s}')) for i, s in enumerate(suffixes)]
            expected += [page_key('example.html', key) for key in
                         ('svg-id-hero', 'img-1', 'canvas-id-plot', 'svg-2', 'demo-new-demo')]
            self.assertCountEqual(scan_figures(site), expected)

    def test_missing_or_orphaned_or_duplicate_record(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory)
            page = site/'index.html'
            page.write_text('<svg id="hero"/>', encoding='utf-8')
            document = {'records': [{'figure_id': page_key('index.html', 'svg-id-hero')[1],
                        'page': 'index.html', 'basis': 'original-computed', 'generator': 'site/index.html',
                        'reviewed': {'date': '2026-12-05', 'by': 'Synthetic test reviewer'}}]}
            self.assertEqual(inventory_errors(document, site), [])
            self.assertIn('missing provenance records:', inventory_errors({'records': []}, site)[0])
            page.write_text('', encoding='utf-8')
            self.assertIn('orphaned provenance records:', inventory_errors(document, site)[0])
            document['records'].append(document['records'][0].copy())
            self.assertIn('duplicate figure_id', ' '.join(inventory_errors(document, site)))

    def test_duplicate_markup_and_empty_demo_fail(self):
        parser = PageFigures('index.html')
        parser.feed('<svg id="hero"/><svg id="hero"/>')
        self.assertEqual(Counter(parser.figures)[page_key('index.html', 'svg-id-hero')], 2)
        with self.assertRaisesRegex(ValueError, 'empty data-demo name'):
            PageFigures('index.html').feed('<section data-demo="">')


if __name__ == '__main__':
    unittest.main()
