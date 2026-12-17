---
paths:
  - "tools/comfyui/**"
---

# ComfyUI workflows

ComfyUI makes images from a workflow, a node graph saved as JSON.

- One workflow, one folder: `tools/comfyui/<workflow>/` holds
  `<workflow>.json`, saved from the editor so it opens there again, and a
  `README.md` listing each model and custom node it needs, with where to
  download it and its licence. Many models are non-commercial, such as
  FLUX.1 [dev]: say so in that list.
- A script or MCP server queues a workflow through `/prompt`, which takes the
  API format: add `<workflow>.api.json` from File > Export (API) only then.
- Models and generated images never go in the repo. Models stay in ComfyUI's
  `models/` folder or one `extra_model_paths.yaml` adds.
- A workflow uses as few nodes as do it clearly. Name each node for what it
  does, and put nodes that do one job together in one group labelled with
  that job. A value someone would tune (a strength, a step count) is set
  once: one Primitive node feeds every input that shares it.
- Seeds in a committed workflow are fixed, never randomised, so a run repeats.
- A custom node is Python that runs with Sandro's rights. Install one only with
  a yes, after naming its repo.
- A generation needs Sandro's yes, given after seeing the workflow, model,
  seed, resolution and batch size.
- ComfyUI listens on this machine only. Never start it with `--listen`.
