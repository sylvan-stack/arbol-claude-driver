"""Strict local state documents: canonical JSON, private directories and atomic files.

This module imports only the standard library and performs no state access on import.
"""

from __future__ import annotations

import base64
import json
import os
import re
import stat
from pathlib import Path
from typing import Any, NoReturn

Object = dict[str, Any]
LIMIT = 4096
MANIFEST_LIMIT = 32 * 1024 * 1024
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}\Z", re.ASCII)


class Refusal(ValueError):
    """A bounded nonsecret refusal; exception text never includes document values."""


def refuse() -> NoReturn:
    raise Refusal("A Driver state document is missing, changed or unsafe.")


def token() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).decode("ascii").rstrip("=")


def valid_token(value: object) -> bool:
    if not isinstance(value, str) or TOKEN.fullmatch(value) is None:
        return False
    try:
        raw = base64.urlsafe_b64decode(value + "=")
        return len(raw) == 32 and base64.urlsafe_b64encode(raw).decode().rstrip("=") == value
    except ValueError:
        return False


def canonical(value: Object) -> bytes:
    try:
        return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                           allow_nan=False) + "\n").encode("utf-8")
    except (ValueError, UnicodeError, TypeError):
        refuse()
    raise AssertionError


def _pairs(items: list[tuple[str, Any]]) -> Object:
    result: Object = {}
    for name, value in items:
        if name in result:
            refuse()
        result[name] = value
    return result


def _constant(value: str) -> Any:
    refuse()


def decode(raw: bytes, *, limit: int = LIMIT, exact: bool = True) -> Object:
    if not raw or len(raw) > limit:
        refuse()
    try:
        value = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_pairs,
                           parse_constant=_constant, parse_float=_constant)
    except (ValueError, UnicodeError):
        refuse()
    if not isinstance(value, dict) or (exact and canonical(value) != raw):
        refuse()
    return value


def fields(value: Object, names: str) -> None:
    if set(value) != set(names.split()) or type(value.get("version")) is not int or value.get("version") != 1:
        refuse()


def physical(path: str | Path, *, directory: bool = True) -> Path:
    """A preexisting absolute physical path, with no symlink component."""
    candidate = Path(path)
    if not candidate.is_absolute() or str(candidate) != os.path.abspath(candidate):
        refuse()
    try:
        if candidate.resolve(strict=True) != candidate:
            refuse()
        info = candidate.lstat()
        if directory and not stat.S_ISDIR(info.st_mode):
            refuse()
    except OSError:
        refuse()
    return candidate


def private_directory(path: Path, *, create: bool = False) -> Path:
    if create:
        # The parent is already verified. Never follow an existing symlink to create children.
        physical(path.parent)
        try:
            path.mkdir(mode=0o700)
            sync_directory(path.parent)
        except FileExistsError:
            pass
    physical(path)
    info = path.lstat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        refuse()
    return path


def sync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _regular(descriptor: int, *, mode: int = 0o600) -> os.stat_result:
    info = os.fstat(descriptor)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != mode:
        refuse()
    return info


def read_bytes(path: Path, *, limit: int = LIMIT) -> bytes:
    private_directory(path.parent)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = _regular(descriptor)
        if info.st_size > limit:
            refuse()
        raw = bytearray()
        while len(raw) <= limit:
            block = os.read(descriptor, min(65536, limit + 1 - len(raw)))
            if not block:
                break
            raw.extend(block)
        current = _regular(descriptor)
        named = path.lstat()
        if ((info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns) !=
                (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns)
                or (named.st_dev, named.st_ino) != (info.st_dev, info.st_ino) or len(raw) > limit):
            refuse()
        return bytes(raw)
    finally:
        os.close(descriptor)


def read(path: Path, *, limit: int = LIMIT) -> Object:
    return decode(read_bytes(path, limit=limit), limit=limit)


def publish_bytes(path: Path, raw: bytes, *, limit: int = LIMIT) -> None:
    private_directory(path.parent)
    if len(raw) > limit:
        refuse()
    try:
        prior = path.lstat()
        if not stat.S_ISREG(prior.st_mode) or prior.st_uid != os.getuid() or stat.S_IMODE(prior.st_mode) != 0o600:
            refuse()
    except FileNotFoundError:
        pass
    temporary = path.parent / ("." + path.name + "." + token())
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        sync_directory(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


def publish(path: Path, value: Object, *, limit: int = LIMIT) -> None:
    publish_bytes(path, canonical(value), limit=limit)


def remove(path: Path) -> None:
    private_directory(path.parent)
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
            refuse()
        path.unlink()
        sync_directory(path.parent)
    except FileNotFoundError:
        pass
