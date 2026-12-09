# Public Learning Lab with publication governance — decision and plan

**Status:** Owner direction recorded 2026-12-05. Planning only: this document makes no settings, workflow, hosting or visibility changes.
**Supersedes:** the semi-private migration as the *primary* plan. [SEMI-PRIVATE-LEARNING-LAB-MIGRATION.md](SEMI-PRIVATE-LEARNING-LAB-MIGRATION.md) is kept as the documented **fallback** (see "Fallback trigger").
**Scope:** The portal, `learning-core`, `course-template`, and the ENEE 620, 630 and 641 course sites. Each course adopts the controls through its own course-owned PRs.

## Decision

All Learning Lab sites, including the course companion sites, stay **public on GitHub Pages**. Instead of gating access, we gate **publication**. Every page must clear explicit content rules, automated checks and owner approval before it goes live. A documented fallback exists if an instructor objects.

Why:
- The content is original explanation and computation. Copyright protects the expression of a work, not its mathematics or ideas. A semi-private site would still need the same content rules, so access control adds cost and administration without removing the core obligation.
- Public sites need no membership list, sign-in service, request form, paid plan or second hosting provider. They keep the existing static architecture.
- The remaining risk is mainly an instructor's wishes about a public companion to a running course. Direct instructor notification addresses that better than access control (control 4).

What this does **not** claim: no automated check can determine copyright status, fair use or an instructor's intent. The controls reduce and surface risk; owner judgment and instructor communication remain the deciding steps. Nothing here is legal advice.

## Content rules (already in force, restated as the baseline)

- Original explanations, derivations, examples and practice only.
- Never publish instructor PDFs or slides, lecture or board images, recordings or transcripts, homework, exams, answer keys, solutions (including officially released ones), student data, private storage URLs or credentials.
- Course sources are cited by neutral identifiers. Textbooks are listed only as the course syllabus lists them.
- New material avoids current homework problems and their solutions. Course-specific avoid lists are kept privately.
- Suspected instructor errors are never published.
- **Figures** follow [FIGURE-PROVENANCE.md](../standards/FIGURE-PROVENANCE.md). That is the core new standard of this plan, because the Learning Lab's purpose is to turn textbook-style figures into interactive ones.

## Controls

| # | Control | Kind | Who | Status |
| --- | --- | --- | --- | --- |
| 1 | Figure provenance standard | Policy | Repo PR | This PR |
| 2 | Branch rulesets on `main` in every repo | GitHub setting | Owner | Not yet configured |
| 3 | Figure-provenance records + automated check | CI | Follow-up PRs | Planned |
| 4 | Instructor notification | Communication | Owner | Planned |
| 5 | PR publication checklist | Template + check | Follow-up PRs | Planned |
| 6 | Takedown statement and procedure | Site text + runbook | Follow-up PRs | Planned |
| 7 | Search-engine `noindex` on course sites | Optional | Owner decision | Not decided |

### 2. Branch rulesets (owner action)

As of 2026-12-05 none of the portal, ENEE-620 or ENEE-630 has branch protection or rulesets on `main`. The publication guard and secret scan therefore run, but nothing stops a merge when they fail, or a direct push that skips them. Rulesets are available on public repositories at no cost.

Configure on each repository's `main`:
- **Require a pull request before merging, with 0 required approvals.** Agents push under the owner's account, and GitHub does not allow approving your own PR, so a required approval would block every merge. The owner's merge is the approval step.
- **Require these status checks to pass** (job names as they appear on PRs):
  - portal: `publication-guard`, `scan`, `validate`, `verify`;
  - ENEE-620: `publication-guard`, `scan`, `math`;
  - ENEE-630: `publication-guard`, `scan`, `node`;
  - ENEE-641, `learning-core`, `course-template`: their equivalent guard, scan and test jobs.
  - CMSC-828W: `publication-guard`, `scan`, `practice`, `browser`. Its `main` currently has no branch protection and no rulesets.
- **Block force pushes and deletion** of `main`.

Verify afterwards: a PR with a failing required check cannot be merged, and a direct push to `main` is rejected.

### 3. Figure-provenance records and check

Each interactive figure gets a provenance record (fields in the figure standard). Per repository, the follow-up adds the following:
- A machine-readable record file, e.g. `content/figure-provenance.json`.
- A validator in the existing provenance or publication workflow. It fails when:
  - a figure lacks a record;
  - a record uses a disallowed basis or a no-derivatives license;
  - required attribution fields are missing.
- Tests for the validator, including rejected cases.

The check verifies that records exist and are complete. It cannot verify that a figure is original; the PR checklist and review cover that.

### 4. Instructor notification (owner)

For each course, the owner sends the instructor a short note:
- what the site is: original explanations and interactive computations, not affiliated with the University;
- that no course materials, figures, homework or solutions are reposted;
- how current homework is avoided;
- an invitation to ask for changes or removal.

The reply is recorded privately, outside the repositories. The possible outcomes are:
- **no objection:** continue;
- **conditions:** record them as course rules and apply them;
- **objection:** apply the fallback trigger for that course.

### 5. PR publication checklist

A pull-request template in each repository asks the author to confirm the following:
- sources used, by neutral identifier;
- no reproduced text, figures or images, and no traced or digitized figure data;
- overlap with current homework checked against the private avoid list;
- figure provenance records added or updated;
- instructor-specific claims verified against the source.

A lightweight check can fail when the checklist section is missing or left unedited.

### 6. Takedown statement and procedure

Each site footer gets a short statement that requests for correction or removal are honoured, with a contact route chosen by the owner. The written runbook covers:
1. Acknowledge the request.
2. Within hours, remove the page or figure in question through a PR, or disable the repository's Pages deployment for a whole-site request.
3. Confirm the change on the live site.
4. Record the request and outcome privately.

Removal from the live site does not remove git history; the runbook says so plainly.

### 7. Optional `noindex`

A `noindex` robots meta tag on course-site pages reduces search visibility. It is not access control; anyone with a link still sees the page. This is an owner decision and is off by default.

## Fallback trigger

For a given course, switch that course's site to the semi-private fallback, or unpublish its course-specific pages, if any of these holds:
- the instructor objects;
- the course syllabus or policy prohibits public study material;
- a rights problem cannot be fixed by removing or replacing specific content.

The fallback plan's own approval gates and phases then apply. Public general-purpose material (the portal, Math Concepts and Quick Reference) stays public in every case.

## Phases

- [ ] **A — Standards (this PR):** governance plan, figure standard, semi-private plan marked as fallback.
- [ ] **B — Rulesets (owner):** configure control 2 on every repo and verify the blocking behaviour.
- [ ] **C — Instructor notes (owner):** send per course and record replies privately.
- [ ] **D — Portal implementation:** figure-provenance validator and tests, PR template and checklist check, takedown statement. One reviewable PR each.
- [ ] **E — Course adoption:** each course repo adopts D through course-owned PRs. Existing interactive figures are back-filled with provenance records. Any figure that cannot document an allowed basis is redrawn or removed.
- [ ] **F — Review:** re-check every course site against the content rules once per term and on any instructor reply.

## Decisions still with the owner

- Contact route for takedown requests.
- Whether to use `noindex` on course sites.
- Whether exam-period restrictions are needed for any course, depending on instructor replies.
- Whether ENEE-641 needs an earlier review, given its exam-review pages.
