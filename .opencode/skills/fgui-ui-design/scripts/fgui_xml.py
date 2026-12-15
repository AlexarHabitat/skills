#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal FairyGUI XML building blocks (generic, no project assets baked in).

Use this when starting a new package. For the concrete Cards package see
`code/p_one_more_pack/tools/fgui_cards/build_cards.py`.

Window dialogs are ordinary exported components whose first child is a
`frame` component (Label) containing direct children `title`, `closeButton`,
`dragArea` and `contentArea`; the runtime wraps them with `fgui.Window`.
See `references/window-system.md` — there is no `extention="Window"`.

Growable rows (faction, filter, bond members, cards) are `<list>` elements;
use `hlist_node` for a horizontal single-row list. Decision rules and runtime
expansion are in `references/list-reasoning.md`.

Every component root carries a design image (`design_image=...`; editor-only,
never published). Full-screen components use offset (0, 0); non-full-screen
components reverse-place the design from a detected element/block anchor (see
`references/design-image-locating.md`).
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import quoteattr
import xml.etree.ElementTree as ET


class Node:
    def __init__(self, tag: str, **attrs):
        self.tag = tag
        self.attrs = {k: v for k, v in attrs.items() if v is not None}
        self.children: list[Node] = []

    def add(self, *nodes: "Node") -> "Node":
        self.children.extend(n for n in nodes if n is not None)
        return self

    def render(self, level: int = 0) -> str:
        pad = "  " * level
        attr = " ".join(f"{k}={quoteattr(str(v))}" for k, v in self.attrs.items())
        head = f"{pad}<{self.tag}" + (f" {attr}" if attr else "")
        if not self.children:
            return head + "/>"
        body = "\n".join(c.render(level + 1) for c in self.children)
        return f"{head}>\n{body}\n{pad}</{self.tag}>"


def rel(side="width-width,height-height", target=""):
    return Node("relation", target=target, sidePair=side)


def gear(kind, controller, pages, **extra):
    if isinstance(pages, (list, tuple)):
        pages = ",".join(map(str, pages))
    return Node(kind, controller=controller, pages=str(pages), **extra)


def controller(name, pages, selected="0", exported=False, actions=None):
    n = Node("controller", name=name, pages=pages, selected=selected)
    if exported:
        n.attrs["exported"] = "true"
    n.add(*(actions or []))
    return n


def transition_item(time, kind, start=None, end=None, duration=None,
                    ease=None, value=None):
    a = {"time": time, "type": kind, "tween": "true"}
    if value is not None:
        a["value"] = value
    else:
        a["startValue"] = start
        a["endValue"] = end
    if duration is not None:
        a["duration"] = duration
    if ease:
        a["ease"] = ease
    return Node("item", **a)


_counter = [0]


def _id():
    _counter[0] += 1
    return f"n{_counter[0]}"


def text(name, x, y, w, h, value, size=28, color="#ffffff", align="left",
         valign="top", bold=False, stroke=None, stroke_size=2,
         auto="none", single=False, leading=None, **extra):
    a = dict(id=_id(), name=name, xy=f"{x},{y}", size=f"{w},{h}",
             fontSize=size, color=color, align=align, vAlign=valign,
             autoSize=auto, text=value)
    if bold:
        a["bold"] = "true"
    if stroke:
        a.update(strokeColor=stroke, strokeSize=stroke_size)
    if single:
        a["singleLine"] = "true"
    if leading is not None:
        a["leading"] = leading
    a.update(extra)
    return Node("text", **a)


def image(name, item_id, file_name, x, y, w, h, **extra):
    a = dict(id=_id(), name=name, src=item_id, fileName=file_name,
             xy=f"{x},{y}", size=f"{w},{h}")
    a.update(extra)
    return Node("image", **a)


def graph(name, x, y, w, h, fill="#00ffffff", corner=None, line_size=0,
          line_color=None, touchable=None, kind="rect"):
    a = dict(id=_id(), name=name, xy=f"{x},{y}", size=f"{w},{h}",
             type=kind, fillColor=fill, lineSize=line_size)
    if corner is not None:
        a["corner"] = corner
    if line_color:
        a["lineColor"] = line_color
    if touchable is not None:
        a["touchable"] = touchable
    return Node("graph", **a)


