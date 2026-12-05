# Math Concepts: architecture, authoring, and course integration

Math Concepts is part of this repository's main website, at
`https://rhhanson-umd.github.io/math/`. The existing Python build writes into
`site/`; the existing GitHub Pages workflow publishes that same artifact.
No additional repository, deployment, domain, account system, runtime API,
framework, package installation, or mathematical library is introduced.

## Baseline and scope (2026-12-02)

- Main site inspected at `59e437fddb2c78d70d25014edd071d499ce51051`.
- Shared library inspected at `b075bda73ae0e169cfba32c7220ba71bb4bf5a7e`.
- Baseline verification: 12 Python tests, static generation/link checks, and
  11 Node shared-engine tests passed.
- Coordination: main-site issue #29 and learning-core issue #11. Homepage,
  Quick Reference navigation, build integration, shared script compatibility,
  and generated-file checks require Main Site and Shared Infrastructure review.
- The Shared Mathematics Library Development Directive was supplied and read
  during implementation. The latest repository/deployment constraints override
  any earlier separate-site plan. The registry establishes all 16 requested
  categories. After batch F (#33), the current registry has 60 implemented draft
  concepts and zero planned records; this count does not imply completion of
  future additions or independent review of every phase in the directive.

## Authoring

`content/math-concepts.json` is the source of truth for taxonomy and concepts.
`scripts/build_math.py`, called by `scripts/build.py`, generates the directory,
category pages, and concept pages. Do not edit generated `site/math/` HTML.
The homepage's Math Concepts introduction is a static integration point.

Concept records contain a stable kebab-case ID, title, category, summary,
search tags, synonyms, abbreviations, notation, primary/secondary categories,
canonical URL, difficulty, typed relationships, general course relevance, optional
demo ID, definition, plain-text formula, assumptions, reasoning steps, original
worked example, counterexample/pitfall, self-check with answer, and verification
method, publication/verification status, references and last verification date.
Text is HTML-escaped; no raw registry text is interpreted as HTML.
The catalog validator rejects unknown categories/courses/references, duplicate
IDs, unsafe paths and cyclic strict prerequisites. Planned records do not
generate pages or links. Category associations reuse a single canonical page.
All eight typed relationship kinds are supported; the relationship explorer
is a searchable list, with no graph framework. Keep prerequisite claims narrow.

Run `python scripts/build.py`, `python scripts/verify_site.py`, and
`python -m unittest discover -s tests -v` with Python 3 and Node 20+ available.
Node checks run as part of the existing Python test discovery in both PR and
deployment workflows. Inspect `git diff -- site/` and confirm rebuilding is
idempotent. When retiring a concept/category, remove its generated directory in
the same reviewed change and provide a redirect if its URL was published.

The conventions reference is authored in `content/math-conventions.html` and
generated within `/math/conventions/`. The theme and navigation come from the main homepage, preserving existing
branding. Math-specific layout/controller code lives in `site/assets/math.css`
and `site/assets/math.js`. Directory search combines whitespace-separated
keywords, category, course relevance and an interactive-only toggle. Filters
are shareable URL parameters. Static directory/category/concept navigation
works without JavaScript; interactive demonstrations require JavaScript.

## Mathematical verification and reuse

Seven existing demonstrations cover projection, Bayes, finite convolution,
quadratic descent, clique verification, a fixed SAT/subset-sum construction,
and complex arithmetic with the Euler unit circle.
Definitions and derivations are original; no private course sources were used.
Pages state domain assumptions and distinguish exact identities from rounded
floating-point output. Inputs are bounded and invalid/undefined cases display
an explanation. Tests use independent population counts, polynomial products,
geometric sequences, adjacency matrices and truth tables.

Text-only records (no `demo`/`engine`) are verified by independent Python tests.
For example, `tests/test_math_linear_algebra.py` covers the complex-number and
linear-algebra batch (#33, batch C). It uses only the standard library, exact
`Fraction` arithmetic where possible and fixed seeds elsewhere. Each worked
example and counterexample stated in a record is reproduced there.
`tests/test_math_probability.py` does the same for the probability batch
(#33, batch D), adding Simpson quadrature and fixed-seed Monte Carlo where
exact enumeration is not possible.
`tests/test_math_signals.py` covers batch E (transforms, sampling, random
processes and least squares), including the text-only extensions of the
discrete-convolution and orthogonal-projection pages.

Pure computations belong in the existing `learning-core` repository. Local
copies under `site/assets/vendor/learning-core/` are pinned artifacts, not a
second maintained library. `provenance.json` records the full source SHA and
SHA-256 byte hashes; consumer tests check those hashes. These are evaluation
copies pending shared-infrastructure review; no stable release tag is claimed.
Before merging the website PR, review the linked library PR and its CI, then
follow `learning-core/docs/VERSIONING.md` for a named release or explicitly
review this initial immutable-SHA evaluation. Never edit vendored calculations
directly. Adopt reviewed changes with
`python scripts/vendor_learning_core.py PATH_TO_LEARNING_CORE FULL_COMMIT_SHA`
and rerun both library and website tests. Restore the previous pin to roll back.

## Course integration contract

The independent ENEE course repositories can link to stable URLs such as:

- `/math/bayes-rule/` and `/math/orthogonal-projection/` for general foundations.
- `/math/discrete-convolution/` for a sequence operation explanation.
- `/math/clique/` and `/math/sat-subset-sum/` for verification/reduction examples.
- `/math/?course=ENEE-620` (also `ENEE-630`, `ENEE-641`) for a filtered directory.
- `/math/orthogonal-projection/#explore` for a direct experiment entry point.

Use full `https://rhhanson-umd.github.io/math/...` URLs from independent course
sites; relative `/math/` links refer to the root host. All navigation within the
math section is relative and also supports serving the portal at a subpath.
Prefer a concise contextual course link over copied general explanations.
Course relevance is not evidence of instructor emphasis, lecture coverage or
exam scope. Each course owner selects links and opens its own implementation PR;
no course files or deployment settings are changed by this work.

## Review and deployment

Review the linked issue/PR before merging shared homepage/build changes. Keep
the existing publication guard and secret scanning mandatory. PR checks validate
the entire generated `site/` tree, catalog links and consumer math. After merge,
the existing GitHub Pages workflow deploys the same site artifact. Its HTTP
smoke check must verify Math Concepts and representative module assets as well
as the root and Quick Reference. Review keyboard operation, both themes,
invalid inputs and narrow layouts in a browser; automated tests alone do not
establish browser or live-deployment success.


## Text-only expansion and batch coordination (2026-12-05)

Issue #33 records the current expansion plan and supersedes older demo tasks
in #31 for this work: new batches are text-only, use the existing static build,
and make no learning-core, vendor, homepage or workflow changes. Original
worked examples, explicit domains, derivations, pitfalls, self-checks, free
public references and independent formula-family checks are required. Course
metadata indicates general relevance, not verified instructor coverage.

| Batch | Scope | Responsibility |
| --- | --- | --- |
| A | 12 calculus/algebra records and conventions | Codex, PR #35 |
| B | Combinatorics, complexity, recurrences, Master theorem, Boolean logic, set theory, numerical errors | Codex, after A |
| C | Complex and linear algebra foundations | Project-management session, PR #36 |
| D | Probability foundations and moments | VM agent, PR #37 |
| E | Signals, processes and projection/least-squares extensions | VM agent, PR #40 |
| F | Advanced decomposition, optimization, estimation and information topics | Project-management session (next) |

Batch A added 12 new records. Batch B promotes six existing planned IDs and
adds only `master-theorem`; canonical URLs and existing categories are
retained. Current record counts come from `content/math-concepts.json` on
`main` (the build prints them); this document does not track them, so it
cannot go stale.

Batch B maps M08 to `combinatorics` and `complexity-analysis`, and M09 to
`recurrence-relations` and `master-theorem`. Boolean logic, set theory and
numerical errors complete additional planned foundations. M00–M07 and the
trigonometric identities in M10 are addressed by A; C, D and E cover the
complex, linear-algebra, probability and signals rows, and F the remaining
advanced rows. A broad page title alone does not establish completion of an
inventory row.

Validation for B lives in `tests/test_math_batch_b.py`: exhaustive small
counting/truth/set cases, exact rational recurrences and recursion-tree sums,
explicit asymptotic-bound fixtures, and high-precision numerical-error
references. Finite fixtures are not proofs of asymptotic theorems. In
particular, the Master theorem page states only the classical three cases,
requires case-3 regularity, and includes a recurrence outside those cases.
Numerical errors distinguish conditioning, algorithm stability, rounding and
truncation rather than treating machine epsilon as a universal tolerance.

One implementation PR per agent remains the coordination limit. When batches
overlap, the later PR merges current `main` into its branch and regenerates
`site/math/` rather than resolving generated HTML by hand. Do not merge an
agent's own implementation PR. Keep implementation, local
validation, remote checks, owner approval, deployment and live verification as
separate states; issue/PR checkpoints carry the latest evidence.
