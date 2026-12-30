"""Fetch an approved source, check its manifest, and build its named programs offline."""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile

from .catalog import REVISION, validate
from .common import CACHE, ROOT, SOURCE, STANDALONE, read, run, tr

# Only release pins in catalog.json can be downloaded over the network.
REMOTE = re.compile(r"https://github\.com/[a-zA-Z0-9][a-zA-Z0-9-]{0,38}")


def normalize(source):
    value = str(source).rstrip("/")
    if REMOTE.fullmatch(value):
        return value
    if not value or "://" in value:
        raise ValueError(tr("Нужен каталог репозиториев или адрес владельца на GitHub.",
                            "Supply a repository directory or GitHub owner URL."))
    path = Path(value).expanduser().resolve()
    if not path.is_dir():
        raise ValueError(f"{path} " + tr("не найден", "not found"))
    if not any((repo / ".git").exists() and (repo / "module.json").is_file()
               for repo in path.glob("revelation-*")):
        raise ValueError(tr("Выбери общую папку с репозиториями модулей.",
                            "Choose the folder containing module repositories.") + f" {path}")
    return str(path)


def selected(override=None):
    explicit = override or os.getenv("REVELATION_SOURCE")
    if explicit:
        return normalize(explicit)
    if SOURCE.is_file():
        return read(SOURCE)["source"]
    if STANDALONE.is_file():
        return read(STANDALONE)["default"]
    if (ROOT / ".git").exists() and (ROOT.parent / "revelation-core/.git").exists():
        return str(ROOT.parent)
    return ""


def locations(override=None):
    """A standalone installation may combine a local module and pinned dependencies."""
    if not (override or os.getenv("REVELATION_SOURCE") or SOURCE.is_file()) and STANDALONE.is_file():
        return {key: (path if REMOTE.fullmatch(path) else Path(path))
                for key, path in read(STANDALONE)["repositories"].items()}
    return selected(override)


def repository(source, row, work):
    key = row["id"]
    if not source:
        raise ValueError(tr("Укажи источник модулей через revelation source.",
                            "Set the modules location with revelation source."))
    if isinstance(source, str) and REMOTE.fullmatch(source):
        repo = work / "repo"
        pin = row["revision"]
        run("git", "init", "--bare", "--quiet", repo)
        run("git", "-c", "protocol.file.allow=never", "fetch", "--no-tags",
            "--depth=1", f"{source}/revelation-{key}.git", pin, cwd=repo, timeout=120)
        if run("git", "rev-parse", "FETCH_HEAD", cwd=repo) != pin:
            raise ValueError(f"{key} / revision mismatch")
        return repo, pin
    repo = source if isinstance(source, Path) else Path(source) / f"revelation-{key}"
    if not (repo / ".git").exists() or Path(run("git", "rev-parse", "--show-toplevel", cwd=repo)).resolve() != repo.resolve():
        raise ValueError(tr("Нет локального репозитория", "Missing local repository") + f" {repo}")
    pin = run("git", "rev-parse", "--verify", "HEAD", cwd=repo)
    if not REVISION.fullmatch(pin):
        raise ValueError(f"{key} / invalid revision")
    return repo, pin


def describe(repo, key):
    """Read the same committed tree that will be installed, even with a dirty checkout."""
    repo, pin = repository(Path(repo).resolve(), {"id": key}, None)
    import json
    row = json.loads(run("git", "show", f"{pin}:module.json", cwd=repo))
    validate(key, row)
    return dict(row, revision=pin)


def unpack(repo, pin, work):
    folder = work / "src"
    folder.mkdir()
    archive = work / "source.tar"
    with archive.open("wb") as stream:
        run("git", "archive", "--format=tar", pin, cwd=repo, stdout=stream)
    with tarfile.open(archive, "r:") as data:
        for entry in data:
            path = Path(entry.name)
            if path.is_absolute() or ".." in path.parts or not (entry.isdir() or entry.isfile()):
                raise ValueError(f"Unsupported git archive entry {entry.name}")
        data.extractall(folder, filter="data")
    return folder


def build(src, manifest):
    # No package hooks, network downloads, or sudo. Only explicit Rust bins
    # from the selected Git tree, with an isolated, disposable build dir.
    args = ["cargo", "build", "--quiet", "--release", "--offline", "--locked", "--target-dir", "target"]
    for name in manifest["binaries"]:
        args.extend(["--bin", name])
    if manifest["binaries"]:
        run(*args, cwd=src, timeout=360)
        for name in manifest["binaries"]:
            dst = src / "profile" / name
            if dst.exists():
                raise ValueError(f"{name} / duplicate binary")
            shutil.copy2(src / "target/release" / name, dst)


@contextmanager
def module(source, row):
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="build-", dir=CACHE) as raw:
        work = Path(raw)
        repo, pin = repository(source, row, work)
        src = unpack(repo, pin, work)
        manifest = read(src / "module.json")
        validate(row["id"], manifest)
        for key in ("id", "api", "requires", "entry", "shared", "binaries", "copies"):
            if manifest[key] != row[key]:
                raise ValueError(f"{row['id']} / {key} " +
                                 tr("повтори ./install.sh для обновления каталога", "rerun ./install.sh to refresh the catalog"))
        build(src, manifest)
        yield pin, src / "profile"
