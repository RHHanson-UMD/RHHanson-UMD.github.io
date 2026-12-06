"""Static curated learning paths, rendered with the Math Concepts page wrapper."""
from html import escape as e
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
STAGES = ('foundations', 'core undergraduate', 'advanced undergraduate', 'graduate')


def load_tracks(catalog):
    """Reject unsafe routes and invalid editorial data before rendering any pages."""
    data = json.loads((ROOT / 'content/math-tracks.json').read_text(encoding='utf-8'))
    concepts = {c['id']: c for c in catalog['concepts'] if c['publication_status'] != 'planned'}
    tracks = data['tracks']
    seen = set()
    for track in tracks:
        slug = track['id']
        if not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug) or slug in seen:
            raise ValueError('Invalid or duplicate track id')
        seen.add(slug)
        if track['stage'] not in STAGES or any(not isinstance(track[k], str) or not track[k].strip() for k in ('title', 'summary')):
            raise ValueError(f'{slug}: invalid track metadata')
        if not isinstance(track['steps'], list) or not track['steps']:
            raise ValueError(f'{slug}: empty track')
        positions = {}
        for n, step in enumerate(track['steps']):
            if step['id'] not in concepts or step['id'] in positions:
                raise ValueError(f'{slug}: unknown or duplicate concept')
            if 'note' in step and (not isinstance(step['note'], str) or len(step['note']) > 120):
                raise ValueError(f'{slug}: invalid step note')
            positions[step['id']] = n
        for concept_id, n in positions.items():
            for edge in concepts[concept_id]['relationships']:
                if edge['type'] == 'strict_prerequisite' and edge['target'] in positions and positions[edge['target']] >= n:
                    raise ValueError(f'{slug}: prerequisite out of order')
    return tracks


def concept_tracks(concept_id, tracks):
    """Links from a concept to each track, with its adjacent concepts in that track."""
    entries = []
    for track in tracks:
        ids = [s['id'] for s in track['steps']]
        if concept_id not in ids:
            continue
        n = ids.index(concept_id)
        links = [f'<a href="../tracks/{track["id"]}/#step-{concept_id}">{e(track["title"])}</a>']
        if n:
            links.append(f'<a href="../{ids[n-1]}/" aria-label="Previous in {e(track["title"], quote=True)}">previous</a>')
        if n + 1 < len(ids):
            links.append(f'<a href="../{ids[n+1]}/" aria-label="Next in {e(track["title"], quote=True)}">next</a>')
        entries.append(' · '.join(links))
    return '<p class="concept-tracks"><strong>In tracks:</strong> ' + ' <span aria-hidden="true">|</span> '.join(entries) + '</p>' if entries else ''


def build_tracks(catalog, tracks, page):
    concepts = {c['id']: c for c in catalog['concepts']}
    groups = []
    for stage in STAGES:
        cards = []
        for track in tracks:
            if track['stage'] != stage:
                continue
            first = ', '.join(concepts[s['id']]['title'] for s in track['steps'][:3])
            cards.append(f'<article class="concept-card"><h3><a href="./{track["id"]}/">{e(track["title"])}</a></h3><p>{e(track["summary"])}</p><p>{len(track["steps"])} steps</p><p>Start with: {e(first)}.</p></article>')
        groups.append(f'<section><h2>{e(stage.capitalize())}</h2><div class="concept-grid">{"".join(cards)}</div></section>')
    page('math/tracks/index.html', 'Learning tracks', 'Ordered paths from algebra to graduate mathematics.', '<p><a href="../">Math Concepts</a> / Learning tracks</p><h1>Learning tracks</h1><p>Choose a starting point and follow an ordered path. Prerequisites from other tracks are linked beside each step.</p>' + ''.join(groups))
    earlier = {}
    for track in tracks:
        rows = []
        current = {s['id'] for s in track['steps']}
        for step in track['steps']:
            c = concepts[step['id']]
            needs = []
            for edge in c['relationships']:
                target = edge['target']
                if edge['type'] == 'strict_prerequisite' and target not in current and target in earlier:
                    previous_track = earlier[target]
                    needs.append(f'<a href="../{previous_track["id"]}/#step-{target}">{e(concepts[target]["title"])} ({e(previous_track["title"])})</a>')
            note = f'<p>{e(step["note"])}</p>' if step.get('note') else ''
            required = '<p><strong>Needs first from other tracks:</strong> ' + ', '.join(needs) + '.</p>' if needs else ''
            rows.append(f'<li id="step-{c["id"]}"><h2><a href="../../{c["id"]}/">{e(c["title"])}</a></h2><p>{e(c["summary"])}</p><p class="concept-meta">{e(c["difficulty"].title())}</p>{note}{required}</li>')
        body = f'<p><a href="../../">Math Concepts</a> / <a href="../">Learning tracks</a></p><h1>{e(track["title"])}</h1><p>{e(track["stage"].capitalize())} · {len(rows)} steps</p><p>{e(track["summary"])}</p><ol>{"".join(rows)}</ol>'
        page(f'math/tracks/{track["id"]}/index.html', track['title'], track['summary'], body)
        for step in track['steps']:
            earlier.setdefault(step['id'], track)
