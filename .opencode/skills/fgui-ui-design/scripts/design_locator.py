#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Locate design-screenshot elements and apply FGUI component design images.

Rather than hand-measuring component offsets, each component declares WHICH
design screen / element it is built from (an *anchor*).  This script locates
that element in the design screenshot with one of three detectors and computes
the component's ``designImage`` + ``designImageOffsetX/Y`` by aligning the
component box (or a local anchor box) with the detected element box.

Detectors
---------
* ``block``    background subtraction: design screenshot minus the page ``bj``
               background, connected components -> UI block rects.  Best for
               large page regions (cards, rows, panels, dialogs' content).
* ``template`` alpha-masked FFT template matching (native scale) for exact
               image assets (icons, badges, title bars, labels, grips).
* ``panel``    color-family matching (RGB palette or HSV gamut) for 9-slice /
               resized panels whose fill color stays in the element's palette.

Anchor kinds
------------
* ``full``    full-screen page: design image at (0, 0).
* ``block`` / ``template`` / ``panel``
               detected rect is centre-aligned with a local box (default: the
               whole component) -> offset = local_center - detected_center.
* ``derived``  reuse a parent component's design origin + local (x, y) offset
               (for small children that have no independent design footprint,
               e.g. AchievementProgress inside AchievementItem).

Existing manually authored design images (CardsRoot, PageOpen, NavBar,
LevelBar, PackThumb) are left untouched.  Run:

    py tools/fgui_cards/design_locator.py            # compute + write XML/.info
    py tools/fgui_cards/design_locator.py --dry-run  # print only
"""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "UIProject" / "assets" / "Cards"
ART = PKG / "ui"
INFO_DIR = ROOT / "UIProject" / ".objs" / "metas" / "y7zuv8qo"
REPORT = Path(__file__).resolve().parent / "design_refs.json"

# ---------------------------------------------------------------------------
# Design screens (design screenshot + page background + published image URL)
# ---------------------------------------------------------------------------

SCREENS = {
    "Main": {
        "design": "主界面/拆卡界面.png",
        "bg": "主界面/bj.jpg",
        "url": "ui://y7zuv8qoi000m",
    },
    "Bond": {
        "design": "切页/羁绊界面.png",
        "bg": "切页/bj.jpg",
        "url": "ui://y7zuv8qofe0414",
    },
    "Collection": {
        "design": "切页/图鉴界面.png",
        "bg": "切页/bj.jpg",
        "url": "ui://y7zuv8qoi001i",
    },
    "Market": {
        "design": "切页/市场界面.png",
        "bg": "切页/bj.jpg",
        "url": "ui://y7zuv8qoi001j",
    },
    "Achieve": {
        "design": "切页/成就界面.png",
        "bg": "切页/bj.jpg",
        "url": "ui://y7zuv8qoi001k",
    },
    "Detail": {
        "design": "拆卡界面/主界面.png",
        "bg": "拆卡界面/bj.png",
        "url": "ui://y7zuv8qoi002f",
    },
    "Settings": {
        "design": "弹窗/设置界面.png",
        "url": "ui://y7zuv8qoi0025",
    },
    "Gift": {
        "design": "弹窗/赠与界面.png",
        "url": "ui://y7zuv8qoi0026",
    },
    "Upgrade": {
        "design": "升级/升级界面.jpg",
        "url": "ui://y7zuv8qofe0415",
    },
}


# ---------------------------------------------------------------------------
# Image helpers: RGB/HSV, FFT template matching, color panels, bg subtraction
# ---------------------------------------------------------------------------

def _rgb2hsv(a: np.ndarray):
    a = a.astype(np.float32) / 255.0
    mx = a.max(axis=-1)
    mn = a.min(axis=-1)
    df = mx - mn
    h = np.zeros_like(mx)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = df > 1e-6
    idx = (mx == r) & m
    h[idx] = ((g[idx] - b[idx]) / df[idx]) % 6
    idx = (mx == g) & m
    h[idx] = (b[idx] - r[idx]) / df[idx] + 2
    idx = (mx == b) & m
    h[idx] = (r[idx] - g[idx]) / df[idx] + 4
    h *= 60
    s = np.where(mx > 0, df / np.maximum(mx, 1e-6), 0.0)
    return h, s, mx


def _palette_colors(path: Path, top_colors=3, min_share=0.08):
    T = np.asarray(Image.open(path).convert("RGBA"))
    a = T[:, :, 3]
    op = T[a > 200][:, :3] if (a > 200).sum() > 0 else T[a > 60][:, :3]
    if len(op) == 0:
        return []
    q = op // 16
    vals, cnt = np.unique(q, axis=0, return_counts=True)
    order = np.argsort(-cnt)[:top_colors]
    total = len(op)
    return [vals[i].astype(np.int16) * 16 + 8
            for i in order if cnt[i] / total >= min_share]


def foreground_blocks(design_path: Path, bg_path: Path, thr=28, ds=2,
                      min_area=300):
    """Background subtraction -> connected-component UI blocks."""
    D = np.asarray(Image.open(design_path).convert("RGB")).astype(np.int16)
    B = np.asarray(Image.open(bg_path).convert("RGB")).astype(np.int16)
    mask = np.abs(D - B).max(axis=2) > thr
    H, W = mask.shape
    h2, w2 = H // ds, W // ds
    m2 = mask[:h2 * ds, :w2 * ds].reshape(h2, ds, w2, ds).mean(axis=(1, 3)) > 0.35
    seen = np.zeros_like(m2, dtype=bool)
    boxes = []
    for y in range(h2):
        for x in np.where(m2[y] & ~seen[y])[0]:
            if seen[y, x]:
                continue
            dq = deque([(y, x)])
            seen[y, x] = True
            minx = maxx = x
            miny = maxy = y
            area = 0
            while dq:
                cy, cx = dq.popleft()
                area += 1
                if cx < minx:
                    minx = cx
                if cx > maxx:
                    maxx = cx
                if cy < miny:
                    miny = cy
                if cy > maxy:
                    maxy = cy
                for ny, nx in ((cy - 1, cx), (cy + 1, cx),
                               (cy, cx - 1), (cy, cx + 1)):
                    if (0 <= ny < h2 and 0 <= nx < w2
                            and m2[ny, nx] and not seen[ny, nx]):
                        seen[ny, nx] = True
                        dq.append((ny, nx))
            if area * ds * ds >= min_area:
                boxes.append((int(minx * ds), int(miny * ds),
                              int((maxx - minx + 1) * ds),
                              int((maxy - miny + 1) * ds),
                              int(area * ds * ds)))
    return boxes


class TemplateMatcher:
    """Alpha-masked SSD template matching via FFT (native scale)."""

    PAD = 600

    def __init__(self):
        self._cache = {}

    def _design_fft(self, design_path: Path):
        key = str(design_path)
        if key not in self._cache:
            D = np.asarray(Image.open(design_path).convert("RGB")).astype(np.float32)
            H, W = D.shape[:2]
            s = (H + self.PAD, W + self.PAD)
            fD = [np.fft.rfft2(D[:, :, c], s=s) for c in range(3)]
            fD2 = [np.fft.rfft2(D[:, :, c] ** 2, s=s) for c in range(3)]
            self._cache[key] = (H, W, s, fD, fD2)
        return self._cache[key]

    def match(self, design_path: Path, tmpl_path: Path, scale=1.0, topk=3):
        H, W, (FH, FW), fD, fD2 = self._design_fft(design_path)
        T0 = Image.open(tmpl_path).convert("RGBA")
        tw, th = max(1, round(T0.width * scale)), max(1, round(T0.height * scale))
        if tw > W or th > H:
            return []
        T = np.asarray(T0.resize((tw, th), Image.LANCZOS)).astype(np.float32)
        M = (T[:, :, 3] / 255.0 >= 0.9).astype(np.float32)
        if M.sum() < 16:
            M = (T[:, :, 3] > 127).astype(np.float32)
        cnt = float(M.sum())
        if cnt == 0:
            return []
        rev = lambda a: a[::-1, ::-1]
        fM = np.fft.rfft2(rev(M), s=(FH, FW))
        t2 = float((M[None, :, :] * (T[:, :, :3] ** 2).transpose(2, 0, 1)).sum())
        ssd = np.zeros((H - th + 1, W - tw + 1), dtype=np.float32)
        for c in range(3):
            fK = np.fft.rfft2(rev(M * T[:, :, c]), s=(FH, FW))
            conv = np.fft.irfft2(fD[c] * fK, s=(FH, FW))
            ssd += -2 * conv[th - 1:th - 1 + H - th + 1,
                             tw - 1:tw - 1 + W - tw + 1]
            conv2 = np.fft.irfft2(fD2[c] * fM, s=(FH, FW))
            ssd += conv2[th - 1:th - 1 + H - th + 1,
                         tw - 1:tw - 1 + W - tw + 1]
        ssd += t2
        rmse = np.sqrt(np.maximum(ssd, 0) / cnt)
        flat = rmse.ravel()
        K = min(40, len(flat) - 1)
        idx = np.argpartition(flat, K)[:K]
        cands = sorted((float(flat[i]), int(i % rmse.shape[1]),
                        int(i // rmse.shape[1])) for i in idx)
        picked = []
        for err, x, y in cands:
            if all(abs(x - p[1]) > tw * 0.4 or abs(y - p[2]) > th * 0.4
                   for p in picked):
                picked.append((round(err, 2), x, y, tw, th, round(scale, 2)))
            if len(picked) >= topk:
                break
        return picked  # [(rmse, x, y, w, h, scale)]


MATCHER = TemplateMatcher()


def panel_boxes(design_path: Path, elem_path: Path, method="rgb", tol=16,
                top_colors=3, min_share=0.08, min_frac=0.15, ds=2,
                dh=10, dsat=0.18, dval=0.18, region=None):
    """Locate a panel/button by its fill-color family (RGB palette or HSV)."""
    D = np.asarray(Image.open(design_path).convert("RGB"))
    H, W = D.shape[:2]
    cols = _palette_colors(elem_path, top_colors, min_share)
    if not cols:
        return []
    if method == "rgb":
        arr = D.astype(np.int16)
        mask = np.zeros((H, W), dtype=bool)
        for c in cols:
            mask |= np.abs(arr - c).max(axis=2) <= tol
    else:
        h, s, v = _rgb2hsv(D)
        pal = np.array(cols, dtype=np.uint8)[None, :, :]
        hc, sc, vc = _rgb2hsv(pal)
        hc, sc, vc = hc[0], sc[0], vc[0]
        mask = np.zeros((H, W), dtype=bool)
        for i in range(len(hc)):
            d = np.abs(h - hc[i])
            hd = np.minimum(d, 360 - d)
            mask |= ((hd <= dh) & (s >= sc[i] - dsat) & (s <= sc[i] + dsat)
                     & (v >= vc[i] - dval) & (v <= vc[i] + dval))
    if region:
        rx0, ry0, rx1, ry1 = region
        m = np.zeros_like(mask)
        m[ry0:ry1, rx0:rx1] = mask[ry0:ry1, rx0:rx1]
        mask = m
    h2, w2 = H // ds, W // ds
    m2 = mask[:h2 * ds, :w2 * ds].reshape(h2, ds, w2, ds).mean(axis=(1, 3)) > 0.5
    seen = np.zeros_like(m2, dtype=bool)
    ew, eh = Image.open(elem_path).size
    min_area = max(16, ew * eh * min_frac / (ds * ds))
    boxes = []
    for y in range(h2):
        for x in np.where(m2[y] & ~seen[y])[0]:
            if seen[y, x]:
                continue
            dq = deque([(y, x)])
            seen[y, x] = True
            minx = maxx = x
            miny = maxy = y
            area = 0
            while dq:
                cy, cx = dq.popleft()
                area += 1
                if cx < minx:
                    minx = cx
                if cx > maxx:
                    maxx = cx
                if cy < miny:
                    miny = cy
                if cy > maxy:
                    maxy = cy
                for ny, nx in ((cy - 1, cx), (cy + 1, cx),
                               (cy, cx - 1), (cy, cx + 1)):
                    if (0 <= ny < h2 and 0 <= nx < w2
                            and m2[ny, nx] and not seen[ny, nx]):
                        seen[ny, nx] = True
                        dq.append((ny, nx))
            if area >= min_area:
                boxes.append((int(minx * ds), int(miny * ds),
                              int((maxx - minx + 1) * ds),
                              int((maxy - miny + 1) * ds),
                              int(area * ds * ds)))
    return boxes


# ---------------------------------------------------------------------------
# Anchors: component -> design screen + how to identify its design reference
# ---------------------------------------------------------------------------
# No pixel coordinates live here: a filter says what kind of footprint the
# component has, detectors find the actual rect in the design screenshot.

def _yx(b):
    return (b[1], b[0])


ANCHORS = {
    # ---- exported full-screen pages / shells --------------------------------
    "CardsRoot": {"keep": True},          # manually authored: Main, alpha 66
    "PageOpen": {"keep": True},           # manually authored: Main, alpha 24
    "PageBond": {"screen": "Bond", "kind": "full"},
    "PageCollection": {"screen": "Collection", "kind": "full"},
    "PageMarket": {"screen": "Market", "kind": "full"},
    "PageAchievement": {"screen": "Achieve", "kind": "full"},
    "CardDetail": {"screen": "Detail", "kind": "full"},

    # ---- Window content components -----------------------------------------
    # Settings/Gift: the Frame title bar (弹窗/bt.png) is present at native size
    # in both dialogs; align the window's Frame titleBar box (0,0,516,77).
    "SettingsWnd": {
        "screen": "Settings", "kind": "template", "asset": "弹窗/bt.png",
        "local": (0, 0, 516, 77),
    },
    "GiftWnd": {
        "screen": "Gift", "kind": "template", "asset": "弹窗/bt.png",
        "local": (0, 0, 516, 77),
    },
    # Upgrade has no title bar; SR badge (3.png) in the srcRarity instance.
    "UpgradeWnd": {
        "screen": "Upgrade", "kind": "template", "asset": "升级/3.png",
        "local": (75, 230, 116, 52),
    },

    # ---- shared chrome (com/) ----------------------------------------------
    "Frame": {
        "screen": "Settings", "kind": "template", "asset": "弹窗/bt.png",
        "local": (0, 0, 516, 77),
    },
    "TitleBar": {
        "screen": "Settings", "kind": "template", "asset": "弹窗/bt.png",
        "local": (0, 0, 516, 77),
    },
    "CloseBtn": {
        "screen": "Settings", "kind": "template", "asset": "弹窗/x.png",
        "local": (8, 8, 32, 32),
    },
    "SettingSlider": {
        "screen": "Settings", "kind": "template", "asset": "弹窗/db3.png",
        "local": (288, 0, 51, 46),
    },
    "SliderGrip": {
        "screen": "Settings", "kind": "template", "asset": "弹窗/db3.png",
        "local": (0, 0, 51, 46),
    },
    "NavBar": {"keep": True},             # manually authored: Main, alpha 12
    "NavTab": {
        "screen": "Main", "kind": "template", "asset": "主界面/ck.png",
        "local": (31, 24, 68, 40),
    },
    "IconPlaque": {
        "screen": "Main", "kind": "block",
        "where": lambda b: b[0] < 100 and b[1] < 150 and b[2] < 90 and b[3] < 90,
        "pick": "yx", "index": 0,
    },
    "LevelBar": {"keep": True},           # manually authored: Main, alpha 44
    "TopCounter": {                       # force-realign existing wrong offset
        "screen": "Main", "kind": "block", "force": True,
        "where": lambda b: b[0] > 600 and b[1] < 250 and b[2] < 100 and b[3] < 70,
        "pick": "yx", "index": 0,
        "style": {"alpha": 40, "layer": 1},
    },
    "PackDisplay": {
        "screen": "Main", "kind": "block",
        "where": lambda b: b[2] > 450 and b[3] > 600,
        "pick": "yx", "index": 0,
    },
    "PackThumb": {"keep": True},          # manually authored: Main, -32,-1070
    "IconBtn": {
        "screen": "Bond", "kind": "template", "asset": "切页/zuo.png",
        "local": (0, 0, 48, 48),
    },
    "exp_step": {                         # child of LevelBar at (119, 9)
        "screen": "Main", "kind": "derived", "parent": "LevelBar",
        "local": (119, 9),
    },
    "SectionHeader": {
        "screen": "Market", "kind": "block",
        "where": lambda b: 480 <= b[2] <= 560 and 60 <= b[3] <= 90,
        "pick": "yx", "index": 0,
    },
    "PriceBtn": {
        "screen": "Market", "kind": "panel", "asset": "主界面/db6.png",
        "method": "hsv", "min_frac": 0.1,
        "where": lambda b: b[2] >= 150 and b[3] >= 40 and b[1] < 550,
        "pick": "yx", "index": 0,
    },
    "ShopPackCard": {
        "screen": "Market", "kind": "block",
        "where": lambda b: 200 <= b[2] <= 230 and 300 <= b[3] <= 370,
        "pick": "yx", "index": 0,
    },
    "FactionItem": {
        "screen": "Bond", "kind": "block",
        "where": lambda b: 160 <= b[2] <= 190 and 60 <= b[3] <= 80 and b[1] < 160,
        "pick": "yx", "index": 0,
    },
    "FactionTab": {
        "screen": "Bond", "kind": "block",
        "where": lambda b: 160 <= b[2] <= 190 and 60 <= b[3] <= 80 and b[1] < 160,
        "pick": "yx", "index": 0,
    },
    "BondTabSg": {
        "screen": "Bond", "kind": "block",
        "where": lambda b: 160 <= b[2] <= 190 and 60 <= b[3] <= 80 and b[1] < 160,
        "pick": "yx", "index": 0,
    },
    "BondTabXy": {
        "screen": "Bond", "kind": "block",
        "where": lambda b: 160 <= b[2] <= 190 and 60 <= b[3] <= 80 and b[1] < 160,
        "pick": "yx", "index": 1,
    },
    "FilterBtn": {
        "screen": "Collection", "kind": "block",
        "where": lambda b: b[1] > 1100 and 80 <= b[2] <= 100 and 60 <= b[3] <= 75,
        "pick": "yx", "index": 0,
    },
    "BondItem": {
        "screen": "Bond", "kind": "block",
        "where": lambda b: b[2] > 600 and b[3] > 200,
        "pick": "yx", "index": 0,
    },
    "MemberChip": {
        "screen": "Bond", "kind": "panel", "asset": "切页/kuang.png",
        "method": "rgb", "tol": 14, "top_colors": 3, "min_frac": 0.03,
        "where": lambda b: 60 <= b[2] <= 90 and 24 <= b[3] <= 45,
        "pick": "yx", "index": 0,
    },
    "ClaimBtn": {
        "screen": "Bond", "kind": "panel", "asset": "拆卡界面/anniu.png",
        "method": "hsv", "dh": 15, "dsat": 0.2, "dval": 0.2, "min_frac": 0.08,
        "where": lambda b: b[2] >= 150 and b[3] >= 40 and 300 <= b[1] <= 450,
        "pick": "yx", "index": 0,
    },
    "PrimaryBtn": {
        "screen": "Detail", "kind": "block",
        "where": lambda b: b[1] > 1100 and b[0] < 300
        and 250 <= b[2] <= 320 and 60 <= b[3] <= 90,
        "pick": "yx", "index": 0,
    },
    "SideTab": {
        "screen": "Detail", "kind": "template", "asset": "拆卡界面/sc.png",
        "local": (0, 0, 44, 116),
    },
    "RarityBadge": {
        "screen": "Upgrade", "kind": "template", "asset": "升级/1.png",
        "local": (0, 0, 116, 52),
    },
    "CardTile": {
        "screen": "Collection", "kind": "block",
        "where": lambda b: 200 <= b[2] <= 240 and 330 <= b[3] <= 380,
        "pick": "yx", "index": 0,
    },
    "CardFaceBig": {
        "screen": "Detail", "kind": "block",
        "where": lambda b: b[2] > 500 and b[3] > 800,
        "pick": "yx", "index": 0,
    },
    "AchievementItem": {
        "screen": "Achieve", "kind": "block",
        "where": lambda b: b[2] > 700 and 110 <= b[3] <= 130,
        "pick": "yx", "index": 0,
    },
    "AchievementProgress": {
        "screen": "Achieve", "kind": "derived", "parent": "AchievementItem",
        "local": (110, 84),
    },
}

DEFAULT_STYLE = {"alpha": 40, "layer": 1}


# ---------------------------------------------------------------------------
# Component XML / package helpers
# ---------------------------------------------------------------------------

def component_sizes(pkg: Path):
    sizes = {}
    for folder in ("view", "com"):
        for p in (pkg / folder).glob("*.xml"):
            r = ET.parse(p).getroot()
            w, h = (int(v) for v in r.get("size").split(","))
            sizes[p.stem] = (w, h, p)
    return sizes


def component_ids(pkg: Path):
    root = ET.parse(pkg / "package.xml").getroot()
    ids = {}
    for res in root.find("resources"):
        if res.tag == "component":
            ids[Path(res.get("name")).stem] = res.get("id")
    return ids


def existing_design_offset(path: Path):
    head = path.read_text(encoding="utf-8").splitlines()[1]
    r = ET.fromstring(head + "</component>") if not head.endswith("/>") else ET.fromstring(head)
    return (int(r.get("designImageOffsetX", "0")),
            int(r.get("designImageOffsetY", "0")))


def _choose(boxes, spec):
    if "where" in spec:
        boxes = [b for b in boxes if spec["where"](b)]
    pick = spec.get("pick", "yx")
    if pick == "yx":
        boxes = sorted(boxes, key=_yx)
    elif pick == "area":
        boxes = sorted(boxes, key=lambda b: -b[4])
    idx = spec.get("index", 0)
    if not boxes or idx >= len(boxes):
        return None
    return boxes[idx]


def resolve_anchors(sizes):
    """Return {name: {screen,url,offsetX,offsetY,rect,kind,style}} + kept."""
    results = {}
    origins = {}  # design origin (local 0,0 point in design coords)

    def resolve(name):
        if name in results:
            return results[name]
        spec = ANCHORS[name]
        cw, ch, path = sizes[name]
        if spec.get("keep"):
            ox, oy = existing_design_offset(path)
            r = {"kind": "keep", "keep": True, "offsetX": ox, "offsetY": oy}
            results[name] = r
            origins[name] = (-ox, -oy)
            return r
        screen = SCREENS[spec["screen"]]
        design = ART / screen["design"]
        kind = spec["kind"]
        rect = None
        if kind == "full":
            ox = oy = 0
        elif kind == "block":
            blocks = foreground_blocks(design, ART / screen["bg"])
            rect = _choose(blocks, spec)
            if rect is None:
                raise RuntimeError(f"{name}: no block matched in {screen['design']}")
        elif kind == "template":
            asset = ART / spec["asset"]
            matches = MATCHER.match(design, asset, scale=spec.get("scale", 1.0))
            if not matches:
                raise RuntimeError(f"{name}: template {spec['asset']} not found")
            # Identical instances (slider grips, repeated icons) share the same
            # RMSE; prefer the top-most/left-most occurrence so anchors are
            # deterministic.
            matches = sorted(matches, key=lambda m: (round(m[0], 1), m[2], m[1]))
            err, x, y, w, h, _ = matches[0]
            if err > spec.get("max_rmse", 70):
                raise RuntimeError(
                    f"{name}: template {spec['asset']} poor match rmse={err}")
            rect = (x, y, w, h, 0)
        elif kind == "panel":
            boxes = panel_boxes(design, ART / spec["asset"], **{
                k: v for k, v in spec.items()
                if k in ("method", "tol", "top_colors", "min_share",
                         "min_frac", "ds", "dh", "dsat", "dval", "region")})
            rect = _choose(boxes, spec)
            if rect is None:
                raise RuntimeError(
                    f"{name}: panel {spec['asset']} not found in {screen['design']}")
        elif kind == "derived":
            parent = spec["parent"]
            resolve(parent)
            px, py = origins[parent]
            dx, dy = spec["local"]
            origin = (px + dx, py + dy)
            ox, oy = -origin[0], -origin[1]
            style = dict(DEFAULT_STYLE)
            style.update(spec.get("style", {}))
            r = {"kind": "derived", "screen": spec["screen"],
                 "url": screen["url"], "design": screen["design"],
                 "offsetX": ox, "offsetY": oy,
                 "parent": parent, "local": [dx, dy], "style": style}
            results[name] = r
            origins[name] = origin
            return r
        else:
            raise ValueError(f"unknown anchor kind {kind}")

        if kind != "full":
            lx, ly, lw, lh = spec.get("local", (0, 0, cw, ch))
            bx, by, bw, bh, _ = rect
            ox = int(round((lx + lw / 2) - (bx + bw / 2)))
            oy = int(round((ly + lh / 2) - (by + bh / 2)))
        origin = (-ox, -oy)
        style = dict(DEFAULT_STYLE)
        style.update(spec.get("style", {}))
        r = {"kind": kind, "screen": spec["screen"], "url": screen["url"],
             "design": screen["design"], "offsetX": ox, "offsetY": oy,
             "rect": ([int(v) for v in rect[:4]] if rect else [0, 0, cw, ch]),
             "style": style}
        if kind == "template":
            r["asset"] = spec["asset"]
            r["rmse"] = err
        elif kind == "panel":
            r["asset"] = spec["asset"]
            r["method"] = spec.get("method", "rgb")
        elif kind == "block":
            r["method"] = "bg-diff"
        results[name] = r
        origins[name] = origin
        return r

    for n in ANCHORS:
        if n in sizes:
            resolve(n)
    return results, origins


def patch_component_xml(path: Path, info):
    lines = path.read_text(encoding="utf-8").splitlines()
    head = lines[1]
    m = re.match(r"<component\b([^>]*?)(/?)>$", head)
    if not m:
        raise RuntimeError(f"unexpected root tag in {path}: {head}")
    attrs = re.findall(r'([\w:-]+)="([^"]*)"', m.group(1))
    order = [k for k, _ in attrs]
    ad = {k: v for k, v in attrs}
    ad["designImage"] = info["url"]
    if "designImage" not in order:
        order.append("designImage")
    for key, val in (("designImageOffsetX", info["offsetX"]),
                     ("designImageOffsetY", info["offsetY"])):
        if val:
            ad[key] = str(val)
            if key not in order:
                order.append(key)
        else:
            ad.pop(key, None)
    if info.get("style"):
        ad["designImageAlpha"] = str(info["style"]["alpha"])
        ad["designImageLayer"] = str(info["style"]["layer"])
        for key in ("designImageAlpha", "designImageLayer"):
            if key not in order:
                order.append(key)
    rendered = " ".join(f'{k}="{ad[k]}"' for k in order if k in ad)
    suffix = m.group(2)
    lines[1] = f"<component {rendered}{suffix}>"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def update_info(comp_id: str, url: str):
    INFO_DIR.mkdir(parents=True, exist_ok=True)
    f = INFO_DIR / f"{comp_id}.info"
    data = {}
    if f.exists():
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data["designImages"] = [url]
    f.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")


def main(argv):
    dry = "--dry-run" in argv
    sizes = component_sizes(PKG)
    ids = component_ids(PKG)
    missing = [n for n in ANCHORS if n not in sizes]
    extra = [n for n in sizes if n not in ANCHORS]
    if missing:
        raise RuntimeError(f"anchors for unknown components: {missing}")
    if extra:
        print("WARNING: components without anchor spec:", ", ".join(sorted(extra)))
    results, origins = resolve_anchors(sizes)
    report = {}
    for name in sorted(sizes):
        if name not in results:
            continue
        info = results[name]
        cw, ch, path = sizes[name]
        origin = origins[name]
        print(f"{name:20s} {info['kind']:8s} off=({info['offsetX']:5d},"
              f"{info['offsetY']:5d}) origin=({origin[0]:5d},{origin[1]:5d})"
              + (f" rmse={info['rmse']}" if "rmse" in info else "")
              + (f" rect={info['rect']}" if "rect" in info else ""))
        report[name] = dict(info, origin=list(origin), size=[cw, ch])
        if dry or info.get("keep"):
            continue
        patch_component_xml(path, info)
        cid = ids.get(name)
        if cid:
            update_info(cid, info["url"])
    if not dry:
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
        print(f"updated {len(report)} components; report -> {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
