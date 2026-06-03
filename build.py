"""Build script to create the PackIt .exe using PyInstaller."""

import subprocess
import sys
import os


def build():
    src = os.path.join(os.path.dirname(__file__), "src", "packit.py")
    if not os.path.exists(src):
        print(f"ERROR: Source file not found: {src}")
        sys.exit(1)

    src_dir = os.path.join(os.path.dirname(__file__), "src")
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "packit",
        "--onefile",
        "--console",
        "--noconfirm",
        "--clean",
        "--paths", src_dir,
        "--hidden-import", "cli",
        "--hidden-import", "gui",
        "--hidden-import", "config",
        "--hidden-import", "archiver",
        src,
    ]

    print("Building PackIt executable...")
    print(" ".join(cmd))
    subprocess.run(cmd, check=True)
    print("Build complete. Output: dist/packit.exe")


if __name__ == "__main__":
    build()
