"""Canonical JSON, atomic publication and read-only freezing of the packaged payload."""
from __future__ import annotations

import json
import os
import stat
import tempfile
from pathlib import Path
from typing import Any

Object = dict[str, Any]


def canonical(value: Object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False) + '\n').encode()


def publish(path: Path, raw: bytes) -> None:
    descriptor, temporary = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        folder = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(folder)
        finally:
            os.close(folder)
    finally:
        Path(temporary).unlink(missing_ok=True)


def freeze(root: Path) -> None:
    for folder, directories, files in os.walk(root, topdown=False, followlinks=False):
        for name in (*files, *directories):
            path = Path(folder) / name
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                continue
            if stat.S_ISDIR(info.st_mode):
                path.chmod(0o555)
            elif stat.S_ISREG(info.st_mode):
                path.chmod(0o555 if info.st_mode & 0o111 else 0o444)
            else:
                raise ValueError('A packaged payload cannot contain special files.')
    root.chmod(0o700)
