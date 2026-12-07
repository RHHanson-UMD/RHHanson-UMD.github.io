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
  categories. After batches F, G, H, I, J and K, the current registry has 252 implemented draft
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


## Mathematical Toolbox coverage (issue #33)

Originally audited 2026-12-05 at portal commit `a069995` (including batches A–F);
the five M11/M12 gaps are filled below against base commit `fcabc31`.
Evidence is the public topic inventory and section-to-record map in issue #33
and its comments, checked against the actual registry fields and built pages;
no private source document was used. The original audit checked coverage; the
gap-fill independently checks the added formulas, without re-verifying the
entire catalog or making claims about instructor coverage.

The table separates named topic groups so a partially covered sheet row cannot
hide an individual missing topic. Field names identify the exact authored
sections inspected: `formula` and `assumptions` appear under Definition,
`derivation` under Reasoning, `example`/`pitfall` under Worked example, and
`question`/`answer` under Self-check. A broad title, link or formula for a
different transform does not establish coverage. Trig families are represented
by the explicitly listed sin/cos/tan and arcsin/arctan entries; no exhaustive
list of every trig function is claimed.

Topic-group totals: **75 covered, 0 partial, 0 missing** (75 groups). All 17
sheet rows are covered after the five M11/M12 additions.
All cited record IDs exist, are draft/cross_checked rather than planned, and
have `site/math/<id>/index.html` pages. The mapping test checks these structural
facts, not whether prose is mathematically complete.

