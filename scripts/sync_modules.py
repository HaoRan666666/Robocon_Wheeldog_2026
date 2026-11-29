#!/usr/bin/env python3
"""Update reviewed source snapshots from public GitHub branch tips."""

import argparse
import fcntl
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("training", "deployment")
MANIFEST = "manifest.json"
MAX_FILE = 512 * 1024
MAX_SNAPSHOT = 20 * 1024 * 1024
EXCLUDED_DIRS = {
    ".git", ".github", ".gitlab", ".idea", ".vscode", ".venv", "venv", "env",
    "__pycache__", ".cache", ".pytest_cache", ".mypy_cache", "build", "dist",
    "install", "log", "logs", "runs", "wandb", "checkpoints", "models", "weights",
    "meshes", "videos", "demos", "firmware", "secrets", "credentials",
}
EXCLUDED_SUFFIXES = {
    ".onnx", ".pt", ".pth", ".jit", ".ckpt", ".safetensors", ".npz", ".npy",
    ".pkl", ".pickle", ".urdf", ".usd", ".usda", ".usdc", ".usdz", ".stl",
    ".obj", ".dae", ".ply", ".step", ".stp", ".blend", ".mp4", ".avi", ".mov",
    ".mkv", ".webm", ".gif", ".png", ".jpg", ".jpeg", ".webp", ".pdf",
    ".zip", ".tar", ".gz", ".xz", ".bz2", ".7z", ".deb", ".whl", ".so",
    ".dll", ".a", ".o", ".pyc", ".log", ".bag", ".db3", ".mcap",
    ".pem", ".key", ".p12", ".pfx", ".kdbx", ".rules",
}
EXCLUDED_NAMES = {
    ".gitattributes", ".gitmodules", ".gitconfig", ".git-credentials", ".netrc",
    "id_rsa", "id_ed25519", "robot.yaml", "robot.yml",
}
SECRET = re.compile(
    rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|\b(?:gh[pousr]_[A-Za-z0-9]{30,}"
    rb"|github_pat_[A-Za-z0-9_]{30,}|(?:AKIA|ASIA)[A-Z0-9]{16})\b"
)


def git(*args, cwd=None):
    # Anonymous source access. Ignore host credential helpers and URL rewrites.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    return subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=True, stdout=subprocess.PIPE, timeout=300
    ).stdout


def load_config(path):
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or set(config) != set(MODULES):
        raise ValueError("Configuration must define training and deployment")
    for name, source in config.items():
        if not isinstance(source, dict) or set(source) != {
            "repository", "branch", "redistribution_approval", "include"
        }:
            raise ValueError(f"{name}: invalid source configuration")
        repo, branch = source["repository"], source["branch"]
        if (
            not isinstance(repo, str)
            or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo)
            or repo.endswith(("/.", "/.."))
        ):
            raise ValueError(f"{name}: expected a GitHub owner/repository")
        if not isinstance(branch, str) or not branch:
            raise ValueError(f"{name}: missing branch")
        git("check-ref-format", f"refs/heads/{branch}")
        approval, includes = source["redistribution_approval"], source["include"]
        if not isinstance(approval, str) or not isinstance(includes, list):
            raise ValueError(f"{name}: invalid approval or include list")
        if bool(approval.strip()) != bool(includes):
            raise ValueError(f"{name}: approval reference and reviewed paths must be set together")
        for pattern in includes:
            if (
                not isinstance(pattern, str)
                or not re.fullmatch(r"[A-Za-z0-9_./*?\[\]-]+", pattern)
                or not re.match(r"[A-Za-z0-9_.-]", pattern)
                or any(part in ("", ".", "..") for part in pattern.split("/"))
            ):
                raise ValueError(f"{name}: invalid include pattern")
    return config


