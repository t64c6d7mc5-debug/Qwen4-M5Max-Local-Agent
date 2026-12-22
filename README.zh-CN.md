# Qwen4 Ultimate · Splash R3

**简体中文** · [English](README.md)　|　[下载 R3](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/tag/splash-r3) · [安装教程](#安装教程) · [监管后台](#监管后台) · [旧版 oMLX](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/tag/v0.1.0-alpha)

在 Apple Silicon 上用 OpenCode Desktop 运行 **Qwen4-35B-A3B-oQ8e-MTP**。R3 正式版采用 Splash 1.9.1 与 Inco DFlash2，支持看图、调用工具和长会话续聊。保留原始权重、BF16 激活与 KV、FP32 循环状态和原生 XHigh 推理。

![R3 生产窗口共 47 次请求，解码中位数 97.32 tok/s，首 Token 延迟中位数 142 毫秒，输入复用率 82.12%。](splash-r3/screens/r3-zh.svg)

## oMLX 与 Splash 性能对比

同一台 **M5 Max · 40 核 GPU · 64 GB**，相同主模型和推理档位。解码速度单位为 tok/s，时间列按 oMLX → Splash 排列。每行是一次配对实测。

| 任务 | oMLX | Splash | 解码提升 | 首 Token（秒） | 完整耗时（秒） |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 短数学 | 156.97 | **285.00** | **+81.56%** | 4.085 → 0.080 | 16.877 → 9.244 |
| 32K 冷 | 139.25 | **184.50** | **+32.50%** | 7.529 → 6.277 | 8.800 → 6.972 |
| 32K 热 | 151.93 | **195.90** | **+28.94%** | 0.310 → 0.040 | 1.475 → 0.720 |
| 128K 冷 | 111.72 | **209.63** | **+87.64%** | 29.212 → 27.110 | 30.716 → 27.788 |
| 128K 热 | 122.42 | **227.83** | **+86.11%** | 1.820 → 0.043 | 3.187 → 0.785 |
| 189,433 冷 | 100.34 | **191.64** | **+90.99%** | 47.670 → 41.652 | 50.165 → 42.905 |

**长会话里，前缀复用直接影响等待时间。** 128K 冷请求的解码提速 87.64%，整轮用时减少 9.53%。热请求中，Splash 复用了 127,993 个输入 Token 中的 127,968 个，整轮只需 0.785 秒。

表格来自 R1 和 R2 同机对照。oMLX 0.8.6rc1 使用 RadixArk 草稿，Splash 使用 Inco 草稿。旧引擎短题含首次请求开销。首图单独统计 R3 日常使用的 47 次请求，其中 45 次正常结束，2 次到达输出上限。

[**单页成绩单 ↗**](splash-r3/reports/Scorecard.zh-CN.pdf) · [Excel](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Performance.xlsx) · [28 页中文白皮书](splash-r3/reports/Whitepaper.zh-CN.pdf)

### 多会话合计吞吐

| 请求路数 · tok/s | 1 | 2 | 4 | 6 | 8 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 短校验任务 | 291.75 | 403.08 | 500.61 | 736.71 | 985.22 |
| 共享 32K 前缀 | 230.41 | 384.50 | 554.84 | 719.12 | 838.61 |
| 128K 加短任务 | — | 321.89 | 594.29 | 515.00 | 825.73 |

合计吞吐按全部输出量除以首发到末次完成的时间计算。共享 32K 前缀时，八路合计 **838.61 tok/s**，为单路的 3.64 倍，每路解码均速 121.77 tok/s。独立的 128K 和 32K 冷请求只观察到单路解码。

## 监管后台

中文后台可查看活跃请求、排队时间、生成速度、草稿接受率、Metal 内存和 SSD 缓存。下图为 R2 验收实拍，点击可查看原图。

| 双路实时生成 | 逐请求明细 |
| :---: | :---: |
| [![双路生成](splash-r3/screens/01.png)](splash-r3/screens/01.png) | [![服务管理与日志](splash-r3/screens/05.png)](splash-r3/screens/03.png) |

[冷预填充](splash-r3/screens/02.png) · [服务管理与日志](splash-r3/screens/05.png) · [资源与精度](splash-r3/screens/04.png) · [窄屏布局](splash-r3/screens/06.png)

## 安装教程

### 1. 准备运行环境和文件

需要 Apple Silicon Mac、macOS 26 或更新系统、Xcode 命令行工具、Python 3.12，以及已安装到“应用程序”的 OpenCode Desktop。实测系统为 macOS 27.3。请为 **62.05 GB** 主模型和最多 **40 GiB** 持久缓存预留空间。

先核对[文件清单](splash-r3/configs/inputs.json)，已有匹配文件可直接复用。下面四项需单独准备。安装程序通过本地链接读取模型，安装后请保留源文件。

| 来源 | 所需文件 |
| --- | --- |
| [Splash 1.9.1](https://github.com/incoai/splash/releases/tag/1.9.1) | `splash-1.9.1-arm64-macos26.tar.gz` |
| [Qwen4 oQ8e-MTP](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ8e-mtp) | 13 个权重分片、索引、配置和处理器 |
| [Qwen tokenizer-compat](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8/tokenizer-compat) | 固定版本目录中的全部 5 个文件 |
| [Inco DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe) | `config.json` + `model.safetensors` |

### 2. 构建桌面入口

将示例中的四个路径改成本机位置。安装程序会校验引擎压缩包、分词器、配置和草稿的哈希。主模型分片仅检查文件名与大小。

```sh
git clone --branch splash-r3 --depth 1 \
  https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent.git
cd Qwen4-M5Max-Local-Agent/splash-r3
python3.12 -B tests/check_release.py
python3.12 prepare.py \
  --archive "$HOME/Downloads/splash-1.9.1-arm64-macos26.tar.gz" \
  --model "$HOME/Models/Qwen4-35B-A3B-oQ8e-mtp" \
  --compat "$HOME/Models/Qwen4-35B-A3B/tokenizer-compat" \
  --draft "$HOME/Models/Qwen4-35B-A3B-DFlash2"
```

安装程序创建独立目录，发现已有公开版时会停止，不会覆盖原项目和 oMLX 入口。构建期间不会启动推理服务。

### 3. 启动和验证

先退出 OpenCode，停止其他推理服务，确认 18193、18194 和 8000 端口空闲。下方第一个入口启动 OpenCode，第二个入口可单独打开监管后台。

```sh
RUNTIME="$HOME/Library/Application Support/Qwen4 Splash R3 Public"
open "$RUNTIME/Qwen4 R3 OpenCode.app"
```

```sh
open "$HOME/Library/Application Support/Qwen4 Splash R3 Public/Qwen4 R3 Monitor.app"
```

1. 在 **Agent-R3** 项目确认选择了 XHigh，检查继承的工具权限。发送一条短消息，在监管页确认新增了请求。
2. 推理端口 `18193` 和监管端口 `18194` 仅供本机使用。推理接口未单设 API 密钥，请勿对外转发端口。
3. 等任务完成后按 **Command + Q** 退出。如果服务由监管后台手动启动，请在后台停止。需要回到 oMLX 时，等 Splash 释放端口，再打开原入口。

## 使用边界

- **上下文**　总计 205,824 Token，输入 189,440，思考与正文共享 16,384 输出预算。仅自动摘要关闭思考。长篇可用 `/longform` 分批生成，再用 `/proofread` 校订。
- **稳定性**　R2 一小时记录共 721 次采样，Metal 峰值 48.81 GiB，Swap 峰值未超过起点。Splash 引擎出现 18 次内存压力提示。
- **验证范围**　原机已完成桌面切换与回滚演练。公开安装程序已通过隔离构建和离线检查，尚未在第二台机器上验证。R3 保留图片理解，未适配原生视频。

## 源码与实测资料

[运行时](splash-r3/runtime/) · [配置模板](splash-r3/configs/) · [测试脚本](splash-r3/bench/) · [复核说明](splash-r3/REPRODUCE.md) · [报告源码](splash-r3/report/)

[白皮书](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Whitepaper.zh-CN.pdf) · [可编辑 Word](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Report.zh-CN.docx) · [成绩单](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Scorecard.zh-CN.pdf) · [Excel 全表](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Performance.xlsx) · [脱敏证据](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/Evidence.zip) · [SHA-256](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/download/splash-r3/SHA256SUMS.txt)

## 旧版 oMLX 入口

原 **oMLX 0.8.5 + Qwen Code 0.29.4** 预览版与安装说明完整保留。上方性能表使用后续 oMLX 0.8.6rc1 作为对照。

[v0.1.0-alpha 下载](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/releases/tag/v0.1.0-alpha) · [旧版首页](https://github.com/t64c6d7mc5-debug/Qwen4-M5Max-Local-Agent/blob/v0.1.0-alpha/README.zh-CN.md) · [安装与回滚](docs/INSTALL.md) · [原版报告](docs/TECHNICAL_REPORT.md)

---

[Apache-2.0](LICENSE) · [第三方声明](THIRD_PARTY_NOTICES) · [安全说明](SECURITY.md) · [更新日志](CHANGELOG.md)
