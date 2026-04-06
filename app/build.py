"""
Build script — produit un exécutable via PyInstaller.

  Linux  → dist/GestionDossiers  (binaire ELF)
  Windows → dist/GestionDossiers.exe

Usage :
    pip install pyinstaller
    python build.py

Linux (Debian / Ubuntu, PEP 668 — pas de pip sur le Python système) :

  sudo apt install python3-venv python3-full   # ou python3.12-venv selon ta version
  cd app
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
  .venv/bin/python build.py

Sinon, depuis un venv déjà activé :  python build.py
"""
import os
import platform
import shlex
import shutil
import subprocess
import sys

APP_NAME  = "GestionDossiers"
MAIN      = "main.py"
# --icon PyInstaller : .ico préféré (surtout Windows). PNG seul est souvent ignoré pour l’exe.
_ICON_CANDIDATES = ("neo-notaires-icon.ico", "icon.ico", "neo-notaires-icon.png")

HERE    = os.path.dirname(os.path.abspath(__file__))
ON_WIN  = platform.system() == "Windows"


def _ensure_ico_from_png() -> None:
    """Génère neo-notaires-icon.ico à partir du PNG (Pillow), si le PNG est plus récent."""
    png = os.path.join(HERE, "neo-notaires-icon.png")
    ico = os.path.join(HERE, "neo-notaires-icon.ico")
    if not os.path.isfile(png):
        return
    try:
        from PIL import Image
    except ImportError:
        print("(icône) Pillow absent — installe les deps : pip install -r requirements.txt")
        return
    try:
        if os.path.isfile(ico) and os.path.getmtime(ico) >= os.path.getmtime(png):
            return
        img = Image.open(png).convert("RGBA")
        try:
            img.save(
                ico,
                format="ICO",
                sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
            )
        except TypeError:
            img.save(ico, format="ICO")
        print(f"(icône) généré {os.path.basename(ico)} à partir du PNG.")
    except Exception as ex:
        print(f"(icône) génération .ico ignorée : {ex}")


def _add_data_file(cmd: list, path: str) -> None:
    if os.path.isfile(path):
        cmd.append(f"--add-data={path}{os.pathsep}.")


def _write_linux_dist_launcher(dist_exe: str) -> None:
    """GNOME/Wayland : l’icône du dock vient du .desktop + PNG à côté ; StartupWMClass = wm class dans main.py."""
    if ON_WIN or not os.path.isfile(dist_exe):
        return
    dist_dir = os.path.dirname(os.path.abspath(dist_exe))
    png_src = os.path.join(HERE, "neo-notaires-icon.png")
    png_dst = os.path.join(dist_dir, "neo-notaires-icon.png")
    if os.path.isfile(png_src):
        shutil.copy2(png_src, png_dst)

    desktop_path = os.path.join(dist_dir, f"{APP_NAME}.desktop")
    exe_abs = os.path.abspath(dist_exe)
    icon_abs = png_dst if os.path.isfile(png_dst) else ""
    exec_field = shlex.quote(exe_abs)
    icon_field = shlex.quote(icon_abs) if icon_abs else ""
    lines = [
        "[Desktop Entry]",
        "Version=1.0",
        "Type=Application",
        "Name=Gestion des dossiers",
        "Comment=Suivi notarial — Étude notariale",
        f"Exec={exec_field}",
        "Terminal=false",
        "Categories=Office;",
        f"StartupWMClass={APP_NAME}",
    ]
    if icon_field:
        lines.append(f"Icon={icon_field}")
    with open(desktop_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    try:
        os.chmod(desktop_path, 0o755)
    except OSError:
        pass
    print(
        f"\n(Linux) Icône dock / barre des tâches : ouvrir l’app via\n"
        f"        {desktop_path}\n"
        f"        (double-clic ; sous GNOME : « Autoriser le lancement »). "
        f"Lancer le binaire seul sous Wayland affiche souvent une icône générique."
    )


def build():
    _ensure_ico_from_png()

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--noconsole",          # pas de fenêtre console (=--windowed)
        f"--name={APP_NAME}",
        "--clean",
        "--noconfirm",
        # Icône fenêtre : import PIL dynamique dans main.py
        "--hidden-import=PIL.Image",
        "--hidden-import=PIL.ImageTk",
        "--hidden-import=PIL._tkinter_finder",
    ]

    for name in _ICON_CANDIDATES:
        icon = os.path.join(HERE, name)
        if os.path.exists(icon):
            cmd += [f"--icon={icon}"]
            break

    # Fichiers à la racine de sys._MEIPASS pour iconphoto / iconbitmap au runtime.
    _add_data_file(cmd, os.path.join(HERE, "neo-notaires-icon.png"))
    _add_data_file(cmd, os.path.join(HERE, "neo-notaires-icon.ico"))

    cmd.append(MAIN)

    print(f"Building {APP_NAME} ({'Windows .exe' if ON_WIN else 'Linux binary'}) …\n")
    result = subprocess.run(cmd, cwd=HERE)

    if result.returncode == 0:
        suffix = ".exe" if ON_WIN else ""
        exe = os.path.join(HERE, "dist", f"{APP_NAME}{suffix}")
        print(f"\n✓  Build terminé → {exe}")
        _write_linux_dist_launcher(exe)
    else:
        print("\n✗  Build échoué.")
        sys.exit(1)


if __name__ == "__main__":
    build()
