"""Compose only the requested Quickshell components in a fresh directory."""
from hashlib import sha256
import json
import re
import shutil
import uuid

from . import sources
from .catalog import ID, REVISION, feature_ids, resolve, safe_path
from .common import PROFILE, read, tr

MARKER = ".revelation.json"


def validate_state(data):
    """Only a complete inventory can authorize reuse or pruning of a generation."""
    invalid = tr("Повреждён список файлов профиля.", "Invalid profile inventory.")
    if (not isinstance(data, dict) or data.get("api") != 1
            or not re.fullmatch("[0-9a-f]{32}", data.get("generation", ""))
            or not isinstance(data.get("modules"), dict)
            or not isinstance(data.get("requested"), list)
            or not isinstance(data.get("hashes"), dict)):
        raise ValueError(invalid)
    modules, names, hashes = data["modules"], data["requested"], data["hashes"]
    if (not set(names).issubset(modules) or len(set(names)) != len(names)
            or bool(modules) != ("shell.qml" in hashes)
            or (modules and ("core" not in modules or "ModuleSet.js" not in hashes))):
        raise ValueError(invalid)
    for path, record in hashes.items():
        safe_path(path)
        if (not isinstance(record, list) or len(record) != 2
                or not re.fullmatch("[a-f0-9]{64}", record[0]) or record[1] not in (0o644, 0o755)):
            raise ValueError(invalid)
    owned = set()
    for key, row in modules.items():
        if (not ID.fullmatch(key) or not isinstance(row, dict)
                or not REVISION.fullmatch(row.get("revision", ""))
                or not isinstance(row.get("files"), list) or not row["files"]):
            raise ValueError(invalid)
        for path in row["files"]:
            if path not in hashes or path in owned or path in ("shell.qml", "ModuleSet.js"):
                raise ValueError(invalid)
            owned.add(path)


def inspect(folder=PROFILE):
    if folder.is_symlink():
        raise ValueError(tr("Путь профиля является ссылкой. Файлы не изменены.",
                            "Profile path is a symlink. Files left intact."))
    if not folder.exists() or (folder.is_dir() and not any(folder.iterdir())):
        return dict(kind="empty", generation="empty", requested=[], modules={})
    marker = folder / MARKER
    if marker.is_symlink():
        raise ValueError(f"Unexpected symlink {marker}")
    if marker.is_file():
        info = read(marker)
        validate_state(info)
        return dict(info, kind="managed" if info["modules"] else "empty")
    # A folder named kiroshi is not sufficient evidence for migration.
    if all((folder / f).is_file() for f in ("shell.qml", "WidgetPrefs.qml", "Bar.qml", "Ui.qml")):
        return dict(kind="legacy", generation="legacy", requested=[], modules={})
    raise ValueError(tr("В каталоге другой профиль. Файлы не изменены.",
                        "Unrecognized profile. Files left intact.") + f" {folder}")


def fingerprint(folder):
    result = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"Unexpected file {path}")
        if path.is_dir() or path == folder / MARKER:
            continue
        result[str(path.relative_to(folder))] = [sha256(path.read_bytes()).hexdigest(),
                                                path.stat().st_mode & 0o777]
    return result


def verify(folder, state):
    if "hashes" not in state:
        return
    actual = fingerprint(folder)
    expected = state["hashes"]
    if expected != actual:
        changes = [key for key in sorted(actual.keys() | expected.keys()) if actual.get(key) != expected.get(key)]
        raise ValueError(tr("В профиле есть локальные изменения. Сохрани их отдельно перед обновлением.",
                            "The profile has local edits. Back up your changes before updating.")
                         + " " + ", ".join(changes[:8]))


def plan(catalog, old, command, names, *, empty=False):
    resolve(names, catalog)
    existing = old["modules"]
    requested = list(old["requested"])
    refresh = []
    if old["kind"] == "legacy" and command != "migrate":
        raise ValueError(tr("Сначала перенеси прежний профиль через revelation migrate.",
                            "Use revelation migrate for the existing full profile."))
    if command == "migrate":
        if old["kind"] != "legacy":
            raise ValueError(tr("Нет цельного профиля для переноса.", "No legacy profile to migrate."))
        requested = names or feature_ids(catalog)
    elif command == "set":
        if not names and not empty:
            raise ValueError("revelation set MODULE... | revelation set --empty")
        requested = names
    elif command == "install":
        if not names:
            raise ValueError("revelation install MODULE...")
        requested.extend(names)
    elif command == "remove":
        if not names:
            raise ValueError("revelation remove MODULE...")
        requested = [key for key in requested if key not in names]
        retained = set(resolve(requested, catalog)).intersection(names)
        if retained:
            users = [key for key in requested if retained.intersection(resolve([key], catalog))]
            raise ValueError(tr("Модуль нужен для работы", "Still required by") + " " + ", ".join(users))
    elif command == "update":
        if not existing or any(k not in existing for k in names):
            raise ValueError(tr("Обновлять можно только установленные модули.", "Only installed modules can be updated."))
        refresh = names or list(existing)
    else:
        raise ValueError(command)
    requested = list(dict.fromkeys(requested))
    resolved = resolve(requested, catalog)
    # The first modular release copied shared QML from the GUI. Adopt all
    # retained modules together, so ownership cannot be mixed on first update.
    if existing and old.get("layout", 1) < 2:
        refresh = [key for key in resolved if key in existing]
    return dict(requested=requested, resolved=resolved, refresh=refresh,
                add=[k for k in resolved if k not in existing],
                remove=[k for k in existing if k not in resolved],
                automatic=[k for k in resolved if k not in requested],
                packages=sorted({p for k in resolved for p in catalog[k]["packages"]}))