| Sheet | Topic group | Record id(s) and section | Status |
| --- | --- | --- | --- |
| M00 | Integer powers of i/j, negative powers and reciprocal of i | `exponent-rules`: formula, assumptions, example; `complex-arithmetic`: formula, example | Covered |
| M00 | Real exponent laws and domains; roots | `exponent-rules`: definition, formula, assumptions, example, pitfall | Covered |
| M00 | Factoring sums of exponentials | `exponent-rules`: formula, derivation, question, answer | Covered |
| M01 | Power, logarithmic and exponential derivatives | `derivative-rules`: formula, assumptions, derivation, example | Covered |
| M01 | Trigonometric and inverse-trigonometric derivatives | `derivative-rules`: formula, assumptions, derivation (sin/cos/tan, arcsin/arctan representatives) | Covered |
| M01 | Product, quotient, chain and inverse-function rules | `derivative-rules`: formula, assumptions, derivation, pitfall | Covered |
| M01 | Repeated real and complex exponential-kernel differentiation | `derivative-rules`: formula, assumptions, derivation | Covered |
| M02 | Power and reciprocal antiderivatives | `antiderivatives`: formula, assumptions, derivation | Covered |
| M02 | Exponential, trig and inverse-trig antiderivatives | `antiderivatives`: formula, assumptions, derivation | Covered |
| M02 | Logarithmic and complex-kernel antiderivatives | `antiderivatives`: formula, assumptions, derivation, example | Covered |
| M02 | Constants of integration and domain intervals | `antiderivatives`: definition, assumptions, pitfall | Covered |
| M03 | Polynomial times exponential integrals and tails | `gaussian-integrals`: formula, assumptions, derivation, question, answer | Covered |
| M03 | Completing the square; scalar full- and half-line Gaussian integrals | `gaussian-integrals`: formula, assumptions, derivation, example | Covered |
| M03 | Radial integral | `gaussian-integrals`: formula, derivation | Covered |
| M03 | Multivariate Gaussian normalization | `gaussian-integrals`: formula, assumptions, derivation, example, pitfall | Covered |
| M04 | Substitution and integration by parts | `integration-techniques`: definition, formula, assumptions, derivation, example | Covered |
| M04 | FTC with moving endpoints and full Leibniz rule | `leibniz-integral-rule`: definition, formula, assumptions, derivation, example, pitfall | Covered |
| M04 | Tonelli and Fubini hypotheses and failure | `interchanging-limits`: formula, assumptions, derivation, question, answer | Covered |
| M04 | Domination for limit and derivative interchange | `interchanging-limits`: formula, assumptions, derivation, example, pitfall | Covered |
| M04 | Improper power-integral convergence tests | `integration-techniques`: formula, assumptions, derivation, pitfall | Covered |
| M05 | Jacobian matrix and absolute determinant | `jacobian-change-of-variables`: definition, formula, assumptions, derivation, question, answer | Covered |
| M05 | Polar area and ball volume | `jacobian-change-of-variables`: formula, assumptions, derivation | Covered |
| M05 | Density transformation: multiple inverse branches and support | `jacobian-change-of-variables`: formula, assumptions, derivation, example | Covered |
| M05 | Atoms on flat pieces | `jacobian-change-of-variables`: assumptions, pitfall | Covered |
| M06 | Logarithm identities and change of base | `logarithm-rules`: definition, formula, assumptions, derivation, example, pitfall | Covered |
| M06 | Positive-base exponent laws | `exponent-rules`: definition, formula, assumptions | Covered |
| M06 | Floor/ceiling including negative inputs | `floor-ceiling-modulo`: definition, formula, assumptions, example | Covered |
| M06 | Quotient and Euclidean remainder | `floor-ceiling-modulo`: formula, assumptions, derivation, example, pitfall | Covered |
| M07 | Arithmetic sums and partial-sum subtraction | `series-and-sums`: formula, assumptions, derivation, example | Covered |
| M07 | Finite/infinite geometric and weighted geometric sums | `series-and-sums`: formula, assumptions, derivation, example (weighted infinite series) | Covered |
| M07 | Harmonic bounds | `series-and-sums`: formula, assumptions, derivation, pitfall | Covered |
| M07 | Telescoping sums and products | `series-and-sums`: formula, assumptions, derivation, example, question, answer | Covered |
| M07 | Exponential series | `series-and-sums`: formula, assumptions, derivation | Covered |
| M08 | Permutations and combinations | `combinatorics`: definition, formula, assumptions, derivation, example, pitfall | Covered |
| M08 | Binomial theorem and factorial growth | `combinatorics`: formula, assumptions, derivation, example | Covered |
| M08 | O/Ω/Θ and dominant-term bounds | `complexity-analysis`: definition, formula, assumptions, derivation, example, pitfall | Covered |
| M09 | Recursion-tree expansion | `recurrence-relations`: formula, assumptions, derivation, example | Covered |
| M09 | Classical Master theorem and regularity condition | `master-theorem`: definition, formula, assumptions, derivation, example, question, answer | Covered |
| M09 | Master-theorem nonapplicable cases | `master-theorem`: assumptions, pitfall (both logarithmic boundary tolls, failed regularity and unequal splits) | Covered |
| M10 | Conjugate, magnitude and reciprocal | `complex-arithmetic`: definition, formula, assumptions, derivation, example | Covered |
| M10 | Euler and trig identities | `complex-exponential`: definition, formula, derivation, example; `trig-identities`: formula, assumptions, derivation, example | Covered |
| M10 | Roots-of-unity orthogonality | `roots-of-unity`: definition, formula, assumptions, derivation, example | Covered |
| M10 | Finite complex exponential sums and removable singularities | `roots-of-unity`: formula, assumptions, derivation, example, pitfall | Covered |
| M11 | DTFT forward/inverse pair, sign and normalization | `fourier-transform`: formula, assumptions, derivation | Covered |
| M11 | Radians/sample versus cycles/sample | `fourier-transform`: definition, formula, assumptions, derivation (normalized-frequency pair, conversion and periods) | Covered |
| M11 | Transform existence | `fourier-transform`: assumptions (absolute convergence versus mean-square finite-energy interpretation) | Covered |
| M11 | DTFT convolution/product duality | `fourier-transform`: formula, assumptions, derivation (both DTFT properties); `discrete-convolution`: formula, example, pitfall; `z-transform`: formula, derivation | Covered |
| M11 | DTFT time-shift property | `fourier-transform`: formula, assumptions, derivation, example, pitfall | Covered |
| M11 | DTFT modulation property | `fourier-transform`: formula, assumptions, derivation, example, pitfall, question, answer (exponential and cosine modulation) | Covered |
| M11 | Parseval identity | `parseval-theorem`: definition, formula, assumptions, derivation, example | Covered |
| M11 | Z-transform ROC and unit-circle condition | `z-transform`: definition, formula, assumptions, derivation, example, pitfall | Covered |
| M11 | Linear versus periodic convolution (extension check) | `discrete-convolution`: formula, example, pitfall (wrapped tail and zero-padding example) | Covered |
| M12 | Matrix products and identity | `vectors-matrices`: definition, formula, assumptions, example | Covered |
| M12 | Transpose/Hermitian-transpose/inverse order | `vectors-matrices`: formula, assumptions, derivation, example, pitfall | Covered |
| M12 | Determinants and 2×2 inverse | `determinants-inverses`: definition, formula, assumptions, derivation, example, pitfall | Covered |
| M12 | Outer products | `vectors-matrices`: definition, formula, assumptions, derivation, example, pitfall, question, answer; `singular-value-decomposition`: formula, derivation | Covered |
| M12 | Rank and rank(BBᴴ) | `singular-value-decomposition`: formula, assumptions (rank via real singular values); `determinants-inverses`: formula, assumptions, derivation, example (complex Gram rank identity) | Covered |
| M13 | Block inverse and Schur complement | `block-inverse-woodbury`: definition, formula, assumptions, derivation, example | Covered |
| M13 | Woodbury identity | `block-inverse-woodbury`: formula, assumptions, derivation, question, answer | Covered |
| M13 | Dimensions, invertibility and failure cases | `block-inverse-woodbury`: assumptions, example, pitfall | Covered |
| M14 | Real/complex inner products and norms | `cauchy-schwarz`: definition, formula, assumptions, derivation, example, pitfall | Covered |
| M14 | Cauchy–Schwarz for vectors, functions and random variables | `cauchy-schwarz`: formula, assumptions, derivation, example | Covered |
| M14 | Projection onto subspaces (extension check) | `orthogonal-projection`: formula, derivation; `least-squares`: definition, formula, derivation | Covered |
| M14 | Normal equations and full-rank versus deficient cases | `least-squares`: formula, assumptions, derivation, pitfall; `singular-value-decomposition`: formula, assumptions, derivation, example | Covered |
| M14 | Completing Hermitian quadratic forms | `quadratic-forms`: definition, formula, assumptions, derivation, example, pitfall | Covered |
| M15 | Hermitian PSD versus PD | `positive-semidefinite-matrices`: definition, formula, assumptions, example, pitfall | Covered |
| M15 | Spectral factors; determinant/eigenvalue relation | `positive-semidefinite-matrices`: formula, derivation; `eigenvalues-eigenvectors`: formula, derivation, example; `matrix-decompositions`: formula, assumptions, example | Covered |
| M15 | Covariance matrices | `covariance`: definition, formula, assumptions, derivation, example; `positive-semidefinite-matrices`: derivation, answer | Covered |
| M15 | Affine covariance propagation; variance of a linear functional | `covariance`: formula, assumptions, derivation | Covered |
| M16 | Linearity and event indicators | `expectation`: formula, assumptions, derivation, example | Covered |
| M16 | Independence versus uncorrelatedness | `expectation`: formula, assumptions; `covariance`: example, pitfall; `conditional-probability`: formula, pitfall | Covered |
| M16 | Real moments and covariance terms in sums | `expectation`: formula, example (LOTUS); `variance`: formula, derivation, example; `covariance`: formula, derivation | Covered |
| M16 | Tower rule and total variance | `law-of-total-variance`: definition, formula, assumptions, derivation, example, answer | Covered |
| M16 | Gaussian fourth moments / Isserlis | `gaussian-moments`: definition, formula, assumptions, derivation, example, pitfall | Covered |
| M16 | MGF/characteristic functions, moment/existence assumptions | `moment-generating-functions`: definition, formula, assumptions, example, pitfall; `derivative-rules`: formula, assumptions, derivation (moment/characteristic derivative identities) | Covered |

