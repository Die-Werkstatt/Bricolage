# Previs

Makes a previs frame from a layout or blockout and up to four more reference
images: a camera angle or pose, the subject (a person, creature, prop or
building), the location, and the light, colour and style. Every reference is
optional. Open `previs.json` in ComfyUI 0.49.0 or
later; the note inside the workflow explains each control.

- **Prompt.** Two text nodes, joined before encoding: Image roles says what
  each image is for, one line per image, and rarely changes; Scene describes
  the shot.
- **References.** Select an image node and press Ctrl+B (bypass) to leave it
  out. The model names the references that are on by position: with image 2
  off, image 3 becomes "image 2", so delete that line in Image roles and
  renumber ([BFL multi-reference guide](https://docs.bfl.ai/guides/prompting_editing_multi_reference)).
- **Subject.** The prompt asks for whatever image 3 mainly shows, so a
  building stays the subject even with a person somewhere in the picture.
- **Frame.** An aspect ratio dropdown (core Resolution Selector) sets the
  frame at 1 megapixel, rounded to multiples of 16.
- **Images.** 1 to 4 variations of the same shot. `batch_size` on the Images
  node makes them at once, in one pass. For one after another, set the Seed
  to increment and raise the run count next to Run.

Switch on at most four at a time: BFL lists FLUX.2 klein for up to 4
references ([BFL](https://docs.bfl.ai/flux_2/flux2_overview)). ComfyUI does
not stop a fifth, and how klein handles one is untested.

## Models

All three are Apache-2.0, so they can be used commercially. They go in the
`models/` folder named in the first column, or in the matching folder of an
`extra_model_paths.yaml`. The links are the ones Comfy's "FLUX.2 [Klein] 4B
Distilled: Image Edit" template uses.

| Folder | File | Size | Source | Licence |
|---|---|---|---|---|
| `diffusion_models` | `flux-2-klein-4b-fp8.safetensors` | 3.8 GB | [black-forest-labs/FLUX.2-klein-4b-fp8](https://huggingface.co/black-forest-labs/FLUX.2-klein-4b-fp8/resolve/main/flux-2-klein-4b-fp8.safetensors) | Apache-2.0 |
| `text_encoders` | `qwen_3_4b.safetensors` | 8.0 GB | [Comfy-Org/z_image_turbo](https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors) | Apache-2.0 (Qwen3-4B) |
| `vae` | `flux2-vae.safetensors` | 336 MB | [Comfy-Org/flux2-dev](https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors) | Apache-2.0 ([BFL](https://bfl.ai/blog/flux-2)) |

The workflow uses no custom nodes.

## Tried in

ComfyUI 0.49.2 with frontend 1.58.5: the workflow opens, and the server
accepts it with all five references on, with some or all of them bypassed, and with
`batch_size` 2. No image has been generated with it yet.
