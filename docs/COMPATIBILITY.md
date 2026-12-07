# USB Harness — 兼容性矩阵

> 记录「USB Harness」对 deepseek-harness (dsh) 能力的覆盖情况，以及各环境下的兼容边界。
> 原则：核心能力来自官方预编译包，**未做裁剪改写**；边界仅来自 U 盘/宿主机约束。

## 1. dsh 能力覆盖

| dsh 能力 | 覆盖 | 说明 |
|----------|------|------|
| Web UI（网页界面） | ✅ 100% | 由 `@deepseek-ai/dsh` 内置 `dsh-web-app` 提供，默认 `127.0.0.1:3080` |
| 实时对话 / 流式输出 | ✅ 100% | 官方实现，未改动 |
| 模型加载（DeepSeek 官方 / OpenAI 兼容 / Ollama） | ✅ 100% | 通过 Web UI「设置→模型」配置 |
| headless 无头单次任务 | ✅ 100% | `dsh --profile headless "任务"`，脚本已封装 `-Headless` |
| 工具/插件体系（文件、Shell、Web 搜索、MCP 等） | ✅ 100% | 全部随 npm 包携带 |
| 会话持久化（SQLite） | ✅ 100% | 存于 `data/dsh/storages`，随盘 |
| 凭据/配置持久化 | ✅ 100% | 存于 `data/dsh/.credentials.yaml` 与 `settings.yaml` |
| **社区插件安装（`dsh plugin`）** | ⚠️ 部分 | 依赖 pnpm；仅 NTFS/本地磁盘可用，exFAT/FAT32 受限（可选扩展，不影响核心运行） |
| `dsh web --public-url / --tls-cert / --tls-key` | ✅ 100% | 0.2.2-rc.5 新增参数；本项目启动器默认不传，按需手动调用 `dsh web` |
| 原生 symlink-free 模块解析 | ✅ 100% | 0.2.2-rc.5 上游原生兼容 FAT32/exFAT，无需复制回退补丁 |

## 2. 文件系统兼容

> `0.2.2-rc.5` 起 `dsh-app-boot` 重构为 `profile-resolution-bootstrap.js`，采用**无符号链接**
> 的模块解析：不向 `profiles/node_modules/` 写 junction，`profiles/node_modules/` 也不再产生
> 数百 MB 的真实包副本。核心运行不依赖文件系统是否支持 symlink。

| 文件系统 | 核心运行 | `dsh plugin`（pnpm） | 备注 |
|----------|----------|----------------------|------|
| NTFS | ✅ | ✅ | 首选，全功能；读写性能最好 |
| exFAT | ✅ | ⚠️ 受限 | 跨平台大文件友好；核心运行原生兼容，不依赖链接 / 副本；装插件建议改 NTFS |
| FAT32 | ✅ | ❌ | 核心运行原生兼容；受单文件 4GB 限制 + 性能差，不推荐 |

## 3. 运行环境兼容

| 项 | 状态 | 依据 |
|----|------|------|
| Node.js 24.x（≥24.9.0） | ✅ 推荐 / 锁定 | dsh `engines.node` 为 `>=24.9.0`，本项目锁定 **24.23.0 LTS Krypton** |
| Node.js 22.x | ❌ 不支持 | 0.2.2-rc.5 起 `engines` 收紧为 `>=24.9.0`，22.x 不再满足 |
| Node.js 23.x | ❌ 不支持 | 上游明确排除 23；新 `engines` 下同样不满足 |
| Windows 10/11 x64 | ✅ 交付目标 | — |
| macOS / Linux | 🔧 可扩展 | 需另行下载对应 Node 构建，脚本逻辑一致 |

## 4. 已验证项（2026-08-21 实装 / 2026-09-17 升级 0.1.5-rc.2 复核 / 2026-12-07 升级 0.2.2-rc.5 复核）

