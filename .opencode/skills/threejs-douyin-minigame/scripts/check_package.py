"""Estimate main and combined package sizes from a clean Douyin build directory."""
import argparse
import json
from pathlib import Path
import sys

MIB = 1024 * 1024


def check(root):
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

    main = 0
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
                main += size
                largest.append((size, path.relative_to(root).as_posix()))
            else:
                sizes[group] += size
    total = main + sum(sizes.values())
    print(f"main={main}/{4*MIB} total={total}/{20*MIB} bytes")
    for path, size in sizes.items():
        print(f"subpackage {path.relative_to(root)}: {size}")
    for size, name in sorted(largest, reverse=True)[:5]:
        print(f"main {size} {name}")
    return int(main > 4*MIB or total > 20*MIB)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        sys.exit(check(args.root.resolve()))
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.error(str(exc))
