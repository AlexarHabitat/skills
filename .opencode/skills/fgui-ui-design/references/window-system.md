# FairyGUI Window system (Cocos / fairygui-cc)

Official manual: <https://fairygui.com/docs/editor/window/>
API: <https://fairygui.com/docs/api/FairyGUI.Window/>
Source used by this project: `fairygui-cc` `Window.ts` / `GRoot.ts`
(`fairygui/FairyGUI-cocoscreator`, ccc3.0 branch).

## 1. Mental model

**Window = content component + runtime window management API.**

There is **no `extention="Window"`** in the editor. A window's content is an
ordinary exported component; the `fgui.Window` class wraps it and adds:

- show / hide lifecycle (`onInit`, `doShowAnimation`, `onShown`,
  `doHideAnimation`, `hideImmediately`, `onHide`);
- stacking and click-to-front (`bringToFront`, `isTop`,
  `GRoot.getTopWindow()`);
- modal blocking and the dim layer (`win.modal = true`, GRoot's
  `_modalLayer`, `UIConfig.modalLayerColor`);
- title-bar drag (`dragArea`);
- automatic close (`closeButton`);
- modal-wait lock (`showModalWait` / `closeModalWait` + `contentArea`);
- centering, clamping into `GRoot`, `toggleStatus`, `closeAllWindows`.

Do **not** model dialogs as a `popup` controller on the root page and do
**not** draw a full-screen dim mask inside the window content component:
the root owns pages, the Window/GRoot owns modal dialogs and the dim layer.

## 2. Required naming conventions

```
ContentComponent (exported, root size = window size, pivot 0,0)
└── frame                       direct child, component, extention="Label"
    ├── title                   Label title text (optional but conventional)
    ├── closeButton             Button (direct child of frame; Window wires click -> hide)
    ├── dragArea                Graph rect, blank/transparent, touchable; Window wires drag
    └── contentArea             Graph rect, blank; only used by ShowModalWait
```

How fairygui-cc finds them (`Window.contentPane` setter):

```ts
this._frame = this._contentPane.getChild("frame");
if (this._frame) {
    this.closeButton = this._frame.getChild("closeButton");
    this.dragArea = this._frame.getChild("dragArea");
    this.contentArea = this._frame.getChild("contentArea");
}
```

Therefore:

- `frame` **must be a direct child** of the content component and named
  exactly `frame`.
- `closeButton`, `dragArea`, `contentArea` **must be direct children** of the
  `frame` component (not nested inside a toolbar child).
- The frame is usually a **Label** extension so `title` is a real label and
  the title can be overridden per window instance (`<Label title="设置"/>`).
- `closeButton` is typically a Button component whose `icon` loader is set to
  the close image.
- `dragArea` and `contentArea` are `graph` objects with `fillColor="#00ffffff"`,
  `lineSize="0"`, `alpha="0"`. `dragArea` must be `touchable="true"`;
  `contentArea` should be `touchable="false"` so it never blocks body clicks.
- `dragArea` covers only the title bar (not the close button). `contentArea`
  covers the body **below** the title bar so `ShowModalWait` locks content
  while leaving the title bar draggable/closable.
- Body content is placed **after** the `frame` instance in the content
  component's display list, so it renders above the frame panel and
  `contentArea`.

## 3. Frame template with a 9-slice panel

One Frame template can serve several window sizes if its children use
relations. `Cards/com/Frame.xml` is the reference implementation
(base 516×600):

