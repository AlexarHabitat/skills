"""Check local totals and, when available, the separate Douyin entry package."""
import argparse
import json
from pathlib import Path
import sys

MIB = 1024 * 1024


def check(root, entry_bytes=None, local_bytes=None):
    config = json.loads((root / "game.json").read_text(encoding="utf-8-sig"))
    if not isinstance(config, dict) or not (root / "game.js").is_file():
        raise ValueError("expected game.json object and game.js in build root")
    if "subPackages" in config and "subpackages" in config:
        raise ValueError("ambiguous game.json subpackage declarations")
    if "subpackages" in config:
        print("Found lowercase subpackages. Confirm recognition in IDE.", file=sys.stderr)
    packages = config.get("subPackages", config.get("subpackages", []))
    if not isinstance(packages, list):
        raise ValueError("expected subPackages array")
    sizes = {}
    for entry in packages:
        rel = entry["root"]
        path = (root / rel).resolve()
        if not rel or Path(rel).is_absolute() or path == root or not path.is_relative_to(root):
            raise ValueError(f"invalid root: {rel}")
        if path.is_dir():
            if not (path / "game.js").is_file():
                raise ValueError(f"missing {rel}/game.js")
        elif not path.is_file() or path.suffix != ".js" or path == root / "game.js":
            raise ValueError(f"invalid JS subpackage: {rel}")
        if any(path.is_relative_to(p) or p.is_relative_to(path) for p in sizes):
            raise ValueError(f"overlapping subpackage: {rel}")
        sizes[path] = 0

    outside_roots = 0
    largest = []
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError(f"unexpected link: {path}")
            if path.is_dir():
                if path == root / ".dy-game-cache":
                    print("Excluded IDE .dy-game-cache", file=sys.stderr)
                else:
                    pending.append(path)
                continue
            size = path.stat().st_size
            group = next((p for p in sizes if path.is_relative_to(p)), None)
            if group is None:
                outside_roots += size
                largest.append((size, path.relative_to(root).as_posix()))
            else:
                sizes[group] += size
    raw = outside_roots + sum(sizes.values())
    if (entry_bytes is None) != (local_bytes is None):
        raise ValueError("provide both byte counts from the same package report")
    if entry_bytes is not None:
        if not 0 < entry_bytes <= local_bytes:
            raise ValueError("expected 0 < entry bytes <= local bytes")
        source = "report"
    else:
        source = "directory-estimate"
        local_bytes = raw
        if sizes:
            entry_bytes = outside_roots
    print(f"source={source} directory_bytes={raw} local_total={local_bytes}/{20*MIB} bytes")
    if entry_bytes is None:
        print("entry=unmeasured other_local=unmeasured (local total only)")
    else:
        print(f"entry={entry_bytes}/{4*MIB} other_local={local_bytes-entry_bytes} bytes")
    for path, size in sizes.items():
        print(f"directory subpackage {path.relative_to(root)}: {size}")
    for size, name in sorted(largest, reverse=True)[:5]:
        print(f"outside declared roots {size} {name}")
    return int((entry_bytes is not None and entry_bytes > 4*MIB) or local_bytes > 20*MIB)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--entry-bytes", type=int, help="entry size from IDE package report")
    parser.add_argument("--local-bytes", type=int, help="combined local size including entry from same report")
    args = parser.parse_args()
    try:
        sys.exit(check(args.root.resolve(), args.entry_bytes, args.local_bytes))
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.error(str(exc))
