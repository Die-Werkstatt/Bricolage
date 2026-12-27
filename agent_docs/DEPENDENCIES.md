# Bricolage: dependency policy and inventory

A decision record, not a lockfile mirror. Every direct dependency gets one line
saying why it is here. Removed or rejected candidates go under "Removed" with
the reason, so the same discussion does not happen twice.

## Policy

- Prefer the standard library, then what is already in the tree.
- A new dependency needs a reason a reviewer can check: what it does that the
  tree cannot reasonably do itself, and what it gets access to.
- Dependabot opens update PRs weekly (`.github/dependabot.yml`).

## Current inventory

### Python

Development only (`requirements-dev.txt`). Tools ship no dependencies: each
runs on what its host provides.

| Package | Why |
|---|---|
| pytest | Runs `tests/` and each tool's `tests/` without the host. |

### Website

`site/public/` runs no package. The motion of the tools is `swing.js`.

| Dependency | Why |
|---|---|
| Barlow 400 and 500, Barlow Condensed 600 (`site/public/fonts/`, OFL) | The Die Werkstatt face. Files from Fontsource 6.0.0, served by the site itself. |
| wrangler (`npx`, pinned in `site.yml`) | Uploads the site to Cloudflare Pages. Runs in CI with the Cloudflare token. |

## Removed

| Dependency | Removed in | Why |
|---|---|---|
| matter-js 0.20 | Before the first site release | Tools leaned on every solid text line and twitched. The page needs three solid sides: left, right and the footer. |
