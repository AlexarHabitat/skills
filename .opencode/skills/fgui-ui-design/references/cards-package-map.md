# Cards package map

Package: `code/p_one_more_pack/UIProject/assets/Cards`
ID: `y7zuv8qo`
Art external: `code/p_one_more_pack/UIProject/assets/Cards/ui` → `^/art/ui`
Generator: `code/p_one_more_pack/tools/fgui_cards/build_cards.py` (bootstrap only;
refuses to rewrite an editor-modified `package.xml` unless `--unsafe-rebuild`)
List decision rules: `list-reasoning.md` (synced with the tables below)
Design image rules: `design-image-locating.md`

## Design sources

| Folder | Design screenshot | Screen | Screen key |
| --- | --- | --- | --- |
| `art/ui/主界面` | `拆卡界面.png` (`i000m`) | 拆卡 / pack-opening home | Main |
| `art/ui/切页` | `羁绊界面.png` (`fe0414`) | 羁绊 / bonds | Bond |
| `art/ui/切页` | `图鉴界面.png` (`i001i`) | 图鉴 / collection | Collection |
| `art/ui/切页` | `市场界面.png` (`i001j`) | 市场 / market | Market |
| `art/ui/切页` | `成就界面.png` (`i001k`) | 成就 / achievements | Achieve |
| `art/ui/拆卡界面` | `主界面.png` (`i002f`) | card detail | Detail |
| `art/ui/弹窗` | `设置界面.png` (`i0025`) | settings popup | Settings |
| `art/ui/弹窗` | `赠与界面.png` (`i0026`) | gift popup | Gift |
| `art/ui/升级` | `升级界面.jpg` (`fe0415`) | rarity upgrade popup | Upgrade |

Note: two screenshots are named after the opposite folder (`主界面/拆卡界面.png`
shows the pack-opening page, `拆卡界面/主界面.png` shows the card detail).
Trust the image content, not the filename.

## Design images in components

Every component root has `designImage` + `designImageOffsetX/Y` (editor-only,
never published), computed by `tools/fgui_cards/design_locator.py` from
`ANCHORS` (no hand-measured offsets). Full-screen pages use offset `(0,0)`.
New components use `designImageAlpha="40" designImageLayer="1"` (overlay on
top); hand-tuned existing pages keep their values. The detector per anchor is
`block` (design − page background), `template` (exact PNG), `panel` (RGB/HSV
palette) or `derived` (parent origin + local xy).

