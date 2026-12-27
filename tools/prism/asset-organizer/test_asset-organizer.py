"""Asset Organizer against a small stand-in for Prism's core.

What the stand-in does was copied from runs of Prism 2.1.5.
"""

import copy
import json
import ntpath
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

# Prism puts the plugin's folder on sys.path when it loads the plugin.
sys.path.insert(0, str(Path(__file__).parent))

import AssetOrganizer
from asset_organizer import project, trash
from asset_organizer import relocate as relocation

SHOT = {"type": "shot", "sequence": "sq01", "shot": "sh010"}


def asset(path):
    return {"type": "asset", "asset_path": path}


def folder(path):
    return {"type": "assetFolder", "asset_path": path}


class Core:
    """The parts of PrismCore that the plugin calls."""

    def __init__(self, root, local=None):
        self.projectPath = str(root)
        self.localPath = str(local)
        self.useLocalFiles = local is not None
        self.assetPath = os.path.join(self.projectPath, "Assets")
        self.scene = ""
        self.structure = {"products": {"value": "@asset@_@product@"}}
        self.entities = self
        self.projects = self
        self.configs = self
        os.makedirs(self.assetPath)

    def getEntityPath(self, entity):
        if entity["type"] == "shot":
            return os.path.join(self.projectPath, "Shots", entity["shot"])
        return os.path.join(self.assetPath, entity["asset_path"])

    def convertPath(self, path, target):
        return path.replace(self.projectPath, self.localPath)

    def getTypeFromAssetPath(self, path):
        if os.path.isdir(path):
            return "asset" if "Scenefiles" in os.listdir(path) else "folder"

    def getAssetSubFolders(self):
        return ["Scenefiles", "Export"]

    def getEntityPreviewPath(self, entity):
        name = os.path.basename(entity["asset_path"])
        return os.path.join(self.getPipelineFolder(), "Assetinfo", name + ".jpg")

    def getPipelineFolder(self):
        return os.path.join(self.projectPath, "00_Pipeline")

    def getProjectExtension(self):
        return ".json"

    def getProjectStructure(self):
        return self.structure

    def getConfigPath(self, config):
        return os.path.join(self.getPipelineFolder(), config + ".json")

    def getConfig(self, config=None, configPath=None, allowCache=True):
        path = configPath or self.getConfigPath(config)
        try:
            return json.loads(Path(path).read_text())
        except (OSError, ValueError):
            return None

    def setConfig(self, configPath, data, updateNestedData):
        os.makedirs(os.path.dirname(configPath), exist_ok=True)
        Path(configPath).write_text(json.dumps(data))

    def clearCache(self, path):
        pass

    def validateStr(self, text):
        return text.replace(":", "_")

    def getCurrentFileName(self):
        return self.scene

    def getShots(self, includeOmitted):
        return [SHOT]

    def getScenefiles(self, entity):
        top = self.getEntityPath(entity)
        return [str(p) for p in sorted(Path(top).rglob("*.hip"))]

    def getDependencies(self, scene):
        info = self.getConfig(configPath=scene[:-4] + "versioninfo.json") or {}
        return info.get("dependencies")

    def setConnectedEntities(self, entities, connected):
        self.connected = copy.deepcopy((entities, connected))


def add_scene(core, entity, task, loads=()):
    top = core.getEntityPath(entity)
    name = os.path.basename(top)
    file = Path(top, "Scenefiles", task, f"{name}_{task}_v0001.hip")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("scene")
    info = {**entity, "asset": name, "path": str(file), "dependencies": list(loads)}
    Path(str(file)[:-4] + "versioninfo.json").write_text(json.dumps(info))
    return str(file)


def files(core, top=None):
    top = top or core.assetPath
    return sorted(str(p.relative_to(top)) for p in Path(top).rglob("*") if p.is_file())


def content(path):
    text = path.read_text()
    return json.loads(text) if path.suffix == ".json" else text


def snapshot(core):
    top = Path(core.projectPath)
    return {
        str(p.relative_to(top)): content(p) if p.is_file() else None
        for p in top.rglob("*")
    }


def relocate(core, entity, path):
    with project.Changes(core) as changes:
        relocation.relocate(core, changes, entity, path)


def delete(core, entity):
    with project.Changes(core) as changes:
        trash.delete(core, changes, entity)


