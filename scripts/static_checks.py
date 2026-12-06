"""Offline structural checks for a static site (stdlib plus optional Node).

These are literal HTML/JS checks, not a JavaScript execution or accessibility
engine. Each check returns readable problems; syntax skips are visibly warned.
"""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import warnings
from urllib.parse import unquote,urlsplit

class Page(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=True)
        self.ids=[];self.links=[];self.scripts=[];self.labels=[];self.controls=[];self.enclosing=0;self.demo=False
        self.feed(text)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'):self.ids.append(a['id'])
        if tag=='a' and 'href' in a:self.links.append(a['href'])
        if tag=='script' and a.get('src'):self.scripts.append(a['src'])
        if tag=='section' and 'data-demo' in a:self.demo=True
        if tag=='label':
            self.enclosing+=1
            if 'for' in a:self.labels.append(a['for'])
        if tag in {'input','select','textarea'}:self.controls.append((tag,a,self.enclosing>0))
    def handle_startendtag(self,tag,attrs):self.handle_starttag(tag,attrs);self.handle_endtag(tag)
    def handle_endtag(self,tag):
        if tag=='label':self.enclosing=max(0,self.enclosing-1)

def pages(site):
    return {p:Page(p.read_text(encoding='utf-8')) for p in sorted(Path(site).resolve().rglob('*.html'))}

def local_target(site,page,raw):
    url=urlsplit(raw)
    if url.scheme or url.netloc:return None
    site=Path(site).resolve();path=unquote(url.path)
    target=(site/path.lstrip('/') if path.startswith('/') else page.parent/path if path else page).resolve()
    target.relative_to(site) # containment, not a string-prefix approximation
    if target.is_dir():target=target/'index.html'
    return target,unquote(url.fragment)

def check_anchors(site):
    parsed=pages(site);issues=[]
    for page,data in parsed.items():
        for raw in data.links:
            try:target=local_target(site,page,raw)
            except (ValueError,OSError):issues.append(f'{page}: link escapes site or is invalid: {raw}');continue
            if target is None:continue
            path,fragment=target
            if fragment and (path not in parsed or fragment not in parsed[path].ids):issues.append(f'{page}: missing anchor {raw}')
    return issues

def check_unique_ids(site):
    return [f'{page}: duplicate id {identifier}' for page,data in pages(site).items() for identifier,count in Counter(data.ids).items() if count>1]

# Explicit, narrow allow-list for shared scripts whose features are absent
# from most pages. Expected feature pages still require every lookup id.
OPTIONAL_FEATURES={
 'assets/app.js':[
  ('resources.html',{'resource-search','resource-counter','empty-resources'},'Resource controls are initialized only by resource input/chips.'),
  ('open-library.html',{'library-search','library-counter','empty-library'},'Library controls are initialized only by library input/chips.')],
 'assets/math.js':[
  ('math/index.html',{'concept-filters','concept-search','concept-category','concept-course','concept-interactive','concept-count','concept-empty'},'Directory controls are guarded by the filter form.'),
  ('math/relationships/index.html',{'relationship-search','relationship-empty'},'Relationship input listener is optional.'),
  ('@demo',{'demo-controls','demo-visual','demo-result','demo-reset'},'Demo controls are guarded by section[data-demo].'),
  ('@dynamic',{'complex-operation'},'Complex demo builds its select with a template before looking it up.')]
}

def uncomment(source):
    # Preserve string contents; remove comments so example code in comments
    # cannot masquerade as a required lookup. Not a general JS parser.
    token=re.compile(r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)|(//[^\n]*|/\*[\s\S]*?\*/)''')
    return token.sub(lambda m:m.group(1) or ' ',source)

def literal_ids(source):
    source=uncomment(source)
    looked=set(re.findall(r'''\bgetElementById\s*\(\s*['"]([^'"]+)['"]\s*\)''',source))
    if re.search(r'(?:\$\s*=|function\s+\$\s*\()[\s\S]{0,120}getElementById',source):
        looked.update(re.findall(r'''\$\s*\(\s*['"]([^'"]+)['"]\s*\)''',source))
    created=set(re.findall(r'''\.id\s*=\s*['"]([^'"]+)['"]''',source))
    return looked-created

def check_script_ids(site):
    site=Path(site).resolve();issues=[]
    for page,data in pages(site).items():
        for raw in data.scripts:
            try:target=local_target(site,page,raw)
            except (ValueError,OSError):issues.append(f'{page}: script escapes site: {raw}');continue
            if target is None:continue
            script=target[0]
            if not script.is_file():issues.append(f'{page}: missing script {raw}');continue
            optional=set();relative=script.relative_to(site).as_posix()
            for expected,ids,_reason in OPTIONAL_FEATURES.get(relative,[]):
                present=data.demo if expected=='@demo' else False if expected=='@dynamic' else page.relative_to(site).as_posix()==expected
                if not present:optional.update(ids)
            for identifier in sorted(literal_ids(script.read_text(encoding='utf-8'))-set(data.ids)-optional):issues.append(f'{page}: {relative} looks up missing id {identifier}')
    return issues

def check_labels(site):
    issues=[]
    for page,data in pages(site).items():
        controls={a.get('id') for _,a,_ in data.controls if a.get('id')}
        for identifier in data.labels:
            if identifier not in controls:issues.append(f'{page}: label for missing control {identifier}')
        for tag,a,enclosed in data.controls:
            if tag=='input' and a.get('type','text').lower() in {'hidden','submit','button','reset','image'}:continue
            named_by=a.get('aria-labelledby','').split()
            aria=bool(a.get('aria-label','').strip()) or bool(named_by) and all(i in data.ids for i in named_by)
            if not (enclosed or a.get('id') in data.labels or aria):issues.append(f'{page}: unlabeled {tag} {a.get("id", "(no id)")}')
    return issues

def check_javascript(site):
    node=shutil.which('node')
    if not node:warnings.warn('JavaScript syntax check skipped: Node is not on PATH',RuntimeWarning);return []
    issues=[];site=Path(site)
    for script in sorted(p for p in site.rglob('*') if p.suffix in {'.js','.mjs'}):
        if script.is_relative_to(site/'assets/vendor'):continue
        source=script.read_text(encoding='utf-8');module=script.suffix=='.mjs' or bool(re.search(r'^\s*(?:import|export)\b',uncomment(source),re.M))
        result=subprocess.run([node,'--input-type='+('module' if module else 'commonjs'),'--check'],input=source,text=True,capture_output=True)
        if result.returncode:issues.append(f'{script}: JavaScript syntax error: {result.stderr.strip()}')
    return issues

CHECKS=(check_anchors,check_unique_ids,check_script_ids,check_labels,check_javascript)
def check_all(site):return [issue for check in CHECKS for issue in check(site)]
