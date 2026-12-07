# RHHanson-UMD Learning Lab

Central hub for [RHHanson-UMD](https://github.com/RHHanson-UMD) course sites.

## Site

Expected GitHub Pages URL: https://rhhanson-umd.github.io/

The static website lives in `site/`. Edit `content/resources.json` to add or
reorganize references, and `content/courses.json` to add courses. Run
`python scripts/build.py` to refresh the generated homepage. The GitHub Actions
workflow also runs this build automatically before publishing.

Math Concepts lives at `/math/` within this same site and Pages deployment.
Edit `content/math-concepts.json` and run the same build to regenerate its directory,
category pages, and concept pages. See [Math Concepts authoring and course
integration](docs/math-concepts.md). Tests require Python 3 and Node 20+;
run `python -m unittest discover -s tests -v`.

### Local preview

```sh
python -m http.server 8000 -d site
```

Visit http://localhost:8000/.

## Weekly link check

The Monday 09:00 UTC scheduled workflow (or manual dispatch after merge) checks
outside links with a polite standard-library client and maintains one
`link-check` issue for broken links. It never runs on PRs or pushes and never
blocks deployment. Unverified and redirected URLs are reported separately.
Run `python3 scripts/check_external_links.py --report report.md --json result.json`
for a network report, or add `--offline-fixtures tests/fixtures/link_check` for a
fully offline dry run. Normal runs exit zero; `--strict` fails on broken links.
The header-only `scripts/link_check_ignore.txt` accepts explicit URL prefixes.

## Deployment

This repository deploys with GitHub Actions. On GitHub choose Settings > Pages >
Build and deployment > Source: GitHub Actions. The workflow publishes `site/`.

## Courses

- [ENEE 620](https://rhhanson-umd.github.io/ENEE-620/)
- [ENEE 630](https://rhhanson-umd.github.io/ENEE-630/)
- [ENEE 641](https://rhhanson-umd.github.io/ENEE-641/)

## Editorial policy

This is an independent learning project, not an official UMD website.
Credit external references. Do not publish unreleased homework solutions or
non-redistributable class materials. Publication of any released solution is
subject to sharing permission, not merely the date of release.

### Checks

Run `python scripts/build.py`, `python scripts/verify_site.py`,
`python scripts/check_publication.py` and `python -m unittest discover -s tests -v`.
The verifier checks local anchors, unique IDs, script literal-ID lookups and form
labels, plus non-vendor JavaScript syntax using Node on stdin. Missing Node emits
a visible syntax-check skip. Shared-script optional features are documented in
`scripts/static_checks.py`; these checks do not replace browser review.

## Browser tests

`npm ci`, `npx playwright install --with-deps chromium`, then `npm run test:browser`
runs Chromium checks on every non-redirect HTML page at 375 and 1280 px: clean
loads, overflow, content alignment, sampled axe accessibility, keyboard focus,
theme persistence, and graph/map interactions. The `browser` CI check always
runs on PRs. Exact existing defects and reasons live in `browser/site.config.mjs`.
