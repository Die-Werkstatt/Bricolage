# Bricolage: roadmap

Intent, not record. What is done lives in the code and the closed issues; this
file says what is next and why. Unchecked items are not done.

## Now

- [ ] First tool in `tools/`, released through `tool-release.yml` to prove the
      workflow end to end.

## Next

- [ ] A check that a Blender tool's `blender_manifest.toml` version matches its
      `tool.toml`. Blender installs the zip as it is (an extension may sit in
      one folder inside the archive), but the version is written twice.
      Arrives with the first Blender tool.

## Later

- [ ] Tools for Maya, Nuke and DaVinci Resolve: a host folder and a line in
      `AGENTS.md` each, with the first tool.
- [ ] Put the website online once Previs and Asset Organizer are released: set
      up Cloudflare (`site/README.md`) and run the `site` workflow. Then deploy
      on every push to `site/` and, through `workflow_run`, after `tool-release`.
- [ ] Bricolage Hub: an app that installs and updates the tools. The website
      shows it as planned.
- [ ] Install wizard: an app that installs one tool and is then done. The
      website shows it as planned. The Hub covers the same job.

## Ideas

Not decided yet. An idea that is decided becomes an issue.
