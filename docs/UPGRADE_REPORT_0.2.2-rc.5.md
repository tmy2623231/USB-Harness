# USB Harness 升级变更清单：dsh `0.1.5-rc.2` → `0.2.2-rc.5`

> 日期：2026-12-07（本地工作区）。历史归档 `docs/UPGRADE_REPORT_0.1.5-rc.2.md` **不改写**。
>
> 本文按 [RELEASE_README_SYNC.md](./RELEASE_README_SYNC.md) §7–§8 组织。所有数字与结论均来自
> 仓库内已落盘的实测记录（`.tmp-upstream/t2-report.txt`、`final-verify.log`、`compat.log`、
> `diff.log`、`negative-control.log`）、setup 脚本与 `smoke-local.sh`，不凭版本号推测。
>
> **不变量原则**：只记录可复验的断言与实测数字，**不固化会漂移的 git SHA / 分支 tree 值**。
> 版本锁定与单 `main` 分支规范保持不变；包装补丁号规则保持不变。

---

## 一、移植内容

### 1.1 版本锁定同步

| 项 | 旧 | 新 | 依据 |
|----|----|----|------|
| `@deepseek-ai/dsh` | `0.1.5-rc.2` | **`0.2.2-rc.5`** | npm `dist-tags.latest` |
| `engines.node` | `^22.19.0 \|\| >=24.0.0` | **`>=24.9.0`** | npm 包元数据（破坏性变更） |
| 便携 Node.js | `22.23.2`（LTS Jod） | **`24.23.0`**（LTS Krypton） | `nodejs.org/dist/index.json` |
| 版本变量 | `$DshVersion` / `DSH_VERSION` | 均改为 `0.2.2-rc.5` | `scripts/setup-windows.ps1`、`scripts/setup-unix.sh` |
| Node 变量 | `$NodeVersion` / `NODE_VERSION` | 均改为 `24.23.0` | 同上 |
| 分支规范 | 单 `main`（无 `Release`） | 不变 | `RELEASE_README_SYNC.md` §5.1 |
| 版本 / 包装补丁号规则 | dsh 版本，热修复追加 `.N` | 不变 | `RELEASE_README_SYNC.md` §5 |

**破坏性变更**：Node 22.x / 23.x 不再满足 `engines`，老包用户必须下载含运行时的完整包，不能只替换 dsh 包。

### 1.2 上游功能变更移植

| 类别 | 变更 | 本项目处理 |
|------|------|-----------|
| 新功能 | `dsh web` 新增 `--public-url <url>`、`--tls-cert <file>`、`--tls-key <file>` | 文档同步；启动器默认不传，按需手动调用 `dsh web` |
| 新功能 / 优化 | `dsh-app-boot` 重构为 `profile-resolution-bootstrap.js`，原生 symlink-free 模块解析 | 移除旧 `cpSync` 复制回退补丁；FAT32/exFAT 原生兼容，`profiles/node_modules/` 不再多占数百 MB |
| 行为变更 | `dsh-client-connection` 拆为 `client.browser.js` + `client.node.js` | 旧补丁移除（两者均无品牌文案） |
| 行为变更 | `dsh/lib/bin.js` 变薄 shim，品牌替换迁移到新 chunk | 旧补丁移除，新增 `bin-CwxESKe-.js` / `plugin-DC80YBt4.js` 两个补丁 |
| 破坏性变更 | `engines.node >=24.9.0` | 完整包改带 Node 24.23.0；文档全面标注 22/23 不支持 |
| 问题修复 | 上游区间累计修复 + GitHub Issue #5（本项目） | 补丁全量重建避免回滚上游修复；启动器 Web 双流重构 |

### 1.3 `brand-patch` 重建（18 文件 / 12 包）

从 `0.2.2-rc.5` 上游 tarball 全量重建，非整文件沿用旧版产物。校验：

