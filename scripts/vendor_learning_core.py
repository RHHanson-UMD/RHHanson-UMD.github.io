"""Explicit, offline adoption from an inspected learning-core checkout and full SHA."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

def vendor(source, commit):
    if not re.fullmatch('[a-f0-9]{40}', commit):
        raise ValueError('Supply a full immutable source commit SHA')
    target = Path(__file__).resolve().parents[1] / 'site/assets/vendor/learning-core'
    target.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name in ('foundations.js', 'graph.js', 'subset-sum.js'):
        payload = subprocess.check_output(['git', '-C', str(source), 'show', f'{commit}:src/{name}'])
        (target / name).write_bytes(payload)
        hashes[name] = hashlib.sha256(payload).hexdigest()
    (target / 'package.json').write_text('{"private":true,"type":"module"}\n', encoding='utf-8')
    pin = {'repository':'https://github.com/RHHanson-UMD/learning-core', 'commit':commit,
           'release':None, 'status':'evaluation pending shared-infrastructure review; no stable release claimed', 'files':hashes}
    (target / 'provenance.json').write_text(json.dumps(pin, indent=2) + '\n', encoding='utf-8')

if __name__ == '__main__':
    vendor(Path(sys.argv[1]).resolve(), sys.argv[2])
