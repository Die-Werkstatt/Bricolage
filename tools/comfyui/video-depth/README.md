# Video depth

Estimates how far every pixel of a video is from the camera and saves it as a
grey video, an EXR sequence, or both. Open `video-depth.json` in ComfyUI 0.50.0
or later; the note inside the workflow explains the steps.

## Which one to save

| | Video | EXR sequence |
|---|---|---|
| For | mattes, fog, blur, simple 3D | projecting the video into 3D |
| Files | one ProRes 422 HQ `.mov` | one 32-bit file per frame |
| Values | grey, white is near | distance, small is near |
| At the start | on | off |

Select a save node and press Ctrl+B to switch it on or off. Windows' own player
[cannot play ProRes](https://learn.microsoft.com/en-us/windows/apps/develop/media-authoring-processing/supported-codecs);
Resolve [can](https://documents.blackmagicdesign.com/SupportNotes/DaVinci_Resolve_20_Supported_Codec_List.pdf).

- **Near and Far.** The video turns this range of distances into white to
  black, the same for every frame. What is closer than Near is flat white, what
  is beyond Far is flat black. Changing them does not estimate the depth again.
- **Distances.** The numbers are proportional to metres, not metres: Depth
  Anything 3 needs the focal length for that
  ([DA3 FAQ](https://github.com/ByteDance-Seed/Depth-Anything-3#-faq)).
- **Resolution.** The size the model works at, in steps of 14. Higher finds
  finer edges and needs more memory.
- **Length.** Every frame of the clip is in memory at once. Cut the clip to
  the shot first.
- **Remove flicker.** Each frame is estimated on its own, and the depth jumps a
  little from one to the next. This node evens it out by following the motion
  in the video. If the depth still flickers, raise its threshold. If moving
  things leave trails, lower it. Ctrl+B turns it off.

## In DaVinci Resolve

The steps are from the
[DaVinci Resolve 21 manual](https://documents.blackmagicdesign.com/UserManuals/DaVinci_Resolve_21_Reference_Manual.pdf),
chapters 88 and 126. They have not been tried in Resolve yet.

**The video as a matte.** On the Color page, drag it from the Media Pool into
the Node Editor. It becomes an external matte for the grade: near things get
the adjustment, far things do not.

**Into 3D, in Fusion.**

1. EXR: add a Loader (Effects Library, Tools, I/O) and pick the first file. In
   Resolve the Loader reads only EXR files. Video: use the clip's MediaIn. In a
   colour managed project, first right-click the clip in the Color page's
   thumbnail timeline and choose Bypass Color Management.
2. Add a Camera 3D at the origin and set its Angle of View to the lens the
   video was shot with. A wrong angle makes the room too deep or too flat.
3. Put the original video on an Image Plane 3D, scaled to fill the camera's
   view. Raise Subdivision Level: Displace 3D only moves points that exist.
4. Join both with a Merge 3D and feed it to a Displace 3D, with the depth on
   its green input. Turn on Point to Camera, pick the camera, set Channel to
   red and use these values:

| | Plane at Z | Bias | Scale |
|---|---|---|---|
| EXR | -1.5, or minus the subject's distance | the same number | -1 |
| Video | minus Far | 0 | Far minus Near |

Through that camera the video looks unchanged; from any other camera it has
depth. Distances are slightly off towards the edges of the picture, less for
things close to the plane. Where a near object covers a far one, the surface
stretches between them. To read a distance off the EXR, use the viewer's Color
Inspector subview.

## Models

| Folder | File | Size | Source | Licence |
|---|---|---|---|---|
| `geometry_estimation` | `depth_anything_3_metric_large.safetensors` | 1.3 GB | [Comfy-Org/Depth-Anything-3](https://huggingface.co/Comfy-Org/Depth-Anything-3/resolve/main/geometry_estimation/depth_anything_3_metric_large.safetensors) | Apache-2.0 |
| `optical_flow` | `raft_large_C_T_SKHT_V2-ff5fadd5.safetensors` | 21 MB | [Comfy-Org/void-model](https://huggingface.co/Comfy-Org/void-model/resolve/main/optical_flow/raft_large_C_T_SKHT_V2-ff5fadd5.safetensors) | Apache-2.0 |

They go in ComfyUI's `models/` folder, or in the matching folders of an
`extra_model_paths.yaml`. The workflow uses no custom nodes.

## Tried in

ComfyUI 0.50.0 with frontend 1.62.3, on 120 frames of 1280x720, 24 fps, from a
fixed camera in a furnished room. Edges are clean down to the leaves of a plant
and a thin lamp arm. The distances ran from 0.27 to 2.24.

Between two frames a still pixel changed by 0.65 % before Remove flicker and by
0.2 % after it; the worst frame went from 3.8 % to 1.1 %. Fast things leave a
faint trail. Over the 5 seconds the room still drifts about 9 % further away.

On 4 CPU cores the depth took 35 minutes and Remove flicker 15. It has not been
tried on a GPU. The depth ran inside ComfyUI; the later steps ran on its result
with the workflow's own nodes, outside the server.