| 校验 | 命令 / 方法 | 结果 |
|------|------------|------|
| 三方基线 | `dsh_patch_compat_check.py --base 0.2.2-rc.5 --target 0.2.2-rc.5 --expect-base 0.2.2-rc.5` | **安全 18 / 需确认 0 / 阻断 0 / 异常 0**；全部基线 `0.2.2-rc.5` |
| 重建幂等 | `rebuild-patch.py --diff` | 零差异，重建结果与上游基线 100% 对应 |
| 浏览器端求值 | `eval-client-module.mjs` 对 4 个 `client.js` | **4/4 PASS（0 FAIL）** |
| 负对照 | 注入未声明标识符 `__usb_negative_control__` | 正确报 `FAIL: ... ReferenceError`，退出码 1 |
| 语法 | `node --check` 逐个文件 | **12/12** 退出码 0 |
| 字面量断言 | `startup.js` / `host-webserver` 的 `0.0.0.0` 拦截计数、base YAML、bin chunk 品牌计数、`index.html` 标题与 polyfill、YAML 解析 | 全部通过（`0.0.0.0` 拦截残留 0；`DeepSeek=0 / USB Harness>=1`） |

**移除的 4 个补丁（已失效 / 无必要）**

| 文件 | 移除原因 |
|------|----------|
| `dsh-app-boot/lib/index.js` | 上游重构为 `profile-resolution-bootstrap.js`（symlink-free 架构），FAT32/exFAT 原生兼容，无需 `cpSync` 复制回退，也省去数百 MB 副本 |
| `dsh-client-connection/lib/client.js` | 上游拆分为 `client.browser.js` + `client.node.js`，均无品牌文案 |
| `dsh-client-ui-renderer/lib/client.js` | 上游已移出标题逻辑且无品牌差异 |
| `dsh/lib/bin.js` | 上游变为薄 shim，无品牌文案（品牌移至新 chunk） |

**新增的 5 个补丁**

| 文件 | 用途 |
|------|------|
| `dsh-host-webserver/lib/index.js` | 移除 `isWildcardAddress` 抛错，放行 `--host 0.0.0.0` |
| `dsh/lib/bin-CwxESKe-.js` | CLI 品牌替换（确保 `dsh --help` 中 `DeepSeek=0 / USB Harness>=1`） |
| `dsh/lib/plugin-DC80YBt4.js` | CLI 品牌替换（同上） |
| `dsh-web-app/presets/cordis.patch.yml` | preset persona 品牌文案 |
| `dsh-web-frontend/dist/favicon-dark.svg` | 暗色模式自绘 USB SVG 图标 |

**核心定制保留（全部有 fail-loud 断言）**

- `--host 0.0.0.0` 双点放行：`dsh-host-webserver/lib/index.js` + `dsh-web-app/lib/startup.js`；
  本机非回环 IPv4 自动加入 `trustedHosts`；`dsh-web-app/lib/index.js` 回环归一化为
  `127.0.0.1:<port>` 并广播 `(LAN: ...)`。
- `dsh-base/cordis.patch.yml`：沿用 `0.1.5-rc.2.7` 决策，`agent-default-model` 保持
  `provider: deepseek` / `model: deepseek-chat`（无路由），并禁用全部官方通道
  （`llm-deepseek` / `llm-deepseek-account` / `deepseek-account` / `web-search-deepseek` /
  `web-deepseek-api`），仅保留自定义 OpenAI 兼容网关。
- 品牌标识与自绘 USB SVG（`brand-official` / `favicon.svg` / `favicon-dark.svg` /
  `manifest.webmanifest` / `index.html` / `system-prompt` / `skill-badge` / `llm-deepseek`）。
- 去 Preview 角标（`conversation`）、权限预设中文化（适配 `PRESET_LABEL_KEYS`）、
  自定义网关引导（`settings-models`）、`index.html` 注入 `crypto.randomUUID` polyfill 与静态资源绝对路径。

### 1.4 peer 依赖补齐清单重定（→ 86 项）

权威工具：`.patch-tools/refscan-registry.py`。放宽上限至 `max_nodes=800, depth<6` 后实测：

| 指标 | 实测值 |
|------|--------|
| 扫描子包 | **314** |
| 发现 peer 依赖 | **110** |
| 主包 `dependencies` 自动覆盖 | **26** |
| 注册表需显式补齐 | **84**（83 个 `@deepseek-ai/dsh-*` + 1 个 `@deepseek-ai/cordis-plugin-group@^1.1.0`） |
| `ws` optional 第三方包 | **2**（`bufferutil@^4.0.1`、`utf-8-validate@^5.0.2`） |
| `$PeerFix` / `PEERS` 合计 | **86 项**，缺失数 0 |

全闭包 **669** 节点实测确认 `react` / `react-dom` / `@types/react` / `@cfworker/json-schema`
**零声明**（`dsh-web-frontend` 前端已由 Vite 预打包进 `dist/assets/vendor-*.js`），
已从补齐清单与 CI `react 18` 断言中移除。