| Component | Screen | Anchor / detector | Offset (x,y) | Style |
| --- | --- | --- | --- | --- |
| `CardsRoot`, `PageOpen` | Main | kept (hand-tuned) | `0,0` | alpha 66 / 24, layer 1 |
| `PageBond` | Bond | full | `0,0` | 40, layer 1 |
| `PageCollection` | Collection | full | `0,0` | 40, layer 1 |
| `PageMarket` | Market | full | `0,0` | 40, layer 1 |
| `PageAchievement` | Achieve | full | `0,0` | 40, layer 1 |
| `CardDetail` | Detail | full | `0,0` | 40, layer 1 |
| `SettingsWnd` | Settings | template `bt.png` (frame title bar) | `-117,-398` | 40, layer 1 |
| `GiftWnd` | Gift | template `bt.png` | `-117,-272` | 40, layer 1 |
| `UpgradeWnd` | Upgrade | template `3.png` (srcRarity badge) | `1,-355` | 40, layer 1 |
| `Frame`, `TitleBar` | Settings | template `bt.png` | `-117,-398` | 40, layer 1 |
| `CloseBtn` | Settings | template `x.png` | `-568,-413` | 40, layer 1 |
| `SettingSlider` | Settings | template `db3.png` (grip) | `-252,-525` | 40, layer 1 |
| `SliderGrip` | Settings | template `db3.png` | `-540,-525` | 40, layer 1 |
| `NavBar` | Main | kept (hand-tuned) | `0,-1211` | alpha 12, layer 1 |
| `NavTab` | Main | template `ck.png` | `-308,-1216` | 40, layer 1 |
| `IconPlaque` | Main | block (rail plaque) | `-10,-52` | 40, layer 1 |
| `LevelBar` | Main | kept (hand-tuned) | `-114,-182` | alpha 44, layer 1 |
| `TopCounter` | Main | block (chest+count) | `-654,-162` | 40, layer 1 |
| `PackDisplay` | Main | block (pack region) | `-199,-292` | 40, layer 1 |
| `PackThumb` | Main | kept (hand-tuned) | `-32,-1070` | below content |
| `IconBtn` | Bond | template `zuo.png` | `-256,-1154` | 40, layer 1 |
| `exp_step` | Main | derived from `LevelBar` `(119,9)` | `-233,-191` | 40, layer 1 |
| `SectionHeader` | Market | block (header bar) | `-56,-88` | 40, layer 1 |
| `PriceBtn` | Market | panel HSV `db6.png` | `-53,-469` | 40, layer 1 |
| `ShopPackCard` | Market | block (shop card) | `-31,-227` | 40, layer 1 |
| `FactionItem` | Bond | block (faction tab 0) | `-25,-84` | 40, layer 1 |
| `FactionTab`, `BondTabSg` | Bond | block (faction tab 0) | `-25,-84` | 40, layer 1 |
| `BondTabXy` | Bond | block (faction tab 1) | `-205,-84` | 40, layer 1 |
| `FilterBtn` | Collection | block (filter 0) | `-21,-1145` | 40, layer 1 |
| `BondItem` | Bond | block (bond card 1) | `-22,-173` | 40, layer 1 |
| `MemberChip` | Bond | panel RGB `kuang.png` | `-27,-298` | 40, layer 1 |
| `ClaimBtn` | Bond | panel HSV `anniu.png` | `-439,-321` | 40, layer 1 |
| `PrimaryBtn` | Detail | block (left ribbon) | `-24,-1129` | 40, layer 1 |
| `SideTab` | Detail | template `sc.png` | `-5,-422` | 40, layer 1 |
| `RarityBadge` | Upgrade | template `1.png` | `-74,-374` | 40, layer 1 |
| `CardTile` | Collection | block (card row 1) | `-26,-205` | 40, layer 1 |
| `CardFaceBig` | Detail | block (big card) | `-75,-166` | 40, layer 1 |
| `AchievementItem` | Achieve | block (row 1) | `-24,-105` | 40, layer 1 |
| `AchievementProgress` | Achieve | derived from `AchievementItem` `(110,84)` | `-134,-189` | 40, layer 1 |

The generated report with detected rects/origins is
`tools/fgui_cards/design_refs.json`; `.objs/metas/y7zuv8qo/<id>.info` carries
the same `designImages` URL for the editor.

## View components

| Component | Size | Controller(s) | Purpose |
| --- | --- | --- | --- |
| `CardsRoot` | 750×1334 | `page` 0拆卡/1羁绊/2图鉴/3市场/4成就 | page shell only (5 pages + NavBar); **no popup layer** |
| `PageOpen` | 750×1334 | — | pack-opening page (logo, rail, level, pack, hint, 7-pack strip) |
| `PageBond` | 750×1334 | `faction` 三国/西游 | **羁绊页**: title banner, horizontal `factionList`, vertical `bondList` (3 `BondItem`), pagination arrows + `1/19` |
| `PageCollection` | 750×1334 | `faction` 三国/西游; `filter` 全部/重复/魏/蜀/吴/群 | **图鉴页**: title banner, horizontal `factionList` (row/h-scroll), 3-column `cardList`, horizontal `filterList` (row/h-scroll) |
| `PageMarket` | 750×1334 | — | 三国/西游 sections × 3 shop cards |
| `PageAchievement` | 750×1334 | — | 8-row trophy list |
| `CardDetail` | 750×1334 | — | big card, cost/profit/price bar, 收藏/卖出 tabs, 分享/卖出 |
| `SettingsWnd` | 516×600 | — | **Window content component**; 音效/音乐/震动 sliders; frame title 设置 |
| `GiftWnd` | 516×900 | `state` 0normal/1copied | **Window content component**; card preview (scaled 0.6), value, copy code; frame title 赠与 |
| `UpgradeWnd` | 550×620 | `step` 0idle/1upgrade/2done | **Window content component**; rarity SR→XR celebration; frame title 品质升级 |

`CardsRoot` page order is intentionally **拆卡 first** so the editor's
first-page reset shows the main screen. Runtime code should use page names, not
indices, to switch tabs.

