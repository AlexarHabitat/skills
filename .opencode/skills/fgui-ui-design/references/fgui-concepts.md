# FairyGUI concepts used in this project

Sources (official):
- Editor manual: <https://fairygui.com/docs/editor/>
- Component: <https://fairygui.com/docs/editor/component/>
- Controller (state machine): <https://fairygui.com/docs/editor/controller/>
- Button: <https://fairygui.com/docs/editor/button/>
- List: <https://fairygui.com/docs/editor/list/>
- Scroll pane: <https://fairygui.com/docs/editor/scrollpane/>
- Publish: <https://fairygui.com/docs/editor/publish/>
- Official example project (Unity): <https://github.com/fairygui/FairyGUI-unity/tree/master/UIProject/assets>
  — `Basics` package contains `Demo_Button`, `Demo_Slider`, `Demo_ProgressBar`,
  `Demo_List`, `Demo_Controller`, `Demo_Window`, etc.
- GButton API: <https://fairygui.com/docs/api/FairyGUI.GButton/>
- Controller API: <https://fairygui.com/docs/api/FairyGUI.Controller/>

## 1. Package model

A FairyGUI **package** is a folder with `package.xml`. Every file in the folder
is a resource with a 5-character ID in this project (8-character package ID).
Resource URL:

```
ui://<package-id(8)><item-id(5)>      e.g. ui://y7zuv8qoi0008
```

`package.xml`:

```xml
<packageDescription id="y7zuv8qo">
  <resources>
    <image id="i0008" name="db5.png" path="/ui/主界面/"
           scale="9grid" scale9grid="50,20,100,40"/>
    <component id="c0003" name="NavBar.xml" path="/com/"/>
    <component id="c000y" name="CardsRoot.xml" path="/view/" exported="true"/>
  </resources>
  <publish name="" path="../assets/cards/ui" packageCount="2"
           genCode="true" codePath="../assets/cards_scripts/ui"/>
</packageDescription>
```

- `exported="true"` on a component is required for `UIPackage.CreateObject`.
- 9-slice is a property of the **image resource**, not of the instance.
- Published roots are the exported components; the editor builds the texture
  closure from them. Declaring unused images is fine; don't reference them.

## 2. Component XML

```xml
<?xml version="1.0" encoding="utf-8"?>
<component size="750,1334" pivot="0.5,0.5" opaque="false">
  <controller name="page" pages="0,拆卡,1,羁绊" selected="0" exported="true"/>
  <displayList>
    <image id="n1" name="bg" src="i0001" fileName="ui/主界面/bj.jpg"
           xy="0,0" size="750,1334">
      <relation target="" sidePair="width-width,height-height"/>
    </image>
    <loader id="n2" name="packArt" xy="170,300" size="410,620"
            align="center" vAlign="middle" fill="scale"
            url="ui://y7zuv8qoi0024"/>
    <text id="n3" name="title" xy="0,8" size="750,60" fontSize="40"
          color="#ffffff" align="center" vAlign="middle" autoSize="none"
          strokeColor="#000000" strokeSize="2" text="标题"/>
    <component id="n4" name="nav" src="c0003" fileName="com/NavBar.xml"
               xy="0,1238" size="750,96" controller="tab,2"/>
  </displayList>
  <transition name="show">
    <item time="0" type="Scale" tween="true" startValue="0,0"
          endValue="1,1" duration="12" ease="Back.Out"/>
  </transition>
</component>
```

### Root attributes

| Attribute | Meaning |
| --- | --- |
| `size="w,h"` | design size; screens are 750×1334 |
| `pivot="0.5,0.5"` | centered on its parent/GRoot (common for full-screen views) |
| `opaque="false"` | modal/popup views should let the page show behind |
| `extention="Button"` | **FGUI's spelling**; required for button behavior |
| `mask="childName"` | clip to a named graph (e.g. card icon) |
| `designImage="ui://..."` | **required** editor-only design reference image; never published. Every component must set it. |
| `designImageOffsetX/Y` | design image top-left in component-local coordinates; omit when 0. Non-full-screen components reverse-place the design (offset = local_center − design_center). |
| `designImageAlpha` | editor overlay opacity 0–100 (new placements: 40; existing hand-tuned pages keep 12–66). |
| `designImageLayer` | `1` = design drawn above content, omit/`0` = below content. |