The three existing-page extensions were also inspected explicitly:
`complex-exponential` covers Euler, arithmetic and sampled periodicity, while
negative i/j powers, roots-of-unity sums and trig identities are substantively
covered on `exponent-rules`, `complex-arithmetic`, `roots-of-unity` and
`trig-identities` instead of all being repeated on that page. Its core Euler
content is covered; this is not a claim that every M00/M10 topic was added to
that single record. `discrete-convolution` includes linear/circular wrapping
and zero-padding in its formula, example and pitfall; the additional DTFT
properties are now stated with hypotheses on `fourier-transform`.
`orthogonal-projection` includes the full-rank
subspace matrix projector and normal-equation derivation; `least-squares` and
`singular-value-decomposition` supply the rank-deficient contrast.

The original audit changed no catalog text. The gap-fill follow-up adds the
normalized-frequency pair, DTFT convolution/product, shift and modulation
rules to `fourier-transform` and explicit outer-product construction to
`vectors-matrices`; publication/verification fields, aliases and relationships
remain unchanged. Independent finite-sum, quadrature and matrix checks live in
`tests/test_math_toolbox_gaps.py`. This completes the named topic inventory for
issue #33, subject to owner review and merge. The separate suggested additions
and issue #31 are not completed by this work.

Batch G adds 14 text-only semester-support records (probability foundations,
random-variable limits, Gaussian vectors, Markov chains, analysis, subspaces
and signal-processing methods), with independent checks in
`tests/test_math_batch_g.py`; the registry then had 74 implemented draft records.

Batch H adds 13 text-only estimation, random-process, optimization and filter-bank
records, checked in `tests/test_math_batch_h.py`; the registry then had 87
implemented draft records.

Batch I adds 10 text-only foundations, nonsmooth optimization and spectral-estimation
records, checked in `tests/test_math_batch_i.py`; the registry then had 97
implemented draft records.

