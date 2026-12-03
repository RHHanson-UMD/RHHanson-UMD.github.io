# Mathematical and Educational Validation Standard

Version: 1.0

## Architecture

Keep mathematical engines pure, independently reusable, and
separate from rendering, browser state, user interaction, and
educational presentation.

Preserve the existing static HTML, CSS, and JavaScript architecture.

Inspect existing course engines and learning-core before introducing
duplicate mathematical implementations.

Shared API changes require compatibility analysis, pinned revisions,
independent tests, and coordinated review.

## Academic source fidelity

Follow SOURCE-PROVENANCE.md and repository-specific academic
source requirements.

Open exact authorized source documents before claiming instructor
coverage, notation, examples, or mathematical conventions.

Visually inspect relevant pages and figures when visual evidence
is required.

Distinguish:

- Verified course coverage.
- Independently authored explanations.
- Supplemental material.
- Original practice.
- Unverified source claims.
- Restricted academic material.

Source verification, mathematical verification, access authorization,
and redistribution rights are separate properties.

## Mathematical conventions

Document applicable:

- Input domains, dimensions, indexing, assumptions, and units.
- Transform signs and normalization.
- Continuous and discrete conventions.
- Frequency units and spectral scaling.
- Complex-number representation.
- Boundary and initial conditions.
- Numerical precision and tolerances.
- Statistical and stochastic model assumptions.

Preserve verified instructor conventions and explain conversions.

Do not silently mix conventions across modules.

## Independent validation

Use applicable independent verification methods:

- Analytical solutions.
- Manually calculated examples.
- Independent numerical algorithms.
- Brute-force reference implementations.
- Mathematical identities and invariants.
- Property-based and exhaustive small-instance tests.
- Limiting cases and counterexamples.
- Independently generated reference data.

Do not validate a function only against another implementation
that repeats the same mathematical assumptions or algorithm.

Do not weaken tests merely to conceal incorrect results.

Test ordinary, invalid, boundary, degenerate, singular, and
numerically challenging cases where applicable.

Justify numerical tolerances.

## Numerical and stochastic calculations

Distinguish exact formulas from their numerical evaluation.

Identify truncation, finite precision, quadrature, discretization,
interpolation, asymptotic assumptions, and approximation errors.

Do not label a finite approximation to an infinite mathematical
expression as exact without an appropriate qualification.

For stochastic simulations:

- Use reproducible configurable random seeds where appropriate.
- Distinguish theoretical values, realizations, sample estimates,
  population statistics, and estimator bias.
- Explain finite-sample variability.
- Use statistically justified deterministic acceptance tests.
- Explain uncertainty intervals and their interpretation.
- Never present simulation alone as mathematical proof.

## Source discrepancy handling

When an instructor source appears ambiguous or incorrect, record:

1. Neutral source identifier and location.
2. A publication-safe description of the source statement.
3. Independent mathematical result and derivation.
4. Required assumptions.
5. Proposed interpretation.
6. Instructor confirmation status.

Do not silently reproduce a known mathematical error or silently
alter the source's stated result.

Do not describe a suspected source error as instructor-confirmed
unless confirmation has actually been obtained.

Keep restricted evidence and private correspondence out of public
discrepancy registers.

## Educational module requirements

A substantial module should provide applicable:

- Learning objectives and prerequisites.
- Clear mathematical definitions and assumptions.
- Derivations and intermediate reasoning.
- Interactive parameter controls.
- Reset and meaningful preset examples.
- Actual computed visualizations.
- Original worked examples.
- Step-through calculations.
- Boundary cases and failure conditions.
- Common misconceptions and counterexamples.
- Original practice, hints, and answer validation.
- Engineering applications.
- Neutral verified source references.

Prioritize complete educational experiences over superficial
calculators or decorative charts.

## Visualization requirements

Clearly label axes, units, scales, and conventions.

Expose important intermediate calculations.

Synchronize related representations where educationally useful.

Ensure plots represent actual engine output.

Bound expensive computations and handle invalid inputs explicitly.

Support keyboard operation, visible focus, accessible labels,
sufficient contrast, reduced motion, responsive layouts,
and remembered light-mode selection with dark mode as default.

Do not use color as the sole means of communicating meaning.

## Acceptance criteria

Before declaring a module implementation-complete:

- Independently validate its mathematics.
- Run relevant automated tests.
- Verify applicable interaction and reset behavior.
- Check boundary and invalid-input cases.
- Review academic provenance and publication eligibility.
- Perform available browser and accessibility checks.
- Review the complete change.
- Document unperformed checks and unresolved limitations.
- Provide a reviewable commit or pull request.

Implementation completion, merge, deployment, and live verification
remain distinct states.