### Design image (editor-only reference)

The design image is the full 750×1334 design screenshot shown behind/over the
component while editing. It is **not** UI artwork and is excluded from publish
(only `designImage` references it). Put it in every component:

- full-screen page/shell: design at `(0, 0)`, e.g.
  `<component size="750,1334" ... designImage="ui://...i001i" designImageAlpha="40" designImageLayer="1">`;
- non-full-screen component: identify where its content sits in the design
  screenshot (background subtraction `block`, exact-asset `template`, or
  palette/HSV `panel`) and shift the design so that region aligns:
  `designImageOffsetX = local_center_x - design_center_x`,
  `designImageOffsetY = local_center_y - design_center_y`. A child with no
  independent footprint derives `origin = parent_origin + local_xy`.
  Do not hand-measure offsets; `tools/fgui_cards/design_locator.py` computes
  them from anchors. See `references/design-image-locating.md`.
- After XML edits, sync `UIProject/.objs/metas/<packageId>/<componentId>.info`
  (`{"designImages": ["ui://..."]}`); the editor also uses it for the design
  image panel.

### Display objects

| Tag | Use | Important attributes |
| --- | --- | --- |
| `image` | static package bitmap | `src`, `fileName`, `xy`, `size`, `aspect`, `color`, `alpha` |
| `loader` | runtime-swappable bitmap | `url`, `fill`, `align`, `vAlign`, `showErrorSign` |
| `graph` | flat fill / rounded panel / hit area | `type="rect|eclipse"`, `fillColor="#AARRGGBB"`, `corner`, `lineSize`, `lineColor`, `touchable` |
| `text` | static/dynamic text | `fontSize`, `color`, `align`, `vAlign`, `autoSize`, `singleLine`, `bold`, `strokeColor`, `strokeSize`, `leading`, `ubb`, `vars`, `input`, `prompt` |
| `component` | instance of a component | `src`, `fileName`, `xy`, `size`, `scale`, `pivot`, `controller`, `grayed` |
| `list` | list/grid | `defaultItem`, `layout`, `overflow`, `lineGap`, `colGap`, `align`, `margin`, `scrollBarFlags`, `<item/>` children |

`fillColor` is `#AARRGGBB` (alpha first). Use `#00ffffff` for transparent hit
areas. Graph `lineSize` defaults to 0 in this project's generator; pass 2 only
when a border is wanted (panels/frames).

### Component instance extension child

```xml
<component ...>
  <Button title="设置" icon="ui://y7zuv8qoi000k"
          controller="tab" page="2" selected="true"/>
  <Label title="三国" icon=" "/>
  <ProgressBar value="92" max="100"/>
  <Slider value="80" max="100"/>
</component>
```

`Button`/`Label` instance overrides only reach children named `title`/`icon`.
The local editor also serializes the controller link as
`controller="name,pageIndex"` on the `<component>` element (see
`SubGame/End.xml`); this project uses that form for preferred editor
compatibility, and the `<Button controller=... page=...>` form when a separate
local state controller is already using the component attribute.

## 3. Extensions and fixed child names

### Button (`extention="Button"`)

```xml
<component size="130,96" pivot="0.5,0.5" extention="Button">
  <controller name="button" pages="0,up,1,down,2,over,3,selectedOver"
              selected="0"/>
  <displayList>
    <graph id="n0" name="hit" xy="0,0" size="130,96"
           type="rect" fillColor="#00ffffff" lineSize="0" touchable="true"/>
    <loader id="n1" name="icon" xy="31,24" size="68,40"
            align="center" vAlign="middle" fill="scale"
            url="ui://y7zuv8qoi0004"/>
    <text id="n2" name="title" xy="0,0" size="130,96" fontSize="30"
          color="#ffffff" align="center" vAlign="middle" autoSize="none"/>
  </displayList>
  <Button mode="Radio" downEffect="none"/>
</component>
```

