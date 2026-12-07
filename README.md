<div align="center">

# 🚀 USB Harness — 即插即用的 U 盘 AI 助手

**deepseek-harness 便携式变体 · 免安装 LLM Web UI · 离线可用 · 中国网络适配**

<img src="docs/banner.svg" alt="USB Harness banner" width="800"/>

[![License](https://img.shields.io/github/license/tmy2623231/USB-Harness?color=blue)](LICENSE)
[![Release](https://img.shields.io/github/v/release/tmy2623231/USB-Harness?color=orange&label=latest)](https://github.com/tmy2623231/USB-Harness/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/tmy2623231/USB-Harness/total?color=green)](https://github.com/tmy2623231/USB-Harness/releases/latest)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-blueviolet)](launch.sh)
[![dsh](https://img.shields.io/badge/dsh-0.2.2--rc.5-purple)](https://github.com/deepseek-ai/deepseek-harness)

</div>

> **一句话**：把 [deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) 装进一个 **U 盘**——插上即用，免安装、零宿主机污染、数据随盘，支持任意 **OpenAI 兼容网关**（Ollama / 百炼 / OpenRouter / vLLM / 本地模型）。

---

## ✨ 核心亮点

- **免安装便携运行时**：内置便携 Node.js 24.23.0 + 预置依赖，不写注册表、不改 PATH，宿主机无需 Node/npm/Python。
- **完整 AI 能力与去品牌化**：Web UI / headless / 工具 / MCP 全部可用；禁用官方 DeepSeek 通道，配自定义 OpenAI 兼容网关即用。
- **跨平台一套目录**：Windows `launch.bat` / Linux·macOS `launch.sh`，中文交互菜单与软重置（清数据、留环境）。
- **数据随盘与局域网共享**：`DSH_HOME` 落盘 `data/dsh/`，默认 `0.0.0.0:3080` + token 围栏 + `trusted_hosts`。
- **原生无 symlink 与中国网络适配**：NTFS / exFAT / FAT32 原生兼容；国内镜像优先，U 盘内置离线 Node 包。
- **多模态与持续对话**：Web 界面支持图片输入（`read_image`）与多轮会话；命令模式面向脚本化单次任务。

两种外壳（Web 界面 / 命令模式）是同一个 agent，能力相同，按需选择即可。

**适合谁**：不想折腾环境、需要在多台电脑间切换、离线/内网使用，或希望把 AI 能力带在 U 盘里的开发者与学生。

---

## 🚀 快速开始

**完整包（推荐）**：到 [Releases 页](https://github.com/tmy2623231/USB-Harness/releases/latest) 下载 `USB-Harness-with-runtime.zip`（**约 314 MB**，含运行时，解压即用）→ 解压到 U 盘（推荐 NTFS 或 exFAT，≥ 8 GB 空间）→ Windows 双击 `launch.bat`，Linux/macOS 运行 `bash launch.sh`。

**源码方式**：`git clone` 或 Download ZIP 下载源码，首次运行按提示自动联网安装一次（中国镜像优先）。

> GitHub 下载的 ZIP 解压后目录名是 `USB-Harness-main`（仓库名 + 分支名），重命名为 `USB-Harness` 即可，不改也不影响使用。

完整包自带运行时与依赖，解压即用、无需联网安装；源码包首次启动才需联网装一次，优先走中国镜像，U 盘内 `.cache/downloads/` 也有离线 Node 包兜底。

启动菜单（4 项，选完即执行）：

```
[1] 启动 Web 界面      [2] 命令模式      [3] 重置      [4] 退出
```

菜单选择是一次性动作，不写回 `config/launch.conf`；命令行不带参数直启时默认按 Web 界面启动。

首次配模型 3 步：

1. 选 `菜单 [1]` 启动 Web 界面，等服务就绪；
2. Ctrl+左键点控制台带 `?token=` 的 `web:` 地址（必须带 token 才能打开）；
3. 「设置 → 模型 → 添加自定义提供方」，填网关地址与密钥。

> 本项目**不内置任何模型凭据**，首次使用自配模型属于正常预期，不是故障。

Web 服务默认监听 `http://127.0.0.1:3080`，局域网为 `http://<本机IP>:3080`；就绪后控制台打印可点击的带 token 地址。

---

## 💡 常用用法速查

| 场景 | 一句话结论 | 详见 |
|------|-----------|------|
| **局域网共享（Issue #4 已修）** | 同网段设备首次访问请点控制台 `(LAN: http://<本机IP>:3080/?token=...)` 完整链接（含 token）；VM NAT / WSL2 / 反向代理 / 主机名访问需在 `config/launch.conf` 配 `trusted_hosts` 或设 `DSH_TRUSTED_HOSTS`。 | [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) |
| **命令模式**（`菜单 [2]` / `--profile headless`） | 一次一问即退出，`stdout` 出答案、`stderr` 出推理；无密钥时退出码 0 并提示 `NO_ADAPTER`（说明插件树正常）。 | [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) |
| **U 盘格式与性能** | `0.2.2-rc.5` 原生无 symlink，NTFS / exFAT / FAT32 直接可用；Win11 冷启动约 `3.93 s`。 | [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) |
| **默认模式与环境变量** | 命令行直启默认值见 `config/launch.conf`（`mode = web`）；全部参数见命令速查。 | [scripts/COMMANDS.md](scripts/COMMANDS.md) |

> **判断口径**：Web 首页能打开、插件列表能加载即说明程序正常，缺的只是模型配置；浏览器出现 `Failed to load plugins` 才属于程序缺陷。

会话基于所选工作区运行，读写文件与执行命令均以该目录为根；工作区在 Web 界面中自行选择。

---

## 📌 版本与环境

| 组件 | 版本 |
|------|------|
| USB Harness | `0.2.2-rc.5` |
| `@deepseek-ai/dsh` | `0.2.2-rc.5` |
| 便携 Node.js | `24.23.0` (LTS Krypton) |

不再支持 Node 22/23；单 `main` 分支。详见 [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) 与 [docs/UPGRADE_REPORT_0.2.2-rc.5.md](docs/UPGRADE_REPORT_0.2.2-rc.5.md)。

> 启动器用便携 Node 绝对路径直调 dsh CLI（`lib/bin.js`），不经依赖 PATH 垫片，宿主机 Node 版本不影响运行。

版本号跟随适配的 dsh 版本（Release tag 与 `HARNESS_VERSION` 一致）；包装热修复追加纯数字后缀，如 `0.2.2-rc.5.1`。

---

## 🔐 安全须知

- 密钥明文存于 `data/dsh/.credentials.yaml`（已被 `.gitignore` 排除），U 盘丢失即泄露，建议 BitLocker / VeraCrypt 加密。
- 只在可信内网使用 `0.0.0.0`；Web UI 可执行命令、读写文件、**勿暴露公网**。
- 一次 token 换签名会话 Cookie；token 每次启动重生成、Cookie 密钥持久化。**勿把带 token 的链接外发或截图公开**。
- 完整握手机制与漏洞报告渠道见 [SECURITY.md](SECURITY.md#token-握手机制详解)。

浏览器首次访问须带 token 完成握手（裸地址返回 401）；成功后种下会话 Cookie，有效期内无需重复粘贴 token。

---

## 📚 文档导航

| 文档 | 内容 |
|------|------|
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | 部署、U 盘格式/权限/端口、启动性能 |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | 故障排查（命令模式 / 局域网 / peer 清单） |
| [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) | 兼容性矩阵与逐条版本变更 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 整合架构与关键决策 |
| [scripts/COMMANDS.md](scripts/COMMANDS.md) | 命令与参数速查 |
| [SECURITY.md](SECURITY.md) | 安全模型、token 握手、漏洞报告 |
| [docs/RELEASE_README_SYNC.md](docs/RELEASE_README_SYNC.md) | 发布同步规范 |
| [docs/UPGRADE_REPORT_0.2.2-rc.5.md](docs/UPGRADE_REPORT_0.2.2-rc.5.md) | 本次升级报告 |
| [CHANGELOG.md](CHANGELOG.md) | 版本更新日志（历史升级归档见 `docs/UPGRADE_REPORT_0.1.5-rc.2.md`） |

> 维护者适配新版 dsh 的流程见 `docs/RELEASE_README_SYNC.md`；历史升级归档仅作留档。

---

## 📄 License & 致谢

本项目为 deepseek-harness 的派生变体，遵循 **MIT License**，详见 [LICENSE](LICENSE)。核心 AI 能力与许可基础来自上游 [deepseek-harness](https://github.com/deepseek-ai/deepseek-harness)，特此致谢。
