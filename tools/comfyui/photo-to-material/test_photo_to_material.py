import json
from pathlib import Path

WORKFLOW = json.loads((Path(__file__).parent / "photo-to-material.json").read_text(encoding="utf-8"))
NODES = {n["id"]: n for n in WORKFLOW["nodes"]}


def test_links_match_node_slots():
    for link_id, origin, origin_slot, target, target_slot, _ in WORKFLOW["links"]:
        assert link_id in NODES[origin]["outputs"][origin_slot]["links"]
        assert NODES[target]["inputs"][target_slot]["link"] == link_id


def test_seeds_are_fixed():
    samplers = [n for n in WORKFLOW["nodes"] if n["type"] == "KSampler"]
    assert samplers
    for sampler in samplers:
        assert sampler["widgets_values"][1] == "fixed"
