"""Build the per-user fork against the installed Positioner 0.8.7a1 runtime."""

import json
import os
from pathlib import Path
import py_compile
import shutil
import sys


def build(runtime):
    if sys.version_info[:2] != (3, 12):
        raise SystemExit("Run with py -3.12")
    if json.loads((runtime / "version.json").read_text())["version"] != "0.8.7a1":
        raise SystemExit("Expected Positioner 0.8.7a1")
    root = Path(__file__).resolve().parent
    dest = root / "build" / "auto"
    dest.mkdir(exist_ok=True, parents=True)
    # The original cx_Freeze entry point, Qt runtime and native Windows
    # extension are unchanged. Never include configs or logs in the build.
    for name in ("Positioner.exe", "python312.dll", "python3.dll"):
        shutil.copy2(runtime / name, dest)
    if not (dest / "lib" / "library.zip").exists():
        shutil.copytree(runtime / "lib", dest / "lib", dirs_exist_ok=True,
                        ignore=lambda path, names: ["src"] if Path(path) == runtime / "lib" else [])
    shutil.copy2(root / "version.json", dest)
    for package in ("src", "src/qml_connections"):
        out = dest / "lib" / package
        out.mkdir(exist_ok=True)
        for src in (root / package).glob("*.py"):
            py_compile.compile(str(src), str(out / (src.name + "c")),
                               dfile=str(src.relative_to(root)), doraise=True)
    shutil.copytree(root / "src/positioner_ui", dest / "lib/src/positioner_ui", dirs_exist_ok=True)
    shutil.copytree(root / "src/movement_transitions", dest / "src/movement_transitions",
                    dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    print("Staged Positioner Auto Restore in", dest)


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ["ProgramFiles(x86)"]) / "Positioner")
