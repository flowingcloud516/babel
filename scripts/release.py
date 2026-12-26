"""Build, test and optionally publish the current Windows version."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
REPO = "flowingcloud516/babel"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Publish the tested executable to GitHub Releases")
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().upper() != "AMD64":
        raise SystemExit("Build on Windows x64")
    version = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]
    if not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", version):
        raise SystemExit("Expected a version like 0.1.0")
    tag = "v" + version
    notes = ROOT / "docs" / "releases" / f"{tag}.md"
    if not notes.is_file() or not notes.read_text("utf-8").strip():
        raise SystemExit(f"Missing release notes: {notes}")
    if args.publish:
        if git("remote", "get-url", "origin") not in (f"git@github.com:{REPO}.git", f"https://github.com/{REPO}.git"):
            raise SystemExit("Unexpected origin repository")
        head = git("rev-parse", "HEAD")
        if git("status", "--porcelain") or git("ls-remote", "origin", "refs/heads/main").split()[0] != head:
            raise SystemExit("Commit and push the clean working tree to main first")
        if git("ls-remote", "origin", f"refs/tags/{tag}"):
            raise SystemExit(f"{tag} already exists. Use a new version.")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    "scripts/build.ps1", "-SingleFile", "-OutputDirectory", "dist"], cwd=ROOT, check=True)
    exe = ROOT / "dist" / f"Babel-{tag}-windows-x64.exe"
    with exe.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    env = dict(os.environ, BABEL_TEST_EXE=str(exe))
    subprocess.run([sys.executable, "-m", "pytest", "-q"], env=env, cwd=ROOT, check=True)
    page = ROOT / "dist" / f"{tag}.md"
    page.write_text(notes.read_text("utf-8").rstrip() + f"\n\n## SHA-256\n\n`{digest}`\n", "utf-8")
    print(exe, page, digest, sep="\n")
    if args.publish:
        if git("status", "--porcelain") or git("rev-parse", "HEAD") != head:
            raise SystemExit("Working tree changed during build")
        subprocess.run(["gh", "release", "create", tag, str(exe), "--repo", REPO, "--target", head,
                        "--title", f"Babel {tag}", "--notes-file", str(page)], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
