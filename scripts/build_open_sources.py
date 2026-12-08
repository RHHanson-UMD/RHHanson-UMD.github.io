"""Validate docs/open-sources/sources.json and generate docs/open-sources/README.md.

Usage:
    python scripts/build_open_sources.py          # validate and regenerate README.md
    python scripts/build_open_sources.py --check  # validate; fail if README.md is stale
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "open-sources" / "sources.json"
README = ROOT / "docs" / "open-sources" / "README.md"
CATALOG = ROOT / "content" / "math-concepts.json"

KINDS = {
    "discovery-tool": "Discovery tools",
    "catalog": "Catalogs and directories",
    "journal": "Open peer-reviewed journals and proceedings",
    "preprint-server": "Preprint servers",
    "textbook": "Textbooks",
    "reference": "Reference works",
    "course": "Open courseware",
    "figure-library": "Figure and media libraries",
    "dataset": "Datasets",
    "software": "Software documentation",
}
PEER = {"yes", "no", "varies"}
COURSES = {"ENEE-620", "ENEE-630", "ENEE-641"}
REUSE = {
    "adapt": "Adapt with attribution",
    "adapt-share-alike": "Adapt; keep the same license",
    "per-item": "Check each item",
    "link-only": "Link and cite only",
}
# Licenses that never allow publishing an adapted figure. Copyleft code (GPL) is
# reference-only: copying it into a site would put the site under the GPL.
LINK_ONLY_LICENSES = {"free-to-read", "nist-copyright", "unverified"}
PER_ITEM_LICENSES = {"varies", "per-article", "per-dataset"}
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def topic_ids() -> dict[str, str]:
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    return {c["id"]: c.get("title") or c.get("name") or c["id"] for c in data["categories"]}


def expected_reuse(license_id: str) -> str:
    if license_id in LINK_ONLY_LICENSES or "-ND" in license_id or license_id.startswith("GPL"):
        return "link-only"
    if license_id in PER_ITEM_LICENSES:
        return "per-item"
    if "-SA" in license_id or "GFDL" in license_id:
        return "adapt-share-alike"
    return "adapt"


def validate(data: dict, topics: dict[str, str]) -> list[str]:
    errors: list[str] = []
    if data.get("schema_version") != 2:
        errors.append("schema_version must be 2")
    areas: set[str] = set()
    for a in data.get("engineering_areas", []):
        aid = a.get("id", "?")
        if not ID_RE.match(aid) or not aid.startswith("eng-"):
            errors.append(f"area {aid}: id must be kebab-case and start with eng-")
        if aid in areas:
            errors.append(f"area {aid}: duplicate id")
        areas.add(aid)
        if not a.get("title", "").strip() or not a.get("concepts"):
            errors.append(f"area {aid}: needs a title and at least one concept")
        for c in a.get("courses", []):
            if c not in COURSES:
                errors.append(f"area {aid}: unknown course {c!r}")
    used: set[str] = set()
    seen: set[str] = set()
    for i, s in enumerate(data.get("sources", [])):
        where = s.get("id", f"#{i}")
        required = ["id", "name", "url", "kind", "peer_reviewed", "license", "figure_reuse",
                    "topics", "areas", "courses", "notes", "verified", "verification"]
        missing = [k for k in required if k not in s]
        if missing:
            errors.append(f"{where}: missing {missing}")
            continue
        if not ID_RE.match(s["id"]):
            errors.append(f"{where}: id must be kebab-case")
        if s["id"] in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(s["id"])
        if not s["url"].startswith("https://"):
            errors.append(f"{where}: url must be https")
        if s["kind"] not in KINDS:
            errors.append(f"{where}: unknown kind {s['kind']!r}")
        if s["peer_reviewed"] not in PEER:
            errors.append(f"{where}: peer_reviewed must be one of {sorted(PEER)}")
        if s["figure_reuse"] not in REUSE:
            errors.append(f"{where}: unknown figure_reuse {s['figure_reuse']!r}")
        elif s["figure_reuse"] != expected_reuse(s["license"]):
            errors.append(f"{where}: license {s['license']!r} requires figure_reuse "
                          f"{expected_reuse(s['license'])!r}")
        for t in s["topics"]:
            if t not in topics:
                errors.append(f"{where}: unknown topic {t!r}")
        for a in s["areas"]:
            if a not in areas:
                errors.append(f"{where}: unknown engineering area {a!r}")
            used.add(a)
        for c in s["courses"]:
            if c not in COURSES:
                errors.append(f"{where}: unknown course {c!r}")
        if s["verified"] is not None and not DATE_RE.match(s["verified"]):
            errors.append(f"{where}: verified must be YYYY-MM-DD or null")
        if not s["name"].strip() or not s["notes"].strip() or not s["verification"].strip():
            errors.append(f"{where}: name, notes and verification must be non-empty")
    for a in sorted(areas - used):
        errors.append(f"area {a}: no source is tagged with it")
    return errors


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def link(s: dict) -> str:
    return f"[{cell(s['name'])}]({s['url']})"


def badge(s: dict) -> str:
    return {"adapt": "adapt", "adapt-share-alike": "adapt (SA)", "per-item": "per item",
            "link-only": "link only"}[s["figure_reuse"]]


def render(data: dict, topics: dict[str, str]) -> str:
    sources = data["sources"]
    by_id = sorted(sources, key=lambda s: s["name"].lower())
    out: list[str] = []
    w = out.append
    w("# Open source and reference index")
    w("")
    w("<!-- Generated by scripts/build_open_sources.py from sources.json. Do not edit by hand. -->")
    w("")
    w("A starting point for finding material quickly: open textbooks, open courseware, open "
      "peer-reviewed journals, discovery tools, figure libraries, software and datasets, organised "
      "by engineering area, math topic and course. Each source has a "
      "**figure reuse** rating that applies [FIGURE-PROVENANCE.md](../standards/FIGURE-PROVENANCE.md):")
    w("")
    for k, v in REUSE.items():
        w(f"- **{k}**: {v}.")
    w("")
    w("A site-level license is a starting point, not a guarantee. Third-party figures inside a "
      "source are often excluded, so confirm the license on the specific item before adapting it. "
      "Sources rated *link and cite only* are still good to read, cite and learn from. "
      "Course textbooks are listed only as each syllabus lists them; this index does not list them.")
    w("")
    w(f"{len(sources)} sources. To add one, edit `sources.json`, then run "
      "`python scripts/build_open_sources.py`, `python scripts/build.py` (which lists every "
      "source on the Open Library page) and the tests.")
    w("")
    w("Link open sources by their landing page, never by a direct PDF link; `tests/test_no_pdf_links.py` enforces this.")
    w("")
    w("## Engineering areas")
    w("")
    w("Engineering applications of the course mathematics, with the key concepts to look for "
      "and the sources that cover them. Course tags show general relevance only.")
    for a in data["engineering_areas"]:
        hits = [s for s in by_id if a["id"] in s["areas"]]
        w("")
        w(f"### {cell(a['title'])}")
        w("")
        w(f"*Courses:* {', '.join(a['courses'])}. *Concepts:* {cell('; '.join(a['concepts']))}.")
        w("")
        w("Sources: " + "; ".join(f"{link(s)} ({badge(s)})" for s in hits))
    w("")
    w("## By math topic")
    w("")
    for tid, title in topics.items():
        hits = [s for s in by_id if tid in s["topics"]]
        if hits:
            w(f"- **{cell(title)}**: " + "; ".join(f"{link(s)} ({badge(s)})" for s in hits))
    general = [s for s in by_id if not s["topics"]]
    w(f"- **All topics (search tools and general libraries)**: "
      + "; ".join(f"{link(s)} ({badge(s)})" for s in general))
    w("")
    w("## By course")
    w("")
    for c in sorted(COURSES):
        titles = [a["title"] for a in data["engineering_areas"] if c in a["courses"]]
        hits = [s for s in by_id if c in s["courses"]]
        w(f"- **{c}**")
        w(f"  - Engineering areas: {cell('; '.join(titles))}")
        w("  - Sources: " + "; ".join(f"{link(s)} ({badge(s)})" for s in hits))
    w("")
    w("General relevance only; this says nothing about any course's lectures, homework or exams.")
    w("")
    w("## Catalog")
    for kind, heading in KINDS.items():
        rows = [s for s in by_id if s["kind"] == kind]
        if not rows:
            continue
        w("")
        w(f"### {heading}")
        w("")
        w("| Source | Peer reviewed | License | Figure reuse | Checked | Notes |")
        w("| --- | --- | --- | --- | --- | --- |")
        for s in rows:
            checked = s["verified"] or "not yet"
            w(f"| {link(s)} | {s['peer_reviewed']} | {cell(s['license'])} | {badge(s)} | "
              f"{checked} | {cell(s['notes'])} |")
    w("")
    w("## Verification notes")
    w("")
    w("How each entry was checked; `not yet` entries need a manual look in a normal browser.")
    w("")
    for s in by_id:
        w(f"- `{s['id']}`: {cell(s['verification'])}")
    w("")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    topics = topic_ids()
    errors = validate(data, topics)
    if errors:
        print("Open-source index validation failed:", *errors, sep="\n  ")
        return 1
    text = render(data, topics)
    if "--check" in argv:
        current = README.read_text(encoding="utf-8").replace("\r\n", "\n") if README.exists() else ""
        if current != text:
            print("docs/open-sources/README.md is stale; run python scripts/build_open_sources.py")
            return 1
        print(f"Open-source index OK: {len(data['sources'])} sources, "
          f"{len(data['engineering_areas'])} engineering areas.")
        return 0
    README.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {README.relative_to(ROOT)} ({len(data['sources'])} sources).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