- Controller **must** be named `button`.
- Pages: `up`, `down`, `over`, `selectedOver`; optionally `disabled`,
  `selectedDisabled` (presence of these pages disables the automatic gray-out).
- `mode`: omitted/`Common` = normal, `Radio` = radio (stays selected),
  `Check` = toggle.
- `downEffect`: `none|dark|scale`; `downEffectValue` = 0..1.
- `title`/`icon` are the names the instance overrides look for. Any additional
  art is allowed.
- For a radio group, link all buttons to one controller + page and set
  `mode="Radio"`; the controller is the single source of truth.

### Label (`extention="Label"`)

- Child `title` (text), `icon` (loader). Instance: `<Label title="..." icon="..."/>`.
- Use for banners/section headers whose text is set per instance.

### ProgressBar (`extention="ProgressBar"`)

- Child `bar` (image with `fillMethod="hz"`), optional `bar_v`, optional `title`.
- Instance: `<ProgressBar value="92" max="100"/>`.
- Use integer/segment visuals separately when the design is segmented.

### Slider (`extention="Slider"`)

- Child `bar` (image, `fillMethod="hz"`), `bar_v` for vertical, `title`, `grip`
  (usually a Button component).
- Instance: `<Slider value="80" max="100"/>`.
- The grip's design-time position is not recalculated in every editor preview;
  the runtime applies the value. Use per-instance instances if the mockup must
  show different knob positions.

### Window content components (no `extention="Window"`)

The editor has no Window extension: **Window = exported content component +
runtime `fgui.Window`**. Conventions (full details in `window-system.md`):

- Content component size = window size, no pivot, **no full-screen mask**.
- Direct child `frame` (usually `extention="Label"`), containing direct
  children `title` (Label title), `closeButton` (Button), `dragArea` (blank
  Graph, touchable), `contentArea` (blank Graph, only for `ShowModalWait`).
- Runtime: `win.contentPane = UIPackage.createObject(pkg, comp).asCom;
  win.modal = true; win.centerOn(GRoot.inst); win.show();`
- `closeButton` click → `hide()`; `dragArea` → window drag;
  `GRoot`'s modal layer draws the dim color (`UIConfig.modalLayerColor`).
- Lifecycle: `onInit` → `doShowAnimation` → `onShown`; `doHideAnimation` →
  `hideImmediately()` → `onHide`. Never call `onHide()` manually.

## 4. Controllers and gears (the state machine)

A controller is a named list of pages. Page records are `id,name` pairs:

```xml
<controller name="page" pages="0,拆卡,1,羁绊,2,图鉴,3,市场,4,成就"
            selected="0" exported="true"/>
```

- `selected` is the page **ID**, not the index, when IDs are explicit.
  Keep IDs stable and equal to `0..n` unless there is a reason not to.
- `exported="true"` lets a parent instance override the page with
  `controller="page,2"`.
- Controller actions can play a transition or change another controller:

```xml
<controller name="step" pages="0,idle,1,upgrade,2,done" selected="0">
  <action type="play_transition" fromPage="" toPage="1"
          transition="upgrade" repeat="-1" stopOnExit="true"/>
</controller>
```

Gears connect an object property to a controller page:

| Gear | XML | Use |
| --- | --- | --- |
| Display | `<gearDisplay controller="page" pages="0,1"/>` | visibility per page |
| XY | `<gearXY controller="page" pages="0,1" values="x,y|x,y" default="x,y"/>` | position |
| Size | `<gearSize controller="page" pages="0,1" values="w,h,sx,sy|..." default="..."/>` | size/scale |
| Color | `<gearColor controller="page" pages="0,1" values="#ffffff|#bfbfbf" default="..."/>` | tint/stroke color |
| Text | `<gearText controller="page" pages="1" values="已复制" default="复制"/>` | text |
| Icon | `<gearIcon controller="page" pages="1" values="ui://..." default="ui://..."/>` | loader/image URL |

