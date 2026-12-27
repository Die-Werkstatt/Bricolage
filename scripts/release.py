"""Check, zip and release the tools under tools/<host>/<tool>/.

Each tool folder holds a tool.toml with its version and a one-line summary.
A tool is released as its own GitHub release, tagged <host>/<tool>-v<version>,
when main has a version that has no tag yet.

    python3 scripts/release.py check              # every tool.toml and README entry
    python3 scripts/release.py zip <host>/<tool>  # dist/<tool>-<version>.zip
    python3 scripts/release.py tag <host>/<tool>  # the tag of its current version
    python3 scripts/release.py publish            # CI: release every untagged version
"""

import re
import subprocess
import sys
import zipfile
from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
DIST = ROOT / "dist"
HOSTS = {"blender", "comfyui", "houdini", "maya", "prism", "standalone"}
NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
VERSION = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
KEYS = {"version", "summary"}
# Kept out of the zip: development files that never reach a user.
SKIPPED = {"__pycache__", ".pytest_cache"}


def tool_dirs(tools=TOOLS):
    return sorted(p.parent for p in tools.glob("*/*/tool.toml"))


def read_tool(folder):
    """Return the tool's metadata, or raise ValueError naming what is wrong."""
    host, name = folder.parent.name, folder.name
    where = f"{host}/{name}"
    if host not in HOSTS:
        raise ValueError(f"{where}: host must be one of {', '.join(sorted(HOSTS))}")
    if not NAME.match(name):
        raise ValueError(
            f"{where}: folder name must be lowercase words joined by hyphens"
        )
    data = tomllib.loads((folder / "tool.toml").read_text(encoding="utf-8"))
    unknown = set(data) - KEYS
    if unknown:
        raise ValueError(
            f"{where}: unknown keys in tool.toml: {', '.join(sorted(unknown))}"
        )
    version, summary = data.get("version"), data.get("summary")
    if not isinstance(version, str) or not VERSION.match(version):
        raise ValueError(f"{where}: version must be MAJOR.MINOR.PATCH, got {version!r}")
    if not isinstance(summary, str) or not summary.strip() or "\n" in summary:
        raise ValueError(f"{where}: summary must be one non-empty line")
    if any(folder.glob("LICENSE*")):
        raise ValueError(
            f"{where}: LICENSE belongs at the repo root, the zip copies it in"
        )
    if not (folder / "README.md").is_file():
        raise ValueError(f"{where}: README.md is missing")
    return {
        "host": host,
        "name": name,
        "version": version,
        "summary": summary.strip(),
        "tag": f"{host}/{name}-v{version}",
        "folder": folder,
    }


def check(tools=TOOLS, readme=ROOT / "README.md"):
    """Return one message per problem; an empty list means every tool is valid."""
    problems = []
    index = readme.read_text(encoding="utf-8")
    for folder in tool_dirs(tools):
        try:
            tool = read_tool(folder)
        except (ValueError, tomllib.TOMLDecodeError) as error:
            problems.append(str(error))
            continue
        link = f"(tools/{tool['host']}/{tool['name']}/)"
        if link not in index:
            problems.append(
                f"{tool['host']}/{tool['name']}: README.md does not link {link[1:-1]}"
            )
    for folder in sorted(p for p in tools.glob("*/*") if p.is_dir()):
        if not (folder / "tool.toml").is_file():
            problems.append(f"{folder.parent.name}/{folder.name}: tool.toml is missing")
    return problems


LICENCES = (ROOT / "LICENSE", ROOT / "LICENSE-EXCEPTION")


def make_zip(tool, out=DIST, licences=LICENCES):
    """Zip the tool folder as <tool>/..., with the repo's licence files, and return the zip's path."""
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{tool['name']}-{tool['version']}.zip"
    folder = tool["folder"]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(folder.rglob("*")):
            relative = file.relative_to(folder)
            if (
                file.is_file()
                and not SKIPPED.intersection(relative.parts)
                and not file.name.startswith("test_")
            ):
                archive.write(file, Path(tool["name"]) / relative)
        for licence in licences:
            archive.write(licence, Path(tool["name"]) / licence.name)
    return path


def untagged(tools, tags):
    """Return the tools whose current version has no tag yet."""
    return [
        tool for tool in map(read_tool, tool_dirs(tools)) if tool["tag"] not in tags
    ]


def git(*args):
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True, cwd=ROOT
    ).stdout


def publish():
    head = git("rev-parse", "HEAD").strip()
    for tool in untagged(TOOLS, set(git("tag", "--list").split())):
        title = f"{tool['name']} {tool['version']} ({tool['host']})"
        # --latest=false: one tool's release must not become the whole repo's "latest".
        subprocess.run(
            [
                "gh",
                "release",
                "create",
                tool["tag"],
                str(make_zip(tool)),
                "--title",
                title,
                "--notes",
                tool["summary"],
                "--latest=false",
                "--target",
                head,
            ],
            check=True,
            cwd=ROOT,
        )
        print(f"released {tool['tag']}")


def main(args):
    if args == ["check"]:
        problems = check()
        print("\n".join(problems) or f"{len(tool_dirs())} tools checked, no problems")
        return 1 if problems else 0
    if len(args) == 2 and args[0] == "zip":
        print(make_zip(read_tool(TOOLS / args[1])))
        return 0
    if len(args) == 2 and args[0] == "tag":
        print(read_tool(TOOLS / args[1])["tag"])
        return 0
    if args == ["publish"]:
        publish()
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