class Composer:
    def __init__(self, folder):
        self.folder = folder
        self.owners = {}

    def put(self, relative, src, owner):
        target = self.folder / safe_path(relative)
        if relative in self.owners:
            raise ValueError(f"{relative} / {self.owners[relative]} + {owner}")
        if src.is_symlink() or not src.is_file():
            raise ValueError(f"Missing or unsafe file {src}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        target.chmod(0o755 if src.stat().st_mode & 0o111 else 0o644)
        self.owners[relative] = owner

    def import_module(self, row, prior, source):
        key = row["id"]
        if prior is not None:
            for name in prior["files"]:
                self.put(name, PROFILE / safe_path(name), key)
            return prior
        with sources.module(source, row) as (pin, directory):
            files = []
            for src in sorted(directory.rglob("*")):
                if src.is_dir() and not src.is_symlink():
                    continue
                path = str(src.relative_to(directory))
                if path in ("shell.qml", "ModuleSet.js") or (path == "shell.qml.in" and key != "core"):
                    raise ValueError(f"{key} / reserved name {path}")
                self.put(path, src, key)
                files.append(path)
            if row["entry"] + ".qml" not in files:
                raise ValueError(f"Missing entry for {key}")
            # An independent installer can reuse an existing module even if
            # the original GUI or checkout was removed in the meantime.
            return dict(revision=pin, files=files, manifest=dict(row, revision=pin))

    def finish(self, catalog, modules):
        ids = list(modules)
        if ids:
            for key in ids:
                for name in catalog[key]["shared"]:
                    if self.owners.get(name) != key:
                        raise ValueError(tr("Обнови исходники модуля", "Update the module checkout") +
                                         f" revelation-{key} / {name}")
            (self.folder / "ModuleSet.js").write_text(
                "const ids = Object.freeze(" + json.dumps(ids) + ")\nfunction has(key) { return ids.includes(key) }\n")
            (self.folder / "ModuleSet.js").chmod(0o644)
            self.owners["ModuleSet.js"] = "core"
            for key in ids:
                for target, src in catalog[key]["copies"].items():
                    self.put(target, self.folder / safe_path(src), key)
            template = (self.folder / "shell.qml.in").read_text()
            if template.count("// @modules") != 1:
                raise ValueError("Invalid core template")
            entries = "\n    ".join(catalog[k]["entry"]+" {}" for k in ids)
            (self.folder / "shell.qml").write_text(template.replace("// @modules", entries))
            (self.folder / "shell.qml").chmod(0o644)
        # Existing Mango keybindings and swayidle hooks use these paths.
        # Preserve only the compatibility commands that were actually present.
        if "services" not in modules and (PROFILE / "kiroshi-audio").is_file():
            audio = self.folder / "kiroshi-audio"
            audio.write_text("""#!/bin/sh
case ${1:-} in
    up) exec wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+ ;;
    down) exec wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%- ;;
    mute) exec wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle ;;
    *) exit 2 ;;
esac
""")
            audio.chmod(0o755)
        if "lock" not in modules and (PROFILE / "kiroshi-lock/lock").exists():
            fallback = self.folder / "kiroshi-lock/lock"
            fallback.parent.mkdir(exist_ok=True)
            fallback.write_text("#!/bin/sh\nexec hyprlock --grace 0 --immediate-render\n")
            fallback.chmod(0o755)


def assemble(folder, catalog, old, changes, source):
    composer = Composer(folder)
    modules = {}
    for key in changes["resolved"]:
        prior = None if key in changes["refresh"] else old["modules"].get(key)
        location = source.get(key) if isinstance(source, dict) else source
        modules[key] = composer.import_module(catalog[key], prior, location)
    composer.finish(catalog, modules)
    state = dict(api=1, layout=2, generation=uuid.uuid4().hex, requested=changes["requested"],
                 modules=modules, hashes=fingerprint(folder))
    validate_state(state)
    (folder / MARKER).write_text(json.dumps(state, indent=2, ensure_ascii=False)+"\n")
    return state