**修正旧文档矛盾**：旧 `README.md` L394 与 `docs/COMPATIBILITY.md` L64 残写「`0.1.5-rc.2` 为 26 个」，
实为把「主包自动覆盖 26 个」误当成补齐数；`0.1.5-rc.2` 实际为 **71 个注册表 peer（77 项含第三方）**。
本次已全部改为据实口径。

---

## 二、冲突差异（保留定制，逐条说明）

| # | 差异点 | 上游行为 | 本项目行为 | 保留原因 |
|---|--------|----------|-----------|----------|
| 1 | `--host 0.0.0.0` | 显式拒绝（安全理由） | 双点放行，默认监听 `0.0.0.0:3080` | U 盘插一台机器、同网段设备访问是核心场景；token 交换 cookie 的 browser-trust fence 兜底，仅限可信内网 |
| 2 | 本机非回环 IPv4 / 地址展示 | 不自动信任；仅打印 `0.0.0.0` | 加入 `trustedHosts`；回环归一化 `127.0.0.1:<port>` 并打印 `(LAN: ...)` | 浏览器不可访问 `0.0.0.0`，需给出可点击地址且 LAN 访问 `/api` 正常 |
| 3 | 符号链接 | 0.2.2-rc.5 上游原生 symlink-free | 沿用上游，不再有复制回退补丁 | FAT32/exFAT 原生兼容，省去数百 MB 副本 |
| 4 | 品牌标识 / 产品名 / 欢迎文案 / 系统提示词 | DeepSeek 品牌 | 「USB Harness」自绘 SVG 标识与文案（含暗色图标） | 去品牌化，避免用户误认为官方发行版 |
| 5 | 官方通道与默认模型 | 官方默认启用 / 官方 provider | `provider: deepseek` / `model: deepseek-chat` 无路由；5 个官方通道全禁用，仅留自定义 OpenAI 兼容网关 | 沿用 `0.1.5-rc.2.7` 决策，不绑定官方通道 |
| 6 | Web 首页 `${title}` / polyfill / 静态资源 | 官方标题、相对路径 | `USB Harness` 标题 + `crypto.randomUUID` polyfill + 静态资源绝对路径 | 兼容旧浏览器与 U 盘本地打开场景 |
| 7 | 权限模式 / Preview 角标 / 网关引导 | 英文 / 有角标 / 官方引导 | 中文化、去角标、引导自定义 OpenAI 兼容网关 | 面向中文终端用户 |

---

## 三、GitHub Issue #5 根因与实测

### 3.1 症状

`win11下使用无法出现web链接`（`ubuntu下使用正常`）：选 `[1]` 启动 Web 后，控制台打印提示与
「按 Ctrl+C 停止服务」，光标停在空白行，**不显示带 token 的 `dsh web:` 链接**，也不报错退出。

### 3.2 根因

`scripts/launch-windows.ps1` 全局 `$ErrorActionPreference = 'Stop'`。旧 `Start-Web` 用
`Invoke-Dsh web ... 2>>$ErrLog | Tee-Object -FilePath $LogFile -Append` 接管输出：
PowerShell 5.1 对**函数**的 `2>>` 重定向会把子进程 stderr 每行包装成终止性 `RemoteException`
（`NativeCommandError`），管道随即中断——URL 行还没回显就被吞，`dsh-web.err.log` 写成 **0 B**，
同时隐藏了 stderr 并叠加管道缓冲。

### 3.3 修复

重构 `Start-Web` 为 `.NET System.Diagnostics.Process` + 并发 `ReadLineAsync()` 主线程双流实时读取：

- stdout / stderr 逐行即时回显并落盘（`AutoFlush`），`dsh web:` 行绿色高亮、stderr 暗灰 / 黄可见；
- 8s / 25s 启动心跳提示，避免用户误判为卡死；
- `try/finally` 中 `taskkill /T /F` 彻底清理子进程树，释放 3080 端口；
- 保留 `--host 0.0.0.0` 与 `--no-open` 上游参数；
- `.patch-tools/smoke-local.sh` 用例 12 与 `.github/workflows/smoke-test.yml` 补齐含负对照的防回归断言
  （禁止 `2>>` + `Tee-Object` 旧写法；必须 `ProcessStartInfo` + 双流重定向 + `AutoFlush`）。