```xml
<component size="516,600" extention="Label">
  <displayList>
    <image id="n1" name="panel" src="i000p" fileName="ui/切页/db.png"
           xy="0,38" size="516,562">
      <relation target="" sidePair="width-width,height-height"/>
    </image>
    <image id="n2" name="titleBar" src="i001z" fileName="ui/弹窗/bt.png"
           xy="0,0" size="516,77">
      <relation target="" sidePair="width-width,top-top"/>
    </image>
    <text id="n3" name="title" xy="0,0" size="516,77" fontSize="34"
          color="#ffffff" align="center" vAlign="middle" autoSize="none"
          bold="true" strokeColor="#0a3c2c" strokeSize="2" text="标题">
      <relation target="" sidePair="width-width,top-top"/>
    </text>
    <graph id="n4" name="dragArea" xy="0,0" size="400,77" type="rect"
           fillColor="#00ffffff" lineSize="0" alpha="0" touchable="true"/>
    <component id="n5" name="closeButton" src="c000k" fileName="com/CloseBtn.xml"
               xy="462,14" size="48,48">
      <relation target="" sidePair="right-right,top-top"/>
      <Button icon="ui://y7zuv8qoi0024"/>
    </component>
    <graph id="n6" name="contentArea" xy="0,77" size="516,523" type="rect"
           fillColor="#00ffffff" lineSize="0" alpha="0" touchable="false">
      <relation target="" sidePair="width-width,height-height"/>
    </graph>
  </displayList>
  <Label/>
</component>
```

Resizing the Frame instance (e.g. `size="516,900"` or `size="550,620"`)
stretches panel/contentArea/titleBar and keeps closeButton pinned to the
top-right through relations.

## 4. Content component skeleton

```xml
<component size="516,600">
  <displayList>
    <component id="n1" name="frame" src="c000z" fileName="com/Frame.xml"
               xy="0,0" size="516,600">
      <relation target="" sidePair="width-width,height-height"/>
      <Label title="设置"/>
    </component>
    <!-- body content, relative to the frame top-left; start below y=77 -->
    <text id="n2" name="label0" xy="33,116" .../>
    <component id="n3" name="slider0" src="c000l" .../>
  </displayList>
  <transition name="show">...</transition>
  <transition name="close">...</transition>
</component>
```

Rules:

- Root size = window size (the `Window.contentPane` setter does
  `this.setSize(contentPane.width, contentPane.height)`).
- Root pivot stays default `0,0`; do **not** use `pivot="0.5,0.5"` on a
  Window content component.
- No `mask` graph, no `titleBar`/`btnClose` duplicates: all chrome is in
  `frame`.
- `frame` is the first child; body elements follow it.
- To resize a child **component instance** as a whole, use `scale`, not
  `size`: setting `size` on an instance does not scale its internally
  positioned children unless those children have relations. Example:
  `CardFaceBig` is native 600×880; in GiftWnd it is placed at `(78,150)`
  with `scale="0.6,0.6"` giving 360×528, so it fits the 516-wide window.

## 5. Runtime usage (Cocos / fairygui-cc, camelCase)

```ts
import * as fgui from "fairygui-cc";

class SettingsWindow extends fgui.Window {
    constructor() {
        super();
        this.modal = true;          // GRoot draws the dim layer
    }

    protected onInit(): void {
        const pane = fgui.UIPackage.createObject("Cards", "SettingsWnd").asCom;
        this.contentPane = pane;    // finds frame/closeButton/dragArea/contentArea
        (this.frame as fgui.GLabel).title = "设置"; // optional: override frame title
        this.centerOn(fgui.GRoot.inst);
    }

    protected doShowAnimation(): void {
        const t = this.contentPane.getTransition("show");
        if (!t) { this.onShown(); return; }
        // Scale from centre during the animation, then restore pivot.
        this.contentPane.setPivot(0.5, 0.5, false);
        this.contentPane.setPosition(this.contentPane.width / 2, this.contentPane.height / 2);
        t.play(() => {
            this.contentPane.setPivot(0, 0, false);
            this.contentPane.setPosition(0, 0);
            this.onShown();
        });
    }

    protected doHideAnimation(): void {
        const t = this.contentPane.getTransition("close");
        if (!t) { this.hideImmediately(); return; }
        t.play(() => this.hideImmediately()); // must call hideImmediately, not onHide()
    }
}

const win = new SettingsWindow();
win.show(); // GRoot.inst.showWindow(this), modal layer, position clamp, bring to front
```

