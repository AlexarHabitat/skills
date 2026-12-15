---
name: threejs-pbr
description: Build WebGL2 Three.js scenes with physically based materials, HDR environment lighting, tone mapping and shadow optimization. Use when implementing PBR rendering, material tuning or lighting performance for Three.js games.
license: MIT
---

# Three.js WebGL2 PBR

1. Use `MeshStandardMaterial` or `MeshPhysicalMaterial`; never mix legacy Phong materials in a PBR pipeline.
2. Generate an environment map with `PMREMGenerator` from an HDR/EXR source and assign `scene.environment`.
3. Set `renderer.toneMapping = ACESFilmicToneMapping` and `renderer.outputColorSpace = SRGBColorSpace`.
4. Keep shadow map size <= 2048 on mobile and reuse one directional light for key lighting.
5. Verify: draw calls stay under budget and no shader compilation warnings appear in console.

## References
- references/checklist.md