def verify_public(repo):
    request = Request(
        f"https://api.github.com/repos/{repo}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "WheelDog-snapshot"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            info = json.load(response)
    except OSError as error:
        raise ValueError(f"{repo}: cannot verify public visibility ({error})") from error
    if (
        info.get("private") is not False
        or info.get("visibility") != "public"
        or str(info.get("full_name", "")).lower() != repo.lower()
    ):
        raise ValueError(f"{repo}: public visibility or repository identity could not be verified")


def materialize(name, source, workspace, target):
    repo = source["repository"]
    verify_public(repo)
    url = f"https://github.com/{repo}.git"
    checkout = workspace / name
    git("init", "--bare", "--quiet", "--template=", str(checkout), cwd=workspace)
    git("fetch", "--depth=1", "--no-tags", url, f"refs/heads/{source['branch']}", cwd=checkout)
    sha = git("rev-parse", "FETCH_HEAD^{commit}", cwd=checkout).decode().strip()
    export_tree(checkout, sha, source["include"], target)
    return {"repository": url.removesuffix(".git"), "branch": source["branch"], "commit": sha}


def export_tree(checkout, sha, includes, target):
    entries = git("ls-tree", "-rlz", sha, cwd=checkout).split(b"\0")
    selected = []
    for entry in filter(None, entries):
        metadata, raw_path = entry.split(b"\t", 1)
        mode, kind, oid, size = metadata.split()
        path = raw_path.decode("utf-8", errors="surrogateescape")
        if kind != b"blob" or mode not in (b"100644", b"100755"):
            continue
        if not any(fnmatch.fnmatchcase(path, pattern) for pattern in includes):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_./+ @-]+", path):
            raise ValueError(f"{target.name}: unsupported path {path!r}")
        parts = PurePosixPath(path.lower()).parts
        if any(part in EXCLUDED_DIRS for part in parts):
            continue
        if parts[-1] in EXCLUDED_NAMES or parts[-1].startswith((".env", "credentials", "secrets")):
            continue
        if PurePosixPath(parts[-1]).suffix in EXCLUDED_SUFFIXES or int(size) > MAX_FILE:
            continue
        selected.append((path, mode, oid.decode(), int(size)))

    if not selected:
        raise ValueError(f"{target.name}: no eligible files matched the approved paths")
    if sum(size for _, _, _, size in selected) > MAX_SNAPSHOT:
        raise ValueError(f"{target.name}: snapshot exceeds {MAX_SNAPSHOT} bytes")

    for path, mode, oid, _ in selected:
        data = git("cat-file", "blob", oid, cwd=checkout)
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if b"\0" in data or data.startswith(b"version https://git-lfs.github.com/spec/v1"):
            continue
        if SECRET.search(data):
            raise ValueError(f"{target.name}: credential-like content in {path}")
        destination = target / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        if mode == b"100755":
            destination.chmod(0o755)
    if not target.exists():
        raise ValueError(f"{target.name}: selected files yielded no publishable source")


def inventory(directory):
    files = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link in snapshot: {path}")
        if path == directory / MANIFEST or path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f"Unexpected entry in snapshot: {path}")
        files[path.relative_to(directory).as_posix()] = [
            hashlib.sha256(path.read_bytes()).hexdigest(),
            bool(path.stat().st_mode & 0o111),
        ]
    return files


def read_current(destination):
    if destination.is_symlink():
        raise ValueError("modules must be a real directory")
    if not destination.exists():
        return {"modules": {}, "files": {}}
    manifest = destination / MANIFEST
    if not manifest.is_file() or manifest.is_symlink():
        raise ValueError("Existing modules directory has no managed snapshot manifest")
    current = json.loads(manifest.read_text(encoding="utf-8"))
    if current["files"] != inventory(destination):
        raise ValueError("Existing snapshots contain local changes. Restore them before syncing.")
    return current


def synchronize(root, config, *, check=False, fetch=materialize):
    enabled = {name: source for name, source in config.items() if source["include"]}
    destination = root / "modules"
    transaction = root / ".snapshot-sync"
    if check:
        print("Approved sources: " + (", ".join(enabled) or "none"))
        return
    if transaction.is_symlink():
        raise ValueError("Snapshot transaction path must be a real directory")
    transaction.mkdir(exist_ok=True)
    with (transaction / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        backup = transaction / "previous"
        staging = transaction / "next"
        clones = transaction / "clones"
        if backup.exists():
            if destination.exists():
                shutil.rmtree(backup)
            else:
                backup.rename(destination)
        for path in (staging, clones):
            if path.exists():
                shutil.rmtree(path)
        current = read_current(destination)
        if not current["modules"].keys() <= enabled.keys():
            raise ValueError("A published module lost its approval. Review and remove it explicitly.")
        if not enabled:
            print("No sources approved for redistribution.")
            return

        try:
            staging.mkdir()
            clones.mkdir()
            metadata = {}
            for name, source in enabled.items():
                metadata[name] = fetch(name, source, clones, staging / name)
            files = inventory(staging)
            if files == current["files"]:
                print("Snapshot files unchanged.")
                return
            for name, details in metadata.items():
                old_files = {key: value for key, value in current["files"].items()
                             if key.startswith(f"{name}/")}
                new_files = {key: value for key, value in files.items() if key.startswith(f"{name}/")}
                if name in current["modules"] and old_files == new_files:
                    metadata[name] = current["modules"][name]
                else:
                    details["synced_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            (staging / MANIFEST).write_text(
                json.dumps({"modules": metadata, "files": files}, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            if destination.exists():
                destination.rename(backup)
            try:
                staging.rename(destination)
            except BaseException:
                if backup.exists():
                    backup.rename(destination)
                raise
            if backup.exists():
                shutil.rmtree(backup)
            print("Updated source snapshots.")
        finally:
            for path in (staging, clones):
                if path.exists():
                    shutil.rmtree(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-config", action="store_true", help="validate configuration offline")
    args = parser.parse_args()
    try:
        synchronize(ROOT, load_config(ROOT / "modules.json"), check=args.check_config)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f"Snapshot sync failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
