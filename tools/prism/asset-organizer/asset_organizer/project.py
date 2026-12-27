"""A Prism project: its assets, what may change, and undoable file changes."""

import os
import re


class AssetError(Exception):
    """A change that is refused. The message is shown to the user."""


# --- names and paths ------------------------------------------------------


def renamed(filename, old, new):
    """Replace the asset name in a file name, only where it is a whole word.

    Prism puts the asset name first, so a task or product that is named like
    the asset keeps its name.
    """
    word = rf"(?<![A-Za-z0-9]){re.escape(old)}(?![A-Za-z0-9])"
    return re.sub(word, lambda match: new, filename, count=1)


def below(path, folder):
    """Return the part of path below folder, "" for folder itself, else None."""
    path, folder = os.path.normpath(path), os.path.normpath(folder)
    if os.path.normcase(path) == os.path.normcase(folder):
        return ""
    if os.path.normcase(path).startswith(os.path.normcase(folder) + os.sep):
        return path[len(folder) + 1 :]
    return None


def moved(path, old, new):
    """Return path with the folder old replaced by new, if it lies in old."""
    rest = below(path, old)
    if rest is None:
        return path
    result = os.path.join(new, rest) if rest else os.path.normpath(new)
    # Prism stores some paths with forward slashes on Windows.
    if "/" in path and os.sep not in path:
        return result.replace(os.sep, "/")
    return result


def with_assets_moved(data, old, new):
    """Return Prism data with every asset_path in it moved from old to new."""
    if isinstance(data, dict):
        return {
            key: moved(value, old, new)
            if key == "asset_path" and isinstance(value, str)
            else with_assets_moved(value, old, new)
            for key, value in data.items()
        }
    if isinstance(data, list):
        return [with_assets_moved(value, old, new) for value in data]
    return data


def without_asset(data, path):
    """Return Prism data without the connections to the asset or folder path."""
    if isinstance(data, dict):
        return {key: without_asset(value, path) for key, value in data.items()}
    if isinstance(data, list):
        return [
            without_asset(value, path)
            for value in data
            if not isinstance(value, dict)
            or below(value.get("asset_path") or os.sep, path) is None
        ]
    return data


# --- file changes ---------------------------------------------------------


class Changes:
    """File changes that are all taken back when one of them fails."""

    def __init__(self, core):
        self.core = core
        self.undo = []

    def __enter__(self):
        return self

    def __exit__(self, kind, error, trace):
        if error is None:
            return
        stuck = []
        for step in reversed(self.undo):
            try:
                step()
            except OSError as problem:
                stuck.append(str(problem))
        if stuck:
            raise AssetError(
                "{}\n\nThese changes could not be taken back:\n{}".format(
                    error, "\n".join(stuck)
                )
            ) from error

    def make_folder(self, path):
        if not os.path.isdir(path):
            self.make_folder(os.path.dirname(path))
            os.mkdir(path)
            self.undo.append(lambda: os.rmdir(path))

    def move(self, source, target):
        # os.rename replaces an existing file on Linux. On Windows a change of
        # case only finds the source itself.
        if os.path.exists(target) and not os.path.samefile(source, target):
            raise AssetError(f"This already exists:\n{target}")
        self.make_folder(os.path.dirname(target))
        os.rename(source, target)
        self.undo.append(lambda: os.rename(target, source))

    def write(self, path, data):
        """Write a Prism config file."""
        before = None
        if os.path.exists(path):
            with open(path, "rb") as file:
                before = file.read()
        else:
            self.make_folder(os.path.dirname(path))

        def restore():
            if before is None:
                os.remove(path)
            else:
                with open(path, "wb") as file:
                    file.write(before)
            self.core.configs.clearCache(path)

        self.undo.append(restore)
        self.core.setConfig(configPath=path, data=data, updateNestedData=False)
        # Prism reports a failed write in a popup and carries on.
        if self.core.getConfig(configPath=path, allowCache=False) != data:
            raise AssetError(f"This file could not be written:\n{path}")


# --- the project ----------------------------------------------------------


def all_assets(core):
    """Return the asset_path of every asset, omitted ones included.

    entities.getAssets(includeOmitted=True) leaves out the omitted assets that
    are in a folder.
    """
    return _walk(core)[0]


def all_folders(core):
    """Return the asset_path of every folder that holds assets."""
    return _walk(core)[1]


