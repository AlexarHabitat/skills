# Cards package map

Package: `code/p_one_more_pack/UIProject/assets/Cards`
ID: `y7zuv8qo`
Art external: `code/p_one_more_pack/UIProject/assets/Cards/ui` → `^/art/ui`
Generator: `code/p_one_more_pack/tools/fgui_cards/build_cards.py`

## Design sources

| Folder | Design screenshot | Screen |
| --- | --- | --- |
| `art/ui/主界面` | `拆卡界面.png` | 拆卡 / pack-opening home |
| `art/ui/切页` | `图鉴界面.png` | 图鉴 / collection |
| `art/ui/切页` | `市场界面.png` | 市场 / market |
| `art/ui/切页` | `成就界面.png` | 成就 / achievements |
| `art/ui/拆卡界面` | `主界面.png` | card detail |
| `art/ui/弹窗` | `设置界面.png` | settings popup |
| `art/ui/弹窗` | `赠与界面.png` | gift popup |
| `art/ui/升级` | no screenshot | rarity upgrade popup (built from element images) |

Note: two screenshots are named after the opposite folder (`主界面/拆卡界面.png`
shows the pack-opening page, `拆卡界面/主界面.png` shows the card detail).
Trust the image content, not the filename.

## View components

| Component | Size | Controller(s) | Purpose |
| --- | --- | --- | --- |
| `CardsRoot` | 750×1334 | `page` 0拆卡/1羁绊/2图鉴/3市场/4成就; `popup` 0none/1设置/2赠与/3升级 | tab shell + popup layer |
| `PageOpen` | 750×1334 | — | pack-opening page (logo, rail, level, pack, hint, 7-pack strip) |
| `PageBond` | 750×1334 | — | placeholder 羁绊 page |
| `PageCollection` | 750×1334 | `faction` 三国/西游; `filter` 全部/重复/魏/蜀/吴/群 | 3-column card grid + filters |
| `PageMarket` | 750×1334 | — | 三国/西游 sections × 3 shop cards |
| `PageAchievement` | 750×1334 | — | 8-row trophy list |
| `CardDetail` | 750×1334 | — | big card, cost/profit/price bar, 收藏/卖出 tabs, 分享/卖出 |
| `SettingsWnd` | 750×1334 | — | modal; 音效/音乐/震动 sliders |
| `GiftWnd` | 750×1334 | `state` 0normal/1copied | modal; card preview, value, copy code |
| `UpgradeWnd` | 750×1334 | `step` 0idle/1upgrade/2done | rarity SR→XR celebration |

`CardsRoot` page order is intentionally **拆卡 first** so the editor's
first-page reset shows the main screen. Runtime code should use page names, not
indices, to switch tabs.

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
| `FactionTab` / `FilterBtn` | Button + state controller | `qy1/qy2` and `qy3/qy4`; `state` 0on/1off |
| `RarityBadge` | — | `rarity` 0n/1r/2sr/3ssr/4ur/5lr/6mr/7xr using `升级/1..8.png` |
| `CardTile` | Button | card sample loader, compact archive/stats, mini radar, `RarityBadge` |
| `CardFaceBig` | — | 600×880 card slot + archive fields + radar + stats + `RarityBadge` |
| `SideTab` / `PrimaryBtn` | Button | `sc/mc2` vertical tabs; `anniu` ribbon buttons |
| `TitleBar` / `CloseBtn` | Label / Button | popup title bar; `x` icon |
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
| `kuang.png` | spare filter plate |
| `qb/cf/wei/shu/wu/qun.png` | 全部/重复/魏/蜀/吴/群 labels |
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
| `1..8.png` | N/R/SR/SSR/UR/LR/MR/XR rarity pills |
| `jt2.png` | green upgrade arrow |
| `ty.png` | golden glow |
| `tbl.png` | “太棒了” text (spare — the view uses a text object) |
| `jt1.png`, `kuang.png`, `db.png` | spares |

### 弹窗

| Image | Role |
| --- | --- |
| `bt.png` | popup title bar (9-slice) |
| `x.png` | close icon |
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
  page  = 拆卡(0) 羁绊(1) 图鉴(2) 市场(3) 成就(4)
  popup = none(0) 设置(1) 赠与(2) 升级(3)
NavBar.tab = 羁绊(0) 图鉴(1) 拆卡(2) 市场(3) 成就(4)
LevelBar.progress = 0..10 (0 also renders the design's five filled segments)
PageCollection.faction = 三国(0) 西游(1)
PageCollection.filter  = 全部(0) 重复(1) 魏(2) 蜀(3) 吴(4) 群(5)
FactionTab.state = on(0) off(1)
FilterBtn.state  = on(0) off(1)
RarityBadge.rarity = n/r/sr/ssr/ur/lr/mr/xr
GiftWnd.state = normal(0) copied(1)
UpgradeWnd.step = idle(0) upgrade(1) done(2)
```

`CardsRoot.nav` has an instance override `controller="tab,2"` so the active
indicator sits on 拆卡 while the root page is 拆卡. `PageOpen.levelBar` has
`controller="progress,5"` so five segments are filled.

## Runtime hooks

- Root tab: `root.getController("page").selectedPage` (`拆卡` etc.).
  The bottom bar is a child component with its own `tab` controller; keep the
  two in sync. Either listen to `root.getChild("nav").getController("tab")`
  changes and set the root page, or set both pages when switching from code.
- Popup layer: `root.getController("popup").selectedPage`.
- Pack art: `pack.getChild("packArt").url = ...` or `.texture`.
- Card art: `card.getChild("cardArt").url = ...`.
- Card text: `CardFaceBig` children `archive`, `k0..k5`, `v0..v5`, `stat0..5`.
- List data: the lists use `defaultItem`; use `numItems` + `itemRenderer`, or
  add/remove items. `PageCollection.cardList` is a flow grid; `PageAchievement.list`
  is a vertical list.
- Buttons: bind to the item root (`CardTile`, `ShopPackCard`, `AchievementItem`,
  `NavTab`, `FilterBtn`, `SideTab`, `PrimaryBtn`, `PriceBtn`). They are real
  GButtons.
- Sliders: `SettingSlider` is a GSlider; set `.value`/`.max` at runtime.
- Gift copied state: set `GiftWnd.getController("state").selectedPage = "copied"`.

## Verification status

- Package XML references validated by `tools/fgui_cards/validate_package.py`
  (124 resources / 34 components).
- Editor reload + `list_components` parses all components.
- Screenshots captured for root (top/bottom), collection, market,
  achievements, card detail, settings, gift, upgrade, nav bar, card face.
- Publish: run `publish_package` and check `assets/cards/ui/Cards.bin` + atlas.
