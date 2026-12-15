---
name: webgpu-compute
description: WebGPU compute shaders and render pipeline for particle systems. Requires WebGPU, not WebGL2. 中文：WebGPU 计算着色器与粒子系统（不兼容 WebGL2）。
license: MIT
---

# WebGPU Compute

1. Initialize a WebGPU adapter and device.
2. Dispatch compute passes for particle simulation.
3. Render with WebGPURenderer and WGSL shaders.
4. Verify fallback is not assumed; WebGPU support is required.