def _walk(core):
    assets, folders = [], []
    for root, names, _ in os.walk(core.assetPath):
        for name in sorted(names):
            path = os.path.join(root, name)
            relative = os.path.relpath(path, core.assetPath)
            if core.entities.getTypeFromAssetPath(path) == "asset":
                names.remove(name)
                assets.append(relative)
            else:
                folders.append(relative)
    return assets, folders


def locations(core, entity):
    """Return the entity's folder in the project and in the local project."""
    folder = os.path.normpath(core.getEntityPath(entity=entity))
    if not core.useLocalFiles:
        return [folder]
    return [folder, os.path.normpath(core.convertPath(folder, target="local"))]


def at(entity, path):
    return {"type": entity["type"], "asset_path": path}


def name_of(entity):
    return os.path.basename(entity["asset_path"])


def assets_in(core, entity):
    return [p for p in all_assets(core) if below(p, entity["asset_path"]) is not None]


def read(core, config):
    return read_file(core, core.configs.getConfigPath(config))


def read_file(core, path):
    """Return the data in a Prism config file, {} when there is no such file."""
    data = core.getConfig(configPath=path, allowCache=False)
    # Prism returns None for a locked or broken file too. Taken for empty, it
    # would be overwritten.
    if data is None and os.path.exists(path):
        raise AssetError(f"This file could not be read:\n{path}")
    return data or {}


def dependents(core, entities):
    """Return the newest scene of each task that loads files from the entities.

    Prism records what a scene loads when the scene is saved, for files that
    were imported with Prism.
    """
    folders = [f for entity in entities for f in locations(core, entity)]
    owners = [{"type": "asset", "asset_path": path} for path in all_assets(core)]
    scenes = []
    for owner in owners + (core.entities.getShots(includeOmitted=True) or []):
        newest = {}
        for scene in core.entities.getScenefiles(entity=owner) or []:
            task = os.path.dirname(scene)
            if task not in newest or os.path.getmtime(scene) > os.path.getmtime(
                newest[task]
            ):
                newest[task] = scene
        for scene in newest.values():
            loaded = core.entities.getDependencies(scene) or []
            if any(below(f, folder) is not None for f in loaded for folder in folders):
                scenes.append(scene)
    return scenes


# --- checks ---------------------------------------------------------------


def check_target(core, entity, path):
    """Raise AssetError when nothing can be put at path."""
    parts = path.split(os.sep)
    for part in parts:
        # Windows drops a dot or space at the end of a folder name.
        if (
            not part
            or part != part.strip().rstrip(".")
            or core.validateStr(part) != part
        ):
            raise AssetError(f'"{part}" is not a valid name.')
        if part in core.entities.getAssetSubFolders():
            raise AssetError(f'Prism uses the name "{part}" inside assets.')
    source = locations(core, entity)
    for folder in locations(core, at(entity, path)):
        if os.path.exists(folder) and not any(
            os.path.exists(s) and os.path.samefile(s, folder) for s in source
        ):
            raise AssetError(f'"{path}" already exists.')
    for depth in range(1, len(parts)):
        parent = os.sep.join(parts[:depth])
        folder = os.path.join(core.assetPath, parent)
        if core.entities.getTypeFromAssetPath(folder) == "asset":
            raise AssetError(f'"{parent}" is an asset, so nothing can go into it.')


def check_name(core, entity, path):
    """Raise AssetError when the asset cannot take the name that path ends in."""
    name = os.path.basename(path)
    for other in all_assets(core):
        if (
            other != entity["asset_path"]
            and os.path.basename(other).casefold() == name.casefold()
        ):
            raise AssetError(
                "Prism keeps descriptions and connections by asset name, "
                f'and "{other}" already has this name.'
            )
    # shortcut: a project that names folders after the asset is refused,
    # revisit when a project does. Prism's own templates never do.
    for key, item in core.projects.getProjectStructure().items():
        if re.search(r"@asset@[^\n\"]*[/\\]", str(item.get("value", ""))):
            raise AssetError(
                f"This project names folders after the asset ({key}), "
                "which Asset Organizer cannot rename."
            )


def check_closed(core, entity):
    """Raise AssetError when the scene open in this app is in the entity."""
    scene = core.getCurrentFileName()
    if scene and any(below(scene, f) is not None for f in locations(core, entity)):
        raise AssetError('The open scene is in "{}".'.format(entity["asset_path"]))


def check_relocation(core, entity, path):
    if below(path, entity["asset_path"]):
        raise AssetError("A folder cannot be moved into itself.")
    check_closed(core, entity)
    check_target(core, entity, path)
    if entity["type"] == "asset" and os.path.basename(path) != name_of(entity):
        check_name(core, entity, path)
