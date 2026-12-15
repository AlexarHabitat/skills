---
name: blender-material-bake
description: Bake PBR textures in Blender (BaseColor, Roughness, Metallic, Normal, AO) and pack ORM channels for GLB export. 中文：Blender 材质烘焙与 PBR 贴图打包。
license: MIT
---

# Blender Material Bake

1. Create a target image per channel at the required resolution.
2. Select the object, set Cycles bake type and bake.
3. Pack ORM (AO/Roughness/Metallic) into RGB channels.
4. Verify the baked maps look correct on the export mesh.