- Gear `pages` are page **IDs**.
- Gears can be placed on any display object, including a loader (`gearIcon`)
  and a text (`gearText`/`gearColor`).
- For a controller-driven tab bar: one radio button per page, each linked to
  the controller; the controller drives `gearDisplay` of the page containers
  and `gearXY` of the active indicator.
- **Editor gotcha:** opening a component resets its controllers to the first
  page. Bake the intended design look into page 0 and/or add an instance
  override `controller="name,index"`. This project verified that instance
  overrides work even when the child's own selection resets.
- A **button** can be linked to a controller (editor "连接"):
  - local instance form: `controller="tab,2"` on the `<component>`;
  - official form: `<Button controller="tab" page="2"/>`;
  - runtime: `button.relatedController = c; button.relatedPageId = c.getPageId(2)`.
  For a Radio group, all buttons link to the same controller and each points to
  its own page; selecting one deselects the others.

## 5. Relations

`<relation target="" sidePair="width-width,height-height"/>` keeps a child
anchored to its parent. Common pairs:

| Pair | Effect |
| --- | --- |
| `width-width,height-height` | stretch with parent (full-screen bg/panels) |
| `center-center,middle-middle` | keep centered |
| `left-left,top-top` | pin top-left |
| `right-right,bottom-bottom` | pin bottom-right |
| `center-center,bottom-bottom` | bottom-centered nav |
| `middle-middle,left-left` | vertically centered left rail |

`target` can be a sibling name for relative anchoring; empty = parent.
Relations are evaluated on resize; `width-width` + `height-height` is the
standard for the 750×1334 → 750×1672 adaptation.

## 6. Lists

> Decision framework, viewport math, generic-item vs variant design, runtime
> expansion and the checklist live in `list-reasoning.md`. The notes below
> are the XML-level summary.

```xml
<list id="n11" name="inventory" xy="30,1005" size="690,120"
      defaultItem="ui://y7zuv8qoc0008" overflow="visible"
      layout="flow_hz" lineGap="0" colGap="10">
  <item/>
  <item/>
</list>
```

- `defaultItem` is a component URL (`ui://`), never a file path.
- Layout values: omitted = **single column**, `row` = **single row**,
  `flow_hz` = horizontal flow/grid, `flow_vt` = vertical flow, `pagination`.
- Horizontal single-row row (tabs/filters that can grow):
  `layout="row" overflow="scroll" scroll="horizontal" scrollBarFlags="0"`,
  with a viewport sized for today's items and extra items overflowing
  horizontally. `overflow="scroll"` alone defaults to vertical scroll.
  Keep `scrollBarFlags="0"` to hide the bar; use `colGap` for item spacing,
  or a negative value to overlap.
- Generic item: name the label loader `icon` and text `title`; set them via
  `<item icon="ui://..." selectedIcon="ui://..." title="..."/>`. Do not put
  `gearIcon` on the `icon` loader when using per-item `icon`/`selectedIcon`
  (gearIcon would overwrite the item URL on state changes). Background
  `gearIcon` on the item's `button` controller is fine.
- `overflow`: `visible`, `hidden`, `scroll`; scroll panes add
  `scrollBarFlags`/`scrollBar` and allow `scrollPane` APIs at runtime.
- `selectionMode="single"` + `selectionController="filter"` (or `faction`)
  links the list selection to a controller. The selected item must be a
  `Button`; the list sets `GButton.selected`, which drives the item's
  `button` controller (down page) and any `gearDisplay`/`gearIcon`/
  `selectedIcon` inside it. Set the initial selection from code
  (`list.selectedIndex = 0`) or with an item `controllers="button,1"`
  override for the design preview.