def loader(name, x, y, w, h, url=None, fill="scale", align="center",
           valign="middle", show_error=False, **extra):
    a = dict(id=_id(), name=name, xy=f"{x},{y}", size=f"{w},{h}",
             align=align, vAlign=valign, fill=fill,
             showErrorSign="false" if not show_error else "true")
    if url:
        a["url"] = url
    a.update(extra)
    return Node("loader", **a)


def list_node(name, x, y, w, h, default_url, items=0, layout=None,
              overflow="scroll", line_gap=None, col_gap=None, align=None,
              margin=None, **extra):
    a = dict(id=_id(), name=name, xy=f"{x},{y}", size=f"{w},{h}",
             defaultItem=default_url, overflow=overflow)
    if layout:
        a["layout"] = layout
    if overflow == "scroll":
        a["scrollBarFlags"] = "0"
    if line_gap is not None:
        a["lineGap"] = line_gap
    if col_gap is not None:
        a["colGap"] = col_gap
    if align:
        a["align"] = align
    if margin:
        a["margin"] = margin
    a.update(extra)
    n = Node("list", **a)
    n.add(*(Node("item") for _ in range(items)))
    return n


def hlist_node(name, x, y, w, h, default_url, items=None, col_gap=0,
               selection_controller=None, **extra):
    """Horizontal single-row list (layout=row, overflow=scroll, horizontal).

    items: list of dicts for <item .../>; e.g.
      [{"icon": "ui://...a", "selectedIcon": "ui://...b"},
       {"icon": "ui://...c", "selectedIcon": "ui://...d"}]
    Viewport (w) is the visible clip width, not the content width; keep it
    sized for today's items so later items overflow and scroll. See
    references/list-reasoning.md.
    """
    a = dict(layout="row", overflow="scroll", scroll="horizontal",
             scrollBarFlags="0")
    if selection_controller:
        a.update(selectionMode="single",
                 selectionController=selection_controller)
    a.update(extra)
    n = list_node(name, x, y, w, h, default_url, items=0, col_gap=col_gap, **a)
    for item_attrs in (items if items is not None else [{}]):
        n.add(Node("item", **item_attrs))
    return n


def component(size, display_list, ctrls=None, ext=None, transitions=None,
              pivot=None, opaque=None, design_image=None, design_offset=None,
              design_alpha=40, design_layer=1, **root_attrs):
    a = {"size": f"{size[0]},{size[1]}"}
    if pivot:
        a["pivot"] = pivot
    if ext:
        a["extention"] = ext  # FGUI spelling
    if opaque is not None:
        a["opaque"] = opaque
    if design_image:
        a["designImage"] = design_image
        dx, dy = design_offset or (0, 0)
        if dx:
            a["designImageOffsetX"] = dx
        if dy:
            a["designImageOffsetY"] = dy
        if design_alpha is not None:
            a["designImageAlpha"] = design_alpha
        if design_layer is not None:
            a["designImageLayer"] = design_layer
    a.update(root_attrs)
    n = Node("component", **a)
    n.add(*(ctrls or []))
    dl = Node("displayList")
    dl.add(*display_list)
    n.add(dl)
    if ext:
        n.add(Node(ext))
    n.add(*(transitions or []))
    return n


def write_component(path: Path, root: Node):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n' + root.render() + "\n",
        encoding="utf-8")


def write_package(pkg: Path, pkg_id: str, images: list[dict],
                  components: list[dict], publish: dict | None = None):
    """images: [{id,name,path,scale9grid?}], components: [{id,name,path,exported?}]"""
    root = Node("packageDescription", id=pkg_id)
    res = Node("resources")
    for im in images:
        a = {"id": im["id"], "name": im["name"], "path": im["path"]}
        if im.get("scale9grid"):
            a.update(scale="9grid", scale9grid=im["scale9grid"])
        res.add(Node("image", **a))
    for c in components:
        a = {"id": c["id"], "name": c["name"], "path": c["path"]}
        if c.get("exported"):
            a["exported"] = "true"
        res.add(Node("component", **a))
    root.add(res)
    if publish:
        root.add(Node("publish", **publish))
    (pkg / "package.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n' + root.render() + "\n",
        encoding="utf-8")


def inspect_component(path: Path) -> dict:
    """Small helper: size, controllers, display types of a component XML."""
    root = ET.parse(path).getroot()
    out = {"size": root.get("size"), "extension": root.get("extention")}
    out["controllers"] = [
        {"name": c.get("name"), "pages": c.get("pages"),
         "selected": c.get("selected")}
        for c in root.findall("controller")]
    out["objects"] = [el.tag for el in (root.find("displayList") or [])]
    return out
