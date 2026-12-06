"""Structural coverage mapping for #33; content status is manually audited.

The documentation table is authoritative about covered/partial/missing topics.
These checks only keep its cited record IDs and built pages from going stale.
"""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHEET_RECORDS = {'M00': ['exponent-rules', 'complex-arithmetic'],
 'M01': ['derivative-rules'],
 'M02': ['antiderivatives'],
 'M03': ['gaussian-integrals'],
 'M04': ['integration-techniques', 'leibniz-integral-rule', 'interchanging-limits'],
 'M05': ['jacobian-change-of-variables'],
 'M06': ['logarithm-rules', 'exponent-rules', 'floor-ceiling-modulo'],
 'M07': ['series-and-sums'],
 'M08': ['combinatorics', 'complexity-analysis'],
 'M09': ['recurrence-relations', 'master-theorem'],
 'M10': ['complex-arithmetic', 'complex-exponential', 'trig-identities', 'roots-of-unity'],
 'M11': ['fourier-transform', 'discrete-convolution', 'z-transform', 'parseval-theorem'],
 'M12': ['vectors-matrices', 'determinants-inverses', 'singular-value-decomposition'],
 'M13': ['block-inverse-woodbury'],
 'M14': ['cauchy-schwarz',
         'orthogonal-projection',
         'least-squares',
         'singular-value-decomposition',
         'quadratic-forms'],
 'M15': ['positive-semidefinite-matrices',
         'eigenvalues-eigenvectors',
         'matrix-decompositions',
         'covariance'],
 'M16': ['expectation',
         'covariance',
         'conditional-probability',
         'variance',
         'law-of-total-variance',
         'gaussian-moments',
         'moment-generating-functions',
         'derivative-rules']}


class MathCoverageTests(unittest.TestCase):
    def test_sheet_records_are_implemented_and_built(self):
        concepts = {c['id']: c for c in json.loads(
            (ROOT/'content/math-concepts.json').read_text(encoding='utf-8'))['concepts']}
        self.assertEqual(set(SHEET_RECORDS), {f'M{i:02}' for i in range(17)})
        for sheet, slugs in SHEET_RECORDS.items():
            self.assertTrue(slugs, sheet)
            for slug in slugs:
                with self.subTest(sheet=sheet, slug=slug):
                    self.assertIn(slug, concepts)
                    self.assertNotEqual(concepts[slug]['publication_status'], 'planned')
                    self.assertTrue((ROOT/'site/math'/slug/'index.html').is_file())

    def test_mapping_matches_documented_table(self):
        document = (ROOT/'docs/math-concepts.md').read_text(encoding='utf-8')
        table = document.split('## Mathematical Toolbox coverage (issue #33)', 1)[1]
        actual = {sheet: set() for sheet in SHEET_RECORDS}
        order = []
        for line in table.splitlines():
            if not line.startswith('| M'):
                continue
            _, sheet, topic, evidence, status, _ = [cell.strip() for cell in line.split('|')]
            self.assertIn(sheet, actual)
            order.append(int(sheet[1:]))
            actual[sheet].update(re.findall(r'`([a-z0-9-]+)`', evidence))
            self.assertIn(status.split(' — ')[0], {'Covered', 'Partial', 'Missing'})
        self.assertEqual(order, sorted(order))
        self.assertEqual(actual, {sheet: set(slugs) for sheet, slugs in SHEET_RECORDS.items()})


if __name__ == '__main__':
    unittest.main()
