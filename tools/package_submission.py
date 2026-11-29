"""Package tracked source, submission materials, and the local Git commit history."""
from __future__ import annotations

import argparse
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*arguments):
    return subprocess.check_output(["git", "-C", str(ROOT), *arguments])


def package(output: Path):
    if git("status", "--porcelain").strip():
        raise SystemExit("Commit the final project changes before packaging its source and history.")
    tracked = git("ls-files", "-z").decode("utf-8").split("\0")
    files = [ROOT / name for name in tracked if name]
    frontend = ROOT / "frontend" / "dist"
    if not (frontend / "index.html").exists():
        raise SystemExit("Build the frontend before packaging the working demonstration.")
    compiled = sorted(path for path in frontend.rglob("*") if path.is_file())
    for file in files:
        if file.name == ".env" or ".venv" in file.parts or "node_modules" in file.parts:
            raise SystemExit("Private environment or installed dependencies were found in tracked files.")
    output = output.resolve()
    if output in files:
        raise SystemExit("Choose an output path outside the tracked source files.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="checkback-package-") as temporary:
        bundle = Path(temporary) / "history.gitbundle"
        git("bundle", "create", str(bundle), "--all")
        git("bundle", "verify", str(bundle))
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for file in files:
                archive.write(file, "checkback/" + file.relative_to(ROOT).as_posix())
            for file in compiled:
                archive.write(file, "checkback/" + file.relative_to(ROOT).as_posix())
            archive.write(bundle, "checkback/history.gitbundle")
            archive.writestr("checkback/RESTORE_HISTORY.txt",
                             "To clone the complete committed source history, run:\n"
                             "git clone history.gitbundle checkback-restored\n")
        with zipfile.ZipFile(output) as archive:
            if archive.testzip() is not None:
                raise SystemExit("Archive validation failed.")
    print(f"Created {output} with {len(files)} project files, {len(compiled)} compiled UI assets and verified Git history.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    package(parser.parse_args().output)
