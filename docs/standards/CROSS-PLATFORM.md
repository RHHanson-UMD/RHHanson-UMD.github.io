# Cross-Platform Development Standard

Version: 1.0

## Supported environments

Maintain compatibility between supported local development
environments and GitHub Actions runners.

Windows and Linux compatibility is required for applicable
repository development tools and tests.

Preserve documented runtime requirements unless an upgrade has
been explicitly reviewed.

Node.js 22 is an established development and CI baseline where
currently configured; do not silently change package compatibility
requirements to match a single workstation.

## Filesystem handling

Use platform-aware filesystem and path APIs.

Do not assume forward slash is the native filesystem separator.

For Node.js:

- Use node:path for native filesystem path manipulation.
- Use relative paths and isAbsolute for lexical containment checks.
- Use realpath when actual filesystem containment is a security
  requirement involving symbolic links.
- Use fileURLToPath when converting file URLs to native paths.
- Pass file URL objects directly to compatible filesystem APIs.
- Do not use URL.pathname as a Windows filesystem path.

Keep browser URL paths distinct from native filesystem paths.

Test traversal boundaries, sibling-directory prefix collisions,
and applicable invalid paths.

## Portable source and scripts

Avoid hard-coded machine-specific absolute paths.

Keep local installation paths, account configuration, and private
source locations outside committed project documentation.

Document required tools and supported invocation methods.

Use platform-appropriate commands or portable Python/Node scripts.

Preserve existing line-ending policies.

When adding or changing .gitattributes, review the effect on tracked
files and avoid unrelated mass normalization.

## Browser and hosting compatibility

Use correct case-sensitive asset names.

Verify relative links and deployment subpaths.

Preserve ES module compatibility with static hosting.

Do not rely on development-server behavior that differs from
production hosting.

## Testing

Run the existing local regression suite.

Add regression tests for corrected platform-specific defects.

Where practical, maintain Windows and Linux CI coverage.

Before expanding CI matrices, evaluate workflow resource usage,
existing checks, and applicable project constraints.

Distinguish operating systems actually tested from expected
portability.

## Known failure patterns

Previously corrected failures included hard-coded filesystem
separators in path containment checks and treating file URL
pathnames as native Windows paths.

These failure classes should not be reintroduced.

Preserve platform-independent mathematical behavior and
deterministic test results.
