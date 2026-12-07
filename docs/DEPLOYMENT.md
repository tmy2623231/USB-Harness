# USB Harness — 部署指南

> 目标：把整个 `USB-Harness` 目录拷到 U 盘，插入任意 Windows 10/11 电脑，
> 双击 `launch.bat` 即可运行 USB Harness Web AI 助手，无需在宿主机安装任何东西。

## 0. 环境要求（宿主机）

| 项 | 要求 |
|----|------|
| 操作系统 | Windows 10/11（x64）。macOS/Linux 可作为扩展，见 §6 |
| 磁盘空间 | U 盘可用空间 **≥ 8 GB**（推荐）。`0.2.2-rc.5` 完整包 `USB-Harness-with-runtime.zip` 约 **314 MB**，解压后约 **1 GB**，运行期还会持续产生日志与会话数据 |
| 接口 | **USB 3.0+** 或外部 SSD（USB 2.0 会导致模块导入明显变慢） |
| 网络 | 首次配置需联网下载 Node 与 dsh；日常对话需访问所配置的模型 API/Ollama |

**宿主机无需预装**：Node.js、npm、pnpm、Python 都不需要。

## 1. 首次准备（两种方式）

### 方式 A：在开发机上先跑一遍（推荐）

在联网的电脑上进入 `USB-Harness` 目录，PowerShell 执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup-windows.ps1
```

脚本会依次完成：
1. 下载便携版 Node.js（24.x LTS，锁定 `v24.23.0` Krypton，满足 dsh `>=24.9.0`）→ 解压到 `.cache/runtimes/windows-x64/node/`
2. `npm install --prefix .cache/app @deepseek-ai/dsh` → 预装 dsh 及全部依赖到 `.cache/app/node_modules/`
3. 应用品牌补丁（去 DeepSeek 化）
4. 初始化 `data/dsh/` 并写入 `.ready.flag`

### 方式 B：直接用 launch.bat 触发按需初始化

`launch.bat` 检测到 `.cache` 未就绪时，会自动调用 `scripts\setup-windows.ps1` 完成首次配置，
然后进入交互菜单。

## 2. 日常启动

双击 **`launch.bat`**（交互菜单），或直接启动：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\launch-windows.ps1 web
```

启动后：
- 默认监听 `0.0.0.0:3080`（本机 `http://127.0.0.1:3080`，局域网 `http://<本机IP>:3080`）
- 首次进入 Web UI：**设置 → 模型** 里添加自定义 OpenAI 兼容网关（baseURL + API Key + 模型），保存即生效
- 选择「工作区」（项目目录）后即可开始对话

### 启动器命令（launch-windows.ps1）

```powershell
.\scripts\launch-windows.ps1            # 交互菜单
.\scripts\launch-windows.ps1 web        # 直接启动 Web（默认 0.0.0.0:3080）
.\scripts\launch-windows.ps1 setup      # 重新配置 / 重装
.\scripts\launch-windows.ps1 status     # 查看状态
.\scripts\launch-windows.ps1 reset      # 重置（清空数据）
```

## 3. USB 文件系统：格式与权限兼容性（重点）

| 文件系统 | 支持度 | 说明 |
|----------|--------|------|
| **NTFS** | ✅ 完全支持 | 首选。读写性能最好，`dsh plugin`（pnpm）也可正常用 |
| **exFAT** | ✅ 核心功能支持 | 推荐用于跨 Win/mac 大文件。0.2.2-rc.5 上游原生 symlink-free，核心运行无需链接 / 副本；`dsh plugin` 装社区插件需 pnpm，会受限 |
| **FAT32** | ✅ 核心功能支持 | 单文件 ≤ 4GB 一般够用；原生无 symlink 可运行，但性能差，不推荐 |

### 机制对比：`0.1.5-rc.2` → `0.2.2-rc.5`（为什么三种格式都能跑核心功能）

| 版本 | `profiles/node_modules/` 的实现 | 对 FAT32 / exFAT 的影响 |
|------|-------------------------------|------------------------|
| `0.1.5-rc.2` 及更早 | 在 `profiles/node_modules/` 下创建指向 `.cache/app/node_modules/` 真实包的**符号链接 / junction**；文件系统不支持链接时，由本项目补丁用 `cpSync` **复制真实包目录兜底** | 回退会在盘上多出**数百 MB 的真实包副本**，启动慢、占空间 |
| `0.2.2-rc.5` | 上游把 `dsh-app-boot` 重构为 `profile-resolution-bootstrap.js`，**直接解析真实包路径**：不创建链接、也不需要副本 | 三种文件系统上的启动路径完全一致，NTFS / exFAT / FAT32 原生兼容 |

