# KNOWA × Animate 引擎融合审计与开发规范

更新：2026-11-30 · 上游 https://github.com/cth9191/animate · 固定 Git revision `7e5eb56feb2dd573f890e1b7b34748af43d58263`

## 来源与授权

- 源代码和 Skill：cth9191/animate；MIT License，Copyright (c) 2026 cth9191。使用与分发时保留许可证及版权声明。
- 直接阅读：README、Skill SKILL.md、craft.md、grammar/FORMATS.md、FRAME.md、styles/README.md、七个 styles 的结构、tools/build.mjs、tools/export.mjs、tools/review.mjs、示例 pieces。
- Skill 是 Claude Code 编排流程 + Canvas/JS 动画库 + Node 构建/导出/质检，不是自动生成真人演出的视频模型。
- 插件的提示词/Claude 问答流程不作为服务端生产运行时；在 KNOWA 重构成内容审校/预览/审批步骤。

## 七套画风的科普场景匹配

| 原生 style id | 中文 | 优先主题 | 直接验证 |
|---|---|---|---|
| cut-paper | 纸片故事 | 儿童生命科学、趣味科普 | 原生构建、浏览器、5秒完整 MP4 |
| crosshatch | 钢笔排线 | 机械、工程、历史 | 原生构建 |
| riso | 孔版印刷 | 复古科普、发明 | 原生构建；成片需质检 |
| sketchbook | 手绘笔记 | 实验步骤、自然观察 | 原生构建；成片需质检 |
| math | 数理动画 | 数学、物理、统计 | 原生构建 + 浏览器逐帧 |
| pixel | 像素动画 | 计算机、科技史 | 原生构建；成片需质检 |
| isometric | 等距工程 | 工程、建筑、系统架构 | 原生构建；上游仅 Demo 成熟度 |

## 架构与兼容

```
KNOWA 现有创作工作台
 -> 原有问题解答/事实来源
 -> 经过来源审核的 Storyboard V3
 -> 可选：Animate 原生程序化风格 / 原有 V3 混剪
 -> Render Free 任务服务：x-knowa-motion-token
 -> 项目 manifest + src 组装 + pinned Animate build.mjs
 -> Chromium renderFrame(t) + FFmpeg 输出 H264/AAC
 -> 现有 /api/motion/jobs/:id 状态与 /file 下载
```

- 不另建独立网站，不修改现有认证、Cloudflare KV、V2/V3 生产路径。
- `animate_bridge.py` 将 KNOWA 科普主题、5/15/30/45 时长、公众号/小红书/抖音输出比例映射到官方 Style Hooks，**不复制实现官方 kit**。
- `animate_renderer.py` 原生镜头时间轴逐帧生成；目前只开放 5 秒低资源云端预览，严格限额每小时每来源IP一次。
- `/api/motion/animate/styles` 列出七种风格及智能匹配；`/api/motion/animate/jobs` 受 Origin、密钥、配额、知识来源约束；下载沿用现有接口。
- 上游 `tools/build.mjs` 禁止在单文件 Canvas 中插入外部 URL、data URI；研究引用只保存在独立的 brief 和 manifest，不能塞入生成脚本。
- 现有 V3 的 15 秒实拍混剪走 PIL/rawRGB/FFmpeg 低内存路线；Animate 的纯程序画面暂时不能替代实拍和照片许可管理。
- 现在 Anime 样片音轨是**明确标记的本地合成测试音**，不宣称自然中文解说、逐词字幕或真正的口型。

## 上游能力的逐阶段挖掘（不得把路线当完成）

| 阶段 | 上游能力 | KNOWA 衔接 | 验收要求 | 状态 |
|---|---|---|---|---|
| A0 | 七个画风 + STYLE hooks | 选择器与智能主题匹配 | 7/7 本机构建、浏览器稳定性 | 已验7/7构建，2画风浏览器 |
| A1 | 原生 build + Canvas | 安全任务、统一 MP4 输出 | 5秒 540x720 H264/AAC 真正下载 | 已通过 |
| A2 | 8种剧情语法、morph 桥 | 按题材改变画面和叙事 | 连续转场、剧情可讲清、逐镜头故事板 | 未完成（当前只作类型推荐） |
| A3 | 导演风格样帧、参照比对 | 用户确认 2–4 样帧和全分镜 | 实际对比图、引用权审查 | 未完成 |
| A4 | 原生节奏、动态音乐、字幕 | Audio-first + 合法 TTS/用户音频 | 语音自然、音效层、口型/字幕对齐 | 未完成 |
| A5 | 工具 tile/still/review/compare | 自动测剪辑/字幕/响度/死镜头 | 实际质检报告与手机安全区截图 | 未完成 |
| A6 | 多规格独立构图 | 9:16、3:4、1:1、16:9、多平台素材 | 3种主要输出比例真视频逐规格验收 | 未完成 |
| A7 | 人物实录与 3D/Manim | KNOWA V3 + 外部引擎协作 | 音画合成实拍和解释动画 | 仅 V3 基础混剪已通过 |

