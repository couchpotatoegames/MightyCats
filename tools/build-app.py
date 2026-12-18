#!/usr/bin/env python3
"""Build the MightyCats app-only ZIP for CouchPotatoGameMachine."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "mightycats-app.zip"
INCLUDE_FILES = (
    "app.json",
    "index.html",
    "anleitung.html",
    "qr.html",
    "VERSION",
    "qr-ap-url.png",
    "qr-ap-url.svg",
    "qr-lan-url.png",
    "qr-lan-url.svg",
    "qr-wifi.png",
    "qr-wifi.svg",
    "wifi-qr.png",
    "qr-local-ip.png",
    "qr-public-auth.png",
    "qr-win-lan-ip.png",
    "qr-wsl-ip.png",
    "qr-code.png",
    "qr-code.svg",
    "qr-test.png",
    "qr-test.svg",
)
INCLUDE_DIRS = ("sounds", "docs")
SKIP_DIRS = {"__pycache__", "dist", "out", ".git", ".opencode"}


def collect() -> list[Path]:
    files: list[Path] = []
    for name in INCLUDE_FILES:
        p = ROOT / name
        if p.is_file():
            files.append(p)
    for name in INCLUDE_DIRS:
        base = ROOT / name
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in sorted(dirnames) if d not in SKIP_DIRS]
            for fn in sorted(filenames):
                if fn.endswith(".pyc") or fn == ".DS_Store":
                    continue
                files.append(Path(dirpath) / fn)
    return sorted(set(files), key=lambda p: p.relative_to(ROOT).as_posix())


def main() -> int:
    manifest_path = ROOT / "app.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    version = (ROOT / "VERSION").read_text(encoding="utf-8-sig").strip()
    if manifest.get("version") != version:
        print(f"Warning: app.json version {manifest.get('version')!r} != VERSION {version!r}", file=sys.stderr)
    if manifest.get("entry") != "index.html":
        print("Warning: entry is not index.html", file=sys.stderr)
    files = collect()
    if manifest_path not in files or not (ROOT / "index.html").exists():
        print("Missing app.json or index.html", file=sys.stderr)
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sums: list[str] = []
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            arc = p.relative_to(ROOT).as_posix()
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            sums.append(f"{digest}  {arc}")
            z.write(p, arc)
        z.writestr("SHA256SUMS", "\n".join(sums) + "\n")
    print(f"Created {OUT.relative_to(ROOT)} ({OUT.stat().st_size} bytes, {len(files) + 1} entries), version {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
