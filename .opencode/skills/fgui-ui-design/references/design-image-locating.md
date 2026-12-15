# Design image in every component (locate first, reverse-place the design)

Every component root in the package carries an FGUI **design image** reference
(`designImage` + `designImageOffsetX/Y`). The design image is an **editor-only**
overlay for tracing and alignment: FGUI never publishes it and the runtime
never sees it. Do not confuse it with UI artwork `<image>` children.

```xml
<component size="705,250"
           designImage="ui://y7zuv8qofe0414"
           designImageOffsetX="-22" designImageOffsetY="-173"
           designImageAlpha="40" designImageLayer="1">
```

## 1. The rule

- **Full-screen components** (750×1334 pages/shells): use the 750×1334 screen
  design at offset `(0, 0)` (`designImageOffsetX/Y` omitted).
- **Non-full-screen components** (shared `com/` components, list items, dialog
  Window content): place the *same* design screenshot in the component and
  shift it so the component's design region lines up with the component origin.
  Do **not** leave offset `(0, 0)` on a small component — that only shows the
  top-left corner of the page design.
- **Never measure offsets by hand one component at a time.** Identify the
  element/block and where it sits in the design screenshot (using background
  subtraction, template matching, or palette/border color families), then
  reverse-place the design image from the component geometry.
- **Style**: design images are drawn on top at 40 % (`designImageAlpha="40"`,
  `designImageLayer="1"`) for newly placed components. `designImageLayer="1"`
  = above content; omit/`0` = below content. Existing hand-tuned pages keep
  their values (`CardsRoot` 66, `PageOpen` 24, `NavBar` 12, `LevelBar` 44,
  `PackThumb` below content).
- Every component registered in `package.xml` must have `designImage`
  (`validate_package.py` enforces this; it must resolve to an image resource).

## 2. Reverse-location formula

The design image's top-left pixel `(0, 0)` is drawn at local `(offsetX,
offsetY)`; equivalently, local `(0, 0)` of the component maps to design point

```text
design_origin = (-offsetX, -offsetY)
```

Align a component's local box with the detected design box:

```text
offsetX = local_box_center_x - design_box_center_x
offsetY = local_box_center_y - design_box_center_y
```

- **Centre alignment** (`local_box` defaults to the component's own `size`) is
  used for panels / blocks. It is stable when the component and the design
  footprint have slightly different sizes or when a 9-slice panel is resized
  (the design element ends up centred inside the component instead of pinned
  to a corner).
- For exact-size images (icons, badges, title bars, grips) the local box can be
  a child loader/image box; centre alignment then equals top-left alignment.
- For a child that has no independent design footprint, derive it from the
  parent's already resolved design origin:

```text
child_design_origin = parent_design_origin + child_local_xy
child_offset        = -child_design_origin
```

  (Cards examples: `AchievementProgress` inside `AchievementItem` at `(110,84)`;
  `exp_step` inside `LevelBar` at `(119,9)`.)

## 3. How to identify the element and its design position

Three detectors cover the designs in `art/ui`:

### 3.1 `block` — background subtraction (large page UI blocks)

The page designs are the page's own background image (`切页/bj.jpg`,
`主界面/bj.jpg`, `拆卡界面/bj.png`) with UI blocks drawn on top. Compute the
per-pixel difference `|design - bg| > 28`, binarise on a 2× downsampled mask,
and take connected components. This returns exact bounding boxes for cards,
rows, buttons, banners, nav bars, etc., without knowing which element PNG was
used.

Examples detected in Cards:

| Screen | Detected blocks (x, y, w, h) |
| --- | --- |
| Bond | `BondItem` card `(22,172,706,252)`, faction tabs `(24,84,174,68)`, `(204,84,174,68)` |
| Collection | `CardTile` `(26,172,224,354)`, `FilterBtn` `(24,1140,88,68)`, faction tabs |
| Market | `SectionHeader` `(118,80,516,76)`, `ShopPackCard` `(28,186,216,352)` |
| Achieve | `AchievementItem` `(18,104,720,122)` etc. |
| Detail | `CardFaceBig` `(86,148,578,916)`, `PrimaryBtn` `(50,1136,288,74)` |
| Main | `PackDisplay` `(156,284,496,636)`, `TopCounter` `(660,164,76,56)`, `IconPlaque` `(12,54,74,80)` |

Use `block` when the component is a distinct page region/panel group. Filter
with simple predicates (`width > 600 and height > 200`, `y > 1100`, ...) and
sort by `(y, x)` to pick the first instance deterministically.

### 3.2 `template` — alpha-masked FFT template matching (exact assets)

For elements that appear in the design at native size and unchanged pixels
(titles, icons, badges, title bars, slider grips, close icon, nav labels, side
tab art), take the RGBA element PNG, keep pixels with `alpha >= 0.9` as a mask,
and compute masked SSD over all positions with FFT:

```text
best = argmin  Σ_{mask} (D - T)² / count(mask)
```

Lowest RMSE wins (values in Cards: `x.png` 0.6, `sc.png` 0.54, `ck.png` 0.96,
`1.png` 5.68, `db3.png` 7.96, `3.png` 8.74, `bt.png` ~51 due to title-bar
alpha/shadow — position is still correct). If the same element occurs several
times with the same RMSE (e.g. 3 slider grips), sort by `(rounded_rmse, y, x)`
and take the top-most/left-most instance.

### 3.3 `panel` — palette / color-family matching (9-slice / recolored panels)

9-slice panels are resized or recolored in the design, so template matching
fails. Use the element's **dominant opaque palette** (quantise opaque pixels to
16-step buckets, keep top colours with share ≥ 8 %) and find matching design
regions:

- `method="rgb"`: design pixel within `tol` (max channel difference) of any
  palette colour. Good for flat cream chips (`kuang.png` on Bond, tol 14).
- `method="hsv"`: convert to HSV, match hue ±`dh`, saturation ±`dsat`, value
  ±`dval` around each palette colour. Good for hue-consistent gradient/teal
  panels that shift in brightness (`anniu.png` claim/primary buttons, `db6.png`
  price pills) and tan/orange panels (`db.png` on Market).

Then choose boxes by size predicate and sort `(y, x)`.

### 3.4 `derived` — children without their own footprint

Small children (progress bars, step cells) are placed inside a detected parent;
resolve the parent's origin first, then add the child's local `(x, y)`.

## 4. Cards screen map

| Screen key | Design screenshot | Background for blocks | Image URL |
| --- | --- | --- | --- |
| Main | `主界面/拆卡界面.png` | `主界面/bj.jpg` | `ui://y7zuv8qoi000m` |
| Bond | `切页/羁绊界面.png` | `切页/bj.jpg` | `ui://y7zuv8qofe0414` |
| Collection | `切页/图鉴界面.png` | `切页/bj.jpg` | `ui://y7zuv8qoi001i` |
| Market | `切页/市场界面.png` | `切页/bj.jpg` | `ui://y7zuv8qoi001j` |
| Achieve | `切页/成就界面.png` | `切页/bj.jpg` | `ui://y7zuv8qoi001k` |
| Detail | `拆卡界面/主界面.png` | `拆卡界面/bj.png` | `ui://y7zuv8qoi002f` |
| Settings | `弹窗/设置界面.png` | — (template `弹窗/bt.png`) | `ui://y7zuv8qoi0025` |
| Gift | `弹窗/赠与界面.png` | — (template `弹窗/bt.png`) | `ui://y7zuv8qoi0026` |
| Upgrade | `升级/升级界面.jpg` | — (template `升级/3.png`) | `ui://y7zuv8qofe0415` |

