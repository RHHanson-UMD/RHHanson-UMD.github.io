"""The Math Concepts sub-menu: on every page under site/math/, one bar with exactly the six section links in order,
each resolving to its page, and at most one current link (only on that link's own page); on no page outside math/."""
import posixpath
import re
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / 'site'
EXPECTED = [('All concepts', 'math/'), ('Knowledge map', 'math/map/'), ('Concept graph', 'math/graph/'),
            ('Learning tracks', 'math/tracks/'), ('Mathematical conventions', 'math/conventions/'),
            ('Concept relationships', 'math/relationships/')]
BAR = re.compile(r'<nav class="study-tools container" aria-label="Math Concepts">(.*?)</nav>', re.S)
LINK = re.compile(r'<a href="([^"]+)"( aria-current="page")?>([^<]+)</a>')


class MathSubmenu(unittest.TestCase):
    def test_every_math_page_has_the_bar(self):
        pages = sorted(SITE.glob('math/**/*.html'))
        self.assertGreater(len(pages), 250)
        for path in pages:
            rel = path.relative_to(SITE).as_posix()
            with self.subTest(page=rel):
                html = path.read_text(encoding='utf-8')
                bars = BAR.findall(html)
                self.assertEqual(len(bars), 1, 'one Math Concepts bar')
                self.assertLess(html.index('</header>'), html.index('aria-label="Math Concepts"'))
                self.assertLess(html.index('aria-label="Math Concepts"'), html.index('<main'))
                links = LINK.findall(bars[0])
                self.assertEqual([label for _, _, label in links], [label for label, _ in EXPECTED])
                here = posixpath.dirname(rel)
                for (href, _, label), (_, target) in zip(links, EXPECTED):
                    resolved = posixpath.normpath(posixpath.join(here, href)) + '/'
                    self.assertEqual(resolved, target, label)
                current = [label for _, cur, label in links if cur]
                self.assertLessEqual(len(current), 1)
                own = [label for label, target in EXPECTED if rel == target + 'index.html']
                self.assertEqual(current, own)

    def test_no_page_outside_math_has_the_bar(self):
        for path in sorted(SITE.rglob('*.html')):
            rel = path.relative_to(SITE).as_posix()
            if rel.startswith('math/'):
                continue
            with self.subTest(page=rel):
                self.assertNotIn('aria-label="Math Concepts"', path.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
