"""Move assets to the project's trash and back."""

import copy
import os
import time

from .project import (
    AssetError,
    Changes,
    all_assets,
    assets_in,
    below,
    check_closed,
    check_target,
    locations,
    name_of,
    read,
    without_asset,
)


def trash_folder(core):
    return os.path.join(core.projects.getPipelineFolder(), "Trash")


def record_path(core, trash):
    return os.path.join(trash, "deleted" + core.configs.getProjectExtension())


def trashed(core):
    """Return (trash folder, record) of every deleted asset, newest first."""
    folder = trash_folder(core)
    names = os.listdir(folder) if os.path.isdir(folder) else []
    found = []
    for name in sorted(names, reverse=True):
        trash = os.path.join(folder, name)
        if os.path.isfile(record_path(core, trash)):
            record = core.getConfig(configPath=record_path(core, trash))
            if record:
                found.append((trash, record))
    return found


def delete(core, changes, entity):
    """Move an asset or asset folder to the project's trash."""
    check_closed(core, entity)
    path = entity["asset_path"]
    now = time.localtime()
    trash = os.path.join(
        trash_folder(core), time.strftime("%Y%m%d-%H%M%S_", now) + name_of(entity)
    )
    # Two assets of one name can be deleted together from different folders.
    while os.path.exists(trash):
        trash += "_"
    inside = assets_in(core, entity)
    info = copy.deepcopy(read(core, "assetinfo"))
    details = info.get("assets", {})
    omits = read(core, "omit")
    omitted = [p for p in omits.get("asset") or [] if below(p, path) is not None]
    names = {os.path.basename(p) for p in inside}
    record = {
        "type": entity["type"],
        "asset_path": path,
        "deleted": time.strftime("%Y-%m-%d %H:%M:%S", now),
        "assets": inside,
        "info": {name: info[name] for name in names if name in info},
        "details": {name: details[name] for name in names if name in details},
        "omitted": omitted,
    }
    kept = {os.path.basename(p) for p in all_assets(core) if p not in inside}
    sources = [f for f in locations(core, entity) if os.path.isdir(f)]
    if not sources:
        raise AssetError(f'"{path}" no longer exists.')
    for source in sources:
        changes.move(source, _trash_slot(core, entity, source, trash))
    changes.write(record_path(core, trash), record)
    for name in names - kept:
        info.pop(name, None)
        details.pop(name, None)
        preview = _preview(core, name)
        if os.path.exists(preview):
            changes.move(
                preview, os.path.join(trash, "previews", os.path.basename(preview))
            )
    cleaned = without_asset(info, path)
    if cleaned != read(core, "assetinfo"):
        changes.write(core.configs.getConfigPath("assetinfo"), cleaned)
    shots = read(core, "shotinfo")
    cleaned = without_asset(shots, path)
    if cleaned != shots:
        changes.write(core.configs.getConfigPath("shotinfo"), cleaned)
    if omitted:
        left = [p for p in omits["asset"] if p not in omitted]
        changes.write(core.configs.getConfigPath("omit"), dict(omits, asset=left))


def _preview(core, name):
    return core.entities.getEntityPreviewPath({"type": "asset", "asset_path": name})


def _trash_slot(core, entity, folder, trash):
    """Return where folder goes: each location has the trash on its own drive."""
    if folder == locations(core, entity)[0]:
        return os.path.join(trash, "asset")
    return os.path.join(core.convertPath(trash, target="local"), "asset")


def restore(core, trash, record):
    """Put a deleted asset or asset folder back where it was."""
    path = record["asset_path"]
    entity = {"type": record["type"], "asset_path": path}
    check_target(core, entity, path)
    previews = os.path.join(trash, "previews")
    with Changes(core) as changes:
        slots = []
        for target in locations(core, entity):
            slot = _trash_slot(core, entity, target, trash)
            if os.path.isdir(slot):
                changes.move(slot, target)
                slots.append(slot)
        if not slots:
            raise AssetError("The deleted files are no longer in the trash.")
        if os.path.isdir(previews):
            for filename in os.listdir(previews):
                target = os.path.join(os.path.dirname(_preview(core, "")), filename)
                # An asset made since may have the name, and keeps its preview.
                if not os.path.exists(target):
                    changes.move(os.path.join(previews, filename), target)
        info = copy.deepcopy(read(core, "assetinfo"))
        info.update({k: v for k, v in record["info"].items() if k not in info})
        details = info.setdefault("assets", {})
        details.update({k: v for k, v in record["details"].items() if k not in details})
        changes.write(core.configs.getConfigPath("assetinfo"), info)
        if record["omitted"]:
            omits = read(core, "omit")
            paths = (omits.get("asset") or []) + record["omitted"]
            changes.write(core.configs.getConfigPath("omit"), dict(omits, asset=paths))
        os.remove(record_path(core, trash))
    for asset in record["assets"]:
        entry = record["details"].get(os.path.basename(asset), {})
        connected = [
            other
            for other in entry.get("connectedEntities") or []
            if os.path.isdir(core.getEntityPath(entity=other))
        ]
        if connected:
            core.entities.setConnectedEntities(
                [{"type": "asset", "asset_path": asset}], connected
            )
    for folder in [previews, *map(os.path.dirname, slots)]:
        if os.path.isdir(folder) and not os.listdir(folder):
            os.rmdir(folder)
