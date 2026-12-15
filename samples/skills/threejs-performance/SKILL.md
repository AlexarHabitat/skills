---
name: threejs-performance
description: Three.js performance optimization: draw call reduction, instancing, texture compression, frame-time budgeting and profiler-driven fixes. 中文：Three.js 性能优化、Draw Call 合并与帧率调优。
license: MIT
---

# Three.js Performance

1. Measure with renderer.info and a frame-time budget before changing code.
2. Merge static geometry and use InstancedMesh for repeated props.
3. Compress textures (KTX2/Basis) and cap max texture size on mobile.
4. Verify: record before/after FPS, draw calls and memory.
