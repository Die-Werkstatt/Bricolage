# Bricolage: security checklist

The threat surface of this project and how each part is held. Pair with
`SECURITY.md` (how to report) and the scanners below (what runs automatically).

## Scanners

- CodeQL (`.github/workflows/codeql.yml`): every push and PR to main, weekly.
- OpenSSF Scorecard (`.github/workflows/scorecard.yml`): weekly.
- Dependabot alerts and updates (`.github/dependabot.yml`).
- GitHub secret scanning and push protection: enable in the repo settings.

## S1. Inputs

- [ ] `scripts/release.py` reads only `tools/*/*/tool.toml` and refuses
      unknown keys, malformed versions and folder names outside the pattern.
- [ ] A ComfyUI custom node or workflow from someone else runs Python with the
      user's rights: installed only with a yes, after naming its repo
      (`.claude/rules/comfyui.md`).
- [ ] An HDA or scene from someone else can run Python when loaded: opened
      only with a yes.
- [ ] A tool reads only the scene it is run on and paths the user picked.

## S2. Credentials and secrets

- [ ] No secrets in the tree; `.claude/settings.json` denies reading `.env*`.
- [ ] Tokens used by CI are repo secrets with least privilege.
- [ ] Shipped files (workflow JSONs, `.usda`, `.blend` files) carry no API keys,
      local paths or user names from the machine they were saved on.

## S3. Paths and processes

- [ ] File paths built from input are resolved and checked against a root.
- [ ] No shell interpolation of untrusted strings.

## S4. CI and supply chain

- [ ] Every third-party action is pinned to a commit SHA.
- [ ] Workflows declare minimal `permissions:`; `pull_request_target` jobs never
      check out PR code.

## Open backlog
