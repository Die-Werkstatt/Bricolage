---
paths:
  - "tools/houdini/**"
  - "tools/maya/**"
  - "tools/blender/**"
  - "**/*.vfl"
  - "**/*.mel"
---

# Tools for Houdini, Maya and Blender

- One tool, one folder: `tools/<app>/<tool>/` holds its code, its install file
  and its test, named `test_<tool>.py`.
- Write for the app version `AGENTS.md` names, in that app's own Python. Check
  each call in that version's API docs (hou, maya.cmds, bpy).
- A tool installs the app's own way: Houdini by a package `.json`, Maya by a
  module `.mod`, Blender as an extension with a `blender_manifest.toml`. Never
  tell anyone to copy files into an app's folders.
- A tool's changes are one undo step: `hou.undos.group`, Maya
  `undoInfo(openChunk=True)` closed in a `finally`, a Blender operator with
  `'UNDO'` in `bl_options`.
- Importing a module changes nothing. Work starts in a function that a shelf
  button, menu entry or operator calls.
- Standard library and the app's own modules only. Never `pip install` into an
  app's Python; a third-party module is a question.
- Logic that does not need the app sits in a module that imports no app module,
  with a pytest test. Code that needs the app is tried in the open session, and
  the pull request says what was tried and in which version.
- Headless Houdini and Maya runs (`hython`, `mayapy`) may take a licence: ask
  first. `blender -b` needs no yes.
- An HDA is committed expanded, never as the binary file:
  `hotl -t tools/houdini/<tool>/otls/<name>.hda <file>.hda` writes a directory
  that Houdini loads directly from an `otls` folder on `HOUDINI_PATH`.
  `hotl -l <directory> <file>.hda` collapses it again.
