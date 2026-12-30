"""Validate the module contract and resolve explicit and automatic dependencies."""
from pathlib import PurePosixPath
import re

from .common import ROOT, read, tr

ID = re.compile(r"[a-z][a-z0-9-]{0,47}")
REVISION = re.compile(r"[0-9a-f]{40}")
FIELDS = {"id", "api", "requires", "title", "summary", "entry", "binaries", "shared", "copies", "packages"}


def safe_path(path):
    if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
        raise ValueError(f"Invalid file name {path!r}")
    for part in path.split("/"):
        if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9._+-]*", part):
            raise ValueError(f"Invalid file name {path!r}")
    return PurePosixPath(path)


def validate(key, item):
    if (not ID.fullmatch(key) or set(item) != FIELDS or item["id"] != key or item["api"] != 1
            or not re.fullmatch(r"[A-Z][a-zA-Z0-9]*", item["entry"])):
        raise ValueError(f"Invalid module {key}")
    for kind in ("title", "summary"):
        if not isinstance(item[kind], list) or len(item[kind]) != 2 or not all(
                isinstance(label, str) and 0 < len(label) < 300 for label in item[kind]):
            raise ValueError(f"{key} / {kind}")
    for kind in ("requires", "binaries", "shared", "packages"):
        values = item[kind]
        if not isinstance(values, list) or len(values) != len(set(values)):
            raise ValueError(f"{key} / {kind}")
        for name in values:
            if kind in ("requires", "binaries", "packages"):
                if not ID.fullmatch(name):
                    raise ValueError(f"{key} / {name}")
            elif len(safe_path(name).parts) != 1:
                raise ValueError(name)
    for dst, src in item["copies"].items():
        safe_path(dst)
        safe_path(src)


def resolve(requested, catalog):
    result, active = [], set()

    def visit(key):
        if key not in catalog:
            raise ValueError(tr("Неизвестный модуль", "Unknown module") + f" {key}")
        if key in result:
            return
        if key in active:
            raise ValueError(tr("Цикл зависимостей", "Dependency cycle") + f" {key}")
        active.add(key)
        for dep in catalog[key]["requires"]:
            visit(dep)
        active.remove(key)
        result.append(key)

    for key in requested:
        visit(key)
    return result


def load():
    return parse(read(ROOT / "catalog.json"))


def parse(raw):
    catalog = {}
    for row in raw["modules"]:
        key = row["id"]
        if key in catalog or not REVISION.fullmatch(row["revision"]):
            raise ValueError(f"Invalid catalog entry {key}")
        validate(key, {k: v for k, v in row.items() if k != "revision"})
        catalog[key] = row
    if raw["api"] != 1 or not catalog:
        raise ValueError("Unknown catalog version")
    for key in catalog:
        if "core" not in resolve([key], catalog):
            raise ValueError(f"{key} needs core")
    return catalog


def feature_ids(catalog):
    return [key for key in catalog if key not in ("core", "services")]