## 质量指标

正式可发布的“精品科普短片”，至少需要：
- 事实来源逐镜头映射，原创表达，不误称模拟为真实实验；素材授权和人物肖像逐项检查。
- 分镜可解释、主题相关，不只是循环三个原色圆球和标题。
- 3秒以内有新信息或有效镜头动作，重要科学概念必须有可理解的过程/因果图解。
- 播放器内实际检查动画流畅、镜头衔接、观众识读、字幕安全区、中文播音准确。
- 逐镜头封面图/审校意见 + 统一 ffprobe、画面哈希、音量 LUFS、故障恢复日志。
- 不未经许可购买实例或调用收费语音服务。

## 真实验收记录

- Docker build `KNOWA_ANIMATE_BRIDGE_SMOKE_PASS`：7/7 官方风格原生构建；cut-paper 与 math 浏览器帧差异和重复帧确定性通过。
- Docker build `KNOWA_ANIMATE_MP4_SMOKE_PASS`：5秒 cut-paper / 540×720 / 12fps / H264+AAC。
- 线上 Render `knowa-motion-render-p0.3` + KNOWA Worker：首个认证任务 `ye78yzjX4kExdR3IbndwZSzqF22Qcvsh`，state=completed，5秒，1,167,211 bytes，三帧哈希不同；文件代理实际 GET 200，`ftypisom`、`moov` 验证。
- 早期因把来源 URL 放进单页脚本违反原生 `build.mjs` 校验导致构建失败；现已将来源数据隔离到 brief/manifest。
- Render 免费实例可能休眠、任务内存存储可能在重启后丢失，5秒之外暂不放开。

> **验收定义：** 当前仅完成原生 Animate 多风格构建及首个5秒线上视频生成；不能标记七种风格全部完成高质量成片，也不能称该工具已生成自然中文人物讲解。


## 2026-11-30 第二轮自主视频生产增量

- 新增 `animate_scene_craft.py`：按 topic + storyboard 选取 nutrition/math/computing/mechanics/nature/physics/history/process 原创学科动画画面，不再把所有镜头画成3个概念圆球。不是物理仿真引擎，数学图形仅为通用教学示意，不得当作用户输入函数的计算结果。
- `animate_bridge.py` 原生使用 Animate upstream `kit/morph.js` 构造 F2 科学史/发展题材的 morph-chain，其他题材保持 beat-cut；智能故事类型 F1/F4/F5 仍只有语法推荐，尚未实现它们各自完整镜头规则。
- 导演音轨切换为官方 Animate `renderAudioWav()` 自带程序化混音，含节奏、转场音效和高潮节点，不产生付费服务调用。自然中文人声、口型仍未完成。
- `animate_renderer.py` 生成场景 contact sheet WebP，`app.py` 新增 `/jobs/{id}/storyboard`，原 Worker 代理允许 `/api/motion/jobs/{id}/storyboard`，创作界面在任务完成后显示该预览入口。
- Docker 自检：`smoke_test_animate_storycraft.py` 实际输出5秒像素风 F2 转场 H264/AAC 视频并生成数学风格项目；同时保留 V2、V3、低内存 V3 和 Animate 纸片风出片回归。
- 正式 Cloudflare 首次升级实测任务 `TOSMWPGMxYy8FRMSsNwzqNoNYlX-puFL`：completed，5秒，540×720，1,031,812 bytes，AAC/H264，原生 Animate 配乐，3镜头分镜图49,216 bytes；HTTP `/storyboard` 返回 image/webp，`/file` 返回 video/mp4。
- 资源约束：Render Free 暂仅开放 Animate 的5秒 MP4，15/30/45秒提供分镜规划；不要向用户保证免费实例能稳定导出完整45秒。线上状态及每段画面质量必须按实际验收单独判断。

**后续必须完成：** 导入真正全文科学论据到每镜头；F1/F4/F5 语法动作、逐镜头独特镜头构图；中文旁白（合法免费引擎）、嘴型、字幕；24fps/1080p 多平台原生构图；原生 review.mjs 检查；实拍 V3 与 Animate 同片融合；稳定持久任务存储、错误恢复和工作台内免切页预览。
