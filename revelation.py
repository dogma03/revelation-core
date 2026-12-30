#!/usr/bin/python3 -IB
"""The same user-local CLI is used from a terminal and Control."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from manager import catalog, profile, settings, sources, store
from manager.common import PARENT, PROFILE, ROOT, SOURCE, STANDALONE, atomic, locked, run, tr


def status(items, current):
    return dict(kind=current["kind"], generation=current["generation"], source=sources.selected(),
                rollback=store.previous() is not None, requested=current["requested"],
                modules=[dict(row, installed=key in current["modules"],
                              current=current["modules"].get(key, {}).get("revision", ""))
                         for key, row in items.items()])


def stop(current):
    if current["kind"] != "empty":
        run("qs", "-p", PROFILE / "shell.qml", "kill", timeout=10)
        return
    # Once the last module has gone, Quickshell cannot resolve "-c kiroshi".
    # Select only instances launched from this profile on the same display.
    path = (PROFILE / "shell.qml").resolve()
    for item in json.loads(run("qs", "list", "--all", "--json", timeout=10)):
        if Path(item["config_path"]).resolve() == path:
            run("qs", "kill", "--pid", str(int(item["pid"])), timeout=10)


def start(current):
    if current["kind"] == "empty":
        raise ValueError(tr("Сначала выбери модули.", "Choose some modules first."))
    profile.verify(PROFILE, current)
    if current.get("layout", 1) >= 2:
        try:
            settings.command("sync", [], current)
        except (ValueError, OSError) as error:
            print(tr("Оставляю предыдущие настройки.", "Keeping the last working settings."),
                  error, file=sys.stderr)
    entry = PROFILE / "shell.qml"
    subprocess.run(["qs", "-p", entry, "kill"], timeout=10, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    run("qs", "-n", "-d", "-p", entry, timeout=20)


def execute(args):
    action = args.action
    if action == "setup":
        from manager.setup import install
        install(args.source)
        return None
    if action == "config":
        result = settings.command(args.operation, args.names, profile.inspect())
        if args.json:
            return result
        settings.display(result)
        return None
    items = catalog.load()
    if action == "source":
        value = sources.normalize(args.path)
        atomic(SOURCE, json.dumps(dict(source=value)) + "\n")
        return dict(source=value)
    if action in ("list", "status"):
        return status(items, profile.inspect())
    if action == "check":
        current = profile.inspect()
        profile.verify(PROFILE, current)
        return status(items, current)
    if action == "migrate" and STANDALONE.is_file() and not args.names:
        raise ValueError(tr("Укажи модули для переноса.", "Name the modules to migrate."))
    if getattr(args, "plan", False):
        return profile.plan(items, profile.inspect(), action, args.names, empty=args.empty)
    with locked(PARENT / ".kiroshi-install.lock"):
        current = profile.inspect()
        if args.expect and args.expect != current["generation"]:
            raise ValueError(tr("Профиль изменился. Обнови список.", "Profile changed. Refresh and retry."))
        if action == "stop":
            stop(current)
            return dict(stopped=True)
        if action == "start":
            start(current)
            return dict(started=True)
        if action == "rollback":
            result = store.rollback(current)
            settings.prepare(result)
            return status(items, result)
        changes = profile.plan(items, current, action, args.names, empty=args.empty)
        if current["kind"] == "empty" and not changes["resolved"]:
            return status(items, current)
        result = store.publish(items, current, changes, sources.locations(args.source))
        settings.prepare(result)
        return status(items, result)


def main():
    parser = argparse.ArgumentParser(prog="revelation", description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    config = actions.add_parser("config", help="Manage the per-module TOML files")
    config.add_argument("--json", action="store_true")
    config.add_argument("operation", choices=("path", "init", "edit", "check", "sync", "apply", "show"))
    config.add_argument("names", nargs="*", metavar="MODULE")
    commands = ["list", "status", "check", "install", "remove", "update", "set", "migrate",
                "rollback", "start", "stop", "source"]
    if (ROOT / "manager/setup.py").is_file():
        commands.append("setup")
    for action in commands:
        sub = actions.add_parser(action)
        sub.add_argument("--json", action="store_true")
        if action == "source":
            sub.add_argument("path")
        if action in ("list", "status", "check", "source"):
            continue
        if action != "setup":
            sub.add_argument("--expect", metavar="GENERATION")
        if action in ("rollback", "start", "stop"):
            continue
        sub.add_argument("--source", metavar="DIRECTORY_OR_GITHUB_OWNER")
        if action != "setup":
            sub.add_argument("--plan", action="store_true")
            sub.add_argument("--empty", action="store_true", help="Explicitly choose no modules with set")
            sub.add_argument("names", nargs="*", metavar="MODULE")
    args = parser.parse_args()
    try:
        reply = execute(args)
        if reply is None:
            return
        if args.json or "modules" not in reply:
            print(json.dumps(reply, ensure_ascii=False, indent=None if args.json else 2))
            return
        print(tr("Профиль", "Profile"), reply["kind"], "·", reply["source"] or "—")
        for row in reply["modules"]:
            tag = "+" if row["id"] in reply["requested"] else "*" if row["installed"] else "-"
            print(f"{tag} {row['id']:<15}", tr(*row["title"]), row["current"][:9])
        print(tr("+ выбран   * зависимость   - не установлен", "+ requested   * dependency   - not installed"))
        if args.action not in ("status", "list", "check"):
            if reply["kind"] == "empty":
                print(tr("Если оболочка ещё работает, используй revelation stop.",
                         "If the shell is still running, use revelation stop."))
            else:
                print(tr("Для запуска или перезапуска используй revelation start.",
                         "Use revelation start to launch or restart the shell."))
    except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