`SettingsWnd` / `GiftWnd` / `UpgradeWnd` follow the FGUI `Window` convention:
they are ordinary **exported** components (no `extention="Window"`), root size
= window size, no pivot, first child is `frame` (shared `com/Frame.xml`). They
are not instantiated in `CardsRoot`; they are opened at runtime with
`fgui.Window` (`assets/cards_scripts/ui/CardsWindows.ts`).

## Shared components (`com/`)

| Component | Extension | Notes |
| --- | --- | --- |
| `NavBar` / `NavTab` | — / Button(Radio) | 5 labels `ck/tj/sc/jb/cj`, `db5` bar, `anniu` active indicator; `tab` controller |
| `IconPlaque` / `IconBtn` / `CloseBtn` | Button | left rail `sz/ph/sbl`; utility icons with transparent hit graphs |
| `LevelBar` | — | `db4` frame, `tb3` badge, 10 `tb1/tb2` segments, `th` tip; `progress` controller 0..10 |
| `TopCounter` | — | `db6` + `bx` + count |
| `PackDisplay` / `PackThumb` | — / Button | loader `packArt`; glow + `db` x123 badge |
| `SectionHeader` | Label | `qy1` 9-slice + `title` |
| `PriceBtn` / `ShopPackCard` | Button / — | `db6` price pill; `db` 9-slice card + `guang` glow + pack loader |
| `FactionTab` | Button + state controller | legacy standalone faction tab (spare; pages now use `factionList`) |
| `FactionItem` | Button(Radio) | **generic horizontal faction list item**; `button` controller drives qy2→qy1 bg; `icon` loader is set per `<item icon="brown" selectedIcon="white"/>` (e.g. `sgs`→`sg`, `sj`→`xy`). Add a faction by adding an item, no new component needed |
| `BondTabSg` / `BondTabXy` | Button(Radio) | legacy fixed-label variants for 三国 / 西游 (kept as spares; pages now use `FactionItem`) |
| `FilterBtn` | Button(Radio) | **generic horizontal filter list item**; `button` controller drives qy3→qy4 bg; `icon` loader (qb/cf/wei/shu/wu/qun) set per `<item icon>` |
| `BondItem` | — | 705×250 羁绊 card: `db` panel, title, desc, **horizontal `memberList`** (row/h-scroll, default `MemberChip`, `<item title="刘备/关羽/张飞"/>`), progressText/hint, `AchievementProgress`, `ClaimBtn`; `state` 0locked/1claimable/2claimed (gearText → 已领取) |
| `MemberChip` | Label | 110×40 member name chip (`kuang` 9-slice + title) |
| `ClaimBtn` | Button | 230×72 `anniu` 领取 button with title |
| `RarityBadge` | — | `rarity` 0n/1r/2sr/3ssr/4ur/5lr/6mr/7xr using `升级/1..8.png` |
| `CardTile` | Button | card sample loader, compact archive/stats, mini radar, `RarityBadge` |
| `CardFaceBig` | — | 600×880 card slot + archive fields + radar + stats + `RarityBadge` |
| `SideTab` / `PrimaryBtn` | Button | `sc/mc2` vertical tabs; `anniu` ribbon buttons (native 340×88) |
| `Frame` | Label | **Window frame template** (516×600 base, id `c000z`): `panel` 9-slice, `titleBar`, `title`, `dragArea`, `closeButton` (CloseBtn), `contentArea`; resized by relations in each dialog |
| `CloseBtn` | Button | `x` icon; direct child of `Frame` as `closeButton` (Window auto-wires hide) |
| `TitleBar` | Label | legacy in-page title bar; kept as spare, Window dialogs use `Frame` instead |
| `SettingSlider` / `SliderGrip` | Slider / Button | `db2` track + `qb3` bar + `db3` grip |
| `AchievementProgress` / `AchievementItem` | ProgressBar / Button | `jd2`/`jd` bar; `db` row, trophy `jb1..3`, `hei` count |

## Element-to-image map

### 主界面