| 验证项 | 结果 | 方法 |
|--------|------|------|
| `@deepseek-ai/dsh` 包存在且可安装 | ✅ v0.2.2-rc.5 | npm `dist-tags.latest` + 本地 `npm install` |
| `brand-patch` 全部 18 个文件（覆盖 12 个包）的基线版本 | ✅ 与 0.2.2-rc.5 一致 | `dsh_patch_compat_check.py --base 0.2.2-rc.5 --target 0.2.2-rc.5 --expect-base 0.2.2-rc.5`：安全 18 / 需确认 0 / 阻断 0 / 异常 0 |
| 重建幂等性 | ✅ 零差异 | `rebuild-patch.py --diff` 对 0.2.2-rc.5 上游基线重建结果 100% 对应 |
| 浏览器端补丁模块可求值 | ✅ 4/4 PASS（0 FAIL） | `eval-client-module.mjs` 对 4 个 `client.js` 求值；负对照注入未声明标识符正确报 FAIL |
| JS 语法检查 | ✅ 12/12 退出码 0 | `node --check` 逐个文件 |
| dsh CLI 启动器参数（`--profile`/`--patch`/`--dump-config`/`web`/`plugin`/`--from-default-profile`） | ✅ | 读取 CLI 入口源码（0.2.2-rc.5 的 `lib/bin.js` 为薄 shim，品牌替换在新 chunk） |
| `DSH_HOME` 环境变量可重定向 | ✅ 官方支持 | 官方文档/第三方实测一致 |
| 默认端口 3080 + `--host 0.0.0.0` 双点放行 | ✅ | `dsh-host-webserver/lib/index.js` 与 `dsh-web-app/lib/startup.js` 定制断言；`resolveLanTrust` 自动信任本机非回环 IPv4 |
| `--no-open` 标志 | ✅ | 官方 README + 启动器实传 |
| Node 24.x 最新 LTS 版本号 | ✅ v24.23.0 (Krypton) | `nodejs.org/dist/index.json` |
| **实测：`dsh --version`** | ✅ 0.2.2-rc.5 | 便携 Node 24.23.0 运行 |
| **实测：`dsh web` 启动到就绪 URL** | ✅ ≈ 3.93 s | Win11 实机运行 `scripts/launch-windows.ps1 web`，实时打印 `dsh web: http://127.0.0.1:3080/?token=...` 与 LAN 行 |
| **实测：web 子命令参数** | ✅ | `--port`（含 0=自动选端口）/`--host`/`--no-open`，以及 0.2.2-rc.5 新增的 `--public-url`/`--tls-cert`/`--tls-key` |
| **实测：`@deepseek-ai/*` 模块解析** | ✅ 669 节点全闭包；`react` 等 4 包零声明 | 静态说明符扫描；前端已由 Vite 预打包进 `dist/assets/vendor-*.js` |
| **实测：`dsh --profile headless`（命令模式）** | ✅ 插件树加载成功 | 便携 Node 直调 CLI 入口 |
| **实测：Web 首页全链路** | ✅ 200 | `token → 303 + Set-Cookie → cookie → 200`，`<title>USB Harness</title>`；`dsh-web.log` 169 B 含完整 URL |
| **实测：Issue #5 负对照** | ✅ | 旧写法在 PS 5.1 下抛 `RemoteException`、`dsh-web.err.log` 0 B；新写法双流各归各位；Ctrl+C 后 3080 端口与 node 子进程零残留 |
| **实测：LAN 信任围栏（Issue #4）** | ✅ 2 正 3 负全通过 | `Host: 198.51.100.42:3080` 与真实 LAN IP 均 `303` + 非 `Secure` Set-Cookie，`POST /api/settings/describe` 200 / `result.ok=true` / `namespaces>0`；无 Cookie 401、`evil.example` 与未信任 IP 各 403；启动器 `Get-TrustedHosts` / `get_trusted_hosts` 透传断言 PASS |
| **实测：`--trusted-host` 额外信任** | ✅ | VM NAT / WSL2 / 反代 / 主机名场景通过 `config/launch.conf` 的 `trusted_hosts` 或 `DSH_TRUSTED_HOSTS` 透传；留空时行为不变 |
| **实测：CLI 双流分离（用例 10）** | ✅ 0 SKIP | 离线 Mock LLM Server（生产 `llm-pi-ai`，0 外网依赖）发射 reasoning + answer；rc=0，stdout 含「收到」且无推理泄漏，stderr 含 `reasoning` + `mock-smoke-reasoning-step` |
| **实测：冒烟测试** | ✅ 全量 0 SKIP | `bash .patch-tools/smoke-local.sh` 退出码 0；用例 10 双流分离、用例 13 LAN 信任围栏 E2E 均 PASS，CI 同步覆盖 |

