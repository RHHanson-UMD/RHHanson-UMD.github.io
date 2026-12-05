"""Checks for the open-source index (docs/open-sources)."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_open_sources", ROOT / "scripts" / "build_open_sources.py")
bos = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bos)


class OpenSourceIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(bos.DATA.read_text(encoding="utf-8"))
        cls.topics = bos.topic_ids()

    def errors_for(self, **changes):
        data = copy.deepcopy(self.data)
        data["sources"][0].update(changes)
        return bos.validate(data, self.topics)

    def test_index_is_valid(self):
        self.assertEqual(bos.validate(self.data, self.topics), [])

    def test_readme_is_current(self):
        current = bos.README.read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertEqual(current, bos.render(self.data, self.topics))

    def test_reuse_must_match_license(self):
        self.assertTrue(self.errors_for(license="CC-BY-NC-ND-4.0", figure_reuse="adapt"))
        self.assertTrue(self.errors_for(license="free-to-read", figure_reuse="adapt"))
        self.assertTrue(self.errors_for(license="CC-BY-SA-4.0", figure_reuse="adapt"))
        self.assertTrue(self.errors_for(license="per-article", figure_reuse="adapt"))
        self.assertFalse(self.errors_for(license="CC-BY-NC-ND-4.0", figure_reuse="link-only"))
        self.assertFalse(self.errors_for(license="CC-BY-4.0", figure_reuse="adapt"))
        self.assertTrue(self.errors_for(license="GPL-3.0", figure_reuse="adapt"))

    def test_rejects_bad_fields(self):
        self.assertTrue(self.errors_for(url="http://example.org/"))
        self.assertTrue(self.errors_for(kind="blog"))
        self.assertTrue(self.errors_for(topics=["not-a-topic"]))
        self.assertTrue(self.errors_for(courses=["ENEE-999"]))
        self.assertTrue(self.errors_for(verified="Dec 5"))
        self.assertTrue(self.errors_for(id="Bad_Id"))
        data = copy.deepcopy(self.data)
        data["sources"].append(copy.deepcopy(data["sources"][0]))
        self.assertTrue(bos.validate(data, self.topics))

    def test_engineering_areas(self):
        self.assertTrue(self.errors_for(areas=["eng-not-an-area"]))
        data = copy.deepcopy(self.data)
        data["engineering_areas"].append({"id": "eng-orphan", "title": "Orphan", "courses": [],
                                          "concepts": ["x"]})
        self.assertTrue(any("eng-orphan" in e for e in bos.validate(data, self.topics)))
        data = copy.deepcopy(self.data)
        data["engineering_areas"][0]["courses"] = ["ENEE-999"]
        self.assertTrue(bos.validate(data, self.topics))
        for course in bos.COURSES:
            self.assertTrue(any(course in a["courses"] for a in self.data["engineering_areas"]), course)

    def test_every_course_and_peer_reviewed_source_present(self):
        for course in bos.COURSES:
            self.assertTrue(any(course in s["courses"] for s in self.data["sources"]), course)
        self.assertGreaterEqual(sum(s["peer_reviewed"] == "yes" for s in self.data["sources"]), 5)


if __name__ == "__main__":
    unittest.main()
