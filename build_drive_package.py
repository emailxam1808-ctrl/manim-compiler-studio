#!/usr/bin/env python3
"""Package Manim Studio into a clean cross-platform Google Drive ZIP archive."""
from __future__ import annotations

import argparse
import os
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_ARCHIVE_ROOT = "Manim-Studio-Tool"
DEFAULT_OUTPUT_ZIP = ROOT_DIR.parent / "Manim-Studio-Tool-Win-Mac.zip"

BUNDLE_FILES = (
    "Chay_Windows.bat",
    "Chay_Mac.command",
    "HuongDan_CaiDat_Va_SuDung.txt",
    "HuongDan_CaiDat_ChiTiet.html",
    "launch_studio.py",
    "server.py",
    "requirements.txt",
    "README.md",
)

BUNDLE_DIRS = (
    "compiler",
    "web",
)

EXCLUDED_NAMES = {
    "__pycache__",
    ".DS_Store",
    ".git",
    ".bangiao",
    ".manim_builds",
    "saved_animations",
    ".venv",
    ".pytest_cache",
}

EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".zip", ".log"}
EXECUTABLE_FILENAMES = {"Chay_Mac.command", "launch_studio.py"}


def _iter_bundle_entries(source_root: Path) -> list[tuple[Path, str]]:
    """Collect verified runtime files and relative archive paths without caches or secrets."""
    entries: list[tuple[Path, str]] = []
    for rel_file in BUNDLE_FILES:
        src = source_root / rel_file
        if not src.is_file():
            raise FileNotFoundError(f"Missing required bundle file: {src}")
        entries.append((src, rel_file))

    for rel_dir in BUNDLE_DIRS:
        base_dir = source_root / rel_dir
        if not base_dir.is_dir():
            raise FileNotFoundError(f"Missing required bundle directory: {base_dir}")
        for current_root, dirnames, filenames in os.walk(base_dir):
            dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_NAMES)
            for fname in sorted(filenames):
                if fname in EXCLUDED_NAMES or Path(fname).suffix.lower() in EXCLUDED_SUFFIXES:
                    continue
                full_path = Path(current_root) / fname
                rel_path = full_path.relative_to(source_root).as_posix()
                entries.append((full_path, rel_path))
    return entries


def build_zip_package(
    output_zip: Path = DEFAULT_OUTPUT_ZIP,
    source_root: Path = ROOT_DIR,
    archive_root: str = DEFAULT_ARCHIVE_ROOT,
) -> tuple[Path, list[str]]:
    """Build and verify a clean ZIP package ready for Google Drive sharing."""
    entries = _iter_bundle_entries(source_root)
    output_zip = Path(output_zip).resolve()
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp_zip = output_zip.with_suffix(".zip.tmp")

    archived_paths: list[str] = []
    try:
        with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for src_path, rel_path in entries:
                arcname = f"{archive_root}/{rel_path}" if archive_root else rel_path
                data = src_path.read_bytes()
                if rel_path == "Chay_Windows.bat":
                    # Normalize CRLF line endings for reliable Windows cmd.exe execution
                    data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                info = zipfile.ZipInfo(arcname)
                info.compress_type = zipfile.ZIP_DEFLATED
                if src_path.name in EXECUTABLE_FILENAMES:
                    info.external_attr = (0o100755 & 0xFFFF) << 16
                else:
                    info.external_attr = (0o100644 & 0xFFFF) << 16
                zf.writestr(info, data)
                archived_paths.append(arcname)

        with zipfile.ZipFile(tmp_zip, "r") as zf:
            bad_member = zf.testzip()
            if bad_member is not None:
                raise zipfile.BadZipFile(f"Corrupt ZIP entry detected: {bad_member}")

        os.replace(tmp_zip, output_zip)
    finally:
        if tmp_zip.exists():
            tmp_zip.unlink()

    return output_zip, archived_paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Google Drive ZIP bundle for Manim Studio (Windows & macOS)")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_ZIP,
        help=f"Output ZIP path (default: {DEFAULT_OUTPUT_ZIP})",
    )
    args = parser.parse_args(argv)
    zip_path, members = build_zip_package(output_zip=args.output)
    size_kb = zip_path.stat().st_size / 1024.0
    print(f"Created clean package: {zip_path} ({size_kb:.1f} KB, {len(members)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
