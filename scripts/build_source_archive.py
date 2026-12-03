#!/usr/bin/env python3
"""Build a self-contained source archive of saes-bundle with all submodules populated.

GitHub's auto-generated release source archives omit Git submodule contents. This script
packages the complete workspace (umbrella repo + saes, saes-ai, saes-ui, saes-plugins)
into a clean, deterministic ``saes-bundle-<tag>-full-source.tar.gz`` archive plus a
``sha256sum``-compatible ``.sha256`` checksum file suitable for archival on Zenodo.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Directory/file names excluded anywhere in the tree
EXCLUDED_NAMES = frozenset(
    {
        ".git",
        ".venv",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".pnpm-store",
        ".coverage",
        "coverage.xml",
        "htmlcov",
        ".DS_Store",
        ".env",
        ".test-dist",
        "prev_assets",
        "release_notes.md",
    }
)

# Relative paths (POSIX) excluded from the archive root
EXCLUDED_REL_PATHS = frozenset(
    {
        "datasets",
        "saes-paper",
        "site",
        "src-tauri/target",
        "src-tauri/binaries",
        "packaging/build",
        "packaging/dist",
        "packaging/.venv",
        "saes-ui/dist",
        "saes/site",
        "saes/dist",
        "saes-ai/dist",
    }
)

EXCLUDED_SUFFIXES = (".pyc", ".pyo")


def should_skip(rel_posix: str, name: str) -> bool:
    if name in EXCLUDED_NAMES:
        return True
    if name.endswith(EXCLUDED_SUFFIXES):
        return True
    if rel_posix in EXCLUDED_REL_PATHS:
        return True
    return False


def build_archive(tag: str, output_dir: Path) -> tuple[Path, Path]:
    clean_tag = tag.strip()
    if not clean_tag:
        raise ValueError("Tag must not be empty.")
    if not clean_tag.startswith("v"):
        clean_tag = f"v{clean_tag}"

    prefix = f"saes-bundle-{clean_tag}"
    output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = output_dir / f"{prefix}-full-source.tar.gz"
    checksum_path = output_dir / f"{prefix}-full-source.tar.gz.sha256"

    archive_resolved = archive_path.resolve()
    checksum_resolved = checksum_path.resolve()

    files_to_add: list[tuple[Path, str]] = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        current = Path(dirpath)
        rel_dir = current.relative_to(ROOT)
        rel_dir_posix = "" if rel_dir == Path(".") else rel_dir.as_posix()

        # Prune excluded directories in-place and sort for deterministic ordering
        kept_dirs: list[str] = []
        for dname in sorted(dirnames):
            child_rel = f"{rel_dir_posix}/{dname}" if rel_dir_posix else dname
            if not should_skip(child_rel, dname):
                kept_dirs.append(dname)
        dirnames[:] = kept_dirs

        for fname in sorted(filenames):
            child_rel = f"{rel_dir_posix}/{fname}" if rel_dir_posix else fname
            if should_skip(child_rel, fname):
                continue
            full_path = current / fname
            resolved = full_path.resolve()
            if resolved in {archive_resolved, checksum_resolved}:
                continue
            files_to_add.append((full_path, f"{prefix}/{child_rel}"))

    with tarfile.open(archive_path, mode="w:gz", format=tarfile.PAX_FORMAT, compresslevel=9) as tf:
        for full_path, arcname in files_to_add:
            tf.add(full_path, arcname=arcname, recursive=False)

    digest = hashlib.sha256()
    with archive_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    hex_digest = digest.hexdigest()
    checksum_path.write_text(f"{hex_digest}  {archive_path.name}\n", encoding="utf-8")

    size_mb = archive_path.stat().st_size / (1024 * 1024)
    print(f"Created {archive_path} ({len(files_to_add)} files, {size_mb:.2f} MB)")
    print(f"SHA-256: {hex_digest}")
    return archive_path, checksum_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build full source tarball with submodules for GitHub Release / Zenodo.")
    parser.add_argument("tag", help="Release tag (e.g. v1.3.0)")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("/tmp/zenodo-dist"),
        help="Output directory for tarball and .sha256 file",
    )
    args = parser.parse_args()
    build_archive(args.tag, args.output_dir)


if __name__ == "__main__":
    main()
