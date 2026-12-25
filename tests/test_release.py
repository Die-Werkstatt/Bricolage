import importlib.util
import zipfile
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "release", Path(__file__).resolve().parent.parent / "scripts" / "release.py"
)
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)


def make_tool(
    tools,
    where="houdini/scatter-tools",
    toml='version = "1.2.0"\nsummary = "Scatter"\n',
):
    folder = tools / where
    folder.mkdir(parents=True)
    (folder / "tool.toml").write_text(toml)
    (folder / "README.md").write_text("# Scatter\n")
    return folder


def test_read_tool_builds_tag(tmp_path):
    tool = release.read_tool(make_tool(tmp_path))
    assert tool["tag"] == "houdini/scatter-tools-v1.2.0"


@pytest.mark.parametrize(
    "where, toml",
    [
        ("nuke/scatter", 'version = "1.0.0"\nsummary = "x"\n'),
        ("houdini/Scatter", 'version = "1.0.0"\nsummary = "x"\n'),
        ("houdini/scatter", 'version = "1.0"\nsummary = "x"\n'),
        ("houdini/scatter", 'version = "1.0.0"\nsummary = ""\n'),
        ("houdini/scatter", 'version = "1.0.0"\nsummary = "x"\nauthor = "me"\n'),
    ],
)
def test_read_tool_refuses_bad_tool(tmp_path, where, toml):
    with pytest.raises(ValueError):
        release.read_tool(make_tool(tmp_path, where, toml))


def test_check_wants_readme_link(tmp_path):
    make_tool(tmp_path / "tools")
    readme = tmp_path / "README.md"
    readme.write_text("no tools yet\n")
    assert len(release.check(tmp_path / "tools", readme)) == 1
    readme.write_text("- [scatter-tools](tools/houdini/scatter-tools/)\n")
    assert release.check(tmp_path / "tools", readme) == []


def test_check_finds_folder_without_tool_toml(tmp_path):
    (tmp_path / "tools" / "houdini" / "loose").mkdir(parents=True)
    readme = tmp_path / "README.md"
    readme.write_text("")
    assert release.check(tmp_path / "tools", readme) == [
        "houdini/loose: tool.toml is missing"
    ]


def test_zip_holds_tool_folder_without_tests(tmp_path):
    folder = make_tool(tmp_path / "tools")
    (folder / "otls").mkdir()
    (folder / "otls" / "scatter.hda").write_text("asset")
    (folder / "test_scatter_tools.py").write_text("")
    licences = (tmp_path / "LICENSE", tmp_path / "LICENSE-EXCEPTION")
    for licence in licences:
        licence.write_text("GPL")
    path = release.make_zip(release.read_tool(folder), tmp_path / "dist", licences)
    assert path.name == "scatter-tools-1.2.0.zip"
    assert sorted(zipfile.ZipFile(path).namelist()) == [
        "scatter-tools/LICENSE",
        "scatter-tools/LICENSE-EXCEPTION",
        "scatter-tools/README.md",
        "scatter-tools/otls/scatter.hda",
        "scatter-tools/tool.toml",
    ]


def test_read_tool_refuses_own_licence(tmp_path):
    folder = make_tool(tmp_path)
    (folder / "LICENSE").write_text("MIT")
    with pytest.raises(ValueError):
        release.read_tool(folder)


def test_untagged_skips_released_version(tmp_path):
    make_tool(tmp_path)
    make_tool(tmp_path, "comfyui/upscale", 'version = "0.1.0"\nsummary = "Upscale"\n')
    tags = {"houdini/scatter-tools-v1.2.0"}
    assert [t["tag"] for t in release.untagged(tmp_path, tags)] == [
        "comfyui/upscale-v0.1.0"
    ]
