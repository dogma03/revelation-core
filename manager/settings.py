"""Read human-edited TOML and merge only deliberate edits into runtime preferences."""
import json
import os
import shlex
import shutil
import subprocess
import sys

from . import options
from .common import CONFIG, PROFILE, atomic, locked, read, tr, xdg

DIRECTORY = CONFIG / "revelation"
RUNTIME = CONFIG / "kiroshi-control.json"
STATE = xdg("XDG_STATE_HOME", ".local/state") / "revelation"
BASELINE = STATE / "applied.json"
LIMIT = 2_000_000


def config_file(name):
    return DIRECTORY / (name + ".toml")


def active(profile):
    return ["common" if name == "core" else name for name in profile["modules"]]


def load_runtime():
    if RUNTIME.is_symlink():
        raise ValueError(f"Unexpected symlink {RUNTIME}")
    before = RUNTIME.read_bytes() if RUNTIME.exists() else None
    try:
        prefs = json.loads(before) if before is not None else {}
    except ValueError as exc:
        raise ValueError(f"{RUNTIME} — {exc}") from exc
    if not isinstance(prefs, dict):
        raise ValueError(f"Invalid {RUNTIME}")
    return before, prefs


def baseline():
    data = read(BASELINE) if BASELINE.exists() else {}
    if not isinstance(data, dict) or not all(isinstance(v, dict) for v in data.values()):
        raise ValueError(f"Invalid {BASELINE}")
    return data


def save(path, data):
    atomic(path, json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def seed(names):
    """Keep user files byte-for-byte, including comments, even during upgrades."""
    _, prefs = load_runtime()
    if "_barTrial" in prefs:
        raise ValueError(tr("Сначала заверши проверку настроек.", "Finish the settings trial first."))
    snapshot = baseline()
    created = []
    for name in names:
        path = config_file(name)
        if path.exists() or path.is_symlink():
            continue
        text = options.render(name, prefs)
        DIRECTORY.mkdir(parents=True, mode=0o700, exist_ok=True)
        # Exclusive creation protects a file saved by an editor during install.
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        except FileExistsError:
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(text)
        snapshot[name] = options.parse(name, text)
        created.append(str(path))
    if created:
        save(BASELINE, snapshot)
    return dict(created=created)


def prepare(profile):
    """An existing broken config must never roll back an otherwise valid installation."""
    names = [name for name in active(profile)
             if (PROFILE / "defaults" / (name + ".toml")).is_file()]
    if not names:
        return
    try:
        with locked(STATE / ".config.lock"):
            seed(names)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(tr("Не удалось создать шаблоны. Повтори revelation config init.",
                 "Could not seed templates. Retry revelation config init."), error, file=sys.stderr)


def parse_file(name):
    path = config_file(name)
    try:
        if not path.is_file() or path.stat().st_size > LIMIT:
            raise ValueError(tr("Нужен обычный файл до 2 МБ", "Expected a regular file up to 2 MB"))
        text = path.read_text(encoding="utf-8")
        return options.parse(name, text)
    except (ValueError, TypeError, OSError, RecursionError) as exc:
        raise ValueError(f"{path} — {exc}") from exc


def merge(selected, force):
    before, prefs = load_runtime()
    snapshot = baseline()
    updates = {}
    for name, values in selected.items():
        prior = snapshot.get(name, {})
        # A change elsewhere (GUI, bar action, other IPC) is authoritative for
        # untouched fields. Explicit 'apply' reasserts all listed values.
        for key, value in values.items():
            if force or key not in prior or prior[key] != value:
                if key not in prefs or prefs[key] != value or type(prefs[key]) is not type(value):
                    updates[key] = value
    if updates:
        if "_barTrial" in prefs:
            raise ValueError(tr("Сначала заверши проверку настроек.", "Finish the settings trial first."))
        if (RUNTIME.read_bytes() if RUNTIME.exists() else None) != before:
            raise ValueError(tr("Настройки изменились. Повтори команду.", "Settings changed. Please retry."))
        save(RUNTIME, prefs | updates)
    if any(snapshot.get(name) != values for name, values in selected.items()):
        save(BASELINE, snapshot | selected)
    return dict(changed=sorted(updates), files=list(selected))


def command(action, requested, profile):
    available = active(profile)
    names = list(dict.fromkeys("common" if item == "core" else item for item in requested))
    if action == "path" and not names:
        return dict(path=str(DIRECTORY))
    names = names or available
    for name in names:
        if name not in available or name not in options.FIELDS:
            raise ValueError(tr("Модуль не установлен", "Module is not installed") + f" {name}")
    if not names:
        raise ValueError(tr("Сначала установи модуль.", "Install a module first."))
    if action in ("show", "path", "edit"):
        if len(names) != 1:
            raise ValueError(f"revelation config {action} MODULE")
        if action == "path":
            return dict(path=str(config_file(names[0])))
        if action == "edit":
            path = config_file(names[0])
            with locked(STATE / ".config.lock"):
                seed(names)
            editor = os.getenv("VISUAL") or os.getenv("EDITOR") or ("nano" if shutil.which("nano") else "vi")
            args = shlex.split(editor)
            if not args:
                raise ValueError("Set VISUAL or EDITOR")
            subprocess.run([*args, path], check=True)
            return command("sync", names, profile)
        return dict(text=options.render(names[0], load_runtime()[1]))
    if action == "init":
        with locked(STATE / ".config.lock"):
            return seed(names)
    if action == "check":
        for name in names:
            parse_file(name)
        return dict(valid=names)
    if action not in ("sync", "apply"):
        raise ValueError(action)
    with locked(STATE / ".config.lock"):
        # Parse all selected files before any write. An invalid edit keeps
        # the last working settings and baseline intact.
        parsed = {name: parse_file(name) for name in names
                  if action == "apply" or requested or config_file(name).exists()}
        return merge(parsed, force=action == "apply")


def display(result):
    if "text" in result:
        print(result["text"], end="")
    elif "path" in result:
        print(result["path"])
    elif "valid" in result:
        print("OK · " + ", ".join(result["valid"]))
    elif "created" in result:
        print("\n".join(result["created"]) or tr("Файлы уже существуют.", "Files already exist."))
    else:
        print(tr("Изменено параметров", "Updated settings"), len(result["changed"]))
