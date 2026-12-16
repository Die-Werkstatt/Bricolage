# Photo to material

Turns one photo of a surface, such as a floor, into a tiling texture and five
PBR maps: basecolor, normal, height, roughness and ambient occlusion. Open
`photo-to-material.json` in ComfyUI 0.49.0 or later. The note inside the
workflow explains each control.

It runs in two stages:

1. **Photo to tile.** Qwen-Image-Edit-2509 redraws the centre square of the
   photo as a flat, evenly lit texture. The Seamless Tiling nodes make its
   edges wrap around.
2. **Tile to maps.** This stage is Comfy's "Comfy Tatami: Image to Material"
   template (2026-12-16), unchanged. Its five Comfy Tatami LoRAs run on the
   same Qwen-Image-Edit-2509 model as stage 1.

Set **Clean Up Photo First** to false to send an image that is already a clean
texture straight to stage 2.

## Models

All of them are Apache-2.0, so they can be used commercially. They go in the
`models/` folder named in the first column, or in the matching folder of an
`extra_model_paths.yaml`.

| Folder | File | Size | Source |
|---|---|---|---|
| `diffusion_models` | `qwen_image_edit_2509_int8_convrot.safetensors` | 19.1 GB | [Comfy-Org/Comfy-Tatami](https://huggingface.co/Comfy-Org/Comfy-Tatami/resolve/main/diffusion_models/qwen_image_edit_2509_int8_convrot.safetensors) |
| `text_encoders` | `qwen_2.5_vl_7b_fp8_scaled.safetensors` | 9.4 GB | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors) |
| `vae` | `qwen_image_vae.safetensors` | 254 MB | [Comfy-Org/Qwen-Image_ComfyUI](https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI/resolve/main/split_files/vae/qwen_image_vae.safetensors) |
| `loras` | `Qwen-Image-Edit-2509-Lightning-4steps-V1.0-bf16.safetensors` | 850 MB | [lightx2v/Qwen-Image-Lightning](https://huggingface.co/lightx2v/Qwen-Image-Lightning/resolve/main/Qwen-Image-Edit-2509/Qwen-Image-Edit-2509-Lightning-4steps-V1.0-bf16.safetensors) |
| `loras` | `comfy_tatami_basecolor`, `_normal`, `_height`, `_roughness`, `_ao` (`.safetensors`) | 1.59 GB each | [Comfy-Org/Comfy-Tatami](https://huggingface.co/Comfy-Org/Comfy-Tatami/tree/main/loras) |
| `embeddings` | `marigold_v2_albedo_conditioning`, `_depth_conditioning`, `_normals_conditioning` | 2.5 MB each | [Comfy-Org/Comfy-Tatami](https://huggingface.co/Comfy-Org/Comfy-Tatami/tree/main/embeddings) |
| `vae` | `marigold_v2_albedo_vae`, `_depth_log_stage2_vae`, `_normals_vae` | 242 MB each | [Comfy-Org/Comfy-Tatami](https://huggingface.co/Comfy-Org/Comfy-Tatami/tree/main/vae) |

The workflow uses no custom nodes.

## Normal maps

The normal map is OpenGL (green up). Comfy's post calls it "DirectX convention
(Y is up)", but DirectX is green down. The green channel of three of Comfy's
own example materials (floor tiles, Roman brick wall, pebbles) follows OpenGL
when compared with their height maps.