| Image | Role |
| --- | --- |
| `bj.jpg` | pack-opening background |
| `logo.png` | 国王模拟器 logo |
| `db4.png` | level-bar frame (9-slice) |
| `tb3.png` | level badge (9-slice) |
| `tb1.png` / `tb2.png` | empty / filled progress segments |
| `th.png` | green “!” helper |
| `sz/ph/sbl.png` | 设置/排行/侧边栏 rail icons (label baked in) |
| `db3.png` | rail plaque (9-slice) |
| `bx.png` / `db6.png` | top pack counter chest / plaque |
| `db.png` | x123 badge |
| `db5.png` | bottom nav bar (9-slice) |
| `ck/tj/sc/jb/cj.png` | 拆卡/图鉴/市场/羁绊/成就 nav labels |
| `tb4.png` | spare quality tile (unused) |

### 切页

| Image | Role |
| --- | --- |
| `bj.jpg` | page background |
| `tj/sc/jb4/jb.png` | 图鉴/市场/羁绊/奖杯 banners |
| `qy1/qy2.png` | dark/light faction tabs (9-slice) |
| `qy3/qy4.png` | light/dark filter buttons (9-slice) |
| `kuang.png` | member chip plate (`MemberChip` bg, 9-slice) |
| `qb/cf/wei/shu/wu/qun.png` | 全部/重复/魏/蜀/吴/群 labels (white, filter list items) |
| `sg/xy.png` | 三国/西游 white labels (selected faction) |
| `sgs/sj.png` | 三国/西游 brown labels (unselected faction; editor-imported IDs fe0412/fe0413) |
| `羁绊界面.png` | 羁绊 design reference (editor-imported fe0414) — `designImage` for `PageBond`, `BondItem`, `MemberChip`, `ClaimBtn`, `FactionItem`; not in publish closure |
| `zz.png` | cream ribbon (editor-imported fe0410; spare) |
| `db.png` | cream panel / row (9-slice) |
| `kuang2.png` | card back/frame (spare in this design) |
| `jd/jd2.png` | light/dark achievement progress bar |
| `jb1/jb2/jb3.png` | white/pink/gold trophies |
| `hei.png` | count badge |
| `guang.png` | glow behind shop packs/card |
| `db3.png`, `lq.png`, `sg/xy.png`, `you/zuo.png` | spares |

### 升级

| Image | Role |
| --- | --- |
| `升级界面.jpg` | upgrade popup design reference (editor-imported fe0415; `designImage` for `UpgradeWnd`, `RarityBadge`) |
| `1..8.png` | N/R/SR/SSR/UR/LR/MR/XR rarity pills |
| `jt2.png` | green upgrade arrow |
| `ty.png` | golden glow |
| `tbl.png` | “太棒了” image (`UpgradeWnd.step=done`) |
| `jt1.png`, `kuang.png`, `db.png` | spares |

### 弹窗

| Image | Role |
| --- | --- |
| `bt.png` | Window frame title bar (9-slice, used by `Frame`) |
| `x.png` | close icon (`Frame.closeButton`) |
| `db2.png` / `qb3.png` / `db3.png` | slider track / fill / knob |
| `db.png` | spare vertical ticket |

### 拆卡界面

| Image | Role |
| --- | --- |
| `bj.png` | card-detail background |
| `bt.png` | cost/profit/price bar (labels baked; overlay values) |
| `db2.png` | 收藏/卖出 vertical ribbon |
| `sc.png` / `mc2.png` | 收藏《 / 卖出》 side tabs |
| `anniu.png` | green ribbon button (9-slice) |
| `fx.png` / `mc.png` | 分享/卖出 text (spare — the view uses text) |

## Placeholder assets (`img/`)

These are **not** from `art/ui`; they are preview placeholders copied from the
game's cards bundle so the FGUI mockup is reviewable. Replace via loader at
runtime.

| File | Source |
| --- | --- |
| `card_sample.png` | `assets/cards/卡面/图.png` (resized to 480 wide) |
| `pack_sample.png` | `assets/cards/art/packs/cnRare_front.png` |
| `radar.png` | `assets/cards/art/ui/radar.png` |

The card sample has an empty cream info panel; `CardFaceBig` and `CardTile`
overlay archive/stats text and the radar. The pack sample has a baked title and
“1张” tag; `PackDisplay` adds the x123 badge.

## Controllers / state summary

