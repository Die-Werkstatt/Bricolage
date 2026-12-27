"""Prism plugin: rename, move and delete assets in the Project Browser."""
# aislop-ignore-file hallucinated-import: Prism provides qtpy.

import os

from asset_organizer import trash
from asset_organizer.project import (
    AssetError,
    Changes,
    all_folders,
    below,
    check_relocation,
    dependents,
    name_of,
)
from asset_organizer.relocate import relocate


class Prism_AssetOrganizer:
    def __init__(self, core):
        self.core = core
        core.registerCallback("openPBAssetContextMenu", self.add_actions, plugin=self)

    def add_actions(self, page, menu, index):
        entities = [
            {"type": item["type"], "asset_path": os.path.normpath(item["asset_path"])}
            for item in page.getCurrentData(returnOne=False)
            if item.get("asset_path")
        ]
        # An entity inside another selected one goes along with it.
        entities = [
            entity
            for entity in entities
            if not any(below(entity["asset_path"], e["asset_path"]) for e in entities)
        ]
        menu.addSeparator()
        if len(entities) == 1:
            menu.addAction(
                "Rename...", lambda: self.run(page, self.rename, entities[0])
            )
        if entities:
            menu.addAction("Move...", lambda: self.run(page, self.move, entities))
            menu.addAction("Delete...", lambda: self.run(page, self.delete, entities))
        menu.addAction("Restore Deleted...", lambda: self.run(page, self.restore))

    def run(self, page, action, *args):
        try:
            changed = action(page, *args)
        except (AssetError, OSError) as error:
            self.core.popup(str(error))
            return
        if changed:
            self.core.entities.refreshOmittedEntities()
            page.refreshEntities(restoreSelection=True)

    def rename(self, page, entity):
        from qtpy.QtWidgets import QInputDialog

        old = name_of(entity)
        new, accepted = QInputDialog.getText(page, "Rename", "New name", text=old)
        new = new.strip()
        if not accepted or new == old:
            return False
        if "/" in new or "\\" in new:
            raise AssetError("A name cannot contain a slash.")
        path = os.path.join(os.path.dirname(entity["asset_path"]), new)
        check_relocation(self.core, entity, path)
        if not self.confirm(f'Rename "{old}" to "{new}"?', "Rename", [entity]):
            return False
        with Changes(self.core) as changes:
            relocate(self.core, changes, entity, path)
        return True

    def move(self, page, entities):
        from qtpy.QtWidgets import QInputDialog

        folder, accepted = QInputDialog.getItem(
            page,
            "Move",
            "Folder (type a name to create one)",
            ["/", *sorted(all_folders(self.core))],
            0,
            True,
        )
        if not accepted:
            return False
        folder = folder.strip().replace("\\", "/").strip("/").replace("/", os.sep)
        targets = [(e, os.path.join(folder, name_of(e))) for e in entities]
        targets = [(e, path) for e, path in targets if path != e["asset_path"]]
        for entity, path in targets:
            check_relocation(self.core, entity, path)
        names = ", ".join(name_of(entity) for entity, _ in targets)
        question = 'Move {} to "{}"?'.format(names, folder or "/")
        if not targets or not self.confirm(
            question, "Move", [entity for entity, _ in targets]
        ):
            return False
        with Changes(self.core) as changes:
            for entity, path in targets:
                relocate(self.core, changes, entity, path)
        return True

    def delete(self, page, entities):
        names = ", ".join(entity["asset_path"] for entity in entities)
        question = f"Delete {names}?\n\nIt goes to the project's trash."
        if not self.confirm(question, "Delete", entities):
            return False
        with Changes(self.core) as changes:
            for entity in entities:
                trash.delete(self.core, changes, entity)
        return True

    def restore(self, page):
        from qtpy.QtWidgets import QInputDialog

        items = {
            "{} (deleted {})".format(record["asset_path"], record["deleted"]): (
                folder,
                record,
            )
            for folder, record in trash.trashed(self.core)
        }
        if not items:
            self.core.popup("The trash is empty.", severity="info")
            return False
        label, accepted = QInputDialog.getItem(
            page, "Restore Deleted", "Asset", list(items), 0, False
        )
        if not accepted:
            return False
        trash.restore(self.core, *items[label])
        return True

    def confirm(self, question, button, entities):
        with self.core.waitPopup(self.core, "Looking for scenes that use it..."):
            scenes = dependents(self.core, entities)
        if scenes:
            shown = [os.path.basename(scene) for scene in scenes[:10]]
            if len(scenes) > 10:
                shown.append(f"and {len(scenes) - 10} more")
            question += "\n\nRelink these scenes afterwards:\n" + "\n".join(shown)
        else:
            question += "\n\nPrism has no record of a scene that uses it."
        answer = self.core.popupQuestion(question, buttons=[button, "Cancel"])
        return answer == button