@pytest.fixture
def core(tmp_path):
    core = Core(tmp_path / "project")
    add_scene(core, asset("Props/Car"), "Carpet")
    add_scene(core, asset("Hero/Bob"), "Rig")
    core.setConfig(
        core.getConfigPath("assetinfo"),
        {
            "Car": {"description": "red"},
            "assets": {"Car": {"connectedEntities": [SHOT]}},
        },
        False,
    )
    core.setConfig(
        core.getConfigPath("shotinfo"),
        {
            "shots": {
                "sq01": {"sh010": {"connectedEntities": [asset(p) for p in PATHS]}}
            }
        },
        False,
    )
    core.setConfig(core.getConfigPath("omit"), {"asset": ["Props/Car"]}, False)
    preview = Path(core.getEntityPreviewPath(asset("Car")))
    preview.parent.mkdir()
    preview.write_text("picture")
    return core


PATHS = ["Props/Car", "Hero/Bob"]


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("Car_Modeling_v0001.hip", "Truck_Modeling_v0001.hip"),
        ("Car_Car_v0001.abc", "Truck_Car_v0001.abc"),
        ("Carpet_v0001.hip", "Carpet_v0001.hip"),
        ("RaceCar.png", "RaceCar.png"),
    ],
)
def test_renamed_only_whole_words(before, after):
    assert project.renamed(before, "Car", "Truck") == after


def test_moved_leaves_similar_names():
    assert project.moved("Props/Carpet", "Props/Car", "X") == "Props/Carpet"


@pytest.mark.parametrize(
    ("path", "result"),
    [
        ("Car", "X\\Truck"),
        ("Car\\Rig", "X\\Truck\\Rig"),
        ("car/Rig", "X/Truck/Rig"),
        ("Carpet", "Carpet"),
    ],
)
def test_moved_on_windows(monkeypatch, path, result):
    monkeypatch.setattr(project, "os", SimpleNamespace(path=ntpath, sep="\\"))
    assert project.moved(path, "Car", "X\\Truck") == result


def test_rename_updates_files_and_info(core):
    relocate(core, asset("Props/Car"), "Props/Truck")

    scene = "Props/Truck/Scenefiles/Carpet/Truck_Carpet_v0001"
    assert files(core)[2:] == [scene + ".hip", scene + "versioninfo.json"]
    info = core.getConfig(
        configPath=os.path.join(core.assetPath, scene) + "versioninfo.json"
    )
    assert info["asset"] == "Truck"
    assert info["asset_path"] == "Props/Truck"
    assert info["path"] == os.path.join(core.assetPath, scene) + ".hip"
    assert core.getConfig("assetinfo") == {
        "Truck": {"description": "red"},
        "assets": {"Truck": {"connectedEntities": [SHOT]}},
    }
    shot = core.getConfig("shotinfo")["shots"]["sq01"]["sh010"]
    assert shot["connectedEntities"] == [asset("Props/Truck"), asset("Hero/Bob")]
    assert core.getConfig("omit") == {"asset": ["Props/Truck"]}
    assert os.path.exists(core.getEntityPreviewPath(asset("Truck")))


def test_move_creates_the_folder(core):
    relocate(core, asset("Props/Car"), "Vehicles/Old/Car")
    assert "Vehicles/Old/Car/Scenefiles/Carpet/Car_Carpet_v0001.hip" in files(core)
    assert core.getConfig("omit") == {"asset": ["Vehicles/Old/Car"]}
    assert "Car" in core.getConfig("assetinfo")


def test_folder_rename_keeps_asset_names(core):
    add_scene(core, asset("Props/Props"), "Rig")
    relocate(core, folder("Props"), "Kit")
    info = core.getConfig(
        configPath=os.path.join(
            core.assetPath, "Kit/Props/Scenefiles/Rig/Props_Rig_v0001versioninfo.json"
        )
    )
    assert (info["asset"], info["asset_path"]) == ("Props", "Kit/Props")


def test_local_files_move_too(core, tmp_path):
    core.useLocalFiles, core.localPath = True, str(tmp_path / "local")
    local = Path(core.localPath, "Assets/Props/Car/Scenefiles/Rig/Car_Rig.hip")
    local.parent.mkdir(parents=True)
    local.write_text("scene")
    relocate(core, asset("Props/Car"), "Truck")
    assert files(core, core.localPath) == ["Assets/Truck/Scenefiles/Rig/Truck_Rig.hip"]


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("Hero/Bob", "already exists"),
        ("Hero/bob", "already has this name"),
        ("Hero/Bob/Car", "is an asset"),
        ("Props/Export", "inside assets"),
        ("Props/a:b", "not a valid name"),
        ("Props/..", "not a valid name"),
        ("Props/Car.", "not a valid name"),
        ("Props/Car/Car", "into itself"),
    ],
)
def test_relocation_refused(core, path, message):
    before = snapshot(core)
    with pytest.raises(project.AssetError, match=message):
        relocate(core, asset("Props/Car"), path)
    assert snapshot(core) == before


