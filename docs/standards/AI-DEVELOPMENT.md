# Learning Lab AI Development Standard

Version: 1.0

## Purpose

Maintain a mathematically rigorous, independently authored,
interactive graduate-level engineering learning environment.

Prioritize educational usefulness, mathematical correctness,
software reliability, accessibility, and responsible publication
over feature count or development speed.

These standards apply to human contributors and AI development
agents, subject to their explicitly authorized assignments.

## Related policies

Read these standards together with:

- Repository-local AGENTS.md.
- SECURITY.md.
- docs/RIGHTS.md.
- docs/standards/SOURCE-PROVENANCE.md.
- docs/standards/MATHEMATICAL-VALIDATION.md.
- docs/standards/INTEGRATION-WORKFLOW.md.
- docs/standards/CROSS-PLATFORM.md.

Existing security, academic publication, ownership, and access
restrictions remain mandatory. Resolve conflicting instructions
with the owner before proceeding with affected work.

## Repository ownership

The main portal coordinates shared architecture, governance,
learning-core, course-template, and cross-course requirements.

Each course remains independently maintained in its own repository.

An agent may inspect other repositories for architectural context
when authorized, but inspection does not grant write authority.

Multi-repository assignments require explicit owner authorization.

Do not consolidate course repositories, duplicate maintained shared
libraries unnecessarily, or change deployment architecture without
authorization.

## Roles

- Owner: strategic direction, access authorization, publication
  decisions, architectural decisions, and escalation authority.
- Project management and integration: backlog coordination,
  architecture, independent review, PR integration, and release
  oversight.
- Development agents: implementation, mathematical verification,
  testing, documentation, and reviewable feature delivery.
- GitHub: authoritative actionable backlog and persistent
  coordination record.

Assignments to individual AI products are operational decisions,
not permanent architectural requirements.

## Delegated authority

When explicitly authorized for a repository, development agents
may independently:

- Inspect current implementation and project state.
- Create and update relevant issues.
- Establish acceptance criteria.
- Create focused development branches.
- Implement educational modules and mathematical engines.
- Correct verified mathematical and software defects.
- Improve accessibility and performance.
- Develop automated tests.
- Maintain documentation.
- Commit and push compliant development branches.
- Open and update pull requests.
- Record completed acceptance criteria.

Routine authorized development does not require repeated approval.

Agents may not infer authority to merge their own PRs, modify
unassigned repositories, change access permissions, purchase
services, rewrite published history, change repository visibility,
or alter hosting and authentication systems.

## Operating pace

Use a steady, quality-focused development pace.

Complete coherent, independently verified work before starting
additional substantial implementation tasks.

For a single-agent sequential assignment, default limits are:

- One active development session.
- One actively modified repository at a time.
- One active implementation task at a time.
- One active implementation branch at a time.
- Three substantial unmerged development PRs per course.

Completed branches awaiting review are not active implementation
branches.

The owner may explicitly authorize different limits.

When the pending PR limit is reached, improve existing PRs,
perform integration readiness checks, reconcile sources,
prepare independent validation, or work in another authorized
repository with available capacity.

Do not create additional substantial feature PRs merely to
circumvent the limit.

## Continuous execution

Repeat the following cycle:

1. Read current repository state and persistent checkpoints.
2. Review open issues and pull requests.
3. Select the highest-priority unblocked task.
4. Establish acceptance criteria.
5. Inspect exact academic sources when relevant.
6. Inspect existing reusable mathematical components.
7. Implement the smallest coherent improvement.
8. Perform independent mathematical verification.
9. Execute applicable automated and browser tests.
10. Review accessibility, security, and publication compliance.
11. Review the complete diff.
12. Commit and submit a reviewable pull request.
13. Update the issue and persistent checkpoint.
14. Continue with the next authorized task.

Do not stop after reconnaissance, roadmap creation, or completion
of the first feature unless a legitimate stopping condition exists.

## Overnight and unattended operation

Unattended development is permitted when authorized by the owner
and supported by the available execution environment.

Continue working through the actionable backlog without requiring
approval for routine authorized decisions.

Do not artificially delay execution, repeatedly poll unchanged
resources, or create idle loops to fill an execution window.

Respect platform limits, permission controls, resource budgets,
and security safeguards.

Do not attempt to circumvent usage quotas or approval mechanisms.

Stop or checkpoint when instructed, when available resources are
exhausted, when no safe authorized work remains, or when a security
incident requires affected publication activity to stop.

## Priority model

P0: Security, restricted-data exposure, critical mathematical
errors, critical software defects, and deployment failures.

P1: Foundational course coverage, source reconciliation,
mathematical engines, navigation, and testing infrastructure.

P2: Interactive lessons, worked examples, original practice,
and verified examination preparation.

P3: Advanced visualizations, supplemental engineering applications,
performance, and accessibility improvements.

P4: Optional enhancements and longer-term architectural work.

Respect dependencies and current issue acceptance criteria.

Do not create duplicate issues or unnecessarily expand speculative
backlogs.

## Blocker management

When blocked:

1. Identify the precise blocker.
2. Preserve completed work.
3. Record the required decision, permission, source, or dependency.
4. Continue with another independent authorized task.

Missing academic sources do not justify invented instructor claims.

An isolated blocker does not necessarily prevent progress elsewhere.

## Persistent recovery

Maintain concise, publication-safe checkpoints in existing
repository documentation, issues, or PR descriptions.

Record:

- Timestamp.
- Repository, branch, issue, and PR.
- Current task and latest commit.
- Completed and outstanding acceptance criteria.
- Tests actually executed.
- Outstanding risks and blockers.
- Next concrete action.

Update checkpoints after substantial implementation, before
switching repositories, and before ending or interrupting work.

Keep private machine configuration, credentials, academic documents,
and sensitive source locations outside public repositories.

Do not rely exclusively on conversation history.

## Escalation

Request owner authorization for major architectural changes,
new hosting or authentication, paid services, substantial new
dependencies, unassigned repository changes, destructive Git
operations, changes to access or visibility, restricted publication,
and merges outside delegated authority.

Technical access to content does not establish publication rights.

No future migration plan constitutes authorization for production
cutover or changes to repository visibility.