### 3.4 实测证据与负对照

| 项 | 实测结果 |
|----|----------|
| Win11 实机 `scripts/launch-windows.ps1 web` | **3.93 s** 实时打印 `dsh web: http://127.0.0.1:3080/?token=...` 及 LAN 行 |
| 全链路 | `token → 303 → cookie → 200`，`<title>USB Harness</title>` |
| 日志 | `dsh-web.log` **169 B** 含完整 URL |
| 负对照（旧写法） | 抛 `RemoteException`，err.log **0 B**，URL 被吞（精确复现 Issue #5） |
| 负对照（新写法） | 双流各归各位，URL 正常回显与落盘 |
| Ctrl+C 清理 | 3080 端口与 node 子进程**零残留** |

### 3.5 GitHub Issue #4：局域网信任围栏（0.2.2-rc.5）

**症状**：本机 `127.0.0.1:3080` 正常，局域网设备打开设置页报
「加载提供方目录失败: settings are unavailable in this browser」，或 `POST /api/settings/describe` 返回 401/403。

**根因（`0.1.5-rc.2.x`）**：`--host 0.0.0.0` 虽由本项目放行，但 `trustedHosts` 为空；
启动器只打印不含 token 的 `(LAN: ...)` 提示，用户自行替换 IP 后发出裸请求，Host 也不在信任围栏内。

**修复**：

- `dsh-web-app/lib/startup.js` 的 `resolveLanTrustedHosts()` 在 `--host 0.0.0.0` 下把本机非回环 IPv4
  自动加入 `trustedHosts`（端口不写入）；
- `dsh-web-app/lib/index.js` 把 `(LAN: http://<本机IP>:<port>/?token=...)` 完整打印，首次访问直接握手；
- 启动器新增 `Get-TrustedHosts` / `get_trusted_hosts`，把 `config/launch.conf` 的 `trusted_hosts` 与
  `DSH_TRUSTED_HOSTS` 合并去重后转成可重复的 `--trusted-host` 透传，覆盖 VM NAT / WSL2 / Docker / 反代 / 主机名（mDNS）；
- 冒烟用例 13 与 `.github/workflows/smoke-test.yml` 用 `HttpClient`（`AllowAutoRedirect=$false` / `UseCookies=$false`）
  做 2 正 3 负对照：可信 Host 与真实 LAN IP 均 `303` + 非 `Secure` Set-Cookie，`settings/describe` 200 /
  `result.ok=true` / `namespaces>0`；可信 Host 无 Cookie 401、`evil.example` 与未信任 IP 各 403。

> 请求体注意：`payload` 必须是 `{"args":{}}`；`payload: []` 会被 `dsh-api-gateway/lib/index.js:1496`
> 以 `Remote payload must contain exactly one plain-object args field` 拒绝（`result.ok=false`）。

---

## 四、冒烟测试与全链路验证

### 4.1 本地冒烟

`bash .patch-tools/smoke-local.sh` → **退出码 0**：

- 全量用例 **0 SKIP**、0 FAIL，退出码 0。
- 用例 10（CLI 双流分离）：不再因「无 API Key」跳过——用 `.patch-tools/mock-llm-server.mjs`
  （生产 `llm-pi-ai`，0 外网依赖）同时发 reasoning + answer，实测 rc=0、stdout 含「收到」且无推理泄漏、
  stderr 含 `reasoning` + `mock-smoke-reasoning-step`。
- 用例 11：两个启动器菜单 `[1]..[4]` 齐全、无残留已取消项（检查更新 / 切换运行模式）；
  `README.md` 与 `scripts/COMMANDS.md` 中所有「菜单 `[N]`」引用均在 `1..4`。
- 用例 12：Issue #5 防回归静态断言，PASS。
- 用例 13（LAN 信任围栏 E2E，Issue #4）：303 非 Secure Cookie 正对照（`198.51.100.42` + 真实 LAN IP）、
  `settings/describe` `result.ok=true` / `namespaces>0`、401/403/403 三条负对照、启动器透传断言全部 PASS。
- CI 同步：`.github/workflows/smoke-test.yml` 的 Web 探测步骤升级为 LAN 信任围栏 + `--trusted-host` 透传防回归，
  并新增「CLI 双流分离实测（离线 Mock LLM Server）」步骤。

### 4.2 其他验证