def test_rename_refused_for_open_scene(core):
    core.scene = os.path.join(core.assetPath, "Props/Car/Scenefiles/Carpet/x.hip")
    with pytest.raises(project.AssetError, match="The open scene is in"):
        relocate(core, asset("Props/Car"), "Props/Truck")


def test_rename_refused_for_named_folders(core):
    core.structure = {"products": {"value": "@entity_path@/@asset@_out/@product@"}}
    with pytest.raises(project.AssetError, match="names folders after the asset"):
        relocate(core, asset("Props/Car"), "Props/Truck")


def test_failure_takes_every_change_back(core, monkeypatch):
    before = snapshot(core)
    write = core.setConfig

    def fail_on_omits(configPath, data, updateNestedData):
        if configPath == core.getConfigPath("omit"):
            return  # Prism shows a popup and does not raise.
        write(configPath, data, updateNestedData)

    monkeypatch.setattr(core, "setConfig", fail_on_omits)
    with pytest.raises(project.AssetError, match="could not be written"):
        relocate(core, asset("Props/Car"), "New/Truck")
    assert snapshot(core) == before


@pytest.mark.parametrize("entity", [asset("Props/Car"), folder("Props")])
def test_restore_undoes_delete(core, entity):
    os.makedirs(core.getEntityPath(SHOT))
    before = snapshot(core)
    delete(core, entity)

    assert files(core) == [
        "Hero/Bob/Scenefiles/Rig/Bob_Rig_v0001.hip",
        "Hero/Bob/Scenefiles/Rig/Bob_Rig_v0001versioninfo.json",
    ]
    assert core.getConfig("assetinfo") == {"assets": {}}
    shot = core.getConfig("shotinfo")["shots"]["sq01"]["sh010"]
    assert shot["connectedEntities"] == [asset("Hero/Bob")]
    assert core.getConfig("omit") == {"asset": []}

    [(slot, record)] = trash.trashed(core)
    trash.restore(core, slot, record)
    assert trash.trashed(core) == []
    after = snapshot(core)
    # Prism's own setConnectedEntities writes the shot's side.
    assert core.connected == ([asset("Props/Car")], [SHOT])
    changed = {k for k in before | after if before.get(k) != after.get(k)}
    assert changed == {os.path.join("00_Pipeline", "shotinfo.json")}


def test_delete_two_assets_of_one_name(core):
    add_scene(core, asset("Old/Car"), "Rig")
    with project.Changes(core) as changes:
        for path in ("Props/Car", "Old/Car"):
            trash.delete(core, changes, asset(path))
    deleted = {record["asset_path"] for _, record in trash.trashed(core)}
    assert deleted == {"Props/Car", "Old/Car"}


def test_restore_refused_when_path_is_taken(core):
    delete(core, asset("Props/Car"))
    add_scene(core, asset("Props/Car"), "Rig")
    [(slot, record)] = trash.trashed(core)
    with pytest.raises(project.AssetError, match="already exists"):
        trash.restore(core, slot, record)
    assert len(trash.trashed(core)) == 1


@pytest.mark.parametrize("config", ["assetinfo", "omit"])
def test_unreadable_file_is_never_overwritten(core, config):
    delete(core, asset("Props/Car"))
    [(slot, record)] = trash.trashed(core)
    Path(core.getConfigPath(config)).write_text('{"Bob": {"descr')
    with pytest.raises(project.AssetError, match="could not be read"):
        trash.restore(core, slot, record)
    assert Path(core.getConfigPath(config)).read_text() == '{"Bob": {"descr'
    assert len(trash.trashed(core)) == 1


def test_dependents_newest_scene_per_task(core):
    product = os.path.join(core.assetPath, "Props/Car/Export/Car_geo.abc")
    old = add_scene(core, SHOT, "Light", [product])
    new = old.replace("v0001", "v0002")
    Path(new).write_text("scene")
    os.utime(old, (1, 1))
    used = add_scene(core, SHOT, "Anim", [product])
    assert project.dependents(core, [folder("Props")]) == [used]


def test_menu_skips_assets_in_a_selected_folder(core):
    core.registerCallback = lambda *args, **kwargs: None
    plugin = AssetOrganizer.Prism_AssetOrganizer(core)
    labels = []
    menu = SimpleNamespace(
        addSeparator=lambda: None, addAction=lambda label, run: labels.append(label)
    )
    page = SimpleNamespace(
        getCurrentData=lambda returnOne: [folder("Props"), asset("Props/Car")]
    )
    plugin.add_actions(page, menu, None)
    assert labels == ["Rename...", "Move...", "Delete...", "Restore Deleted..."]
