"""Build environment bootstrap (stdlib only).

Creates a private virtualenv and fetches the tectonic TeX engine into the
user's cache directory, so the skill folder itself stays read-only and the
same steps work on macOS, Windows and Linux without admin rights.
"""
import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

TECTONIC_VERSION = "0.17.0"
REQUIREMENTS = ["python-pptx>=1.0.2", "PyMuPDF>=1.24", "PyYAML>=6.0"]


def home() -> Path:
    """Where the venv, tectonic and its package cache live."""
    override = os.environ.get("SLIDE_DECK_HOME")
    if override:
        return Path(override)
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "slide-deck"


def venv_python() -> Path:
    venv = home() / "venv"
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _log(msg: str) -> None:
    print("[slide-deck] " + msg, file=sys.stderr, flush=True)


def ensure_venv() -> Path:
    py = venv_python()
    stamp = home() / "venv" / ".requirements"
    want = hashlib.sha256("\n".join(REQUIREMENTS).encode()).hexdigest()
    if py.exists() and stamp.exists() and stamp.read_text().strip() == want:
        return py
    if sys.version_info < (3, 9):
        raise SystemExit("Python 3.9 이상이 필요합니다.")
    if not py.exists():
        _log("전용 Python 환경을 만듭니다: %s" % (home() / "venv"))
        import venv

        venv.EnvBuilder(with_pip=True, clear=True).create(str(home() / "venv"))
    _log("Python 패키지를 설치합니다: " + ", ".join(REQUIREMENTS))
    subprocess.check_call(
        [str(py), "-m", "pip", "install", "--quiet", "--disable-pip-version-check"] + REQUIREMENTS
    )
    stamp.write_text(want)
    return py


def _tectonic_asset() -> str:
    system, machine = platform.system(), platform.machine().lower()
    arm = machine in ("arm64", "aarch64")
    if system == "Darwin":
        triple, ext = ("aarch64" if arm else "x86_64") + "-apple-darwin", "tar.gz"
    elif system == "Windows":
        triple, ext = "x86_64-pc-windows-msvc", "zip"  # ARM Windows runs it emulated
    elif system == "Linux":
        triple, ext = ("aarch64" if arm else "x86_64") + "-unknown-linux-musl", "tar.gz"
    else:
        raise SystemExit("지원하지 않는 OS입니다: " + system)
    return "tectonic-%s-%s.%s" % (TECTONIC_VERSION, triple, ext)


def ensure_tectonic() -> Path:
    exe = home() / "bin" / ("tectonic.exe" if os.name == "nt" else "tectonic")
    stamp = home() / "bin" / ".tectonic-version"
    if exe.exists() and stamp.exists() and stamp.read_text().strip() == TECTONIC_VERSION:
        return exe
    override = os.environ.get("SLIDE_DECK_TECTONIC") or shutil.which("tectonic")
    if override:
        return Path(override)
    asset = _tectonic_asset()
    url = "https://github.com/tectonic-typesetting/tectonic/releases/download/tectonic%%40%s/%s" % (
        TECTONIC_VERSION,
        asset,
    )
    exe.parent.mkdir(parents=True, exist_ok=True)
    archive = exe.parent / asset
    _log("TeX 엔진(tectonic %s)을 내려받습니다." % TECTONIC_VERSION)
    try:
        with urllib.request.urlopen(url, timeout=120) as resp, open(archive, "wb") as out:
            shutil.copyfileobj(resp, out)
    except Exception as err:  # offline server, proxy, ...
        raise SystemExit(
            "tectonic을 내려받지 못했습니다(%s).\n"
            "다른 기기에서 %s 를 받아 실행 파일을 %s 에 두거나,\n"
            "SLIDE_DECK_TECTONIC 환경변수로 tectonic 경로를 지정하세요." % (err, url, exe)
        )
    if asset.endswith(".zip"):
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(exe.parent)
    else:
        with tarfile.open(archive) as tf:
            tf.extractall(exe.parent)
    archive.unlink()
    if os.name != "nt":
        exe.chmod(0o755)
    stamp.write_text(TECTONIC_VERSION)
    return exe


def ensure() -> dict:
    home().mkdir(parents=True, exist_ok=True)
    return {"python": ensure_venv(), "tectonic": ensure_tectonic()}


if __name__ == "__main__":
    info = ensure()
    print("home     :", home())
    print("python   :", info["python"])
    print("tectonic :", info["tectonic"])
    print(subprocess.check_output([str(info["tectonic"]), "--version"]).decode().strip())
