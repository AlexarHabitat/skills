"""Offline preflight for a Douyin remote-manifest.json and its staged assets."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit


CODE = re.compile(r"\.(?:[cm]?[jt]sx?|wasm|wat|lua|py|glsl|wgsl|vert|frag|shader|wxs|swf)(?:\.|$)", re.I)
ACTIVE = re.compile(rb"<script\b|javascript\s*:|\bon(?:load|error|click)\s*=", re.I)


def screen_asset(key, name, path):
    for label in (key, name):
        if CODE.search(label.split("/")[-1]):
            raise ValueError("code belongs in the local package")
    with path.open("rb") as stream:
        head = stream.read(4096)
        if head.startswith(b"\0asm"):
            raise ValueError("WebAssembly belongs in the local package")
        if head.startswith((b"PK\x03\x04", b"\x1f\x8b")) or name.lower().endswith(
            (".zip", ".gz", ".br", ".7z", ".tar", ".rar")
        ):
            raise ValueError("inspect archive contents and stage unpacked static assets")
        if name.lower().endswith((".html", ".htm", ".svg", ".xml", ".xhtml")) or head.lstrip().startswith(b"<"):
            if ACTIVE.search(head + stream.read()):
                raise ValueError("active markup is not a static CDN asset")


def check(manifest, stage, export=None):
    data = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or (data.get("platform"), data.get("strategy")) != ("douyin", "remote"):
        raise ValueError("expected platform=douyin and strategy=remote")
    url = urlsplit(data.get("baseUrl") or "")
    if url.scheme != "https" or not url.hostname or not data.get("version"):
        raise ValueError("expected HTTPS baseUrl and version")
    files = data.get("files")
    if not isinstance(files, dict) or not files or not stage.is_dir():
        raise ValueError("expected nonempty files map and existing stage directory")
    total = failed = 0
    selected = {}
    for key, entry in files.items():
        try:
            if "path" in entry or "hash" in entry:
                name, digest = entry["path"], entry["hash"]
            else:
                name, digest = key, entry["sha256"]
            if not isinstance(name, str) or any(c in name for c in "\\:?#") or any(
                part in ("", ".", "..") for part in name.split("/")
            ):
                raise ValueError("invalid relative object path")
            path = (stage / name).resolve()
            if not path.is_relative_to(stage) or not path.is_file():
                raise ValueError("missing file or outside stage")
            screen_asset(key, name, path)
            size = path.stat().st_size
            if size != entry["size"]:
                raise ValueError("size mismatch")
            if not re.fullmatch("[0-9a-f]{10,64}", digest):
                raise ValueError("expected SHA-256 prefix of 10 to 64 hex digits")
            with path.open("rb") as stream:
                if not hashlib.file_digest(stream, "sha256").hexdigest().startswith(digest):
                    raise ValueError("SHA-256 mismatch")
            selected[name] = path
            total += size
        except (KeyError, OSError, ValueError, TypeError, RuntimeError) as exc:
            failed += 1
            print(f"{key!r}: {exc}", file=sys.stderr)
    if not failed and (data.get("fileCount", len(files)) != len(files)
                       or data.get("totalBytes", total) != total):
        raise ValueError("manifest totals mismatch")
    if export is not None and not failed:
        if export.resolve().is_relative_to(stage):
            raise ValueError("export outside the stage directory")
        export.mkdir(parents=True, exist_ok=False)
        for name, source in selected.items():
            target = export / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open("rb") as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
    unique_bytes = sum(p.stat().st_size for p in selected.values())
    print(f"entries={len(files)} objects={len(selected)} object_bytes={unique_bytes} failed={failed}")
    return int(bool(failed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--export", type=Path, help="copy listed objects to a new directory for CDN plan")
    args = parser.parse_args()
    try:
        sys.exit(check(args.manifest, args.stage.resolve(), args.export))
    except (ValueError, OSError, TypeError, AttributeError) as error:
        parser.error(str(error))
