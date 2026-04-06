"""
Build script — produit un exécutable via PyInstaller.

  Linux  → dist/GestionDossiers  (binaire ELF)
  Windows → dist/GestionDossiers.exe

Usage :
    pip install pyinstaller
    python build.py
"""
import os
import platform
import subprocess
import sys

APP_NAME  = "GestionDossiers"
MAIN      = "main.py"
# Priorité : logo étude (PNG), sinon icon.ico pour Windows / PyInstaller.
_ICON_CANDIDATES = ("neo-notaires-icon.png", "icon.ico")

HERE    = os.path.dirname(os.path.abspath(__file__))
ON_WIN  = platform.system() == "Windows"


def build():
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--noconsole",          # pas de fenêtre console (=--windowed)
        f"--name={APP_NAME}",
        "--clean",
        "--noconfirm",
    ]

    for name in _ICON_CANDIDATES:
        icon = os.path.join(HERE, name)
        if os.path.exists(icon):
            cmd += [f"--icon={icon}"]
            break

    cmd.append(MAIN)

    print(f"Building {APP_NAME} ({'Windows .exe' if ON_WIN else 'Linux binary'}) …\n")
    result = subprocess.run(cmd, cwd=HERE)

    if result.returncode == 0:
        suffix = ".exe" if ON_WIN else ""
        exe = os.path.join(HERE, "dist", f"{APP_NAME}{suffix}")
        print(f"\n✓  Build terminé → {exe}")
    else:
        print("\n✗  Build échoué.")
        sys.exit(1)


if __name__ == "__main__":
    build()
