"""Build a Candidate of this component, or install one.

A Candidate is a Build made for testing. "build" packages the source into
~/Builds/arbol-candidates/<component>/<build>/ and prints that folder. "install" makes a Candidate the
Installed Build: it moves the folder to ~/.arbol/installed/<component>/<build>/ and links the component's
commands in ~/.arbol/bin/ to it. The Build installed before stays beside it until the next install, so a
program that still runs from it can finish.

Every Sylvan Stack command-line component carries this file. The arbol-build.json beside the source names
the component, its build commands and its entry.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

NUMBER = re.compile(r"[1-9a-f][0-9a-f]*")
RECORD_KEYS = ("contract", "installationLayout", "schemaCompatibility", "dataFormat")


def candidates(component: str) -> Path:
    return Path.home() / "Builds/arbol-candidates" / component


def installed(component: str) -> Path:
    return Path.home() / ".arbol/installed" / component


def commands() -> Path:
    return Path.home() / ".arbol/bin"


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def read(path: Path) -> dict[str, Any]:
    value: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must hold a JSON object.")
    return value


def write(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def numbers(folder: Path) -> list[int]:
    if not folder.is_dir():
        return []
    return [int(item.name, 16) for item in folder.iterdir() if NUMBER.fullmatch(item.name)]


def git(source: Path, *arguments: str) -> str:
    result = subprocess.run(["git", *arguments], cwd=source, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def provenance(source: Path) -> dict[str, Any]:
    return {
        "repository": git(source, "rev-parse", "--show-toplevel"),
        "branch": git(source, "rev-parse", "--abbrev-ref", "HEAD"),
        "commit": git(source, "rev-parse", "HEAD"),
        "uncommittedChanges": bool(git(source, "status", "--porcelain")),
    }


def remove(folder: Path) -> None:
    """Remove a Build folder. A packaged payload can be read-only."""
    subprocess.run(["/bin/chmod", "-R", "u+w", str(folder)], check=True)
    shutil.rmtree(folder)


def build(source: Path) -> Path:
    recipe = read(source / "arbol-build.json")
    component = str(recipe["component"])
    entry = str(recipe["entry"])
    taken = [*numbers(installed(component)), *numbers(candidates(component))]
    number = format(max(taken, default=0) + 1, "x")
    folder = candidates(component) / number
    folder.mkdir(parents=True)
    record: dict[str, Any] = {
        "component": component,
        "build": number,
        "packageVersion": read(source / "package.json")["version"],
        "status": "building",
        "startedAt": now(),
        "source": provenance(source),
        "entry": entry,
        "checks": [],
        **{key: recipe[key] for key in RECORD_KEYS if key in recipe},
    }
    write(folder / "build.json", record)
    environment = {**os.environ, "ARBOL_BUILD_DIR": str(folder), "ARBOL_BUILD_NUMBER": number}
    try:
        for command in recipe["build"]:
            print(f"$ {command}", file=sys.stderr, flush=True)
            subprocess.run(["/bin/sh", "-c", command], cwd=source, env=environment, stdout=sys.stderr, check=True)
        if not os.access(folder / entry, os.X_OK):
            raise ValueError(f"The build left no executable {entry}.")
    except (subprocess.CalledProcessError, ValueError):
        remove(folder)
        raise
    record.update(status="working", finishedAt=now())
    write(folder / "build.json", record)
    return folder


def linked_build(place: Path, command: Path) -> Path | None:
    """The Build folder of this component that a command links to."""
    if not command.is_symlink():
        return None
    target = Path(os.readlink(command))
    return place / target.relative_to(place).parts[0] if target.is_relative_to(place) else None


def link(command: Path, target: Path) -> None:
    temporary = command.with_name(f".{command.name}.new")
    temporary.unlink(missing_ok=True)
    temporary.symlink_to(target)
    temporary.replace(command)


def install(source: Path, folder: Path) -> Path:
    recipe = read(source / "arbol-build.json")
    component = str(recipe["component"])
    record = read(folder / "build.json")
    number = record.get("build")
    if (record.get("component") != component or record.get("status") != "working"
            or not isinstance(number, str) or not NUMBER.fullmatch(number)):
        raise ValueError(f"{folder} is not a working Candidate of {component}.")
    names: dict[str, str] = recipe.get("commands", {component.replace("/", "-"): recipe["entry"]})
    for entry in names.values():
        if not os.access(folder / entry, os.X_OK):
            raise ValueError(f"The Candidate has no executable {entry}.")
    place = installed(component)
    destination = place / number
    if destination.exists():
        raise ValueError(f"Build {number} of {component} is already installed.")
    place.mkdir(parents=True, exist_ok=True)
    commands().mkdir(parents=True, exist_ok=True)
    previous = linked_build(place, commands() / next(iter(names)))
    shutil.move(folder, destination)
    record["installedAt"] = now()
    write(destination / "build.json", record)
    for name, entry in names.items():
        link(commands() / name, destination / entry)
    for other in place.iterdir():
        if other not in (destination, previous):
            remove(other)
    for older in candidates(component).iterdir():
        if NUMBER.fullmatch(older.name) and int(older.name, 16) < int(number, 16):
            remove(older)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("build", "install"))
    parser.add_argument("candidate", nargs="?", type=Path, help="The Candidate folder to install.")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1],
                        help="The component's source folder.")
    arguments = parser.parse_args()
    source = arguments.source.resolve()
    try:
        if arguments.action == "build":
            if arguments.candidate is not None:
                parser.error("build takes no Candidate folder.")
            result = build(source)
        else:
            if arguments.candidate is None:
                parser.error("install needs the Candidate folder that build printed.")
            result = install(source, arguments.candidate.resolve(strict=True))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(f"Cannot {arguments.action}: {error}", file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
