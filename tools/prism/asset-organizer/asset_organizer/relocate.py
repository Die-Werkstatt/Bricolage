"""Rename and move assets.

Prism 2.1.5 has entities.renameAsset, but no menu for it. It is not used here:
it replaces the asset's name inside task and product names too (Car to Truck
turns a Carpet task into Truckpet), cannot move into a new folder, and leaves
shots connected to the old asset.
"""

import copy
import os

from .project import (
    AssetError,
    all_assets,
    at,
    below,
    check_relocation,
    locations,
    moved,
    name_of,
    read,
    renamed,
    with_assets_moved,
)


def relocate(core, changes, entity, path):
    """Give an asset or asset folder the new asset_path, with its files."""
    check_relocation(core, entity, path)
    old_name = name_of(entity)
    # The files in an asset folder are named after their asset, not the folder.
    new_name = os.path.basename(path) if entity["type"] == "asset" else old_name
    folders = []
    for source, target in zip(
        locations(core, entity), locations(core, at(entity, path))
    ):
        if os.path.isdir(source):
            changes.move(source, target)
            folders.append((source, target))
    if not folders:
        raise AssetError('"{}" no longer exists.'.format(entity["asset_path"]))
    if new_name != old_name:
        for _, target in folders:
            _rename_files(changes, target, old_name, new_name)
    paths = (entity["asset_path"], path)
    _update_sidecars(core, changes, folders, paths, (old_name, new_name))
    if new_name != old_name:
        _rename_info(core, changes, entity, path)
    _update_project(core, changes, *paths)


def _rename_files(changes, folder, old, new):
    for root, _, files in os.walk(folder):
        for filename in files:
            target = renamed(filename, old, new)
            if target != filename:
                changes.move(os.path.join(root, filename), os.path.join(root, target))


def _update_sidecars(core, changes, folders, paths, names):
    """Update the info files that Prism keeps beside scenes, products and media.

    folders holds (old, new) folders; paths and names are the (old, new)
    asset_path and asset name.
    """
    ending = "info" + core.configs.getProjectExtension()
    for _, target in folders:
        for root, _, files in os.walk(target):
            for filename in files:
                if filename.endswith(ending):
                    file = os.path.join(root, filename)
                    data = core.getConfig(configPath=file, allowCache=False)
                    result = with_assets_moved(repointed(data, folders, names), *paths)
                    if result != data:
                        changes.write(file, result)


def repointed(data, folders, names):
    """Return an info file's data with its own paths and asset name updated."""
    if isinstance(data, dict):
        result = {}
        for key, value in data.items():
            # These list what the scene loads, which stays the old paths until
            # someone relinks the scene.
            if key in ("dependencies", "externalFiles"):
                result[key] = value
            elif key == "asset" and value == names[0]:
                result[key] = names[1]
            else:
                result[key] = repointed(value, folders, names)
        return result
    if isinstance(data, list):
        return [repointed(value, folders, names) for value in data]
    if isinstance(data, str) and os.path.isabs(data):
        for old, new in folders:
            if below(data, old) is not None:
                path = moved(data, old, new)
                if os.path.isdir(path):
                    return path
                filename = os.path.basename(path)
                return path[: len(path) - len(filename)] + renamed(filename, *names)
    return data


def _rename_info(core, changes, entity, path):
    """Rename the description, metadata and preview that Prism keeps by name."""
    old, new = name_of(entity), os.path.basename(path)
    # The asset itself is already at its new path here.
    shared = old in map(os.path.basename, all_assets(core))
    info = copy.deepcopy(read(core, "assetinfo"))
    found = False
    for entries in (info, info.get("assets", {})):
        if old in entries:
            found = True
            entries[new] = copy.deepcopy(entries[old])
            if not shared:
                del entries[old]
    if found:
        changes.write(core.configs.getConfigPath("assetinfo"), info)
    preview = core.entities.getEntityPreviewPath(entity)
    if os.path.exists(preview) and not shared:
        changes.move(preview, core.entities.getEntityPreviewPath(at(entity, path)))


def _update_project(core, changes, old, new):
    """Point the connections and the omitted list at the new asset_path."""
    for config in ("assetinfo", "shotinfo"):
        data = read(core, config)
        result = with_assets_moved(data, old, new)
        if result != data:
            changes.write(core.configs.getConfigPath(config), result)
    omits = read(core, "omit")
    paths = [moved(path, old, new) for path in omits.get("asset") or []]
    if paths != (omits.get("asset") or []):
        changes.write(core.configs.getConfigPath("omit"), dict(omits, asset=paths))