- `brand-patch` 三方校验 18 安全 / 0 需确认 / 0 阻断 / 0 异常；基线全为 `0.2.2-rc.5`。
- 4/4 `client.js` 求值 PASS，负对照 FAIL；`node --check` 12/12 退出码 0。
- Win11 冷启动到就绪 URL ≈ 3.93 s（0.1.5-rc.2 ≈ 8.3 s）。
- 版本与 MIT License、单 `main` 分支、包装补丁号规则均保持不变。

---

## 五、README 逐条改动追溯表（§7）

| # | README 位置 | 修改内容 | 对应上游变更 | 变更类别 |
|---|-------------|----------|--------------|----------|
| 1 | 顶部 `dsh` 徽章 | `0.1.5--rc.2` → `0.2.2--rc.5` | dsh 版本升级 | 版本同步 |
| 2 | 💾 U 盘格式要求 | 改标题与机制为「原生无 symlink」；删 `cpSync` 复制回退与数百 MB 副本说明 | `dsh-app-boot` → `profile-resolution-bootstrap.js` | 行为变更 / 废弃项 |
| 3 | 三种格式对比表 / 注意事项 / 选择建议 | 三格式均标「不需要符号链接」；插件安装改为「可选扩展，pnpm 受限」 | 同上 | 行为变更 |
| 4 | ✨ 功能特性 · 格式兼容条 | 改为「原生无 symlink，无需目录复制回退」 | 同上 | 行为变更 |
| 5 | 关于启动与运行速度 · 实测表 | `dsh web` 冷启动 `≈8.3 s` → `≈3.93 s`（0.2.2-rc.5 实测），注明旧版对照 | 原生无 symlink 启动 | 优化 |
| 6 | 同节 · 成因 / 优化建议 | 删「创建链接 / 复制回退」开销，改为原生解析；「首启 8.3 s」→「3.93 s」 | 同上 | 优化 |
| 7 | 版本锁定 · 表格 | dsh → `0.2.2-rc.5`；Node → `24.23.0` (Krypton)；`>=24.9.0`；标注 22/23 不支持 | `engines.node` 收紧 | 破坏性变更 |
| 8 | 版本锁定 · peer 说明 | 修正「26 个」为 71（旧版实际）；新增 86 项推导（314/110/26/84+2）与 4 包零声明 | peer 清单重定 | 问题修复 / 修正矛盾 |
| 9 | 新增 `### dsh 0.2.2-rc.5 变更要点（相对 0.1.5-rc.2）` | 五类表：Node 破坏性、`web` 新参数、symlink-free、Issue #5、废弃 4 补丁 | 本次升级整体 | 版本同步 |
| 10 | 同上 · 定制差异表 | 更新为 6 项：双点放行、LAN / 回环、symlink-free、品牌（含暗色图标）、官方通道全禁用、默认模型沿用 | 补丁重建与定制保留 | 冲突差异 |
| 11 | 维护者升级流程 | 「14 个包」→「12 个包」；补充 Node 完整包提示 | 补丁包数变化 | 版本同步 |
| 12 | 文档表 | 新增 `UPGRADE_REPORT_0.2.2-rc.5.md` 链接，旧报告标为历史归档 | 本次升级归档 | 文档同步 |
| 13 | 安全须知 · 局域网设备首次访问（新增小节） | LAN 行带 token 的首次访问步骤、401/403 判据、`trusted_hosts` / `DSH_TRUSTED_HOSTS` 示例 | GitHub Issue #4 修复 | 问题修复 |
| 14 | dsh 0.2.2-rc.5 变更要点表 / 定制差异表 | 新增 Issue #4 修复行；定制差异第 2 行补 LAN token 与额外 Host 透传 | LAN 信任围栏 + `--trusted-host` | 问题修复 |

**明确未改动的区块及原因**：

- **启动菜单块 / 两种用法 / token 握手机制**：四项菜单结构与 browser-trust fence 机制本次无上游变更，仍有效；
  但 LAN 行改为打印带 token 的完整地址（见新增小节）。所有「菜单 `[N]`」引用保持在 `1..4`（冒烟用例 11 守护）。
- **中国网络 / 离线安装、软重置、License、致谢**：本次无相关上游变更，内容仍有效，按规范「不删有效内容」保留。
- **功能特性中的图片输入（多模态）**：0.1.5-rc.2 引入的管线本次未见移除，保留。
- **`docs/UPGRADE_REPORT_0.1.5-rc.2.md`**：历史事实归档，按要求不改写。

