"""Figure-file acceptance and rejection tests; stdlib only, no network."""
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from validate_figures import OPEN_LICENSES, SCHEMA, validate

EXAMPLE = json.loads((ROOT/'examples/figure-record.example.json').read_text(encoding='utf-8'))


class FigureProvenanceTests(unittest.TestCase):
    def assertError(self, document, message):
        self.assertIn(message, [error for _, error in validate(document)])

    def changed(self, field, value, index=0):
        item = copy.deepcopy(EXAMPLE)
        item['records'][index][field] = value
        return item

    def test_example_valid(self):
        self.assertEqual(validate(EXAMPLE), [])
        self.assertEqual({r['basis'] for r in EXAMPLE['records']},
                         {'original-computed', 'open-license', 'public-domain', 'owner-created'})
        self.assertEqual(validate({'records': []}), [])

    def test_file_structure(self):
        self.assertError([], 'file must be an object')
        self.assertError({}, 'missing records')
        self.assertError({'records': {}}, 'records must be an array')
        self.assertError({'records': [], 'extra': 1}, 'unknown field extra')
        self.assertError({'records': [None]}, 'record must be an object')

    def test_required_and_unknown_fields(self):
        for field in ('figure_id', 'page', 'basis', 'reviewed'):
            with self.subTest(field=field):
                item = copy.deepcopy(EXAMPLE)
                del item['records'][0][field]
                self.assertError(item, f'missing {field}')
        self.assertError(self.changed('extra', 'unsupported'), 'unknown field extra')

    def test_nonempty_strings(self):
        # Every text field, including optional fields when present, rejects
        # null, whitespace and structured values without raising an exception.
        for field in SCHEMA['$defs']['record']['properties']:
            if field == 'reviewed':
                continue
            for value in ('', ' \n ', None, 1, True, [], {}):
                with self.subTest(field=field, value=value):
                    self.assertError(self.changed(field, value), f'{field} must be a non-empty string')

    def test_kebab_case_and_duplicate_ids(self):
        for value in ('Upper', '-leading', 'trailing-', 'double--dash', 'under_score', 'has space', 'abc\n'):
            self.assertError(self.changed('figure_id', value), 'invalid figure_id: expected kebab-case')
        for value in ('a', 'a-2', '2026-example'):
            self.assertEqual(validate(self.changed('figure_id', value)), [])
        item = copy.deepcopy(EXAMPLE)
        item['records'][1]['figure_id'] = item['records'][0]['figure_id']
        self.assertIn((item['records'][0]['figure_id'], 'duplicate figure_id'), validate(item))

    def test_relative_page(self):
        message = 'invalid page: expected a site-relative path without scheme, leading slash, .., backslash, URL escapes, query or fragment'
        for value in ('/math/demo/', '../demo.html', 'math/../demo.html', 'math/foo..bar.html',
                      'https://example.org/a', '//example.org/a', 'C:\\site\\a.html',
                      'math\\demo.html', 'math/%2e%2e/a', 'math/a?x=1', 'math/a#figure', 'math/a b.html', 'math/a\n'):
            with self.subTest(value=value):
                self.assertError(self.changed('page', value), message)
        for value in ('math/demo/', 'math/demo/index.html', 'index.html'):
            self.assertEqual(validate(self.changed('page', value)), [])

    def test_invalid_basis(self):
        for value in ('traced', 'Open-License', None, [], {}):
            self.assertError(self.changed('basis', value), 'invalid basis')

    def test_conditional_fields(self):
        required = {0: ('generator',), 1: ('source_url', 'author', 'license', 'license_url', 'changes'),
                    2: ('source_url', 'license'), 3: ('author', 'generator')}
        for index, fields in required.items():
            for field in fields:
                item = copy.deepcopy(EXAMPLE)
                record = item['records'][index]
                del record[field]
                self.assertError(item, f'missing {field} for {record["basis"]}')

    def test_owner_created_needs_owner_confirmation(self):
        # The basis rests on the owner's own statement, so an unconfirmed
        # inventory placeholder is rejected in any letter case.
        for by in ('Inventory; owner confirmation pending', 'PENDING owner review'):
            with self.subTest(by=by):
                self.assertError(self.changed('reviewed', {'date': '2026-12-05', 'by': by}, 3),
                                 'owner-created needs recorded owner confirmation')
        self.assertEqual(validate(self.changed('reviewed', {'date': '2026-12-05', 'by': 'Owner'}, 3)), [])
        # Other bases keep accepting the inventory placeholder wording.
        self.assertEqual(validate(self.changed('reviewed', {'date': '2026-12-05', 'by': 'Inventory; owner confirmation pending'}, 0)), [])
        # The ND guard still applies when an owner-created record names a license.
        self.assertError(self.changed('license', 'CC-BY-ND-4.0', 3), 'no-derivatives license is forbidden')

    def test_https_urls(self):
        for field in ('source_url', 'license_url'):
            for value in ('http://example.org/a', 'https://', 'https:///a', '//example.org/a',
                          'https://example.org/a b', 'https://example.org:bad/a',
                          'https://user:password@example.org/a', 'https://@example.org/a', 'https://[broken/a',
                          'https://example.org:70000/a', 'https://example.org\\a'):
                with self.subTest(field=field, value=value):
                    self.assertError(self.changed(field, value, 1), f'{field} must be an https:// URL with a host and no credentials')
        self.assertEqual(validate(self.changed('source_url', 'https://example.org/a?version=2#figure', 1)), [])

    def test_no_derivatives_license(self):
        # Applies to optional licenses too, on all three bases, in any case.
        for index in range(4):
            for license_id in ('CC-BY-ND-4.0', 'CC-BY-NC-ND-4.0', 'cc-by-nd-3.0', 'Custom-nD-license'):
                self.assertError(self.changed('license', license_id, index), 'no-derivatives license is forbidden')

    def test_open_license_allowlist_and_review(self):
        expected = {'CC0-1.0'} | {f'CC-{suffix}-{version}' for suffix in
                    ('BY', 'BY-SA', 'BY-NC', 'BY-NC-SA') for version in ('3.0', '4.0')}
        self.assertEqual(set(OPEN_LICENSES), expected)
        for license_id in expected:
            self.assertEqual(validate(self.changed('license', license_id, 1)), [])
        for license_id in ('MIT', 'all-rights-reserved', 'CC0-3.0', 'cc-by-4.0'):
            self.assertError(self.changed('license', license_id, 1), 'license needs recorded owner review')

    def test_reviewed_structure(self):
        for value in (None, [], '2026-12-05'):
            self.assertError(self.changed('reviewed', value), 'reviewed must be an object')
        for field in ('date', 'by'):
            item = copy.deepcopy(EXAMPLE)
            del item['records'][0]['reviewed'][field]
            self.assertError(item, f'missing reviewed.{field}')
        self.assertError(self.changed('reviewed', {'date': '2026-12-05', 'by': 'Reviewer', 'extra': True}), 'unknown reviewed.extra')
        for value in ('', ' \n ', None, 1, [], {}):
            self.assertError(self.changed('reviewed', {'date': '2026-12-05', 'by': value}), 'reviewed.by must be a non-empty string')

    def test_real_calendar_dates(self):
        for value in ('2026-02-30', '2025-02-29', '2026-13-01', '2026-00-01', '0000-01-01',
                      '2026-12-5', '20261205', '2026-12-05T00:00:00', '2026-12-05\n', None, 42, {}):
            with self.subTest(value=value):
                self.assertError(self.changed('reviewed', {'date': value, 'by': 'Reviewer'}),
                                 'reviewed.date must be a real YYYY-MM-DD calendar date')
        self.assertEqual(validate(self.changed('reviewed', {'date': '2024-02-29', 'by': 'Reviewer'})), [])

    def test_private_source_guard(self):
        # Build synthetic locators at runtime, like check_publication.py's
        # self-tests; no literal private-access links belong in tracked files.
        locators = [f'https://{host}/example' for host in (
            'drive.google.com', 'DOCS.GOOGLE.COM', 'elms.umd.edu',
            'school.instructure.com')]
        for locator in locators + ['file:///private/example']:
            for field in ('illustrates', 'generator', 'author', 'changes', 'source_url', 'license_url'):
                with self.subTest(locator=locator, field=field):
                    self.assertError(self.changed(field, 'Context: '+locator), 'private source locator is forbidden')
            self.assertError(self.changed('reviewed', {'date': '2026-12-05', 'by': locator}), 'private source locator is forbidden')
            self.assertError(self.changed('extra', {'nested': [locator]}), 'private source locator is forbidden')
            self.assertError({'records': [], 'extra': {'nested': [locator]}}, 'private source locator is forbidden')
            self.assertError({'records': locator}, 'private source locator is forbidden')
            self.assertError({'records': [locator]}, 'private source locator is forbidden')

    def test_schema_contract(self):
        # Check shared schema constraints directly without a schema dependency.
        self.assertEqual(SCHEMA['required'], ['records'])
        self.assertFalse(SCHEMA['additionalProperties'])
        spec = SCHEMA['$defs']['record']
        self.assertFalse(spec['additionalProperties'])
        self.assertEqual(set(spec['properties']), {'figure_id', 'page', 'basis', 'generator', 'illustrates',
                         'source_url', 'author', 'license', 'license_url', 'changes', 'reviewed'})
        self.assertEqual(set(spec['properties']['reviewed']['required']), {'date', 'by'})
        self.assertFalse(spec['properties']['reviewed']['additionalProperties'])
        public_pattern = re.compile(SCHEMA['$defs']['publicText']['pattern'])
        for value in ('', '  ', 'https://DRIVE.GOOGLE.COM/a', 'line\ndocs.google.com/a', 'file:///a'):
            self.assertIsNone(public_pattern.fullmatch(value))
        self.assertIsNotNone(public_pattern.fullmatch('Independent example'))
        page_pattern = re.compile(spec['properties']['page']['allOf'][1]['pattern'])
        self.assertIsNotNone(page_pattern.fullmatch('math/demo/index.html'))
        for value in ('../demo', '/demo', 'https://example.org/demo', 'math\\demo', 'math/%2e%2e/a'):
            self.assertIsNone(page_pattern.fullmatch(value))
        for record in EXAMPLE['records']:
            for field in spec['required']:
                self.assertIn(field, record)
            for rule in spec['allOf']:
                if rule['if']['properties']['basis']['const'] == record['basis']:
                    for field in rule['then']['required']:
                        self.assertIn(field, record)

    def cli(self, *files):
        return subprocess.run([sys.executable, str(ROOT/'scripts/validate_figures.py'), *map(str, files)],
                              capture_output=True, text=True, check=False)

    def test_cli_multiple_files_and_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            valid = root/'valid.json'
            invalid = root/'invalid.json'
            broken = root/'broken.json'
            valid.write_text(json.dumps(EXAMPLE), encoding='utf-8')
            document = copy.deepcopy(EXAMPLE)
            del document['records'][0]['generator']
            invalid.write_text(json.dumps(document), encoding='utf-8')
            broken.write_text('{', encoding='utf-8')
            passed = self.cli(valid, valid)
            self.assertEqual(passed.returncode, 0)
            self.assertEqual(passed.stderr, '')
            failed = self.cli(valid, invalid, broken)
            self.assertEqual(failed.returncode, 1)
            self.assertEqual(failed.stderr.splitlines(), [
                f'{invalid}: example-computed-sine: missing generator for original-computed',
                f'{broken}: <file>: unable to read JSON (JSONDecodeError)'])
            missing = self.cli(root/'missing.json')
            self.assertEqual(missing.returncode, 1)
            self.assertIn(': <file>: unable to read JSON (FileNotFoundError)', missing.stderr)
            # Duplicate scope is each file, not all input files combined.
            self.assertNotIn('duplicate', passed.stdout+passed.stderr)

    def test_cli_diagnostics_stay_on_one_line(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'invalid.json'
            document = copy.deepcopy(EXAMPLE)
            document['records'][0]['bad\nkey'] = 'invalid'
            path.write_text(json.dumps(document), encoding='utf-8')
            result = self.cli(path)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stderr.splitlines(), [
                f'{path}: example-computed-sine: unknown field bad\\nkey'])

    def test_escaped_keeps_backslashes_and_escapes_controls(self):
        from validate_figures import escaped
        windows_path = r'C:\data\figures.json'
        self.assertEqual(escaped(windows_path), windows_path)
        self.assertEqual(escaped('bad\nkey\tx'), r'bad\nkey\tx')
        self.assertEqual(escaped('caf\u00e9'), 'caf\u00e9')

    def test_cli_invalid_encoding_and_usage(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'invalid-utf8.json'
            path.write_bytes(b'\xff')
            result = self.cli(path)
            self.assertEqual(result.returncode, 1)
            self.assertIn(': <file>: unable to read JSON (UnicodeDecodeError)', result.stderr)
        result = self.cli()
        self.assertEqual(result.returncode, 1)
        self.assertIn('Usage: python scripts/validate_figures.py FILE [FILE ...]', result.stderr)


if __name__ == '__main__':
    unittest.main()
