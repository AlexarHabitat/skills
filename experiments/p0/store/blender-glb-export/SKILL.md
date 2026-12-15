---
name: blender-glb-export
description: Export game-ready GLB assets from Blender with baked PBR textures, applied transforms, correct scale and optimized mesh counts. Use for Blender asset production, GLB export and mesh optimization.
license: MIT
---

# Blender GLB Export

1. Apply all transforms (`Ctrl+A`) and set units to meters before export.
2. Bake PBR textures to BaseColor / Normal / ORM and pack them into the GLB.
3. Keep triangles under the per-asset budget and name meshes consistently.
4. Export with `bpy.ops.export_scene.gltf(export_format='GLB', export_apply=True)`.
5. Verify the GLB loads in a glTF validator before adding to the project.