Two screenshot names are swapped relative to their folders: `主界面/拆卡界面.png`
is the pack-opening home (Main), `拆卡界面/主界面.png` is the card detail
(Detail). Trust the content.

## 5. Tool: `tools/fgui_cards/design_locator.py`

The script holds an `ANCHORS` table (component → screen + detector + optional
`where` predicate + optional `local` box; no pixel coordinates) and a generic
detector library. It:

1. loads each component `size` from its XML;
2. resolves every anchor (`keep` leaves hand-authored components untouched;
   `full` = offset 0; `block` / `template` / `panel` = centre-align;
   `derived` = parent origin + local);
3. patches the component root `<component ...>` attributes
   (`designImage`, `designImageOffsetX/Y`, `designImageAlpha/Layer`);
4. syncs `UIProject/.objs/metas/y7zuv8qo/<component-id>.info` `designImages`;
5. writes a report `tools/fgui_cards/design_refs.json` with detected rect,
   origin and offset per component.

```powershell
# inspect without touching XML
py tools/fgui_cards/design_locator.py --dry-run
# apply (close open FGUI docs first; then reload in the editor)
py tools/fgui_cards/design_locator.py
py tools/fgui_cards/validate_package.py UIProject/assets/Cards
```

Workflow when adding/moving a component:

1. Add an `ANCHORS[name]` entry: screen + detector + footprint filter, or
   `derived` from its parent. Never type a design offset by hand.
2. Run `--dry-run`, check the detected `rect` / `origin`; adjust the filter if a
   different instance was picked (use `index` or a `where` predicate).
3. Run for real, reload FGUI, open the component and confirm the overlay lines
   up with the built content. The preview (`screenshot target=preview`) never
   shows design images — only the editor canvas does.
4. Re-run after changing component `size` or design screenshots so offsets stay
   in sync.

The canonical copy of the script lives at
`.opencode/skills/fgui-ui-design/scripts/design_locator.py` as well; keep both
in sync. `validate_package.py` fails when a component has no `designImage` or
its URL does not resolve to an image.
