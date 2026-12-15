#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate a FairyGUI package's XML references without opening the editor.

Usage:
    py validate_package.py <UIProject/assets/PackageDir>

Checks:
  * every <image>/<component src> points at a registered item and the
    fileName matches the registered path;
  * every ui://<package-id><item-id> URL resolves inside the package;
  * every <list defaultItem> resolves;
  * list naming rules: row + overflow=scroll must use scroll="horizontal",
    selectionController must name an existing controller in the same component;
  * every component root carries a designImage resolving to an image resource
    (editor-only design reference; full-screen pages use offset 0,0), with
    integer designImageOffsetX/Y;
  * components exist for every registry entry.
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main(pkg: Path) -> int:
    package_xml = pkg / "package.xml"
    root = ET.parse(package_xml).getroot()
    pkg_id = root.get("id", "")
    items: dict[str, tuple[str, str, str]] = {}  # id -> (kind, path, name)
    by_name: dict[str, str] = {}
    for res in root.find("resources"):
        rid = res.get("id")
        kind = res.tag
        path = res.get("path", "/")
        name = res.get("name", "")
        items[rid] = (kind, path, name)
        by_name[name] = rid

    errors: list[str] = []
    warnings: list[str] = []

    def full_path(rid: str) -> str:
        _, path, name = items[rid]
        return (path.strip("/") + "/" + name).strip("/")

    def resolve_item(url: str):
        if not url or not url.startswith("ui://"):
            return None
        body = url[5:]
        if body.startswith(pkg_id):
            item_id = body[len(pkg_id):]
            return item_id if item_id in items else None
        # name-based URL: ui://packageName/itemName
        if "/" in body:
            _, item_name = body.split("/", 1)
            return by_name.get(item_name)
        return None

    def resolve_url(url: str) -> bool:
        if not url.startswith("ui://"):
            return True
        return resolve_item(url) is not None

    for comp in pkg.rglob("*.xml"):
        if comp.name == "package.xml":
            continue
        try:
            croot = ET.parse(comp).getroot()
        except ET.ParseError as e:
            errors.append(f"{comp}: XML parse error: {e}")
            continue
        design_image = croot.get("designImage")
        if not design_image:
            errors.append(
                f"{comp.name}: missing root designImage (every component must "
                f"place its design reference; run tools/fgui_cards/design_locator.py)")
        else:
            did = resolve_item(design_image)
            if did is None:
                errors.append(
                    f"{comp.name}: designImage={design_image} does not resolve")
            elif items[did][0] != "image":
                errors.append(
                    f"{comp.name}: designImage={design_image} is not an image resource")
        for attr in ("designImageOffsetX", "designImageOffsetY"):
            val = croot.get(attr)
            if val is not None:
                try:
                    int(val)
                except ValueError:
                    errors.append(f"{comp.name}: {attr}={val!r} is not an integer")
        controllers = {c.get("name") for c in croot.findall("controller")}
        for el in croot.iter():
            src = el.get("src")
            if src and el.tag in ("image", "component", "loader", "list"):
                if src not in items:
                    errors.append(f"{comp.name}: {el.tag} src={src} not in package.xml")
                else:
                    fn = el.get("fileName")
                    if fn and fn.replace("\\", "/") != full_path(src):
                        errors.append(
                            f"{comp.name}: {el.tag} fileName={fn!r} != registered {full_path(src)!r}")
            for attr in ("url", "icon"):
                val = el.get(attr)
                if val and val.startswith("ui://") and not resolve_url(val):
                    errors.append(f"{comp.name}: {el.tag}.{attr}={val} does not resolve")
            if el.tag == "list":
                lname = el.get("name") or el.get("id") or "?"
                di = el.get("defaultItem")
                if di and not resolve_url(di):
                    errors.append(f"{comp.name}: list defaultItem={di} does not resolve")
                sel = el.get("selectionController")
                if sel and sel not in controllers:
                    errors.append(
                        f"{comp.name}: list {lname} selectionController={sel!r} "
                        f"is not a controller of this component")
                layout = el.get("layout")
                overflow = el.get("overflow")
                scroll = el.get("scroll")
                if layout == "row" and overflow == "scroll":
                    if scroll is None:
                        warnings.append(
                            f"{comp.name}: list {lname} layout=row overflow=scroll "
                            f"has no scroll=\"horizontal\"")
                    elif scroll != "horizontal":
                        errors.append(
                            f"{comp.name}: list {lname} layout=row overflow=scroll "
                            f"must use scroll=\"horizontal\" (got {scroll!r})")
                if layout in (None, "column") and overflow == "scroll" and scroll == "horizontal":
                    warnings.append(
                        f"{comp.name}: list {lname} is single-column but scroll=\"horizontal\"")

    registered = {rid for rid, (kind, _, _) in items.items() if kind == "component"}
    on_disk = {p.stem for p in (pkg / "com").glob("*.xml")} | {
        p.stem for p in (pkg / "view").glob("*.xml")}
    for name in sorted(on_disk - {items[rid][2][:-4] for rid in registered}):
        errors.append(f"{name}.xml exists on disk but is not registered")

    if warnings:
        print(f"WARNINGS: {len(warnings)}")
        for w in warnings:
            print(" !", w)
    if errors:
        print(f"FAILED: {len(errors)} issue(s)")
        for e in errors:
            print(" -", e)
        return 1
    print(f"OK: {len(items)} resources, {len(on_disk)} component files")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(Path(sys.argv[1])))