- 核心运行**不再依赖符号链接**：`data\dsh\profiles\node_modules\` 不再有数百 MB 副本；旧版残留的空目录（如 `@deepseek-ai`）直接删掉即可，**无需重建**。
- **`dsh plugin`（装社区插件）另说**：该子命令内部用 pnpm，涉及 pnpm 自身的链接 / 存储机制，在 exFAT / FAT32 上仍可能受限；它属**可选扩展，不影响核心对话与 Web 服务**。要用它请改用 NTFS 或本地磁盘。

### 格式化 / 转换步骤（Windows）

**方法一：格式化（新 U 盘，或已备份数据）**

1. 备份 U 盘内所有数据——**格式化会清空整盘**。
2. 资源管理器右键 U 盘 → **格式化**。
3. 文件系统选 **NTFS**（Windows 为主、性能最好）或 **exFAT**（跨 Windows / macOS 读写）；分配单元大小保持默认 → 开始。
4. 完成后把 `USB-Harness` 目录复制进去即可。

**方法二：无损转换为 NTFS（U 盘已有数据，仅限转 NTFS）**

1. 先检查并修复文件系统错误：`chkdsk X: /f`（`X` 换成实际盘符）。
2. 若卷标为空，先设置：`label X: USB-Harness`。
3. 执行转换：`convert X: /fs:ntfs`（无需格式化，**数据保留**）。
4. 若提示卷被占用，关闭占用程序后重试，或按提示安排在下次重启时转换。

> ⚠️ **备份 / 坏块提醒**：转换 / 格式化前务必备份数据，并先跑 `chkdsk X: /f`。文件系统存在坏块时
> 转换可能中途报错（如 `数据错误(循环冗余检查)`），虽然多数情况下仍能完成，但风险不可控。
> `convert` 是单向的——NTFS 转不回 FAT32 / exFAT，要换回只能格式化。

## 4. 端口与监听地址

- dsh Web 默认端口 **3080**，本项目默认监听 **`0.0.0.0`（全接口）**——本机 + 局域网均可访问。
- 已移除 dsh 对 `--host 0.0.0.0` 的安全拒绝（双点放行：`dsh-host-webserver/lib/index.js`
  去掉 `isWildcardAddress` 抛错、`dsh-web-app/lib/startup.js` 去掉 `isWildcardHost` 报错），
  绑定 0.0.0.0 时 dsh 会把本机非回环 IPv4 加入 `trustedHosts`，跨机器访问 `/api` 正常；
  `dsh-web-app/lib/index.js` 把回环归一化为 `127.0.0.1:<port>` 并打印 `(LAN: ...)` 提示。
- `launch-windows.ps1` 启动前会探测 3080 是否被占用：若占用，自动选择下一个可用端口。
  启动器用 .NET `Process` 并发读取 stdout/stderr 并实时回显落盘（`dsh web:` 链接绿色高亮），
  修复了 Win11 下只显示空白光标、不出现链接的 GitHub Issue #5；Ctrl+C 会 `taskkill /T /F` 清理子进程树。
- 需要反向代理 / HTTPS 时，可手动调用 `dsh web` 并传 0.2.2-rc.5 新增的
  `--public-url <url>` / `--tls-cert <file>` / `--tls-key <file>`（启动器默认不传）。
- ⚠️ **不要对公网开放**：Web UI 可执行命令、读写文件、管理凭据，0.0.0.0 仅用于可信局域网。

## 5. 路径 / 权限 / 安全

### 路径长度（Windows MAX_PATH）
- dsh 的 `node_modules` 层级较深，若 U 盘被挂载为超长盘符路径（如多层子目录），可能触发 260 字符限制。
- 建议：把 `USB-Harness` 放在**盘符根目录**（如 `E:\USB-Harness`），或开启长路径支持。
- `launch-windows.ps1` 会输出完整 `DSH_HOME` 路径，便于排查。

### 权限与凭据
- 凭据明文存放在 `data/dsh/.credentials.yaml`，U 盘丢失即泄露。**务必用 BitLocker
  （Windows 专业版）或 VeraCrypt 加密 U 盘**。
- 该文件已被 `.gitignore` 排除，切勿提交到任何仓库。

### 杀毒软件
- 便携 `node.exe` 及大量 `.js`/`.cmd` 可能被实时扫描拖慢启动，或极少数误报。
- 若启动异常缓慢，可将 U 盘目录加入杀软排除项（企业环境需遵循安全策略）。

### 从可移动盘执行
- 个别安全策略（如 AppLocker / WDAC / 组策略「禁止从可移动介质运行程序」）会阻止
  从 U 盘执行 `node.exe`。若被拦截，属**宿主机策略**而非本项目问题，需 IT 放行，
  或临时把目录复制到本地磁盘运行（`launch-windows.ps1` 支持在任意本地路径运行）。

## 启动速度与性能优化

本项目的性能画像与「U 盘 + 便携运行时」的定位强相关，**不是程序缺陷**。实测数据与成因如下：

| 环节 | 实测耗时 | 说明 |
|------|----------|------|
| 便携 node 冷启动 | ≈ 0.75 s | Windows 首次加载 `node.exe`（从 U 盘 / 需杀软扫描） |
| dsh 模块解析（`--version`） | ≈ 1.3 s | 插件树 + 依赖图解析 |
| **`dsh web` 冷启动到可响应** | **≈ 3.93 s**（`0.2.2-rc.5` 实测） | 原生无 symlink 启动；`0.1.5-rc.2` 同项约 8.3 s |
| token 交换握手 | ≈ 4 ms | 纯本地计算，可忽略 |
| 带 cookie 取首页 | ≈ 7 ms（28.5 KB） | 之后为静态资源（gzip 后更小） |
| 浏览器侧 JS 总量 | ≈ 9.8 MB（41 个 UI 包） | 首次加载需解压 + 执行，是「感觉慢」的主因 |

> 表中除标注外，细分项沿用 `0.1.5-rc.2` 实测口径；总体冷启动为本版 Win11 实机结果。

### 主要成因（按影响排序）

1. **前端体积大**：`dsh-web-frontend` 4.8 MB（含 `vendor` 724 KB、语法高亮 `cpp` 624 KB、
   `ruby` 416 KB 等按需 chunk），41 个 `dsh-client-ui-*` 包共约 9.8 MB 源码。
   浏览器首次执行 + React 挂载占了大头。**第二次打开会走浏览器缓存**，明显变快。
2. **U 盘顺序读 + 杀毒扫描**：`.cache/` 下上万个文件，每次冷启动都要重新遍历；
   实时防护对 `node.exe` 的首次扫描会额外增加数秒。
3. **冷启动一次性开销**：便携 node 首次加载、插件树解析、会话目录初始化；`0.2.2-rc.5`
   用原生无 symlink 解析，省掉了旧版创建链接 / 复制回退的那段开销。
4. **模型未配置不算卡点**：`NO_ADAPTER` 是立即返回的，不产生等待。

### 优化建议（按性价比排序）

- **把包放在本机硬盘（推荐）**：U 盘定位是「带走即用」，日常使用建议拷到本地 SSD
  再启动，可省掉 U 盘读 + 杀软扫描两项开销。
- **把包目录加入杀毒软件白名单**：实时防护停止对 `.cache/` 的逐文件扫描，效果最明显。
- **保持 Web 服务常驻**：启动后不关，用浏览器刷新而非重启服务。首启 3.93 s 是**一次性的**，
  之后就绪状态下的请求都在毫秒级。
- **用本机 `http://127.0.0.1:3080` 而非局域网 IP**：loopback 免去网卡栈开销，
  上游也明确说明部分功能在局域网地址下受限。
