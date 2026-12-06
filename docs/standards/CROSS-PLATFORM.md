# Platform Targets and Portability Standard

Version: 1.1

## Platform targets

The Learning Lab sites are static sites. They have two supported
targets, in priority order.

1. **Primary: GitHub.**
   - Each site is published by GitHub Pages from its repository.
   - The required checks run on GitHub Actions Linux runners
     (`ubuntu-latest`).
   - A change is complete when its checks pass on GitHub and the
     deployed Pages site serves it correctly.
2. **Secondary: a locally hosted Linux server.**
   - The same published files must work when served by an ordinary
     static web server on Linux.
   - The repository test suites must run unchanged on Linux with the
     documented Node.js and Python versions.

A local Windows PC is not a target.

- Windows may still be used to edit, review or preview.
- A failure that occurs only on a local Windows checkout is not a
  defect and does not block a pull request.
- Do not add Windows-specific code paths, workarounds, CI matrix
  entries or line-ending rules to support local Windows use.
- A change that is simply more correct on every platform is still
  welcome, for example the proper file-URL converters.

## Runtime baseline

Preserve documented runtime requirements unless an upgrade has
been explicitly reviewed.

Node.js 22 is an established development and CI baseline where
currently configured; do not silently change package compatibility
requirements to match a single workstation.

## Filesystem handling

Use node:path (or the Python equivalents) for native filesystem
paths, and keep them distinct from browser URL paths.

For Node.js:

- Use relative paths and isAbsolute for lexical containment checks.
- Use realpath when actual filesystem containment is a security
  requirement involving symbolic links.
- Use fileURLToPath and pathToFileURL when converting between file
  URLs and native paths.

Test traversal boundaries, sibling-directory prefix collisions,
and applicable invalid paths.

## Portable source and scripts

Avoid hard-coded machine-specific absolute paths.

Keep local installation paths, account configuration, and private
source locations outside committed project documentation.

Document required tools and supported invocation methods.

Prefer portable Node.js or Python scripts over shell-specific
commands.

Repositories store text with LF line endings. Preserve existing
line-ending policies, and avoid unrelated mass normalization.

## Browser and hosting compatibility

Both targets serve files from a case-sensitive filesystem, so use
correct case-sensitive file and asset names.

Use relative links so a site works both under its GitHub Pages
project subpath and at the root or a subpath of a Linux static
server.

Preserve ES module compatibility with static hosting.

Do not rely on development-server behavior that differs from
static hosting, such as server-side rewrites or directory listings.

## Testing and evidence

Run the repository's regression suite locally before opening a
pull request. The GitHub Actions result is the deciding check.

After a merge, confirm that the Pages deployment succeeded and that
the changed pages return HTTP 200 on the live site.

Do not expand CI to additional operating systems without an
explicit owner decision.

In pull requests, state where a check actually ran (GitHub Actions,
a Linux host, or another machine), and do not claim more coverage
than that.

## Known failure patterns

Previously corrected failures included hard-coded filesystem
separators in path containment checks and treating file URL
pathnames as native paths. These failure classes should not be
reintroduced.

Preserve platform-independent mathematical behavior and
deterministic test results.
