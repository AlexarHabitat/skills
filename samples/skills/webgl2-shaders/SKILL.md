---
name: webgl2-shaders
description: Custom WebGL2 / GLSL shaders for Three.js effects, vertex animation and post effects without relying on external libraries. 中文：WebGL2 着色器与 GLSL 特效编写。
license: MIT
---

# WebGL2 Shaders

1. Write GLSL ES 3.0 shaders and load them with ShaderMaterial.
2. Keep uniforms minimal; reuse one time uniform across materials.
3. Avoid dynamic branching in fragment shaders on mobile.
4. Verify with a reference screenshot and frame-time check.
