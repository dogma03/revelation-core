"""Publish a complete generation in one directory exchange, including rollback."""
import ctypes
import os
import re
import shutil
import uuid

from . import profile
from .common import PROFILE, VAULT, atomic, tr

POINTER = VAULT / "previous"


def previous():
    if VAULT.is_symlink() or POINTER.is_symlink():
        raise ValueError(f"Unexpected symlink in {VAULT}")
    if not POINTER.is_file():
        return None
    name = POINTER.read_text().strip()
    if not re.fullmatch("generation-[0-9a-f]{32}", name):
        raise ValueError("Invalid rollback reference")
    folder = VAULT / name
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError(f"Invalid rollback directory {folder}")
    return folder


def exchange(left, right):
    # Both directories live on the same filesystem. On an unsupported
    # filesystem leave the existing profile in place, even on an error.
    libc = ctypes.CDLL(None, use_errno=True)
    if not hasattr(libc, "renameat2"):
        raise ValueError("renameat2 is required for atomic profile updates")
    rename = libc.renameat2
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(left), -100, os.fsencode(right), 2):  # AT_FDCWD, RENAME_EXCHANGE
        errno = ctypes.get_errno()
        raise OSError(errno, os.strerror(errno))


def rollback(current):
    other = previous()
    if not other:
        raise ValueError(tr("Нет предыдущего профиля.", "No previous profile."))
    before = profile.inspect(other)
    profile.verify(PROFILE, current)
    profile.verify(other, before)
    exchange(PROFILE, other)
    return profile.inspect()


def publish(catalog, old, changes, source):
    VAULT.mkdir(mode=0o700, parents=True, exist_ok=True)
    prior = previous()
    candidate = VAULT / ("generation-" + uuid.uuid4().hex)
    candidate.mkdir(mode=0o700)
    try:
        profile.verify(PROFILE, old)
        new = profile.assemble(candidate, catalog, old, changes, source)
        profile.verify(candidate, new)
        if profile.inspect()["generation"] != old["generation"]:
            raise ValueError(tr("Профиль изменился. Обнови список.", "Profile changed. Refresh and retry."))
        profile.verify(PROFILE, old)
    except BaseException:
        shutil.rmtree(candidate)
        raise
    if (old.get("hashes") == new.get("hashes") and old["requested"] == new["requested"]
            and old["modules"] == new["modules"]):
        shutil.rmtree(candidate)
        return old
    empty = not PROFILE.exists()
    if empty:
        PROFILE.mkdir(mode=0o700)
    try:
        exchange(candidate, PROFILE)
    except (OSError, ValueError):
        if empty:
            PROFILE.rmdir()
        shutil.rmtree(candidate)
        raise
    try:
        atomic(POINTER, candidate.name + "\n")
    except OSError:
        exchange(candidate, PROFILE)
        if empty:
            PROFILE.rmdir()
        shutil.rmtree(candidate)
        raise
    # Never discard a pre-module profile or an edited generation.
    if prior and prior != candidate:
        try:
            previous_state = profile.inspect(prior)
            if previous_state["kind"] != "legacy":
                profile.verify(prior, previous_state)
                shutil.rmtree(prior)
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return profile.inspect()