- **不要在命令模式下反复启动**：该模式每次都要重新加载整棵插件树，
  批量任务场景建议改用 `web` 模式常驻。

> 说明：本项目**不做**上游包的裁剪（如删语法高亮 chunk）——那会让 `brand-patch`
> 与上游快照产生额外分叉，抬高后续版本对齐成本。性能优化一律走「环境侧」手段。

## 6. Linux / macOS 运行

已内置 Linux/macOS 脚本（与 Windows 逻辑一致，自动下载对应平台的便携 Node）：

```bash
bash scripts/setup-unix.sh   # 首次配置：下载 Linux 便携 Node + 安装 dsh + 应用品牌补丁
bash launch.sh               # 启动（交互菜单；直接启动用 bash launch.sh web）
```

- 支持 `linux-x64` / `linux-arm64` / `darwin-x64` / `darwin-arm64`（自动识别）。
- 便携 Node 下载自 nodejs.org（`node-v24.23.0-<os>-<arch>.tar.xz`），解压到 `.cache/runtimes/<os>-<arch>/node/`。
- 凭据权限：Linux/macOS 建议 `chmod 600 data/dsh/.credentials.yaml`（Windows 无此概念）。
- 脚本已通过 `bash -n` 语法校验，且为 LF 换行（Windows 上编辑后勿转成 CRLF）。

## 7. 升级与清理

- **升级 dsh**：删除 `.cache/app/node_modules` 与 `.cache/app/package*.json`，重跑
  `scripts\setup-windows.ps1`（版本在脚本顶部 `$DshVersion` 可锁定）。
- **升级便携 Node**：删除 `.cache/runtimes/windows-x64/node`，重跑 setup（版本在 `$NodeVersion`，当前 `24.23.0`）。
  dsh 0.2.2-rc.5 要求 `>=24.9.0`，Node 22.x / 23.x 已不支持，务必下载含运行时的完整包。
- **彻底重置**：删除 `data/dsh/` 会清空所有配置、密钥与会话——**操作前先备份**。
