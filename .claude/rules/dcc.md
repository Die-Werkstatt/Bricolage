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
- Houdini: the package `.json` goes in `$HOUDINI_USER_PREF_DIR/packages` and
  puts the tool folder on `HOUDINI_PATH`, which holds `toolbar/` (shelf tools)
  and `scripts/python/` (modules; `pythonX.Ylibs/` would need one folder per
  Python version). Solaris and USD tools are Python plus `.usda` files. Tools
  run in Houdini 22 and 21: Python 3.11 syntax, NumPy 1.26 and 2.3
  ([packages](https://www.sidefx.com/docs/houdini/ref/plugins.html),
  [H22](https://www.sidefx.com/docs/houdini/news/22/platforms.html),
  [H21](https://www.sidefx.com/docs/houdini/news/21/platforms.html)).
- A tool installs the app's own way: Houdini by a package `.json`, Maya by a
  module `.mod`, Blender as an extension with a `blender_manifest.toml`. Never
  tell anyone to copy files into an app's folders.
- A tool's changes are one undo step: `hou.undos.group`, Maya
  `undoInfo(openChunk=True)` closed in a `finally`, a Blender operator with
  `'UNDO'` in `bl_options`.
- A node network (an HDA, a node group) uses as few nodes as do it clearly.
  Code goes in a node only where it is clearer than built-in nodes, and stays
  in one place. Name each node for what it does (`scatter_rocks`, not
  `scatter1`). Nodes that do one job together sit in one box labelled with
  that job: a Houdini network box, a Blender frame.
- A value someone would tune (an angle, a count, a strength) is set in one
  visible place, never typed into code or repeated on several nodes. Houdini:
  a parameter on the node, read with `chf("angle")`. Blender: a Group Input
  socket.
- Importing a module changes nothing. Work starts in a function that a shelf
  button, menu entry or operator calls.
- Standard library and the app's own modules only. Never `pip install` into an
  app's Python; a third-party module is a question.
- Logic that does not need the app sits in a module that imports no app module,
  with a pytest test. Code that needs the app is tried in the open session, and
  the pull request says what was tried and in which version.
- Headless Houdini and Maya runs (`hython`, `mayapy`) may take a licence: ask
  first. `blender -b` needs no yes.
- A Houdini tool ships no HDA or `.hip`: Houdini saves the licence tier
  (Indie, Education) into the file and downgrades the session of whoever loads
  it ([SideFX FAQ](https://www.sidefx.com/faq/question/indie-or-commercial-session-downgrades-to-non-commercial/)). A tool that needs nodes builds them with Python when it runs, in the
  user's own licence.