```text
CardsRoot
  page  = 拆卡(0) 羁绊(1) 图鉴(2) 市场(3) 成就(4)     (no popup controller)
NavBar.tab = 羁绊(0) 图鉴(1) 拆卡(2) 市场(3) 成就(4)
LevelBar.progress = 0..10 (0 also renders the design's five filled segments)
PageBond.faction = 三国(0) 西游(1)                 -> factionList (layout=row, h-scroll)
PageBond.bondList = 3 BondItem + pagination 1/19
PageCollection.faction = 三国(0) 西游(1)          -> factionList (layout=row, h-scroll)
PageCollection.filter  = 全部(0) 重复(1) 魏(2) 蜀(3) 吴(4) 群(5) -> filterList (layout=row, h-scroll)
BondTabSg/Xy.button = up(0) down/selected(1) over(2) selectedOver(3)
FilterBtn.button    = up(0) down/selected(1) over(2) selectedOver(3)
BondItem.state = locked(0) claimable(1) claimed(2)
RarityBadge.rarity = n/r/sr/ssr/ur/lr/mr/xr
SettingsWnd : (none; Window lifecycle only)
GiftWnd.state = normal(0) copied(1)
UpgradeWnd.step = idle(0) upgrade(1) done(2)
```

`CardsRoot.nav` has an instance override `controller="tab,2"` so the active
indicator sits on 拆卡 while the root page is 拆卡. `PageOpen.levelBar` has
`controller="progress,5"` so five segments are filled.

## Frame / Window conventions in Cards

```text
com/Frame.xml                 (Label, 516×600 base, id c000z)
├── panel         切页/db.png 9-slice, y=38, grows with height (relations)
├── titleBar      弹窗/bt.png 9-slice, top, grows with width
├── title         Label title text (instance <Label title="..."/>)
├── dragArea      transparent graph, 400×77, touchable, title-bar drag region
├── closeButton   CloseBtn (48×48), pinned right-right/top-top; Window wires hide()
└── contentArea   transparent graph y=77..bottom, touchable=false; ShowModalWait rect
```

Each window content places `frame` first and sizes it to the window:
`SettingsWnd` 516×600, `GiftWnd` 516×900, `UpgradeWnd` 550×620. No full-screen
mask is drawn in these components — `win.modal = true` makes GRoot insert its
modal layer behind the window.

## Runtime hooks

- Root tab: `root.getController("page").selectedPage` (`拆卡` etc.).
  The bottom bar is a child component with its own `tab` controller; keep the
  two in sync. Either listen to `root.getChild("nav").getController("tab")`
  changes and set the root page, or set both pages when switching from code.
- Dialogs (Window): `import { openCardsWindow } from "../ui/CardsWindows";`
  `openCardsWindow("SettingsWnd" | "GiftWnd" | "UpgradeWnd")`;
  `closeCardsWindow(id)`, `closeAllCardsWindows()`, `getCardsWindow(id)`.
  `CardsWindow` subclasses `fgui.Window`, creates the content in `onInit`,
  sets the frame title, centers on `GRoot.inst`, drives `show`/`close`
  transitions, and calls `onShown` / `hideImmediately` correctly.
- Window internals: `win.frame` is `com/Frame.xml` (Label); change title via
  `(win.frame as fgui.GLabel).title`; `win.closeButton`, `win.dragArea`,
  `win.contentArea` come from the frame's direct children automatically.
- Pack art: `pack.getChild("packArt").url = ...` or `.texture`.
- Card art: `card.getChild("cardArt").url = ...`.
- Card text: `CardFaceBig` children `archive`, `k0..k5`, `v0..v5`, `stat0..5`.
- List data: the lists use `defaultItem` / `<item url/icon>`; use `numItems` +
  `itemRenderer` or add/remove items.
  - `PageBond.factionList` / `PageCollection.factionList`: horizontal single-row
    lists (`layout="row" overflow="scroll" scroll="horizontal"`), default item
    `FactionItem`; items are
    `<item icon="sgs/sj (brown)" selectedIcon="sg/xy (white)"/>`; selection
    controller `faction`. Add a faction with `numItems` + `itemRenderer`
    setting `item.icon` / `item.selectedIcon`, or with more `<item>` entries.
    Set `selectedIndex` when switching faction, or listen to selection changes.
  - `PageCollection.filterList`: horizontal single-row list, item `FilterBtn`,
    `<item icon="ui://...">` for labels; selection controller `filter`. Add a
    filter by appending an `<item icon=...>` or at runtime `numItems` +
    `itemRenderer` setting `item.icon`.
  - `PageCollection.cardList`: `flow_hz` card grid; `PageBond.bondList`: vertical
    `BondItem` list; `PageAchievement.list`: vertical `AchievementItem` list.
