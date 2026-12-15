---
name: threejs-postfx
description: Three.js post-processing pipeline with EffectComposer, bloom, depth of field and tone mapping for cinematic look. 中文：Three.js 后期特效 Bloom 与电影感调色。
license: MIT
---

# Three.js Post-processing

1. Build an EffectComposer with RenderPass and UnrealBloomPass.
2. Enable MSAA via WebGLRenderTarget samples where supported.
3. Keep resolution <= devicePixelRatio 2 on mobile.
4. Verify visual quality and frame time.
