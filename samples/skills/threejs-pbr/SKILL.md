---
name: threejs-pbr
description: Three.js WebGL2 PBR rendering: physically based materials, HDR environment lighting, ACES tone mapping and mobile shadow optimization. 中文：Three.js 的 PBR 材质、光照、环境贴图与阴影优化。
license: MIT
---

# Three.js WebGL2 PBR

1. Use MeshStandardMaterial or MeshPhysicalMaterial; do not mix legacy Phong materials in a PBR pipeline.
2. Generate an environment map with PMREMGenerator and assign scene.environment.
3. Set renderer.toneMapping = ACESFilmicToneMapping and renderer.outputColorSpace = SRGBColorSpace.
4. Keep shadow map size <= 2048 on mobile and reuse one directional light as key light.
5. Verify: draw calls stay within budget and no shader compilation warnings appear.
