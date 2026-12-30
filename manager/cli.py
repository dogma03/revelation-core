"""Install a self-contained command line shared by both installation paths."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from .common import DATA, HOME, ROOT, tr

LAUNCHER_LOCK = DATA / "revelation/.launcher.lock"
BIN = HOME / ".local/bin/revelation"
CLI = DATA / "revelation/cli"


def check_launcher():
    if not BIN.exists() and not BIN.is_symlink():
        return
    if BIN.is_symlink():
        target = BIN.resolve()
        if (target.name == "revelation.py" and target.parent.parent in
                (CLI.resolve(), (DATA / "revelation/control").resolve())):
            return
    raise ValueError(tr("Команда уже занята", "Launcher already exists") + f" {BIN}")


def stage_cli(items, locations=None):
    """A private copy of just the CLI survives moving or deleting the checkouts."""
    CLI.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CLI) as tmp:
        app = Path(tmp) / "app"
        (app / "manager").mkdir(parents=True)
        paths = [ROOT / "revelation.py", *sorted((ROOT / "manager").glob("*.py"))]
        for src in paths:
            if src.name == "setup.py":
                continue
            shutil.copy2(src, app / src.relative_to(ROOT))
        for filename, data in [("catalog.json", dict(api=1, modules=list(items.values()))),
                               ("standalone.json", locations)]:
            if data is None:
                continue
            (app / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        digest = hashlib.sha256()
        for file in sorted(app.rglob("*")):
            if file.is_file():
                digest.update(str(file.relative_to(app)).encode() + b"\0" + file.read_bytes() + b"\0")
        target = CLI / digest.hexdigest()
        if target.is_symlink():
            raise ValueError(f"Unexpected symlink {target}")
        if not target.exists():
            app.rename(target)
        else:
            for src in app.rglob("*"):
                dest = target / src.relative_to(app)
                if dest.is_symlink() or (src.is_file() and src.read_bytes() != dest.read_bytes()):
                    raise ValueError(f"Modified CLI file {dest}")
    return target / "revelation.py"
