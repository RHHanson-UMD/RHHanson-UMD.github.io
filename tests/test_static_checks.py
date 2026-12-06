"""All negative fixtures live in temporary directories, never site/."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import static_checks as sc

class StaticChecksTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.site=Path(self.temp.name)/'site';self.site.mkdir()
    def write(self,path,text):
        p=self.site/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8');return p
    def only(self,check,contains):
        issues=check(self.site);self.assertEqual(len(issues),1,issues);self.assertIn(contains,issues[0])
        for other in sc.CHECKS:
            if other!=check:self.assertEqual(other(self.site),[],other.__name__)
    def test_real_site(self):self.assertEqual(sc.check_all(Path(__file__).resolve().parents[1]/'site'),[])
    def test_missing_anchor(self):
        self.write('index.html','<a href="other/#missing">missing</a>');self.write('other/index.html','<p id="present"></p>')
        self.only(sc.check_anchors,'missing anchor')
    def test_duplicate_id(self):
        self.write('index.html','<p id="x"></p><div id="x"></div>');self.only(sc.check_unique_ids,'duplicate id x')
    def test_script_id(self):
        self.write('index.html','<script src="a.js"></script>');self.write('a.js',"document.getElementById('missing')")
        self.only(sc.check_script_ids,'missing id missing')
    def test_dangling_label(self):
        self.write('index.html','<label for="missing">Label</label>');self.only(sc.check_labels,'label for missing control')
    def test_unlabeled(self):
        self.write('index.html','<input id="x">');self.only(sc.check_labels,'unlabeled input x')
    @unittest.skipUnless(shutil.which('node'),'Node missing: syntax fixture skipped')
    def test_module_syntax(self):
        self.write('a.js','export const broken = ;');self.only(sc.check_javascript,'JavaScript syntax error')
    def test_escape_and_sibling_name(self):
        self.write('index.html','<a href="../outside.html#x">bad</a><a href="..notes.html#ok">good</a>')
        (self.site.parent/'outside.html').write_text('<p id="x"></p>')
        self.write('..notes.html','<p id="ok"></p>');self.only(sc.check_anchors,'escapes site')
    def test_decoding_external_and_ignored_bodies(self):
        self.write('index.html','''<!-- <p id="same"></p> --><style>/* <p id="same"> */</style><script>const t='<p id="same">';</script><p id="same"></p><a href="other/#a%20b">ok</a><a href="//example.test/#no">external</a><a href="mailto:a#b">mail</a>''')
        self.write('other/index.html','<p id="a b"></p>');self.assertEqual(sc.check_all(self.site),[])
    def test_helpers_created_ids_and_comments(self):
        self.write('index.html','<p id="exists"></p><script src="a.js"></script>')
        self.write('a.js',"const $ = id => document.getElementById(id); $('exists'); const a={}; a.id='made'; document.getElementById('made'); // document.getElementById('comment')")
        self.assertEqual(sc.check_all(self.site),[])
        self.write('a.js',"function $(id) {return document.getElementById(id)}; $('absent')")
        self.only(sc.check_script_ids,'absent')
    def test_label_variants(self):
        self.write('index.html','<label>Wrapped<input></label><label for="x">Name</label><select id="x"></select><textarea aria-label="Notes"></textarea><b id="name">Title</b><input aria-labelledby="name"><input type="hidden">')
        self.assertEqual(sc.check_labels(self.site),[])
    def test_vendor_and_missing_node(self):
        self.write('assets/vendor/bad.mjs','export const = ;');self.assertEqual(sc.check_javascript(self.site),[])
        with patch.object(sc.shutil,'which',return_value=None):
            with self.assertWarnsRegex(RuntimeWarning,'Node is not on PATH'):self.assertEqual(sc.check_javascript(self.site),[])
    def test_required_feature_not_allowlisted(self):
        self.write('resources.html','<input id="resource-search" aria-label="Search"><script src="assets/app.js"></script>')
        self.write('assets/app.js',"document.getElementById('resource-counter')")
        self.only(sc.check_script_ids,'resource-counter')

if __name__=='__main__':unittest.main()
