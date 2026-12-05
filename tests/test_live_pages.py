"""Offline tests for the post-deployment Pages verification gate."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.verify_live_site import FILES, inspect_payloads  # noqa: E402

SHA = "0123456789abcdef0123456789abcdef01234567"


def expected_pages():
    return {
        "deployment-sha.txt": SHA + "\n",
        "index.html": (
            '<html lang="en" data-theme="dark">'
            '<button id="theme-toggle"></button>'
            '<section id="courses"></section>'
            '<a href="./quick-reference.html">Quick Reference</a>'
            '<a href="./resources.html">Learning Resources</a>'
            '<a href="./open-library.html">Open Library</a>'
            '<a href="./about.html">About</a></html>'
        ),
        "resources.html": (
            '<html lang="en" data-theme="dark">'
            '<button id="theme-toggle"></button>'
            '<input id="resource-search"></html>'
        ),
        "open-library.html": (
            '<html lang="en" data-theme="dark">'
            '<button id="theme-toggle"></button>'
            '<input id="library-search"></html>'
        ),
        "about.html": (
            '<html lang="en" data-theme="dark">'
            '<button id="theme-toggle"></button>'
            '<section id="about"></section></html>'
        ),
        "quick-reference.html": (
            '<html lang="en" data-theme="dark">'
            '<button id="theme-toggle"></button>'
            '<input id="quick-search"></html>'
        ),
        "assets/styles.css": ':root {color-scheme:dark;--bg:#0d141f}',
        "assets/app.js": "const key='learning-lab-theme';",
        "math/index.html": '<input id="concept-search">',
        "math/orthogonal-projection/index.html": '<section data-demo="projection">',
        "assets/math.js": "import {} from './vendor/learning-core/foundations.js';",
        "assets/math.css": '.concept-grid { display: grid }',
        "assets/vendor/learning-core/foundations.js": 'export function project() {}',
    }


class LivePagesGateTests(unittest.TestCase):
    def test_known_good_artifact(self):
        self.assertEqual(inspect_payloads(expected_pages(), SHA), [])

    def test_version_marker_rejects_old_deployment(self):
        pages = expected_pages()
        pages["deployment-sha.txt"] = "f" * 40
        self.assertIn("Deployment marker differs",
                      " ".join(inspect_payloads(pages, SHA)))

    def test_readme_served_instead_of_homepage(self):
        pages = expected_pages()
        pages["index.html"] = "<html><body><h1>README.md</h1></body></html>"
        errors = " ".join(inspect_payloads(pages, SHA))
        self.assertIn("Homepage", errors)
        self.assertIn("Quick Reference navigation", errors)

    def test_missing_quick_reference_fails(self):
        pages = expected_pages()
        del pages["quick-reference.html"]
        self.assertIn("Missing response: quick-reference.html",
                      inspect_payloads(pages, SHA))

    def test_missing_standalone_page_fails(self):
        for path in ("resources.html", "open-library.html", "about.html"):
            pages = expected_pages()
            pages[path] = "<html><body>Not found</body></html>"
            self.assertTrue(inspect_payloads(pages, SHA), path)

    def test_missing_stylesheet_fails(self):
        pages = expected_pages()
        pages["assets/styles.css"] = "body { color: red }"
        self.assertTrue(any("Stylesheet" in error
                            for error in inspect_payloads(pages, SHA)))

    def test_all_expected_paths(self):
        self.assertEqual(set(expected_pages()), set(FILES))

    def test_missing_math_directory_or_engine_fails(self):
        for path in ('math/index.html', 'assets/vendor/learning-core/foundations.js'):
            pages = expected_pages()
            pages[path] = '<html>Not found</html>'
            self.assertTrue(any('Math Concepts' in error for error in inspect_payloads(pages, SHA)))


if __name__ == "__main__":
    unittest.main()
