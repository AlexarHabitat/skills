# List reasoning for FairyGUI

Use this before placing a repeated row in a component. The goal is not only
"make it look right today" but "keep it cheap to add the next item".

## 1. First question: list or fixed instances?

A row should be a **`<list>`** when any of these is true:

- the number of items can change later (factions, filters, cards, bonds,
  rewards, packs, achievements, ranking rows);
- the items share one structure and only their data differs;
- the row can overflow and should scroll;
- items will be selected as a radio group / have item click events;
- the data comes from config or server and is rendered in a loop.

Fixed sibling instances are fine only for a **closed, decorative set**, e.g.
the 5 fixed tabs of `NavBar` (until it becomes data-driven). Even a small row
inside one card is a list when its count or content can vary: the member chips
inside `BondItem` are `memberList`, so a bond with 4 members or a different
member set needs only data — not a new XML layout.

> Rule of thumb: **growable/variable row = list**. Do not encode such a row
> as N sibling `<component>` instances; every new item then becomes a manual
> XML edit and the scroll/selection behaviour is lost.

Cards package examples:

| Element | Shape | Why |
| --- | --- | --- |
| `PageCollection.factionList` | horizontal row list | factions can be added |
| `PageCollection.filterList` | horizontal row list | filters can be added |
| `PageBond.factionList` | horizontal row list | same faction data |
| `PageCollection.cardList` | `flow_hz` scroll grid | card count is data-driven |
| `PageBond.bondList` | vertical list | bond count is data-driven |
| `PageAchievement.list` | vertical scroll list | achievement count is data-driven |
| `PageOpen.inventory` | `flow_hz` strip | pack count is data-driven |
| `BondItem.memberList` | horizontal row list | member count varies per bond |
| `NavBar` 5 tabs | fixed bar | closed set, active indicator uses `gearXY` |

`BondItem.memberList` shows that a list can live **inside a list item**:
`BondItem` is itself the default item of `PageBond.bondList`, and its member
chips are a nested horizontal list with `defaultItem=MemberChip` and
`<item title="刘备"/>` entries. Do not replace such a nested row with fixed
`member0/1/2` components.

## 2. Pick the layout and overflow separately

| Intended arrangement | `layout` | `overflow` | `scroll` |
| --- | --- | --- | --- |
| vertical list | omitted (single column) | `scroll` or `visible` | default (vertical) |
| horizontal single row | `row` | `scroll` | `horizontal` |
| horizontal wrapping grid | `flow_hz` | `scroll` / `hidden` / `visible` | default vertical |
| vertical wrapping flow | `flow_vt` | `scroll` | default horizontal |
| pages | `pagination` | `scroll` + page mode | — |

Important:

- **Omitted `layout` means single column**, not row. A row of items without
  `layout="row"` will stack vertically.
- Horizontal sliding tabs/filters need all three:
  `layout="row"` + `overflow="scroll"` + `scroll="horizontal"`.
  `overflow="scroll"` alone defaults to vertical scroll and does nothing useful
  for a single row.
- `scrollBarFlags="0"` hides the scrollbar for a clean mobile look. If you
  omit it, a scrollbar/placeholder may appear.
- `colGap` is spacing between items in a horizontal row; `lineGap` is spacing
  between rows in a vertical/grid list. Negative gaps are allowed and are used
  to overlap filter plates (`94px` item, step `91px` → `colGap="-3"`).
- `autoItemSize` / `autoResizeItem` defaults to `true` for single column/row:
  items stretch to the list's cross-axis size. Keep the list height equal to
  the item height (`67` for `FactionItem`, `58` for `FilterBtn`) so nothing is
  distorted. Set `autoItemSize="false"` when items must keep their own size.

## 3. Viewport math: keep today's items visible, let tomorrow's scroll

The list viewport (`size="w,h"`) is the visible clip window, not the content
width. Items lay out along the main axis; any overflow becomes scrollable.

```text
factionList:  item 172, colGap 9   → 2 items = 172*2 + 9 = 353
              viewport width 354   → 2 items visible; item 3 overflows → scroll
filterList:   item 94, colGap -3   → 6 items = 94*6 + 5*(-3) = 549
              viewport width 580   → 6 items visible; item 7 → x=570..664 overflow → scroll

memberList:   item 110, colGap 8   → 3 items = 110*3 + 8*2 = 346
              viewport width 346   → 3 chips visible; item 4 overflows → horizontal scroll
```

Rules:

- Do **not** size the viewport to the content when the row is expected to
  grow; keep one item pitch of headroom / the design width, and let extra
  items overflow.
- Do **not** clip current items either: `filterList` was widened from `541`
  to `580` because the 6th filter ended at `x + 549`. A too-narrow viewport
  silently cuts the last item.
- The list's own `x,y` is its top-left on the page. Item positions are
  computed by the list: `x_i = list.x + sum(item widths + colGap)`.
