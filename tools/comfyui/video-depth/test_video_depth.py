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


def test_exr_gets_unscaled_depth():
    # Any other normalization is set per frame, and the depth would pump.
    (save,) = [n for n in WORKFLOW["nodes"] if n["type"] == "SaveImageAdvanced"]
    assert save["widgets_values"][1:] == ["exr", "32-bit float", "linear"]
    (image,) = [i for i in save["inputs"] if i["name"] == "images"]
    (origin,) = [link[1] for link in WORKFLOW["links"] if link[0] == image["link"]]
    assert NODES[origin]["widgets_values"][:2] == ["depth", "raw"]


def test_video_gets_the_same_unscaled_depth():
    (shader,) = [n for n in WORKFLOW["nodes"] if n["type"] == "GLSLShader"]
    links = {i["name"]: i["link"] for i in shader["inputs"]}
    origins = {link[0]: NODES[link[1]] for link in WORKFLOW["links"]}
    assert origins[links["images.image0"]]["widgets_values"][:2] == ["depth", "raw"]
    assert origins[links["floats.u_float0"]]["title"] == "Near"
    assert origins[links["floats.u_float1"]]["title"] == "Far"
