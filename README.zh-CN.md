# Qwen4 M5 Max 本地 Agent

## Splash R3 · OpenCode Desktop

[源码和安装说明](splash-r3/) · [下载发布版](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/tag/splash-r3) · [白皮书](splash-r3/reports/Whitepaper.zh-CN.pdf) · [一页成绩单](splash-r3/reports/Scorecard.zh-CN.pdf) · [数据与复核](splash-r3/REPRODUCE.md)

本次发布包含 Splash 1.9.1 集成、DFlash2、中文监管后台、桌面入口、摘要与回滚逻辑、测试脚本和五项技术归档。M5 Max 64 GB 上的日常窗口含 47 次请求，解码中位数 **97.32 tok/s**。共享 32K 前缀的八路合计吞吐为 **838.61 tok/s**。

公开安装脚本创建独立副本。模型、草稿、分词器、引擎和客户端请按说明从上游取得。下方保留原 oMLX 方案。

## 旧版 oMLX 预览

**实验性技术预览 · v0.1.0-alpha · 生产验收 PARTIAL**

适用于 Apple Silicon 的高精度本地 Agent 部署与可靠性补丁。基于官方 oMLX 0.8.5、Qwen Code 0.29.4 和完整的 Qwen4-35B-A3B-oQ8e-mtp。实测设备为 M5 Max 40 核 GPU、64 GB 统一内存。

[English](README.md) · [安装、原生监控与回滚](docs/INSTALL.md) · [技术报告](docs/TECHNICAL_REPORT.md) · [脱敏实测数据](benchmarks/summary.json)

- 原生文字、图片、视频分别验证。视频补丁接回原始 MP4 采样和时序，保持 BF16 视觉编码器。
- 客户端配置 189440 输入、16384 单轮输出、原生 `xhigh` 与 `preserve_thinking`。客户端自动压缩可能提前触发。
- 输出达到长度上限时有界自动续写。同次恢复交互中发现与已有回执匹配的有副作用操作，会返回明确的核实要求。
- 暂存和连接脚本使用独立目录和本机地址。正式环境中自动接管、停止及恢复原生服务的专用脚本仍留在私有部署。公开方案由用户显式切换原生应用配置，另有一键连接已启动服务的脚本。

基线平均生成 121.6 tok/s 来自优化前已有部署。短间隔相同 170K 请求命中 99.9977%，真实交错负载中的 8 次复用检查加权命中 74.9982%。60.12 分钟真实 Agent 负载的文件工作单业务正确 126/126，严格交付 119/126。旧 27B 是独立备用环境，配置与工作负载不同。

图像与视频混放仍被拒绝，长稳缓存未达 99%。跨进程换 ID 及语义等价命令仍可能重复产生副作用。使用默认人工批准，重复操作前先只读核实。该版本允许任务显式失败与人工介入。

[许可证](LICENSE) · [第三方声明](THIRD_PARTY_NOTICES) · [安全说明](SECURITY.md)
