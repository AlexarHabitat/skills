---
name: game-hud
description: Game HUD and UI layout for web games: health bars, minimap, menus and responsive canvas UI without DOM. 中文：游戏 HUD 界面布局、血条、小地图与菜单。
license: MIT
---

# Game HUD

1. Design HUD in safe-area coordinates; keep touch targets >= 44px.
2. Render HUD with sprites or a separate orthographic scene.
3. Update text only when values change to avoid GC.
4. Verify on small and large screens.
