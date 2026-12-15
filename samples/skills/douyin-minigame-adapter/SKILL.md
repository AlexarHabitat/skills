---
name: douyin-minigame-adapter
description: Adapt a Three.js project to Douyin mini games (WebGL2, no DOM): canvas creation, asset loading, lifecycle and memory rules. 中文：抖音小游戏适配，WebGL2/无 DOM/包体与生命周期。
license: MIT
---

# Douyin Mini Game Adapter

1. Create the canvas via dt.createCanvas() instead of document.createElement.
2. Replace window/document assumptions; polyfill only what is needed.
3. Keep main package under the platform limit; lazy-load assets.
4. Verify with the platform simulator and real device.