- Bond item: `BondItem` children `title`, `desc`, `memberList` (horizontal
  `GList`, default `MemberChip`), `progressText`, `hint`, `progress`,
  `btnClaim`; controller `state` 0 locked / 1 claimable / 2 claimed (claimed
  changes button title via `gearText`). Set text/list values from bond config
  at runtime: `memberList.numItems = members.length; itemRenderer = (i,item) =>
  item.text = members[i]`; `claim` click on `btnClaim`.
- Buttons: bind to the item root (`CardTile`, `ShopPackCard`, `AchievementItem`,
  `NavTab`, `FilterBtn`, `SideTab`, `PrimaryBtn`, `PriceBtn`). They are real
  GButtons.
- Sliders: `SettingSlider` is a GSlider; set `.value`/`.max` at runtime.
- Gift copied state: `win.contentPane.getController("state").selectedPage = "copied"`.
- List expansion: `factionList` / `filterList` are generic item lists. For a new
  faction/filter, append data and use `numItems` + `itemRenderer` to set
  `item.icon` / `item.selectedIcon` (see `list-reasoning.md`); then set
  `list.selectedIndex` to keep `selectionController` in sync. `bondList`,
  `cardList`, `list`, `inventory` follow the same list-reasoning table.

## Verification status

- `tools/fgui_cards/validate_package.py`: `OK: 137 resources, 42 component
  files` after adding `Frame`, the bond components, `FactionItem`, and
  editor-imported resources (`fe0410..fe0415`, `exp_step`); validator now
  enforces a resolvable root `designImage` on every component (42/42 set).
- Design images applied via `tools/fgui_cards/design_locator.py` (anchors from
  background subtraction / template matching / palette detection / derived
  parent); editor preview confirmed overlay alignment on `PageBond` and
  `BondItem`. Design images are editor-only and stay out of the publish closure.
- Editor reload + `list_components` parses all components; `CardsRoot` has
  only the `page` controller.
- Window previews verified in editor: `SettingsWnd` 516×600, `GiftWnd`
  516×900 (frame stretches; card scaled 0.6 fits), `UpgradeWnd` 550×620
  (frame stretches to 550 wide).
- 羁绊页 built from `羁绊界面.png` with `BondItem` / `MemberChip` /
  `ClaimBtn` / `FactionItem`; `PageBond` faction row, `PageCollection`
  faction/filter rows, and `BondItem.memberList` (nested inside each bond
  card) are horizontal lists (`layout="row" overflow="scroll"
  scroll="horizontal"`); `FactionItem` uses per-item `icon`/`selectedIcon`
  (brown→white labels), `MemberChip` items use `<item title="..."/>`.
- Publish: `publish_package Cards` succeeds; generated `UI_Frame.ts`,
  `UI_FactionItem.ts`, `UI_MemberChip.ts`, `UI_ClaimBtn.ts`,
  `UI_BondItem.ts`, updated `UI_PageBond.ts` / `UI_PageCollection.ts`
  (with `m_factionList` / `m_filterList` / `m_bondList`), updated
  `UI_CardsRoot.ts` (no popup), `UI_SettingsWnd.ts`, `UI_GiftWnd.ts`,
  `UI_UpgradeWnd.ts`. `UI_BondTabSg.ts`/`UI_BondTabXy.ts` remain stale
  dead files from the legacy variants (not bound in the binder).
- Runtime helper `assets/cards_scripts/ui/CardsWindows.ts` added (not yet
  compiled by Cocos in this environment).
- Editor note: the "图鉴/羁绊" title banner currently uses `qy1.png` +
  text (`titleBg` / `titleText`) because the original `tj.png`/`jb4.png`
  image IDs rendered blank in the editor preview after the artist update.
  The text/bg elements are in the published page; verify in runtime.