- Items can be mixed resources:
  `<item url="ui://...c0011" icon="ui://..." controllers="button,1"/>`.
  `url` picks the item component, `icon` sets its `icon` child, `title` its
  `title` child, and `controllers` overrides controller pages. This is how
  faction tabs can share one generic item (icon/selectedIcon per item) or use
  one component variant per faction without duplicating the list.
- Use a `Button` item when the row needs a pressed/selected state; otherwise a
  plain component (e.g. `MemberChip` Label items in `BondItem.memberList`) is
  enough. `<item title="刘备"/>` sets the item's `title` text; at runtime
  `item.text`/`item.title` updates it in `itemRenderer`.
- Lists can be nested: `BondItem` is an item of `PageBond.bondList`, and its
  member chips are a horizontal `memberList` inside it. Prefer a nested list
  over fixed `member0/1/2` children whenever the inner count can vary.

## 7. Buttons: patterns used here

1. **Nav tab** — `NavTab` is a `Radio` Button with the `button` controller and
   an `icon` loader. `NavBar` links every tab to its `tab` controller and moves
   a single `anniu` active indicator with `gearXY`.
2. **Icon plaque** — `IconPlaque` is a Button with a plaque image and an `icon`
   loader; instances supply `sz/ph/sbl`.
3. **Filter/faction list item** — a `Radio` Button with the `button`
   controller; the background `loader`/label uses `gearIcon` on pages `1,3`
   (selected/down) so the list's `selected` state drives the selected art.
   Put these items in a horizontal `<list layout="row" overflow="scroll"
   scroll="horizontal">` with `selectionMode="single"` and
   `selectionController="filter"`/`faction`; add items via `numItems` +
   `itemRenderer`, `<item icon=.../>`, or mixed `<item url=.../>` resources.
   This is the preferred shape for rows that will grow; avoid fixed
   standalone button instances for faction/filter rows.
4. **Popup action** — `PrimaryBtn` is a Button with a `title` child; instances
   set `title` and optionally `gearText` for a "copied" state.
5. **Close/utility** — `CloseBtn`/`IconBtn` are Buttons with a transparent hit
   graph (lineSize 0) and an `icon` loader.

## 8. Publish

- Per-package publish settings live in `package.xml`:
  `path`, `packageCount`, `genCode`, `codePath`.
- `发布` regenerates atlases and the description; `仅发布定义` updates only the
  descriptor (fast iteration when images didn't change).
- Exported components are the roots of the publish closure. Unused images that
  are merely declared in `package.xml` should not end up in an atlas; verify.
  Root `designImage` attributes are editor-only and do not pull the 750×1334
  design screenshots into the publish closure (they are not `<image>` children
  and never appear in the runtime bin or atlas).
- Exclude test-only images through the publish "资源排除设置" if they are
  referenced but should not ship.
- After publishing, refresh Cocos AssetDB and run `npm run recompile`
  (project rule).

## 9. Editor limits worth remembering

- The MCPBridge `screenshot target=preview` uses the editor camera; it clips to
  the visible canvas viewport. Use it for strips/rows, not full-height sign-off.
- Editor overlays in screenshots: "Loader"/"List" labels, dashed text bounds,
  green component outlines. They are not runtime UI.
- A loader that failed once can keep an error sign; set
  `showErrorSign="false"` or close/reopen the document. The sign does not exist
  in the published runtime.
- `switch_controller` on the open document is the fastest way to validate
  states; `list_controllers` confirms names and page counts.
- Design images only render on the **editor canvas** (above content when
  `designImageLayer="1"`, at `designImageAlpha`%). Preview/publish never show
  them. If a component's design overlay is missing after editing XML, reload
  the project (and ensure `.objs/metas/<pkgId>/<componentId>.info` has the
  `designImages` URL) before reopening the component.
- When applying design images with `design_locator.py`, close open documents
  first: the editor caches open docs and may overwrite disk XML on save.
