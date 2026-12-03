# Integration and Pull Request Workflow

Version: 1.0

## Canonical state

Current GitHub files, issues, PRs, commits, workflow runs, and
deployment evidence take precedence over historical status records.

Verify the active repository, branch, remote, identity, permissions,
and working-tree state before making changes.

Preserve unfamiliar or uncommitted work.

## Development workflow

For each substantial task:

1. Select or create a relevant issue.
2. Synchronize the intended base branch.
3. Create a focused development branch.
4. Establish acceptance criteria.
5. Implement the change.
6. Run applicable local checks.
7. Review the complete diff.
8. Perform mathematical, security, and publication review.
9. Commit coherent changes.
10. Push the development branch.
11. Open or update the PR.
12. Record evidence and update the issue.
13. Continue within authorized work-in-progress limits.

Do not commit directly to main, bypass required checks, force-push
published branches, or overwrite another contributor's work without
appropriate authorization.

## Pull request requirements

Record:

- Linked issue and objective.
- Educational or engineering value.
- Scope and changed paths.
- Source documents actually inspected.
- Mathematical assumptions and validation.
- Automated, browser, and accessibility tests actually performed.
- Security and publication review.
- Dependencies and integration conflicts.
- Known limitations.
- Expected deployment verification.
- Recommended follow-up tasks.

Keep sensitive material out of all public descriptions and evidence.

## Review and integration

Independent review is required for mathematical correctness,
publication safety, architectural compatibility, and integration risk.

Successful CI is necessary but does not alone establish mathematical
correctness, academic source fidelity, licensing, or usability.

Review current PR head commits and their actual workflow results.

Respect dependency order and known overlapping changes.

When integration conflicts exist:

- Identify exact overlapping files.
- Preserve independently validated functionality.
- Resolve against the current intended base.
- Rerun affected tests and the complete relevant regression suite.
- Review the combined result.
- Confirm current required remote checks before merging.

Use isolated scratch branches or worktrees when useful for combined
validation. Do not deploy or unnecessarily publish scratch branches.

Do not merge your own PR unless explicitly authorized by the owner
or an applicable approved repository policy.

Do not close implementation issues merely because a PR exists.
Close them when applicable acceptance and integration requirements
are satisfied.

## Security and publication gates

Preserve existing mandatory security and publication rules,
including pinned Actions, least-privilege permissions,
publication checks, and secret scanning.

Never disable or weaken a safeguard to accelerate integration.

Review staged files, generated artifacts, workflow changes, and
the complete diff for restricted material.

Passing automated scans cannot certify publication rights.

## CI resource management

Prefer local validation before pushing.

Group coherent changes to avoid unnecessary CI runs.

Do not repeatedly rerun unchanged failing workflows without a
specific diagnostic reason.

If remote checks are unavailable, document the missing evidence.
Do not treat an unavailable required check as successful.

## Deployment verification

Distinguish:

1. Implementation complete.
2. Local validation complete.
3. PR awaiting review.
4. Required remote checks passed.
5. Merged.
6. Deployment completed.
7. Live site verified.

After authorized integration, inspect the deployment run and
verify the actual public or approved protected route.

Check affected assets, navigation, controls, and relevant browser
behavior.

A merged PR or successful test run is not proof of deployment.

For repositories that do not deploy websites, report deployment
as not applicable and verify relevant release/version artifacts.

## Cross-repository changes

Coordinate shared dependencies through explicit issues,
reviewed PRs, and non-sensitive handoffs.

Document expected interfaces, mathematical conventions,
compatibility requirements, pinned revisions, consumer tests,
and migration or recovery instructions.

Do not silently modify another repository as part of a local task.

## Reporting

Each substantial work cycle records:

- Repository, branch, issue, PR, and commit identifiers.
- Exact files changed.
- Sources actually opened.
- Mathematical verification performed.
- Commands and tests actually executed.
- Security and publication findings.
- CI and deployment status.
- Unresolved risks and decisions.
- Next concrete action.

Never represent proposed, unperformed, or unverified work as done.