---

## 六、验收检查表（§8）

- [x] 两处版本变量已改为 `0.2.2-rc.5` / `24.23.0`，且与 `brand-patch` 基线一致
- [x] `brand-patch` 已按「新基线 + 定制意图」重建（18 文件 / 12 包），每个定制点有 fail-loud 断言
- [x] `$PeerFix` / `PEERS` 已按静态依赖闭包扫描重定（86 项，缺失数 0）
- [x] 五类变更均已分类，无遗漏、无凭空推测
- [x] 破坏性变更（Node `>=24.9.0`）已给旧用法标注 + 替代方案（下载含运行时完整包）
- [x] 功能特性、安装升级、版本与依赖、命令 / 参数示例、兼容性说明五个区块均已检查
- [x] 与上游的定制差异已逐条列出并说明原因（冲突时保留定制）
- [x] 现有结构与标题层级未被破坏，仍有效的内容未被删除
- [x] 旧版本残留扫描通过（历史归档与对比章节除外），全文无过时版本号 / 菜单号残留
- [x] 冒烟测试全绿：**0 SKIP / 0 FAIL**（用例 10 离线 Mock LLM 双流分离、用例 13 LAN 信任围栏 E2E 均 PASS）
- [x] CI 同步：`smoke-test.yml` 含 LAN 信任围栏（2 正 3 负 + 启动器透传）与离线 Mock LLM 双流实测两个步骤
- [x] GitHub Issue #4 已修复并留防回归：本机 IPv4 自动信任、`(LAN: ...)` 带 token、`trusted_hosts` / `DSH_TRUSTED_HOSTS` 透传 `--trusted-host`
- [x] 仓库卫生：`.gitignore` 排除 `.qoder/`，新增 `SECURITY.md` 与 `.github/ISSUE_TEMPLATE/`
- [x] 全量文档同步：README、CHANGELOG、RELEASE_NOTES、COMPATIBILITY、ARCHITECTURE、DEPLOYMENT、TROUBLESHOOTING、COMMANDS、launch.conf
- [x] 多粒度隐私扫描 0 泄露
- [x] 改动清单已输出，逐条可追溯到上游变更或 Issue #5

---

## 七、隐私扫描结果

### 7.1 扫描范围与规则

覆盖本次**全部新增与修改文档**：`README.md`、`CHANGELOG.md`、`.github/RELEASE_NOTES.md`、
`docs/COMPATIBILITY.md`、`docs/ARCHITECTURE.md`、`docs/DEPLOYMENT.md`、
`docs/TROUBLESHOOTING.md`、`docs/UPGRADE_REPORT_0.2.2-rc.5.md`、`scripts/COMMANDS.md`、
`config/launch.conf`。

| 规则 | 模式 | 结果 |
|------|------|------|
| 疑似 API Token | `sk` 前缀 + 16 位以上字母数字（不写出字面前缀，避免自命中） | 0 |
| 真实密钥赋值 | `api_key=` / `apiKey:` 后接真实值 | 0（仅 `<...>` / `...` 占位说明） |
| 私有 IP | `192\.168\.` / `10\.` / `172.(16-31).` | 0（仅 `127.0.0.1` / `0.0.0.0` 与 RFC 5737 文档地址，已排除） |
| 本机用户名 | 本地账号片段（三段式用户名） | 0（仓库 owner 名为公开 URL 组成部分，非个人信息，已排除） |
| 个人网关 / 模型名 | 具体域名 / 账号 / 私有模型 ID | 0（统一用 `your-gateway.example.com` / `<本机IP>` 等占位） |

### 7.2 结论

**0 泄露**。未在任何新增 / 修改文档中固化密钥、token、真实凭据、私有 IP、本机用户名或个人网关 / 模型名。
历史归档 `docs/UPGRADE_REPORT_0.1.5-rc.2.md` 按禁令不改写；本轮不固化任何 git SHA 或分支 tree 值，
只保留可复验的不变量断言。

### 7.3 敏感路径防护确认

- `data/dsh/.credentials.yaml`、`data/`、`work/`、`.cache/` 均不入 git，文档仅引用路径、不写内容。
- 启动器不自动打开浏览器；token 仅在控制台出现，文档只说明其用途与「不要外传」的注意事项，
  不写入任何真实 token 值。
