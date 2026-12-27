# Asset Organizer

Rename, move and delete assets from the right-click menu of Prism's Project
Browser.

## Install

1. Download the zip from
   [Releases](https://github.com/Die-Werkstatt/Bricolage/releases) and unpack it
   to a folder where it can stay.
2. In Prism, open User Settings > Plugins.
3. Drag `AssetOrganizer.py` into the plugin list.

## Use

Right-click an asset or folder in the Assets tab.

- **Rename...** renames the asset, its files, and Prism's records of it: shot
  connections, description, preview and omits.
- **Move...** puts the selected assets into another folder, or a new one if you
  type a name.
- **Delete...** moves the selected assets to `00_Pipeline/Trash` in the project.
- **Restore Deleted...** puts a deleted asset back.

If a step fails, for example because a file is open, everything done so far is
taken back.

## Before you rename or move

- Close the scenes that belong to the asset, on every computer.
- File paths inside Houdini, Maya and Blender scenes keep pointing to the old
  place. Asset Organizer lists the scenes that Prism knows to use the asset, and
  you relink them by hand. Prism only knows about files imported through Prism,
  as they were when the scene was last saved.
- Assets linked to Kitsu, Flow Production Tracking or Ftrack are not renamed
  there.

The trash is never emptied. Delete a folder in `00_Pipeline/Trash` yourself to
free the space.

## Tried in

Prism 2.1.5 on Linux, with a test project. Not yet tried on Windows or inside
Houdini, Maya or Blender.
