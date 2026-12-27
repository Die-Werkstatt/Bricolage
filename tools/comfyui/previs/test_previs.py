import json
from pathlib import Path

WORKFLOW = json.loads((Path(__file__).parent / "previs.json").read_text(encoding="utf-8"))
NODES = {n["id"]: n for n in WORKFLOW["nodes"]}


def test_links_match_node_slots():
    for link_id, origin, origin_slot, target, target_slot, _ in WORKFLOW["links"]:
        assert link_id in NODES[origin]["outputs"][origin_slot]["links"]
        assert NODES[target]["inputs"][target_slot]["link"] == link_id


def test_seed_is_fixed():
    (noise,) = [n for n in WORKFLOW["nodes"] if n["type"] == "RandomNoise"]
    assert noise["widgets_values"][1] == "fixed"


def test_every_reference_is_an_optional_input():
    # Bypassing an image node drops its link; only an optional input runs without it.
    (refs,) = [n for n in WORKFLOW["nodes"] if n["type"] == "ReferenceMultiLatent"]
    images = [n for n in WORKFLOW["nodes"] if n["type"] == "LoadImage"]
    inputs = [i for i in refs["inputs"] if i["name"].startswith("images.")]
    # ComfyUI's editor saves an optional input with shape 7.
    linked = {i["link"] for i in inputs if i.get("shape") == 7}
    assert len(images) == 5
    for image in images:
        assert set(image["outputs"][0]["links"]) <= linked
