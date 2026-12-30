#!/usr/bin/python3 -IB
"""Install selected local Revelation modules and the CLI, without any graphical settings app."""
import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from manager import catalog, profile, sources, store, settings
from manager.cli import BIN, CLI, LAUNCHER_LOCK, check_launcher, stage_cli
from manager.common import PARENT, ROOT, locked, read, tr


def collect(args, current, requested):
    primary = args.module_repo.resolve() if args.module_repo else ROOT
    base = primary.parent
    if not args.module_repo and os.getenv("REVELATION_SOURCE"):
        base = Path(sources.normalize(os.environ["REVELATION_SOURCE"]))
        if not base.is_dir():
            raise ValueError("The core installer expects local checkouts")
    rows, saved, build = {}, {}, {}
    # Remember previous repositories when modules were cloned in different
    # folders. Installed parts can be removed or rolled back even offline.
    previous = BIN.resolve().parent if BIN.is_symlink() else None
    if (previous is not None and previous.parent == CLI.resolve()
            and (previous / "standalone.json").is_file()):
        rows = catalog.parse(read(previous / "catalog.json"))
        saved = read(previous / "standalone.json")["repositories"]
        build = {k: (s if sources.REMOTE.fullmatch(s) else Path(s)) for k, s in saved.items()}

    for key, item in current["modules"].items():
        if "manifest" in item:
            row = item["manifest"]
            if row["id"] != key or row["revision"] != item["revision"]:
                raise ValueError(f"Invalid installed manifest for {key}")
            rows[key] = row

    locations = {}
    for path in sorted(base.glob("revelation-*")):
        name = path.name.removeprefix("revelation-")
        if (catalog.ID.fullmatch(name) and (path / ".git").exists()
                and (path / "module.json").is_file() and not path.is_symlink()):
            locations[name] = path
    if args.services_repo:
        locations["services"] = Path(args.services_repo).resolve()
    locations["core"] = ROOT
    if args.module_repo:
        locations[args.module_id] = primary
    required = {"core", *requested, *current["modules"]}
    if args.services_repo:
        required.add("services")
    for key, path in locations.items():
        try:
            rows[key] = sources.describe(path, key)
        except (KeyError, TypeError, ValueError, OSError):
            if key in required:
                raise
            continue
        build[key] = path
        if args.bootstrap_dir and path.parent == args.bootstrap_dir.resolve():
            owner = "https://github.com/" + args.github_owner
            if not sources.REMOTE.fullmatch(owner):
                raise ValueError("Invalid bootstrap source")
            saved[key] = owner
        else:
            saved[key] = str(path)
    if set(current["modules"]) - rows.keys():
        missing = ", ".join(sorted(set(current["modules"]) - rows.keys()))
        raise ValueError(tr("Нужны исходники прежних модулей", "Missing existing module sources") + f" {missing}")
    # An incomplete sibling checkout (e.g. a bar with no services) should
    # not block an unrelated core-only or wallpaper installation.
    for key in list(rows):
        try:
            catalog.resolve([key], rows)
        except ValueError:
            if key in required:
                raise
            del rows[key]
            saved.pop(key, None)
    data = dict(api=1, modules=list(rows.values()))
    return catalog.parse(data), build, dict(default=str(base), repositories=saved)


def install(args):
    if args.deps and args.offline:
        raise ValueError("--offline is incompatible with --deps (pacman)")
    requested = [args.module_id] if args.module_repo else args.modules or ["core"]
    if args.module_repo and args.modules:
        raise ValueError("Install more modules using revelation install MODULE...")
    with (nullcontext() if args.plan else locked(LAUNCHER_LOCK),
          nullcontext() if args.plan else locked(PARENT / ".kiroshi-install.lock")):
        current = profile.inspect()
        items, build, locations = collect(args, current, requested)
        action = "migrate" if args.migrate else "install"
        changes = profile.plan(items, current, action, requested)
        # Repeating ./install.sh also updates this part and its dependencies.
        refresh = set(changes["refresh"]) | set(catalog.resolve(requested, items))
        changes["refresh"] = sorted(refresh.intersection(current["modules"]))
        if args.plan:
            print(json.dumps(changes, ensure_ascii=False, indent=2))
            return
        check_launcher()
        if args.deps:
            packages = sorted({"git", "python", "rust", "quickshell", "qt6-svg", "qt6-wayland",
                               *changes["packages"]})
            subprocess.run(["sudo", "pacman", "-S", "--needed", *packages], check=True)
        if args.offline and any(isinstance(build.get(k), str) for k in changes["refresh"] + changes["add"]):
            raise ValueError("Offline installation needs local dependencies")
        launcher = stage_cli(items, locations)
        BIN.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=BIN.parent) as tmp:
            link = Path(tmp) / "revelation"
            link.symlink_to(launcher)
            state = store.publish(items, current, changes, build)
            os.replace(link, BIN)
        settings.prepare(state)
    print(tr("Установлено", "Installed"), " · ".join(state["modules"]))
    print(tr("Настройки", "Settings"), settings.DIRECTORY)
    print("~/.local/bin/revelation start")


def main():
    parser = argparse.ArgumentParser(prog="./install.sh", description=__doc__)
    parser.add_argument("modules", nargs="*")
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--migrate", action="store_true", help="Replace the legacy profile with the named modules")
    parser.add_argument("--deps", action="store_true", help="Install selected Arch packages with pacman")
    for option in ("module-id", "module-repo", "services-repo", "github-owner", "bootstrap-dir"):
        parser.add_argument("--" + option, type=Path if option in ("module-repo", "bootstrap-dir") else str,
                            help=argparse.SUPPRESS)
    install(parser.parse_args())


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, TypeError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