Facts from `fairygui-cc` source that matter:

- `win.show()` → `GRoot.inst.showWindow(win)`: adds the window to GRoot,
  clamps it into root bounds, then `adjustModalLayer()` inserts GRoot's
  dim layer behind the lowest modal window. `win.showOn(root)` does the same
  on another GRoot.
- `win.hide()` only plays `doHideAnimation()` if `isShowing`; the base
  implementation calls `hideImmediately()`. Override `doHideAnimation()` for
  an animation and call `hideImmediately()` at the end — **do not call
  `onHide()` yourself**; `onDisable()` calls `onHide()` when GRoot removes
  the window.
- `onInit()` runs once, on the first show (`init()` → `_init()`), before
  `doShowAnimation()`; put contentPane creation, title, listeners there.
- `onShown()` runs after the show animation; `onHide()` runs when disabled.
- `bringToFront()` respects modal layering; clicking a window also brings it
  to front when `bringToFontOnClick` is true (note the library's spelling).
- `closeButton` click → `hide()` automatically; override `closeEventHandler`
  to intercept. `Window` already sets `closeButton.onClick(...)` and
  `dragArea.draggable = true` + `DRAG_START` → `startDrag`.
- `contentArea`: `showModalWait()` adds the `UIConfig.windowModalWaiting`
  component and layouts it to `contentArea`'s global rect; `closeModalWait()`
  removes it. If there is no `contentArea`, the whole window is locked.
- `frame`: in fairygui-cc 3.8.x `Window` has no `title` property (Unity SDK
  does); set the title through the frame Label:
  `(win.frame as fgui.GLabel).title = "..."` or override `<Label title>`
  on the frame instance in each content component.
- `GRoot.inst.closeAllWindows()`, `closeAllExceptModals()`,
  `getTopWindow()`, `hasModalWindow`, `modalWaiting` manage window stacks.
- `UIConfig.modalLayerColor` controls the dim color; set alpha to 0 to hide it.

## 6. Project usage (`Cards`)

Exported Window content components (`view/`):

| Component | Size | Controller | Frame title |
| --- | --- | --- | --- |
| `SettingsWnd` | 516×600 | — | 设置 |
| `GiftWnd` | 516×900 | `state` normal/copied | 赠与 |
| `UpgradeWnd` | 550×620 | `step` idle/upgrade/done | 品质升级 |

- `Cards/com/Frame.xml` (id `c000z`) is the shared frame template.
- `CardsRoot` has **no popup controller and no popup instances**; it only has
  `page` (拆卡/羁绊/图鉴/市场/成就) and the nav.
- Runtime helper: `assets/cards_scripts/ui/CardsWindows.ts`
  (`openCardsWindow("SettingsWnd" | "GiftWnd" | "UpgradeWnd")`,
  `closeCardsWindow`, `closeAllCardsWindows`, `CardsWindow` subclass with
  title/center/animation handling).
- `TitleBar.xml` is the old in-page title bar; it is kept only as a spare.
  New windows must use `Frame`.

## 7. Pitfalls

- Modal mask inside the content component: double dim + wrong sizing; remove
  it and let GRoot's modal layer work.
- `frame` nested inside another wrapper: Window's `getChild("frame")` won't
  find it.
- `closeButton` nested inside `frame`'s TitleBar component: Window's
  `frame.getChild("closeButton")` won't find it.
- `dragArea` with `alpha="0"` but `touchable` default false/absent: no drag.
- `contentArea` touchable or above body content: blocks interaction.
- `contentArea` covering the title bar: ShowModalWait disables close/drag.
- Resizing a Window content component with pivot 0.5,0.5: content shifts
  off-position; keep pivot 0,0 and center with `centerOn(GRoot.inst)`.
- Calling `onHide()` manually in `doHideAnimation`: use `hideImmediately()`.
- Putting `SettingsWnd` in a root `gearDisplay` popup layer instead of using
  `Window`: loses stacking, modal layer, drag, close wiring and show/hide
  lifecycle.
