# Video depth

Estimates how far every pixel of a video is from the camera and saves it as an
EXR sequence. Fusion, in DaVinci Resolve, can push the video into 3D with it.
Open `video-depth.json` in ComfyUI 0.50.0 or later; the note inside the
workflow explains the steps.

- **EXR sequence.** `output/video-depth/depth_00001.exr` and on, one 32-bit
  file per frame. Each pixel holds a distance: small is near. The numbers are
  proportional to metres, not metres: Depth Anything 3 needs the focal length
  for that ([DA3 FAQ](https://github.com/ByteDance-Seed/Depth-Anything-3#-faq)).
- **Preview.** A grey MP4 to look at. ComfyUI sets its brightness frame by
  frame, so the same distance changes grey during the shot. Do not use it as
  the depth.
- **Resolution.** The size the model works at, in steps of 14. Higher finds
  finer edges and needs more memory.
- **Length.** Every frame of the clip is in memory at once. Cut the clip to
  the shot first.

Each frame is estimated on its own, so the depth can shimmer over time.

## In Fusion

The node settings are from the
[DaVinci Resolve 21 manual](https://documents.blackmagicdesign.com/UserManuals/DaVinci_Resolve_21_Reference_Manual.pdf),
chapter 88. The setup has not been tried in Resolve yet.

1. Add a Loader (Effects Library, Tools, I/O) and pick the first EXR. In
   Resolve the Loader reads only EXR files.
2. Add a Camera 3D at the origin and set its Angle of View to the lens the
   video was shot with. A wrong angle makes the room too deep or too flat.
3. Put the video on an Image Plane 3D at Z -10, scaled to fill the camera's
   view. Raise Subdivision Level: Displace 3D only moves points that exist.
4. Join both with a Merge 3D and feed it to a Displace 3D, with the Loader on
   its green input. Turn on Point to Camera, pick the camera, and set Channel
   to red, Bias to -10 and Scale to -1. This puts every pixel at its distance
   in the EXR. For a plane at another Z, use that number as the Bias.

Through that camera the video looks unchanged; from any other camera it has
depth. Where a near object covers a far one, the surface stretches between
them.

## Model

| Folder | File | Size | Source | Licence |
|---|---|---|---|---|
| `geometry_estimation` | `depth_anything_3_metric_large.safetensors` | 1.3 GB | [Comfy-Org/Depth-Anything-3](https://huggingface.co/Comfy-Org/Depth-Anything-3/resolve/main/geometry_estimation/depth_anything_3_metric_large.safetensors) | Apache-2.0 |

It goes in ComfyUI's `models/` folder, or in the matching folder of an
`extra_model_paths.yaml`. The workflow uses no custom nodes.

## Tried in

ComfyUI 0.50.0 with frontend 1.62.3: the workflow opens and the server accepts
it. No depth map has been made with it yet.
