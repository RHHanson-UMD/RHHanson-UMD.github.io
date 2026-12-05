"""Static checks on the shared stylesheet; stdlib only, no browser."""
from pathlib import Path
import re
import unittest

CSS = (Path(__file__).resolve().parents[1]/'site/assets/styles.css').read_text(encoding='utf-8')


def rule(selector):
    """Return the declarations of the first top-level rule for an exact selector."""
    match = re.search(r'(?:^|[}\s])' + re.escape(selector) + r'\{([^}]*)\}', CSS)
    return match.group(1) if match else None


class SharedStyleTests(unittest.TestCase):
    def test_footer_links_wrap_on_narrow_screens(self):
        # Seven footer links measure about 480px in one row, so they must
        # wrap or a 320px phone scrolls sideways on every page.
        declarations = rule('.footer-links')
        self.assertIsNotNone(declarations)
        self.assertIn('display:flex', declarations)
        self.assertIn('flex-wrap:wrap', declarations)


if __name__ == '__main__':
    unittest.main()
