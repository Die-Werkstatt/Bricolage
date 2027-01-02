import json
from pathlib import Path

WORKFLOW = json.loads(
    (Path(__file__).parent / "video-depth.json").read_text(encoding="utf-8")
)
NODES = {n["id"]: n for n in WORKFLOW["nodes"]}


def test_links_match_node_slots():
    for link_id, origin, origin_slot, target, target_slot, _ in WORKFLOW["links"]:
        assert link_id in NODES[origin]["outputs"][origin_slot]["links"]
        assert NODES[target]["inputs"][target_slot]["link"] == link_id


def source(node_type, title, input_name):
    (node,) = [
        n for n in WORKFLOW["nodes"] if (n["type"], n["title"]) == (node_type, title)
    ]
    (link_id,) = [i["link"] for i in node["inputs"] if i["name"] == input_name]
    (origin,) = [link[1] for link in WORKFLOW["links"] if link[0] == link_id]
    return NODES[origin]


def test_flicker_is_removed_from_unscaled_depth():
    # Any other normalization is set per frame, and the depth would pump.
    raw = source("GLSLShader", "Distance to 0-1", "images.image0")
    assert raw["widgets_values"][:2] == ["depth", "raw"]
    assert source("VideoDeflicker", "Remove flicker", "images")["title"] == "Distance to 0-1"
    assert source("GLSLShader", "Back to distance", "images.image0")["type"] == "VideoDeflicker"


def test_both_saves_get_the_steady_distance():
    save = ("SaveImageAdvanced", "Save EXR sequence")
    flat = ("ImageCompositeMasked", "Make it flat")
    assert source(*flat, "destination")["title"] == "Back to distance"
    assert source(*save, "images")["title"] == "Make it flat"
    (node,) = [n for n in WORKFLOW["nodes"] if n["type"] == save[0]]
    assert node["widgets_values"][1:] == ["exr", "32-bit float", "linear"]
    grey = ("GLSLShader", "Distance to grey")
    assert source(*grey, "images.image0")["title"] == "Make it flat"


def test_grey_range_comes_from_the_whole_clip():
    # A range per frame would pump. The repeated range is the same for every frame.
    grey = ("GLSLShader", "Distance to grey")
    assert source(*grey, "images.image1")["title"] == "Same for all"
    assert source("RepeatImageBatch", "Same for all", "image")["title"] == "Nearest and farthest"
    nearest = ("GLSLShader", "Nearest and farthest")
    assert source(*nearest, "images.image0")["type"] == "ImageGrid"
    assert source("ImageGrid", "All frames in one picture", "images")["type"] == "VideoDeflicker"


def test_flat_area_is_off_and_uses_the_painted_mask():
    flat = ("ImageCompositeMasked", "Make it flat")
    (node,) = [n for n in WORKFLOW["nodes"] if n["type"] == flat[0]]
    assert node["mode"] == 4  # bypassed: the first image input passes through
    assert node["inputs"][0]["name"] == "destination"
    assert source(*flat, "mask")["title"] == "Painted frame"
    assert source(*flat, "source")["title"] == "To the clip's distances"
