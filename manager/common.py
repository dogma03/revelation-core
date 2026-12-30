import contextlib
import fcntl
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()


def xdg(name, fallback):
    path = Path(os.getenv(name) or HOME / fallback)
    if not path.is_absolute():
        raise ValueError(f"{name} must be absolute")
    return path


CONFIG = xdg("XDG_CONFIG_HOME", ".config")
DATA = xdg("XDG_DATA_HOME", ".local/share")
CACHE = xdg("XDG_CACHE_HOME", ".cache") / "revelation"
PARENT = CONFIG / "quickshell"
PROFILE = PARENT / "kiroshi"
VAULT = PARENT / ".revelation"
STANDALONE = ROOT / "standalone.json"
SOURCE = DATA / "revelation" / ("cli-source.json" if STANDALONE.is_file() else "source.json")


def tr(ru, en):
    return en if os.getenv("KIROSHI_LANGUAGE") == "en" else ru


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def atomic(path, text, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(text.encode("utf-8"))
            f.flush()
            os.fchmod(f.fileno(), mode)
            os.fsync(f.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


@contextlib.contextmanager
def locked(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_CLOEXEC | os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def run(*args, cwd=None, timeout=60, stdout=subprocess.PIPE):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
        env.pop(key, None)
    proc = subprocess.run(args, cwd=cwd, stdout=stdout, stderr=subprocess.PIPE, env=env,
                          stdin=subprocess.DEVNULL, timeout=timeout)
    if proc.returncode:
        raise ValueError(f"{args[0]} ({proc.returncode}) " + proc.stderr.decode(errors="replace").strip()[-1400:])
    return proc.stdout.decode().strip() if proc.stdout is not None else ""