Batch J adds 10 text-only sparsity, spectral, estimation, detection and process
records, checked in `tests/test_math_batch_j.py`; the registry then had 107
implemented draft records.

Batch K adds 10 text-only systems, control, complex-analysis, numerical and
algorithm records, checked in `tests/test_math_batch_k.py`; the registry then had
117 implemented draft records.

## Catalog consistency rules

`tests/test_math_catalog_consistency.py` supplements generator validation with
record/field diagnostics: canonical IDs/URLs/categories; valid distinct typed
relationships and acyclic strict prerequisites; reciprocal related links and no
orphans; current status values and nonfuture ISO verification dates; named tests
for verified records; unique HTTPS references; unique aliases within and across the two alias fields of a record;
known course tags; and exact concept-page coverage without stale pages.

9. **Difficulty order:** strict and recommended prerequisites must have difficulty
   no higher than the record that depends on them (introductory < intermediate < advanced).
10. **No overlapping types:** a target cannot be both related and a strict or
    recommended prerequisite of the same record.

Shared aliases across records are reported for editorial review, not rejected.
Related links are symmetric topic associations, never prerequisite assertions.
Status sets describe this audited catalog and require an explicit editorial
update before a new publication or verification status is adopted.

The 2026-12-06 audit of 117 records found no strict-prerequisite cycles or
orphans. It added 195 missing reverse related links and removed three redundant
alternative-name entries (MGF, FFT, ACF), retaining them as searchable
abbreviations. Fourteen aliases shared by different records remain valid
editorial reports, including the distinct meanings of PSD and ROC.

Batch L adds 10 core algorithm records, checked in `tests/test_math_batch_l.py`;
the registry then had 127 implemented draft records.

Batch M adds 12 college-algebra records (`tests/test_math_batch_m.py`); 139 implemented draft records.

Batch N adds 11 precalculus and trigonometry records (`tests/test_math_batch_n.py`); 150 implemented draft records.

Batch O adds 12 Calculus I records (`tests/test_math_batch_o.py`); 162 implemented draft records.

Batch P adds 12 Calculus II records (`tests/test_math_batch_p.py`); 174 implemented draft records.

Batch Q adds 12 vector-calculus records (`tests/test_math_batch_q.py`); 186 implemented draft records.

Batch R adds 13 differential-equation records (`tests/test_math_batch_r.py`); 199 implemented draft records.

Batch S adds 13 applied-linear-algebra records (`tests/test_math_batch_s.py`); 212 implemented draft records.

Batch T adds 10 discrete-mathematics records (`tests/test_math_batch_t.py`); 222 implemented draft records.

Batch U adds 12 probability/pattern-recognition records (`tests/test_math_batch_u.py`); 234 implemented draft records.

Batch V adds 8 symbolic/numerical-computation records (`tests/test_math_batch_v.py`); 242 implemented draft records.

Batch W adds 10 algorithm-analysis foundations records (`tests/test_math_batch_w.py`); 252 implemented draft records.

## Learning tracks

Edit `content/math-tracks.json` to curate ordered paths through existing concept
IDs. Each track has a unique kebab-case `id`, `title`, `summary`, `stage`
(foundations, core undergraduate, advanced undergraduate, or graduate), and
`steps`. A step contains an `id` and optionally a plain-text `note` of at most
120 characters. Keep strict prerequisites before the steps that need them when
both appear in the track. Include every introductory concept in at least one
track. Graduate tracks also follow recommended prerequisite edges, with ties
broken by catalog order.

`scripts/build_tracks.py` uses the shared Math Concepts page wrapper. Run the
normal build to regenerate `/math/tracks/`, each track page, and the concept
pages' track and previous/next links. The index groups tracks by stage; step
notes link strict prerequisites from earlier tracks. No completion state or
additional JavaScript is required. Run `tests/test_math_tracks.py` through
unittest discovery along with the full suite before committing generated pages.

## Concept graph

`/math/graph/` draws every published concept as one circle and every concept-to-concept relationship as one line. Prerequisites become solid arrows from the concept learned first, and related or application links become one dashed line per pair. Discipline nodes from the knowledge map are left out. `scripts/build_graph.py`, called from `scripts/build.py`, writes `site/math/graph/graph-data.json` and the page: the positions come from a seeded Fruchterman–Reingold layout with a fixed iteration count and a weak pull toward each subject's anchor, so every build gives byte-identical output. A static SVG of that layout and a "Concepts by subject" list keep the page readable without JavaScript. The browser code is split into `graph-core.mjs` (pure graph logic, tested with `node --test`) and `graph.js` (the DOM). The graph changes only when `content/math-concepts.json` does, so fix a surprising line in the catalog, not in the graph.
