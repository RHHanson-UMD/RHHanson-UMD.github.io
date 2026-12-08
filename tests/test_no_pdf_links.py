"""Open-source links must lead to landing pages rather than PDF files."""
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Hrefs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []

    def handle_starttag(self, tag, attrs):
        self.urls.extend(value for name, value in attrs if name == 'href' and value)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def pdf_links(root):
    """Return file/URL diagnostics for generated hrefs and source JSON values."""
    issues = []
    files = sorted((root / 'site').rglob('*.html'))
    files += sorted((root / 'content').glob('*.json'))
    source = root / 'docs/open-sources/sources.json'
    if source.exists():
        files.append(source)
    for file in files:
        text = file.read_text(encoding='utf-8')
        if file.suffix == '.html':
            parser = Hrefs()
            parser.feed(text)
            urls = parser.urls
        else:
            urls = strings(json.loads(text))
        for url in urls:
            if urlsplit(url).path.lower().endswith('.pdf'):
                issues.append(f'{file.relative_to(root).as_posix()}: {url}')
    return issues


class NoPdfLinksTests(unittest.TestCase):
    def test_no_pdf_links(self):
        issues = pdf_links(ROOT)
        self.assertEqual(issues, [], 'Direct PDF links:\n' + '\n'.join(issues))

    def test_planted_pdf_links(self):
        for file in ('site/nested/index.html', 'content/example.json', 'docs/open-sources/sources.json'):
            for url in ('https://example.org/book.pdf', 'https://example.org/book.PDF?download=1#page=2', '../book.PdF#page=3'):
                with self.subTest(file=file, url=url), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    path = root / file
                    path.parent.mkdir(parents=True)
                    text = f"<a HREF='{url}'>Book</a>" if file.endswith('.html') else json.dumps({'nested': [{'url': url}]})
                    path.write_text(text, encoding='utf-8')
                    self.assertEqual(pdf_links(root), [f'{file}: {url}'])

    def test_landing_pages_and_non_href_attributes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'site').mkdir()
            (root / 'site/index.html').write_text(
                '<a href="https://example.org/book.html?format=.pdf#book.pdf">Book</a>'
                '<a href="https://example.org/book.pdf.html">Details</a>'
                '<img src="example.pdf">', encoding='utf-8')
            self.assertEqual(pdf_links(root), [])


if __name__ == '__main__':
    unittest.main()
