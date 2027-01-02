# ComfyUI 测试夹具

- `demo_i2v.api.json`：仅用 ComfyUI 核心节点（LoadImage、ImageScale、RepeatImageBatch、CreateVideo、SaveVideo）
  把首帧转成 8 帧 MP4，用于 `/history`、`/view` 与 media CLI 协议的离线/在线测试。
- `demo_i2v_last.api.json`：同上的含尾帧版本：节点 13 为 `ImageBatch(image1=首帧序列, image2=尾帧)`，
  尾帧由 `comfyui_adapter` 依据 `last_frame.create` 配置克隆的新 LoadImage 节点提供。
- `first.png` / `last.png`：192x192 品红底测试角色（首帧蓝衣、尾帧红衣 + 2px 偏移）。
- `portrait_3x4.png`：672x896 竖版角色首帧（3:4 参考图，用于分辨率映射验证）。
