#!/usr/bin/env python3
"""Install the bundled Paperlogy fonts for the current user (no admin rights).

Building decks does NOT need this — the build reads the font files directly.
Run it once on a machine where you will open the .pptx in PowerPoint/Keynote,
otherwise the text falls back to another typeface there.

    python install_fonts.py
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def target_dir() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Fonts"
    if os.name == "nt":
        return Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Fonts"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "fonts"


def main():
    dst = target_dir()
    dst.mkdir(parents=True, exist_ok=True)
    installed = []
    for f in sorted(FONTS.glob("*.ttf")):
        out = dst / f.name
        if not out.exists() or out.stat().st_size != f.stat().st_size:
            shutil.copyfile(f, out)
            installed.append(out)
    if os.name == "nt":
        # per-user fonts must also be registered, or apps will not list them
        import winreg

        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows NT\CurrentVersion\Fonts")
        for f in sorted(FONTS.glob("*.ttf")):
            weight = f.stem.split("-", 1)[1]  # e.g. 5Medium
            name = "Paperlogy %s %s (TrueType)" % (weight[0], weight[1:])
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, str(dst / f.name))
        winreg.CloseKey(key)
    elif sys.platform != "darwin" and shutil.which("fc-cache"):
        subprocess.call(["fc-cache", "-f", str(dst)])
    print("폰트 폴더: %s" % dst)
    print("새로 복사: %d개 (전체 %d개)" % (len(installed), len(list(FONTS.glob('*.ttf')))))
    print("열려 있는 PowerPoint는 다시 시작해야 새 폰트가 보입니다.")


if __name__ == "__main__":
    main()
