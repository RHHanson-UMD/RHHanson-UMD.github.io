#!/usr/bin/env python3
"""Check the generated static portal before deployment (stdlib only).

This validates the files that will be uploaded. It does *not* claim to
replace a real browser/accessibility review or a live GitHub Pages check.
"""
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = (ROOT / "site").resolve()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        for field in ("href", "src"):
            value = attributes.get(field)
            if value:
                self.links.append((tag, field, value))


def check_local_links(page, html):
    parser = LocalLinks()
    parser.feed(html)
    for tag, field, raw in parser.links:
        url = urlsplit(raw)
        if url.scheme or url.netloc:
            continue
        path = unquote(url.path)
        if not path:
            continue  # local #fragment; no filesystem path
        target = (page.parent / path).resolve()
        try:
            target.relative_to(SITE)
        except ValueError as exc:
            raise AssertionError(
                f"{page.name}: {tag} {field} escapes the deployed site: {raw}"
            ) from exc
        if target.is_dir():
            target = target / "index.html"
        require(target.is_file(), f"{page.name}: broken {tag} {field}={raw}")


def check_page(filename):
    page = SITE / filename
    require(page.is_file(), f"Missing public page: {filename}")
    html = page.read_text(encoding="utf-8")
    require(re.search(r'<html\b[^>]*\bdata-theme="dark"', html),
            f"{filename}: missing dark-first HTML default")
    require('id="theme-toggle"' in html, f"{filename}: missing theme toggle")
    require('href="./assets/styles.css"' in html,
            f"{filename}: missing shared stylesheet")
    check_local_links(page, html)
    return html


def main():
    from static_checks import check_all
    problems = check_all(SITE)
    require(not problems, "Static structure checks failed:\n" + "\n".join(problems))
    resources = json.loads((ROOT / "content/resources.json").read_text())
    courses = json.loads((ROOT / "content/courses.json").read_text())
    home = check_page("index.html")
    shown = re.search(r"<!-- COURSE_COUNT -->(\d+)<!-- /COURSE_COUNT -->", home)
    require(shown is not None, "index.html: missing the COURSE_COUNT metric")
    require(shown.group(1) == f"{len(courses):02d}",
            f"index.html: course metric shows {shown.group(1)} but content/courses.json lists {len(courses)} courses")
    quick = check_page("quick-reference.html")
    toolbox = check_page("resources.html")
    library_html = check_page("open-library.html")
    about = check_page("about.html")
    nav_targets = ("./math/", "./resources.html", "./open-library.html",
                   "./quick-reference.html", "./about.html")
    for name, html in (("index.html", home), ("quick-reference.html", quick),
                       ("resources.html", toolbox), ("open-library.html", library_html),
                       ("about.html", about)):
        for target in nav_targets:
            require(f'href="{target}"' in html, f"{name}: missing navigation link to {target}")
    require('id="about"' in about, "About page content missing")
    require('href="./math/"' in home, 'Homepage must link to Math Concepts')
    require('href="./math/"' in quick, 'Quick Reference must link to Math Concepts')
    math_pages = list((SITE / 'math').rglob('*.html'))
    require(math_pages, 'Math Concepts has not been generated')
    for page in math_pages:
        html = page.read_text(encoding='utf-8')
        check_local_links(page, html)
        require('id="theme-toggle"' in html and 'data-theme="dark"' in html,
                f'{page}: shared theme missing')

    require((SITE / ".nojekyll").is_file(), "Missing .nojekyll for Pages")
    for html, markers in ((home, ("COURSES",)), (toolbox, ("FILTERS", "RESOURCES")),
                          (library_html, ("LIBRARY_FILTERS", "LIBRARY"))):
        for marker in markers:
            require(html.count(f"<!-- {marker}_BEGIN -->") == 1,
                    f"{marker}: missing/duplicate BEGIN marker")
            require(html.count(f"<!-- {marker}_END -->") == 1,
                    f"{marker}: missing/duplicate END marker")

    require('href="./quick-reference.html"' in home,
            "Homepage must link to Quick Reference")
    require('href="./"' in quick, "Quick Reference must link home")
    require('id="resource-search"' in toolbox, "Missing searchable toolbox")
    require('id="quick-search"' in quick, "Missing quick-reference search")
    require("learning-lab-theme" in (SITE / "assets/app.js").read_text(),
            "Theme persistence removed from portal script")

    for course in courses:
        target = f'https://rhhanson-umd.github.io/{course["id"]}/'
        require(escape(target, quote=True) in home,
                f"Missing course card link: {course['id']}")

    categories = {category["id"] for category in resources["categories"]}
    require(len(categories) == len(resources["categories"]), "Duplicate category ID")
    for category in categories:
        require(f'data-category-group="{escape(category)}"' in toolbox,
                f"Missing resource category: {category}")

    urls = [resource["url"] for resource in resources["resources"]]
    require(len(urls) == len(set(urls)), "Duplicate toolbox URL")
    for resource in resources["resources"]:
        require(resource["category"] in categories,
                f"Unknown category: {resource['category']}")
        require(escape(resource["url"], quote=True) in toolbox,
                f"Missing toolbox link: {resource['name']}")

    library = json.loads((ROOT / "docs/open-sources/sources.json").read_text(encoding="utf-8"))
    require('id="library-search"' in library_html, "Missing searchable open library")
    for source in library["sources"]:
        require(escape(source["url"], quote=True) in library_html,
                f"Missing open-library link: {source['name']}")
    require(library_html.count('class="library-item"') == len(library["sources"]),
            "Open library entry count does not match sources.json")

    print(f"Static Pages checks passed: {len(courses)} courses, "
          f"{len(urls)} resources, {len(categories)} categories, "
          f"{len(library['sources'])} open sources, "
          "five dark-first pages and all local linked files.")


if __name__ == "__main__":
    main()
