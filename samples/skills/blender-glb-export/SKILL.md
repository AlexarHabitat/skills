---
name: blender-glb-export
description: Export game-ready GLB assets from Blender: apply transforms, bake PBR textures, pack ORM maps and validate the glTF. 中文：Blender 导出 GLB、应用变换、烘焙贴图与校验。
license: MIT
---

# Blender GLB Export

1. Apply all transforms and set unit scale to meters.
2. Bake BaseColor/Normal/ORM and pack them into the GLB.
3. Export with bpy.ops.export_scene.gltf(export_format='GLB', export_apply=True).
4. Validate with the glTF validator and check triangle budget.
