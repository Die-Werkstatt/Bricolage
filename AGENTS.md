# Bricolage

Small tools and workflows for 3D work, one folder per tool. Each tool is
released and downloaded on its own.

<!-- Project-owned. Seeded once from sandrogekeler/AllesSandro; rewrite freely.
The one agent file: Codex reads it directly, CLAUDE.md and GEMINI.md import it.
Keep it under ~200 lines, since it loads into every session. Put rules that
only matter for some files in .claude/rules/ with `paths:` frontmatter. -->

Rules shared with other projects are in `.claude/rules/`. An agent that does
not load that directory itself reads `working.md`, `writing.md` and
`simplicity.md` there before starting.

## Stack

- Python 3.13 for the repo's own scripts and tests (`scripts/`, `tests/`).
- Tool code runs on the Python its host ships, which can be older. Check the
  host's version before using newer syntax.
- pytest for unit tests, ruff through aislop for lint.

## Project structure

- `tools/<host>/<tool>/`: one tool. `<host>` is one of `blender`, `comfyui`,
  `houdini`, `prism`, `standalone`. `<tool>` is lowercase words joined by
  hyphens. Every tool folder holds:
  - `tool.toml`: `version` (`MAJOR.MINOR.PATCH`) and `summary` (one line),
    no other keys.
  - `README.md`: what the tool does, how to install it, which host versions
    it was tried in.
  - `tests/` (optional): unit tests that run without the host. Never zipped.
  - the tool's files, laid out the way its host loads them (below).
- `scripts/release.py`: checks every tool, zips one, publishes releases.
- `tests/`: tests for `scripts/`.
- `README.md`: the tool index. Every tool folder is linked from it.
- `agent_docs/`: roadmap, dependencies, health and security checklists.

How each host loads a tool:

- `houdini`: a Houdini package: `<tool>.json`, which the user copies into
  `$HOUDINI_USER_PREF_DIR/packages`, beside the folders Houdini reads from
  `HOUDINI_PATH`: `toolbar/` (shelf tools) and `scripts/python/` (Python
  modules; `pythonX.Ylibs/` would need one folder per Python version). Solaris
  and USD tools are Python plus `.usda` files. Tools target Houdini 22 and 21:
  Python 3.11 syntax, NumPy 1.26 and 2.3 both. See
  [packages](https://www.sidefx.com/docs/houdini/ref/plugins.html),
  [H22](https://www.sidefx.com/docs/houdini/news/22/platforms.html) and
  [H21](https://www.sidefx.com/docs/houdini/news/21/platforms.html) platforms.
- `blender`: a Blender extension with a `blender_manifest.toml`
  ([extensions](https://docs.blender.org/manual/en/latest/advanced/extensions/getting_started.html)).
- `comfyui`: a workflow JSON, or a custom node package the user unzips into
  `ComfyUI/custom_nodes/`. Custom nodes are not on the Comfy Registry:
  `comfy node publish` packs the whole repo it runs in
  ([Comfy docs](https://docs.comfy.org/registry/publishing)).
- `prism`: a Prism plugin: one `<Name>.py` holding class `Prism_<Name>`, or
  the folder Prism's Create Plugin dialog makes
  ([Prism docs](https://prism-pipeline.com/docs/latest/development/developingPlugins)).
- `standalone`: a script that runs outside any host.

A new host gets a line here and its folder name in `HOSTS` in
`scripts/release.py`.

## Architecture rules

- Every tool is GPL-3.0-or-later. The licence lives only in the root
  `LICENSE`; a tool folder holds no `LICENSE` of its own.
- A tool never imports from another tool. Each zip must work alone.
- Nothing outside `tools/<host>/<tool>/` ships in that tool's zip.
- A Houdini tool ships no `.hda`, `.hip` or other Houdini-saved file. Its
  licence tier (Indie, Education) is saved into the file and downgrades the
  user's session
  ([SideFX FAQ](https://www.sidefx.com/faq/question/indie-or-commercial-session-downgrades-to-non-commercial/)).
  A tool that needs nodes builds them with Python when it runs.
- No `eval` or `exec`.

## Releases

A tool's version lives only in its `tool.toml`. Merging a change to main that
gives a tool a new version releases it: `.github/workflows/tool-release.yml`
creates the tag `<host>/<tool>-v<version>` and a GitHub release holding
`<tool>-<version>.zip`, which unpacks to a `<tool>/` folder with the repo's
`LICENSE` copied in. No tool's release becomes the repo's "latest". Bump the
version in the pull request that makes the change it ships.

## Build & dev commands

```sh
python3 .claude/suite-check.py           # every health check in .claude/suite.json
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q                     # unit tests for scripts and tools
python3 scripts/release.py check         # every tool.toml and README link
python3 scripts/release.py zip houdini/<tool>   # dist/<tool>-<version>.zip
```

Run the first one before calling a task done. A check it reports as skipped did
not pass. CI (`.github/workflows/checks.yml`) runs the tests and the tool check.

## Task tracking
Work is tracked in GitHub Issues. Every issue carries a `type:`, an `area:` and
exactly one priority (`p0`-`p3`) label. The issue forms ask for it and the
`issue-priority` workflow applies it; an issue opened through the API (by an
agent) sets the label in the same call, `p2` when unclear. Close issues from
the pull request with `Fixes #N`.

## Pull requests

Follow `CONTRIBUTING.md`: one pull request per piece of work, a `## Changelog`
line per change, an `area:` label.

## Files that come from the template

Some files are owned by sandrogekeler/AllesSandro and must not be edited here:
`.claude/rules/template-files.md` lists them.

## Docs

Describe what is on disk, in the present tense. Intent goes in
`agent_docs/ROADMAP.md` as an unchecked item. Unsure whether something landed?
Check before writing it down.

## Do not

- Commit secrets, `.env` files or credentials.
- Edit generated files or lockfiles by hand; regenerate them.
- Add a dependency without reading `agent_docs/DEPENDENCIES.md`.