### 已知坑位（2026-08-21 实装记录 / 2026-12-07 按 0.2.2-rc.5 重定）

1. **npm 大依赖树解析卡死**（20 分钟纯 CPU 空转、零网络）→ 需加 `--legacy-peer-deps`。
2. **peer 依赖未被主包 bundle 携带**：多个 `dsh-*` 子包把彼此声明为 `peerDependencies`，
   主包 bundle 未包含 → `--legacy-peer-deps` 会跳过这些 peer，启动报
   `ERR_MODULE_NOT_FOUND`。**修复**：显式补齐缺失的 peer 包（见 `scripts/setup-windows.ps1`
   注释）。**该问题在 0.2.2-rc.5 下依然存在**，且补齐清单**必须逐版本重定**：
   - `0.1.1-rc.2` 为 **25** 个；**`0.1.5-rc.2` 实测为 71 个注册表 peer（含第三方共 77 项）**——
     旧文档里的「26 个」是把「主包自动覆盖 26 个」误当成补齐数，本次已修正；
     **`0.2.2-rc.5` 为 86 项**（84 个注册表 peer + 2 个第三方）。
   - 重定方法：遍历 npm 注册表依赖闭包，取所有 `peerDependencies` 的并集，再减去主包
     `dependencies` 已自动覆盖的部分。放宽上限至 `max_nodes=800, depth<6` 后实测：
     扫描 **314** 个子包，发现 **110** 个 peer，主包自动覆盖 **26** 个，
     注册表需显式补齐 **84** 个（83 个 `@deepseek-ai/dsh-*` + 1 个
     `@deepseek-ai/cordis-plugin-group@^1.1.0`），加 2 个 `ws` optional 第三方包
     （`bufferutil@^4.0.1`、`utf-8-validate@^5.0.2`）合计 86 项；缺失数 0。
     全闭包 669 节点确认 `react` / `react-dom` / `@types/react` / `@cfworker/json-schema`
     零声明，已从清单与 CI `react 18` 断言中移除。
   - **反面教材**：用「跑一次 dsh，看报哪个包缺失就补哪个」的做法**会严重漏报**
     （实测只报出 1 个，而注册表闭包实际需补 86 个）——因为绝大多数模块是**懒加载**的，
     单次启动根本不会触达；必须做静态依赖闭包扫描。详见
     [TROUBLESHOOTING.md](./TROUBLESHOOTING.md#peer-依赖补齐清单的重定方法)。
   > 注意：`brand-patch` 内的文件是针对具体 dsh 版本改写的，**升级版本号时必须同步重做补丁**，
   > 否则会出现「装新版、打旧版补丁」的错配：轻则定制失效（如品牌回退、`0.0.0.0` 被重新拦截），
   > 重则启动时因缺少新版导出而崩溃。**补丁必须按「新上游基线 + 重新施加定制意图」重建，
   > 不能整文件沿用上一版的补丁产物**——上一版 17 个补丁文件里有 9 个曾是整文件快照，
   > 直接沿用会把这些文件的上游修复全部回滚掉；本版已重建为 18 个文件 / 12 个包。
3. **npm 缓存 EPERM**：强杀进程残留的缓存锁会触发 `EPERM` 打不开缓存文件 →
   `scripts/setup-windows.ps1` 已把 npm 缓存移入项目内 `.cache/npm-cache`（随盘，避开系统盘）。
4. **PowerShell `$Host` 是只读自动变量**：早期 `start.ps1` 曾把监听地址参数命名为 `-Host`
   导致脚本无法运行，已改用 `0.0.0.0` 直通 dsh `--host`（见 `scripts/launch-windows.ps1`）。

> ⚠️ dsh 官方变更声明：官方明确「THERE WILL BE COMPATIBILITY-BREAKING CHANGES」。
> 配置字段、端口、目录名（如 `storages` vs `sessions`）可能随版本变化。升级后请以
> 当前版本文档为准；本项目锁定版本号以降低风险。

## 5. 版本变更追踪

> 变更来源：`deepseek-ai/deepseek-harness` 的 tag 区间 compare（上游无 CHANGELOG、不发 GitHub Release）。
> 同步流程见 [RELEASE_README_SYNC.md](./RELEASE_README_SYNC.md)。

### 0.1.5-rc.2 → 0.2.2-rc.5（本项目 2026-12-07 跟进）

> 锁定版本由 npm `dist-tags.latest` 确定：`@deepseek-ai/dsh` `0.1.5-rc.2` → **`0.2.2-rc.5`**。
> 便携 Node `22.23.2` (Jod) → **`24.23.0` (Krypton)**，`engines.node` 收紧为 **`>=24.9.0`**。

#### 新功能

| 变更 | 证据 | 用户可见性 |
|------|------|-----------|
| `dsh web` 新增 `--public-url <url>` | 上游 0.2.2-rc.5 `web` 子命令参数 | 反向代理场景可注入外部访问地址；本项目默认启动器不传 |
| `dsh web` 新增 `--tls-cert <file>` / `--tls-key <file>` | 同上 | 可直挂 HTTPS 证书；本项目默认启动器不传 |
| 原生 symlink-free 模块解析（上游 `dsh-app-boot` → `profile-resolution-bootstrap.js`） | 上游包内容三方 diff | 无感但收益明显：FAT32/exFAT 原生兼容，不再有数百 MB 副本；Win11 冷启动到就绪 URL 实测 ≈ 3.93 s（旧版约 8.3 s） |

#### 行为变更

| 变更 | 证据 | 需要的动作 |
|------|------|-----------|
| `engines.node` 由 `^22.19.0 \|\| >=24.0.0` 收紧为 `>=24.9.0` | npm 包元数据 | **Node 22.x / 23.x 不再支持**；必须换用含便携 Node 24.23.0 的完整包，不能只替换 dsh 包 |
| `dsh-client-connection` 拆为 `client.browser.js` + `client.node.js` | 上游包内容 diff | 无感；两者均无品牌文案，旧补丁已移除 |
| `dsh/lib/bin.js` 变为薄 shim，品牌替换迁移到 `bin-CwxESKe-.js` / `plugin-DC80YBt4.js` | 上游包内容 diff | 无感；CLI 入口仍可用，`dsh --help` 实测 `DeepSeek=0 / USB Harness>=1` |

#### 破坏性变更

| 变更 | 旧 | 新 | 迁移动作 |
|------|----|----|----------|
| Node 运行时下限 | `^22.19.0 \|\| >=24.0.0`（22.x 可用） | `>=24.9.0` | 升级到 Node 24.23.0 LTS Krypton；使用下载即用的完整包 |

> 除此之外，本次区间未发现配置项改名 / 删除类破坏性变更；执行档位仍为 `web` / `acp` / `headless` / `sdk`。

#### 废弃 / 移除（本项目补丁）

| 项 | 状态 | 替代方案 |
|----|------|----------|
| `dsh-app-boot/lib/index.js` 的 `cpSync` 复制回退补丁 | **已移除** | 上游原生 symlink-free，无需补丁 |
| `dsh-client-connection/lib/client.js` 补丁 | **已移除** | 上游拆分为 browser/node 两文件且无品牌文案 |
| `dsh-client-ui-renderer/lib/client.js` 补丁 | **已移除** | 上游已移出标题逻辑且无品牌差异 |
| `dsh/lib/bin.js` 品牌补丁 | **已移除** | 品牌迁移到 `bin-CwxESKe-.js` / `plugin-DC80YBt4.js` 两个新补丁 |

#### 冲突差异（本项目保留的定制，逐条说明）

| # | 差异点 | 上游行为 | 本项目行为 | 保留原因 |
|---|--------|----------|-----------|----------|
| 1 | `--host 0.0.0.0` | 显式拒绝（安全理由） | 双点放行：`dsh-host-webserver/lib/index.js` 移除 `isWildcardAddress` 抛错，`dsh-web-app/lib/startup.js` 移除 `isWildcardHost` 报错 | U 盘插一台机器、手机/平板/同事浏览器经局域网访问是核心场景；已有 token 交换 cookie 的 browser-trust fence，必须只在可信内网使用 |
| 2 | 本机非回环 IPv4 / 额外 Host | 不自动信任 | `dsh-web-app/lib/startup.js` 将其加入 `trustedHosts`；`dsh-web-app/lib/index.js` 归一化回环为 `127.0.0.1:<port>` 并广播**带 token** 的 `(LAN: ...)`；启动器把 `trusted_hosts` / `DSH_TRUSTED_HOSTS` 转成 `--trusted-host` | 浏览器不可访问 `0.0.0.0`，须给出可点击地址且 LAN 访问 `/api` 正常；VM NAT / WSL2 / 反代 / 主机名的 Host 需显式声明 |
| 3 | 符号链接 | 0.2.2-rc.5 上游原生 symlink-free | 沿用上游，不再有复制回退补丁 | FAT32/exFAT 原生兼容，省去 `profiles/node_modules/` 数百 MB 副本 |
| 4 | 品牌标识 / 产品名 / 欢迎文案 / 系统提示词 | DeepSeek 品牌 | 「USB Harness」自绘 SVG 标识与文案（含暗色 `favicon-dark.svg`） | 去品牌化，避免用户误认为官方发行版 |
| 5 | 官方 DeepSeek 通道与默认模型 | 官方默认启用 / 官方 provider | `agent-default-model` 保持 `provider: deepseek` / `model: deepseek-chat` 但**无路由**；`llm-deepseek` / `llm-deepseek-account` / `deepseek-account` / `web-search-deepseek` / `web-deepseek-api` 全部禁用，仅保留自定义 OpenAI 兼容网关 | 沿用 `0.1.5-rc.2.7` 决策：不绑定官方通道，密钥与网关由使用者自行提供 |
| 6 | Web 首页 `${title}` / polyfill / 静态资源 | 官方标题、相对路径 | `USB Harness` 标题 + `crypto.randomUUID` polyfill + 静态资源绝对路径 | 兼容旧浏览器与 U 盘本地打开场景 |
| 7 | 权限模式 / 去 Preview 角标 / 自定义网关引导 | 英文 / 有 Preview 角标 / 官方引导 | 中文化（只读 / 工作区可写 / 完全访问）、去角标、引导自定义 OpenAI 兼容网关 | 面向中文终端用户 |

#### 问题修复

| 修复 | 说明 |
|------|------|
| GitHub Issue #5（`win11下使用无法出现web链接`） | 旧 `Start-Web` 在 PS 5.1 全局 `$ErrorActionPreference='Stop'` 下用 `2>>$ErrLog` 加 `Tee-Object` 管道接管输出，stderr 每行被包成终止性 `RemoteException`、管道中断，`dsh web:` URL 被吞且 err.log 写 0 B。改为 .NET `Process` + 并发 `ReadLineAsync()` 双流实时回显 / `AutoFlush` 落盘，8s/25s 心跳，`try/finally` 中 `taskkill /T /F` 清理进程树。Win11 实机 3.93 s 打印带 token 的 URL，负对照证实旧写法必然失败 |
| GitHub Issue #4（LAN 信任围栏） | `0.1.5-rc.2.x` 的 `trustedHosts` 为空且 `(LAN: ...)` 不带 token，局域网设备打开设置页报「加载提供方目录失败: settings are unavailable in this browser」或 401/403。`0.2.2-rc.5` 在 `--host 0.0.0.0` 下自动信任本机非回环 IPv4，`(LAN: ...)` 带 token；额外 Host 由 `trusted_hosts` / `DSH_TRUSTED_HOSTS` 透传 `--trusted-host`。CI 与冒烟用例 13 覆盖 303 非 Secure + describe 200 + 401/403/403 |
| 品牌补丁重建 | 18 个文件按 0.2.2-rc.5 上游基线重建，校验安全 18 / 需确认 0 / 阻断 0 / 异常 0；4/4 `client.js` 可求值、12/12 `node --check` 通过 |
| peer 补齐清单重定 | 25 → 26（0.1.5-rc.2 实为 71）→ **86 项（0.2.2-rc.5）**；移除 `react` 等零声明包 |

> 完整移植记录、逐条实测与隐私扫描见 [UPGRADE_REPORT_0.2.2-rc.5.md](./UPGRADE_REPORT_0.2.2-rc.5.md)。

### 0.1.1-rc.2 → 0.1.5-rc.2（本项目 2026-09-17 跟进）

> 区间跨越 `0.1.2` / `0.1.3` / `0.1.4` / `0.1.5` 多个预发布版本。
> 主线为 **agent-presets 可挂载化** 与 **执行档位（profile）精简**。

#### 新功能

| 变更 | 证据 | 用户可见性 |
|------|------|-----------|
| 新增 `dsh.configTrees` 挂载机制：`agent-presets` 从发布包内 `config/` 目录迁出，改为挂载 `packages/preset/agent-presets/presets`；发布包的 `files` 收窄为 `["lib/*.js"]` | 包内 `package.json` 的 `files` 字段与挂载声明 | 无感；预设能力不变，仅落点变化 |
| CLI 新增 `--from-default-profile <name>`：以已保存的默认 profile 为起点启动 | `lib/bin.js` | 可把调好的会话配置固化成默认档 |
| CLI 入口支持模块化调用：`import.meta.main` + `export { runCli }` | `lib/bin.js` | 无感（上游内部结构调整） |

#### 行为变更

| 变更 | 证据 | 需要的动作 |
|------|------|-----------|
| 执行档位精简为 `web` / `acp` / `headless` / `sdk`；裸跑 `dsh` 报 `error: --profile <name> is required` | `dsh --help` 实测 | **必须显式给 profile**；本项目「命令行模式」= `--profile headless`，已封装进启动器 |
| Web 侧新增 `rejectElectronProfile` 校验 | `lib/bin.js` | 无感 |
| `--host 0.0.0.0` 被上游显式拒绝（安全理由） | `dsh-web-app/lib/startup.js` 的 `program.error(...)` | **本项目保留放行**（有意定制差异），见下表「冲突差异」 |

#### 破坏性变更

> 本区间内**上游未出现**新的配置项改名/删除类破坏性变更。
> 真正影响本项目的是「执行档位」变化与「`--host 0.0.0.0` 拦截」——后者属安全策略收紧，
> 本项目按 USB / 局域网场景需要**有意放开**，不视为需要跟随的迁移项。

#### 冲突差异（本项目保留的定制，逐条说明）

| # | 差异点 | 上游行为 | 本项目行为 | 保留原因 |
|---|--------|----------|-----------|----------|
| 1 | `--host 0.0.0.0` | 显式 `program.error` 拒绝 | 移除该拦截，默认监听 `0.0.0.0:3080` | U 盘插一台机器、手机/平板/同事浏览器经局域网访问是本项目的核心使用场景。dsh 自身已有 browser-trust fence（裸 URL 返回 401，需 `?token=` 换取会话 cookie 才放行），风险可控。**必须只在可信内网使用，禁止对公网开放** |
| 2 | 符号链接创建失败 | 直接抛错 | 回退为真实目录复制（`cpSync`） | FAT32/exFAT 不支持 symlink，回退后三种文件系统均可运行 |
| 3 | 品牌标识 / 产品名 / 欢迎文案 / 系统提示词 | DeepSeek 品牌 | 「USB Harness」自绘 SVG 标识与文案 | 去品牌化，避免用户误认为官方发行版 |
| 4 | 官方 `llm-deepseek` 适配器 | 默认启用 | 默认禁用，仅保留自定义 OpenAI 兼容网关 | 密钥与网关由使用者自行提供，不绑定官方通道 |
| 5 | 默认模型 | 官方默认 | `provider: deepseek` / `model: deepseek-chat`（无路由） | 上游的占位 provider 是空引用（一跑就报 NO_ADAPTER）；改为官方 provider 名但无凭据无路由，仍不绑定官方通道 |
| 6 | Web 首页 `${title}` | DeepSeek 相关标题 | `USB Harness`；追加 `crypto.randomUUID` polyfill 与静态资源绝对路径 | 兼容旧浏览器与 U 盘本地打开场景 |
| 7 | 权限模式文案 | 英文 | 中文化（只读 / 工作区可写 / 完全访问），并把 `t` 贯穿到 `displayPermissionPreset` | 面向中文终端用户 |

#### 问题修复（上游区间累计，本项目直接受益）

| 修复 | 说明 |
|------|------|
| 插件树加载稳定性 | 修复 `dsh: plugin tree failed to load` 类问题 |
| 会话持久化与查询 | 稳定性与一致性改进 |
| 工具链稳定性（bash/fs/web 等） | 各项缺陷修复 |

> **重要**：以上上游修复要通过 `brand-patch` **重建**才能生效。本项目的 17 个补丁文件已
> 全部按「0.1.5-rc.2 基线 + 重新施加定制意图」重建，校验结果 17 安全 / 0 需确认 / 0 阻断 / 0 异常，
> 不存在「补丁整文件沿用旧版导致上游修复被回滚」的情况。

---

### 0.1.1-rc.1 → 0.1.1-rc.2（2026-08-21，本项目 2026-08-30 跟进）

区间共 35 个提交、300 个文件变更，主线为**统一图片请求管线**与**权限命名空间改名**。

#### 新功能

| 变更 | 证据 | 用户可见性 |
|------|------|-----------|
| 统一图片请求管线：`read_image` 走规范化存储 + Files API 回退 | `feat(images): unify master and Files request pipeline`、`feat(attachment-local): store a deterministic canonical image encoding` | 多模态输入稳定性提升 |
| 新增图片配额配置项：`maxRequestFilesBytes`(128 MiB)、`maxInlineRequestImageBytes`(20 MiB)、`maxImagesPerRequest`(600)、`imageOffloadByteQuantum`(64 MiB)、`inlineImageOffloadByteQuantum`(10 MiB)、`imageOffloadCountQuantum`(20) | `docs/config-catalog.md` +48/-15 | 可按需调大图片提交上限 |
| 新增附件归一化配置项：`normalizedImageMaxDimension`、`normalizedImageMaxBytes`、`imageCompressionConcurrency` | 同上 | 一般无需调整 |
| 新增 Files 生命周期配置：`filesApiTimeoutMs`(60s)、`fileExpiresAfterSeconds`(7 天)、`fileRefreshMarginSeconds`(1h)、`fileQuotaCleanupBatch`(100) | `packages/llm/llm-deepseek/README.md` +27/-10 | 仅 DeepSeek 官方通道生效 |

#### 行为变更

| 变更 | 证据 | 需要的动作 |
|------|------|-----------|
| `read_image` 执行时校验当前路由模型（route gate） | `packages/fs/tool-fs/README.md` | 切模型后重新提交图片请求 |
| `read_image` 返回值新增缩放后尺寸与坐标比例 | `feat(tool-fs): read_image reports downscaled dimensions and coordinate scale` | 无（信息更全） |
| 权限预设 `defaultPreset` 语义由「初始化新会话」改为「未来会话的默认值」 | `packages/interaction/permission-presets/README.md` | 已有会话不受影响 |

#### 破坏性变更

| 变更 | 旧 | 新 | 迁移动作 |
|------|----|----|----------|
| 图片配额配置项拆分 | `maxRequestImageBytes` | `maxRequestFilesBytes` + `maxInlineRequestImageBytes` | `settings.yaml` 按新名改写，旧名失效 |
| 权限预设 Settings 命名空间改名 | `permission` | `permissionPresets` | 自定义 `cordis.patch.yml` 同步改名 |
| 权限预设事件名改名 | `permission/preset` | `permissionPresets/preset` | 监听该事件的配置同步改名 |

#### 废弃 / 移除

| 项 | 状态 | 替代方案 |
|----|------|----------|
| 图片区域读取（image-region / region reads） | **已移除**（`refactor(image): remove region reads`） | 需裁剪图片时改用文件系统路径上的其他工具 |

#### 问题修复

| 修复 | 证据 |
|------|------|
| Files 解析失败自动回退为内联提交 | `fix(llm-deepseek): fall back when Files resolution fails` |
| Files 超时与流式读超时解耦 | `fix(deepseek): decouple files and stream timeouts` |
| 解析 Files 返回中缺失的 id 列表 | `fix(images): parse listed missing Files ids` |
| 兼容不透明 WebP 缺失 alpha 通道的情况 | `fix(attachment): accept opaque WebP alpha omission` |
| 排除元数据载体与动效走直通路径、校验归一化预算 | `fix(attachment-local): exclude metadata carriers and animation from passthrough` |
| 保持引用字段顺序稳定（便于日志对比） | `fix(attachment-local): keep reference field order stable for logged fixtures` |

> 注：`fix/permission-copy-and-default`（#2608）在该区间被 **revert**（`Revert "Merge pull request #2608 ..."`），
> 相关权限默认值修复未生效，故不计入上表。

## 6. 边界与风险

> **已解决（0.2.2-rc.5）**：GitHub Issue #4 的 LAN 信任围栏问题（空 `trustedHosts` / LAN URL 不带 token）
> 已修复，CI 与冒烟用例 13 用 2 正 3 负对照守护；用例 10 双流分离改由离线 Mock LLM 实测，本地冒烟 0 SKIP。
> 下列为仍需关注的风险。

| 风险 | 等级 | 缓解 |
|------|------|------|
| dsh 预发布版本破坏性变更 | 中 | 锁定 `@deepseek-ai/dsh` `0.2.2-rc.5` 与便携 Node `24.23.0`（`>=24.9.0`）；升级走下载完整包 |
| Node 22.x / 23.x 已不满足 `engines` | 中 | 必须换用含 Node 24.23.0 的完整包，不能只更新 dsh 包 |
| U 盘丢失 → 凭据泄露 | 高 | BitLocker/VeraCrypt 加密 U 盘 |
| 宿主机禁止从可移动盘执行 | 低 | 复制到本地磁盘运行（脚本已支持） |
| exFAT 装社区插件失败 | 低 | 改用 NTFS，或本地磁盘装好再拷回 |
| 端口 3080 冲突 | 低 | `launch-windows.ps1` 自动探测并换端口 |
