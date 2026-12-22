# Qwen4 Ultimate · Splash R3

面向 Apple Silicon 的本地 Agent 部署源码、中文监管后台和同机测量记录。生产记录来自一台 M5 Max（40 核 GPU，64 GB）和原始 Qwen4-35B-A3B-oQ8e-MTP。引擎为 Splash 1.9.1，草稿为 Inco DFlash2，客户端为 OpenCode Desktop。

[中文版白皮书](reports/Whitepaper.zh-CN.pdf) · [一页成绩单](reports/Scorecard.zh-CN.pdf) · [可编辑文档](reports/Report.zh-CN.docx) · [Excel 全表](reports/Performance.xlsx) · [脱敏证据](reports/Evidence.zip) · [校验清单](reports/SHA256SUMS.txt)

## 怎样解读性能

| 已测条件 | 结果 | 范围 |
| --- | ---: | --- |
| R1 短数学 | 285.00 tok/s | 单次解码，oMLX 对照 156.97 |
| R2 独立 128K 冷输入 | 209.63 tok/s | TTFT 27.11 秒，全程 27.79 秒 |
| R2 共享 32K 前缀八路 | 838.61 tok/s | 全程合计，每路解码均值 121.77 |
| R2 连续运行 | 3,610.84 秒 | 721 次采样，Metal 峰值 48.81 GiB，引擎压力提示 18 次 |
| R3 正式使用 | 97.32 tok/s | 47 条请求的解码中位数，其中两条到达输出上限 |
| R3 同一使用窗口 | 30.81% | 接受 60,118 / 提出 195,145。没有关闭草稿的同条件加速比 |

多数单路对照为每条件一次请求。共享 32K 时复用约 99.8%，独立冷输入 128K 加 32K 只观察到单路解码。R3 已在原始主机切换并演练回滚。公开安装程序另做了隔离构建和离线测试，未在第二台机器复验。超过输入上限、单轮超长写作及严格结构输出需要独立核查。

![中文性能监控，R2 双路实测截图](screens/01.png)

[冷预填充](screens/02.png) · [请求明细](screens/03.png) · [硬件与精度](screens/04.png) · [服务管理](screens/05.png) · [窄屏](screens/06.png)

## 在本机准备独立副本

需要 Apple Silicon、相容的 macOS 26 或更新系统、Xcode Command Line Tools、Python 3.12 和已安装的 OpenCode.app。原始测试机为 macOS 27.3，归档时桌面应用 2.6.6，隔离自动压缩回放为 OpenCode 2.5.1。其他版本的配置格式和会话库可能不同。预留权重和缓存空间。请在可信的本地用户环境中使用。

从原发布方分别取得以下文件。程序只读取已有文件，不会自动下载、重新量化或修改原权重。

1. [Splash 1.9.1](https://github.com/incoai/splash/releases/tag/1.9.1) 的 `splash-1.9.1-arm64-macos26.tar.gz`。
2. [mlx-community 主模型](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ8e-mtp)，需含 13 个权重分片、配置及处理器。先审阅本地模型代码。
3. [官方 tokenizer-compat 目录](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8/tokenizer-compat) 的 5 个文件。
4. [Inco DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe) 的配置和权重。

在仓库的 `splash-r3` 目录执行，将示例路径换成本机文件位置。

```sh
python3.12 prepare.py \
  --archive "$HOME/Downloads/splash-1.9.1-arm64-macos26.tar.gz" \
  --model "$HOME/Models/Qwen4-35B-A3B-oQ8e-mtp" \
  --compat "$HOME/Models/Qwen4-35B-A3B/tokenizer-compat" \
  --draft "$HOME/Models/Qwen4-35B-A3B-DFlash2"
```

[输入清单](configs/inputs.json) 固定 CLI、补丁前后文件、模型配置、分词器及草稿的 SHA-256。主模型分片只检查文件名和尺寸，请另用上游校验值验证文件内容。模型和草稿以链接接入，原目录需保持可用。已有同名安装时停止。

程序把本地构建的两个入口放在 `~/Library/Application Support/Qwen4 Splash R3 Public`，不修改原启动器。首次使用前退出其他推理服务及 OpenCode，确认 18193、18194 和 8000 空闲。打开以下任一入口。

```sh
RUNTIME="$HOME/Library/Application Support/Qwen4 Splash R3 Public"
open "$RUNTIME/Qwen4 R3 OpenCode.app"
# 也可以单独打开监控
open "$RUNTIME/Qwen4 R3 Monitor.app"
```

- 客户端启动后进入独立项目 Agent-R3。确认项目、工作目录、工具权限和 XHigh 后再执行任务。公开模板省略作者的 MCP、权限、历史数据库和凭据。OpenCode 的其他用户级设置仍可能生效。
- 推理接口仅监听本机 18193，未另设请求密钥。监控仅监听本机 18194，默认保留 400 天统计。勿转发这两个端口。监控采用项目内的元数据补丁，正式启动器与生成版的差异见下文。
- 原始权重、BF16 激活和 KV、FP32 循环状态、exact 缓存。总量 205,824，输入 189,440，单轮输出 16,384。只有自动摘要关闭思考。长文可用 `/longform` 每轮五段，之后 `/proofread`。清单可用 `/full-list`。每批仍要验证结束标记。
- 按 Command + Q 退出 OpenCode，等待推理进程结束。若此前从监控手动加载，在后台停止。监管进程可独立保留。卸载时先完全退出相关进程，备份 Agent-R3 和历史记录，再移走独立运行目录。原有部署不需要执行回滚。
- 开源版在独立目录使用自己的进程锁，遇到其他后端占用会停止。不同安装之间没有全局互斥保证，请勿双开。程序不读取旧引擎的认证设置，不改其他项目。

## 源码与复核

| 目录 | 内容 |
| --- | --- |
| [runtime](runtime) | 本机启动、监管服务与页面源文件。原版依赖特定路径，使用 prepare.py 生成独立副本 |
| [configs](configs) | 主配置和项目覆盖层的公开模板。保留 omlx-local 与 omlx-summary 作为历史路由名称，均指向 Splash |
| [macos](macos) | 原生入口与图标绘制源码。构建时使用桌面 R3 动作和独立路径，应用在本机签名 |
| [migration](migration) | 原始迁移、两层配置变换、快照校验和回滚算法。仅供评审。依赖原机器的签名包与验收清单，勿在新机器直接运行 |
| [patches](patches) | 仅在固定版本的 CLI 副本应用遥测补丁，采集时间与计数，不记录用户文本 |
| [bench](bench) | 单路、并发、长清单、视觉、工具、代码验证和稳定性采样脚本 |
| [report](report) | 报告绘图、Word、PDF 与 Excel 构建源码和脱敏输入 |
| [tests](tests) | 历史日志回放、HTTP 接口及发布件离线检查 |

```sh
python3 -B tests/check_release.py
python3 -B tests/test_monitor.py
(cd reports && shasum -a 256 -c SHA256SUMS.txt)
```

上述检查不加载模型。监管测试使用临时数据库及回环临时端口。真实负载另见 [实验说明](REPRODUCE.md)。项目原创代码和报告采用仓库 [Apache-2.0 许可](../LICENSE)。上游项目与外部资源保留原条款，详见 [第三方说明](../THIRD_PARTY_NOTICES)。