- When you need to reproduce an existing hand-placed row, set `colGap` to
  `next_x - x - item_width` (negative for overlap).

## 4. Item component design

### 4.1 A selectable item must be a `Button`

`GList` selection only works on `GButton` items. The item root needs
`extention="Button"` and a controller named `button` with pages
`up/down/over/selectedOver`.

The list sets the item's `selected` state (`GList.addChildAt` sets
`changeStateOnClick = false`; the list itself handles clicks). When selected,
the button controller goes to `down` (`1`); when hovered, `selectedOver` (`3`).

Use `gearIcon`/`gearDisplay`/`gearColor` on the **item's own `button`
controller**:

```xml
<loader name="bg" ... url="qy2.png">
  <gearIcon controller="button" pages="1,3" values="qy1.png" default="qy2.png"/>
</loader>
```

Then a selected item automatically turns from beige to dark green; do not add
a private `state` controller for list items and do not set
`controller="state,..."` on instances.

### 4.2 Generic item vs item variants

Prefer one **generic** item component whenever only label/icon differ:

- Faction item (`FactionItem`): `icon` loader + `button` gear on background.
  The list item supplies both labels:
  `<item icon="brown-sgs" selectedIcon="white-sg"/>`, so selecting the item
  applies `selectedIcon` automatically. Adding a faction is just another
  `<item>` (or runtime `item.icon` / `item.selectedIcon`).
- Filter item (`FilterBtn`): one `icon` loader + `button` gear on background
  (`qy3 → qy4`). Every filter uses the same selected label; only the icon
  differs: `<item icon="qb.png"/>`, `<item icon="cf.png"/>`, etc.

Use **mixed resources** (`<item url="ui://...">`) only when items differ
structurally (not just icon/selected icon), e.g. one item has a badge, another
has a progress bar. `itemProvider` does the same at runtime.

Caution: **do not put `gearIcon` on the `icon` loader** if you intend to use
per-item `icon`/`selectedIcon` overrides. A gearIcon on the icon loader wins on
every state change and overwrites the URL set by `item.icon`. Use the Button's
built-in `icon`/`selectedIcon` pair for the label swap, and reserve `gearIcon`
for the background and other state-only visuals.

### 4.3 Naming that enables `<item>` overrides

- Name the label loader `icon` and the text `title` if the list item should
  set them through `<item icon="..." title="..."/>` / `item.icon`,
  `item.title`.
- Background gearIcon looks at controller pages `1,3` (`down`, `selectedOver`).
- A Radio/Check mode on the item Button is appropriate; the list controls
  actual selection.

## 5. Selection and controller sync

```xml
<list name="filterList" xy="24,1143" size="580,58"
      layout="row" overflow="scroll" scroll="horizontal" scrollBarFlags="0"
      colGap="-3"
      selectionMode="single"
      selectionController="filter"
      defaultItem="ui://...FilterBtn">
  <item icon="ui://...qb" controllers="button,1"/>
  <item icon="ui://...cf"/>
  ...
</list>
```

- `selectionMode="single"`: one item selected. (Omit only if selection is
  not needed; GList default is Single.)
- `selectionController="filter"`: when an item is clicked, the list selects
  it and moves the `filter` controller to the same index. Conversely, when
  the controller changes, `GList.handleControllerChanged` selects the item
  with the same index.
- Initial selection:
  - Runtime: `filterList.selectedIndex = 0` (do this after items exist / on
    page init). This selects item 0 and syncs the controller.
  - Design preview: an item `controllers="button,1"` (or the controller's
    initial page + list sync) makes the first item look selected before any
    click. Do not rely on it for runtime state.
- Click handling: use `list.onClickItem` (or bind on the item root) rather
  than creating one handler per fixed button. The list's click runs after
  selection; `list.selectedIndex` is already updated.
- `itemRenderer` is where you set data: `item.icon`, `item.selectedIcon`,
  `item.title`, child text, and child controller pages. Render item 0 as
  selected only via list selection, not by hand-toggling `button`.

## 6. Runtime expansion patterns

Small/medium lists (config arrays, dozens of items):

```ts
list.numItems = data.length;
list.itemRenderer = (index, item) => {
    const vo = data[index];
    const btn = item.asButton;
    if (vo.label) btn.icon = vo.labelUrl;
    if (vo.selectedLabel) btn.selectedIcon = vo.selectedLabelUrl;
    const title = item.getChild("title");
    if (title) title.text = vo.title;
};
list.selectedIndex = selectedIndex; // sync selection + selectionController
```

- `numItems` creates/reuses items from the pool; do not `addChild` manually
  and do not destroy items returned to the pool.
- Adding a faction/filter at runtime is purely data: set `numItems` and
  assign `item.icon` / `item.selectedIcon` in the renderer (or append to the
  data array and refresh `numItems`). No XML/component change is needed for a
  new label.
- If a new item needs a different structure, extend `itemProvider(index)`
  to return a different `ui://` component URL; that is why the list is cheap
  to extend.
