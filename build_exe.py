"""Build the single-file Tide settings + trial GUI exe with bundled cursor assets."""
import json
import os
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent
VERSION = json.loads((ROOT / "theme" / "tide.json").read_text(encoding="utf-8"))["version"]
NAME = f"Tide-{VERSION}"


def build():
    os.environ["PYINSTALLER_CONFIG_DIR"] = str(ROOT / "build" / "pyinstaller-cache")
    args = [
        str(ROOT / "app.py"),
        "--windowed",
        "--onefile",
        "--clean",
        "--noconfirm",
        f"--name={NAME}",
        f"--icon={ROOT / 'packaging' / 'tide.ico'}",
        f"--add-data={ROOT / 'assets'}{os.pathsep}assets",
        f"--add-data={ROOT / 'theme' / 'tide.json'}{os.pathsep}.",
        "--exclude-module=PySide6.QtNetwork",
        "--exclude-module=PySide6.QtQml",
        "--exclude-module=PySide6.QtQuick",
        f"--distpath={ROOT / 'dist'}",
        f"--workpath={ROOT / 'build' / 'pyinstaller-gui'}",
        f"--specpath={ROOT / 'build' / 'pyinstaller-gui'}",
        "--noupx",
    ]
    PyInstaller.__main__.run(args)
    exe = ROOT / "dist" / f"{NAME}.exe"
    print("Built", exe, exe.stat().st_size, "bytes")
    return exe


if __name__ == "__main__":
    build()