- Large lists (hundreds/thousands): call `list.setVirtual()` after setting
  `itemRenderer`, `defaultItem`, and a scroll overflow. Then only assign
  `numItems`; never add/remove children. `setVirtualAndLoop()` is only valid
  for single row / single column layouts (not flow/pagination).
- `BondItem.memberList` (nested inside a `BondItem` list item) is a plain
  Label-item list: `memberList.numItems = bond.members.length;
  memberList.itemRenderer = (i, item) => { item.text = bond.members[i]; };`
  The `MemberChip` component is a Label (`title` child), so `<item title=...>`
  or `item.text` sets the member name. Use `selectionMode` only if member
  chips become selectable Buttons.
- `PageBond.bondList` uses ordinary items + separate pagination arrows for
  its 3-per-page/1/19 design. If switching to true paged data at runtime,
  either keep the vertical list and replace the items for the current page,
  or use `layout="pagination"` + `pageController` for real page snapping.
- Grid card list (`cardList`): `flow_hz` + `overflow="scroll"`, `colGap=16`,
  `lineGap=18`, `align="center"`, `defaultItem=CardTile`; set `numItems` to
  the filtered card count, renderer fills the card art/name/stats.

## 7. Checklist before committing a list

1. Is the row extendable? If yes, is it a `<list>` (not sibling buttons)?
2. Is the layout explicit (`row` for single row, omitted for column,
   `flow_hz` for grid)?
3. Does a horizontal scroll row have `overflow="scroll"` **and**
   `scroll="horizontal"`?
4. Is the viewport wide enough for current items but not equal to the full
   future content? Does item 1..N fit, and does item N+1 overflow?
5. Is `scrollBarFlags="0"` set if the bar is not in the design?
6. Is the item a `Button` with `button` controller pages `up/down/...`?
7. Does the background use `gearIcon` on `button` pages `1,3`?
8. Is the label a generic `icon` loader with per-item
   `icon`/`selectedIcon` (and no conflicting `gearIcon` on that loader)?
9. Is `selectionMode="single"` + `selectionController="<ctrl>"`
   configured, and is `selectedIndex` initialized in code?
10. Do the item names match what the renderer sets (`icon`, `title`, child
    names)? Are item URLs `ui://<pkg><item>`?
11. Are `colGap` / `lineGap` / negative gaps matching the intended pixel
    rhythm and checked against the viewport?
12. Did you test selection with a controller switch (`filter`/`faction`)
    and at least one extra item beyond the viewport?

## 8. Cards list reference

| List | Layout / overflow | Item | Viewport | Gap | Selection |
| --- | --- | --- | --- | --- | --- |
| `PageCollection.factionList` | row, scroll, horizontal | `FactionItem` | 354×67 | colGap 9 | single → `faction` |
| `PageCollection.filterList` | row, scroll, horizontal | `FilterBtn` | 580×58 | colGap −3 | single → `filter` |
| `PageBond.factionList` | row, scroll, horizontal | `FactionItem` | 354×67 | colGap 10 | single → `faction` |
| `PageCollection.cardList` | flow_hz, scroll | `CardTile` | 750×964 | colGap 16, lineGap 18 | none |
| `PageBond.bondList` | vertical (omitted), visible | `BondItem` | 690×800 | lineGap 12 | none |
| `BondItem.memberList` | row, scroll, horizontal | `MemberChip` | 346×40 | colGap 8 | none (Label items) |
| `PageAchievement.list` | vertical, scroll | `AchievementItem` | 710×1000 | lineGap 8 | none |
| `PageOpen.inventory` | flow_hz, visible | `PackThumb` | 690×120 | colGap 10 | none |

`PageCollection.filterList` intentionally uses `colGap="-3"`: each `FilterBtn`
is 94 px wide, placed on a 91 px step, reproducing the original hand-placed
filter positions. The viewport is 580 px so all six current items fit; a 7th
item starts at x=570 and scrolls.

## 9. Common mistakes

- Fixed sibling buttons for a growable faction/filter row; no horizontal
  scroll, no selection controller, every new item is an XML edit.
- `layout` omitted on a horizontal row → items stack vertically.
- `overflow="scroll"` without `scroll="horizontal"` on a row → vertical
  scroll/default, no useful horizontal sliding.
- Viewport width exactly equal to content or too narrow → no scroll or
  clipped last item.
- List item not extending `Button` → list selection does nothing.
- `selectionMode` enabled but `selectionController` missing → the page
  controller never follows the list.
- Item `controllers="button,1"` used as the only initial selection → runtime
  still needs `list.selectedIndex`.
- `gearIcon` on the label loader combined with per-item `item.icon` →
  per-item labels get overwritten on state changes.
- `AddChild` / `RemoveChild` on a virtual list → use `numItems` /
  `RefreshVirtualList`.
- `item.icon` set with a file path instead of `ui://<pkg><item>`.
