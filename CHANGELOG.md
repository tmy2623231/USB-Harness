# 更新日志

本项目（USB Harness）自身的版本变更记录。
上游 `deepseek-harness (dsh)` 的逐条变更见
[docs/COMPATIBILITY.md](docs/COMPATIBILITY.md#5-版本变更追踪)。

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/)，
版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

> **版本体系**：自 `0.1.1-rc.2` 起，**项目版本号 = 适配的 dsh 版本**（Release tag、
> HARNESS_VERSION 均与 dsh 版本一致）；如需发布「不涉及上游变更」的包装热修复，
> 在 dsh 版本后追加包装补丁号，如 `0.1.1-rc.2.1`。`v1.0.0`–`v1.0.5` 为旧版外壳自编号，已弃用。

---

## [0.2.2-rc.5] — 2026-12-07

> **上游版本升级**：`@deepseek-ai/dsh` `0.1.5-rc.2` → `0.2.2-rc.5`（npm `dist-tags.latest`），
> 便携 Node `22.23.2` (Jod) → `24.23.0` (Krypton)，`engines.node` 收紧为 `>=24.9.0`。
> **破坏性变更：Node 22.x / 23.x 不再支持**，须下载含运行时的完整包，不能只替换 dsh 包。

### 升级

1. **版本锁定与补丁基线同步**：两个 setup 脚本版本变量改为 `0.2.2-rc.5` / `24.23.0`；
   `brand-patch` 从上游 tarball 全量重建（18 文件 / 12 包），
   `dsh_patch_compat_check.py --base 0.2.2-rc.5 --target 0.2.2-rc.5 --expect-base 0.2.2-rc.5`
   判定安全 18 / 需确认 0 / 阻断 0 / 异常 0；`eval-client-module.mjs` 4/4 PASS（负对照 FAIL），
   `node --check` 12/12 退出码 0。
2. **peer 补齐清单重定（→ 86 项）**：放宽上限至 `max_nodes=800, depth<6` 后扫描 314 子包，
   发现 110 个 peer，主包自动覆盖 26 个，注册表补齐 84 个（83 个 `@deepseek-ai/dsh-*` + 1 个
   `@deepseek-ai/cordis-plugin-group@^1.1.0`），加 2 个 `ws` optional 第三方包
   （`bufferutil@^4.0.1`、`utf-8-validate@^5.0.2`）共 86 项。
   修正旧文档「26 个」矛盾（0.1.5-rc.2 实为 71 个注册表 peer / 77 项含第三方）。
   全闭包 669 节点确认 `react` / `react-dom` / `@types/react` / `@cfworker/json-schema` 零声明，
   已移出补齐清单与 CI `react 18` 断言。
3. **补丁增删**：移除 4 个失效补丁（`dsh-app-boot/lib/index.js` 的复制回退、
   `dsh-client-connection/lib/client.js`、`dsh-client-ui-renderer/lib/client.js`、
   `dsh/lib/bin.js` 品牌补丁）；新增 5 个（`dsh-host-webserver/lib/index.js`、
   `dsh/lib/bin-CwxESKe-.js`、`dsh/lib/plugin-DC80YBt4.js`、
   `dsh-web-app/presets/cordis.patch.yml`、`dsh-web-frontend/dist/favicon-dark.svg`）。
   `--host 0.0.0.0` 双点放行、LAN 信任、品牌与默认模型等核心定制全部保留且有 fail-loud 断言。

### 优化

- **原生 symlink-free 启动**：上游 `dsh-app-boot` 重构为 `profile-resolution-bootstrap.js`，
  FAT32/exFAT 原生兼容，`profiles/node_modules/` 不再多占数百 MB 副本。
- **冷启动更快**：Win11 实机到就绪 URL 约 **3.93 s**（0.1.5-rc.2 约 8.3 s）。
- **新参数**：`dsh web` 新增 `--public-url <url>` / `--tls-cert <file>` / `--tls-key <file>`
  （启动器默认不传，按需手动调用）。

### 修复（GitHub Issue #5：`win11下使用无法出现web链接`）

- **症状**：Win11 下选 `[1]` 启动 Web 后终端停在空白光标，不显示带 token 的 `dsh web:` 链接（Ubuntu 正常）。
- **根因**：PowerShell 5.1 全局 `$ErrorActionPreference='Stop'` 下，旧 `Start-Web` 用
  `2>>$ErrLog` 加 `Tee-Object` 管道接管输出，stderr 每行被包装成终止性 `RemoteException`
  （NativeCommandError），管道中断、URL 行被吞，`dsh-web.err.log` 写成 0 B。
- **修复**：`Start-Web` 改用 .NET `Process` + 并发 `ReadLineAsync()` 双流实时读取，
  stdout/stderr 即时 `AutoFlush` 落盘并回显（`dsh web:` 绿色高亮、stderr 暗灰/黄可见），
  8s/25s 启动心跳，`try/finally` 中 `taskkill /T /F` 清理子进程树释放端口。
- **防回归**：冒烟用例 12 与 `smoke-test.yml` 补齐含负对照的断言。

### 修复（GitHub Issue #4：局域网信任围栏）

- **症状**：局域网设备打开设置页报「加载提供方目录失败: settings are unavailable in this browser」，
  或裸 LAN 地址 401、带 token 的 Host 仍 403。
- **根因**：`0.1.5-rc.2.x` 的 `trustedHosts` 为空，本机非回环 IPv4 不在信任围栏；
  启动器打印的 `(LAN: ...)` 只是地址提示、不含 token。
- **修复**：`--host 0.0.0.0` 时自动信任本机所有非回环 IPv4；`(LAN: ...)` 改为打印带 token 的完整地址；
  启动器把 `config/launch.conf` 的 `trusted_hosts` 与环境变量 `DSH_TRUSTED_HOSTS` 合并去重后
  转成可重复的 `--trusted-host` 透传（Windows `Get-TrustedHosts` / Unix `get_trusted_hosts`），
  覆盖 VM NAT / WSL2 / 反向代理 / 主机名（mDNS）场景。
- **防回归**：本地冒烟用例 13 与 `smoke-test.yml` 用真实 HTTP 做 2 正 3 负对照
  （303 非 Secure + `settings/describe` 200 + 401/403/403 + 启动器透传断言）。

### 验证

- Win11 实机：3.93 s 打印 `dsh web: http://127.0.0.1:3080/?token=...` 与 LAN 行；
  `token → 303 → cookie → 200` 且 `<title>USB Harness</title>`；`dsh-web.log` 169 B 含完整 URL；
  负对照证实旧写法抛 `RemoteException` / err.log 0 B；Ctrl+C 后 3080 端口与 node 子进程零残留。
- 冒烟：`bash .patch-tools/smoke-local.sh` 退出码 0，**全量 0 SKIP**——用例 10 用离线 Mock LLM Server
  （生产 `llm-pi-ai` 链路，0 外网依赖）实测双流分离：stdout 为最终答案「收到」且无推理泄漏，
  stderr 含 `reasoning` + `mock-smoke-reasoning-step`；用例 13 LAN 信任围栏 E2E 正/负对照全通过。
- CI：`smoke-test.yml` 新增「CLI 双流分离实测（离线 Mock LLM Server）」步骤，
  并把原 Web 探测步骤升级为 LAN 信任围栏 + `--trusted-host` 透传防回归（2 正 3 负对照）。
- 仓库卫生：`.gitignore` 排除 `.qoder/`；新增 `SECURITY.md` 与 `.github/ISSUE_TEMPLATE/`
  （bug_report / feature_request / config）。
- 文档：README / COMPATIBILITY / ARCHITECTURE / DEPLOYMENT / TROUBLESHOOTING / COMMANDS /
  RELEASE_NOTES 全量同步；新增 `docs/UPGRADE_REPORT_0.2.2-rc.5.md`；多粒度隐私扫描 0 泄露。

---

## [0.1.5-rc.2.8] — 2026-09-18

> **包装热修复**：不涉及上游 dsh 变更。仅一处修复：`launch.bat` 的 UTF-8 中文
> 注释在 GBK 代码页下被错误拆分、部分被当作命令执行，双击启动时刷一串
> 「不是内部或外部命令」乱码报错。控制逻辑零变更。

### 修复

1. **启动时乱码报错（「不是内部或外部命令」刷屏）**。
   - 根因：`0.1.5-rc.2.7` 重写 `launch.bat` 时写了 UTF-8 中文注释，而 cmd 在
     zh-CN 系统按 GBK 代码页逐字节解析 `.bat`，中文被错误拆分后其中一部分被
     当作命令执行（报错内容即注释片段的乱码）。
   - 修复：`launch.bat` 恢复**纯 ASCII**（注释改回英文），控制逻辑一行未动
     （`break off` + Ctrl+C 后 `:loop` 重进菜单 + `.cache\launcher-exit.flag`
     退出标记 + 显式参数单次执行）。
   - 中文文案本就都在 `.ps1`（带 BOM 的 UTF-8）与 `.sh`（bash 原生兼容）层，
     不受影响；`scripts/launch-windows.ps1` 头部新增「launch.bat 保持纯 ASCII」
     契约说明，防止回归。

---

## [0.1.5-rc.2.7] — 2026-09-18

> **包装热修复**：不涉及上游 dsh 变更。七项启动器与文案整改：
> 取消检查更新、去掉版本展示、清除内部占位符与个人信息、Web 启动输出重排（不再自动开浏览器）、
> 修复 Ctrl+C 连带退出、菜单文案对齐 dsh 的「命令模式」。

### 变更

1. **取消「检查更新」**。菜单 `[3] 检查更新` 移除，升级与检查更新相关代码全部删除：
   - 启动器菜单收缩为四项：`[1] 启动 Web 界面 / [2] 命令模式 / [3] 重置 / [4] 退出`
     （重置 `[4]`→`[3]`、退出 `[5]`→`[4]`，`[2]` 编号不变）；
   - 删除 `check-update` / `upgrade` 直通分支与启动时的升级残留裁决调用；
   - **删除 `scripts/upgrade-windows.ps1` 与 `scripts/upgrade-unix.sh`**；
   - CI 删除「检查更新脚本冒烟」步骤。
   - 不内置自动升级的原因：`brand-patch` 是整文件快照覆盖，原地升级 dsh 会
     静默覆盖 14 个包的定制。升级唯一路径 = 下载新完整包（`data/dsh/` 沿用）。

2. **不再展示「程序版本」**。横幅与状态面板的 `版本 : v…` / `程序版本 : …（未记录（旧版包））`
   两行删除，`Get-HarnessVersion` / `get_harness_ver` 一并移除（`HARNESS_VERSION` 文件保留）。

3. **清除 `pi-ai` 占位符**。默认模型 `provider: pi-ai` 是空引用——对应的适配器没被任何人启用，
   一跑就报 `NO_ADAPTER: no adapter registered for provider "pi-ai"`，看着像程序坏了。
   改为 `provider: deepseek` / `model: deepseek-chat`，但**不给它任何路由**
   （官方适配器仍禁用，无凭据即无路由，不绑定官方通道；首次在「设置 → 模型」配好即覆盖）。
   内部的 `llm-pi-ai` 适配器挂载**保留**——那是 Web 模型页写自定义网关的机制，动了会坏设置页。

4. **清除个人信息**。文档审计记录中引用的个人网关域名与账号片段全部脱敏。

5. **Web 启动输出重排，不再自动打开浏览器**。原「启动 Web 界面（http://127.0.0.1:3080）+
   本机访问/局域网访问/功能完整请用本机地址…」改为：

   ```
   [启动] 启动 Web 界面
     正在启动服务，请稍候…
     启动服务后,会显示url(ctrl+鼠标左键 打开网页)
     （web: 开头、带 token 的那行才是可点击的完整地址）
     LAN: http://<本机IP>:3080
     按 Ctrl+C 停止服务
   ```

   `web:` 行由 dsh 就绪后自己打印（带 token、可直接点击）；删除了端口轮询自动开浏览器的逻辑
   （`Start-Job` / `xdg-open` 轮询段），启动器不再代开浏览器。

6. **修复 Ctrl+C 连带退出**。原 `launch.bat` 直调 PowerShell，Ctrl+C 时 cmd 弹
   「终止批处理操作吗(Y/N)?」，即便答 `n` 整个启动器也退出了。现改为：
   `break off` 关闭 cmd 的 Ctrl+C 检查 + 退出标记（菜单选「退出」时写
   `.cache\launcher-exit.flag`）+ 循环重进——Ctrl+C 只打断当前这一轮（服务停了），
   自动回到菜单；显式传动作参数（`web`/`cli`/…）时行为不变、只跑一次。

7. **「单次任务 CLI」更名「命令模式」**。上游把 headless 的入参叫 task（命令行视角），
   但对启动器用户来说输入的就是一条命令、跑完即退。菜单项、提示语、等价命令示例、
   状态面板标签（`CLI（单次任务 task）`→`命令模式（dsh --profile headless）`）、
   `[task]` 前缀（→`[command]`）全部对齐。

### 测试

- 冒烟用例 11 更新：菜单断言 `1..5` → `1..4`；新增「菜单不得残留已取消项（检查更新/切换运行模式）」断言；
  菜单号引用扫描文件列表移除已删除的升级脚本。

---

## [0.1.5-rc.2.6] — 2026-09-18

> **包装热修复**：不涉及上游 dsh 变更。取消「先切换模式、下次启动才生效」的绕路，
> 改为菜单里直接选要哪种用法。

### 变更（启动器菜单：取消「切换运行模式」）

**问题**：原菜单是

```
[1] 启动（当前模式：Web 界面 / CLI 单次任务）
[2] 检查更新
[3] 重置
[4] 切换运行模式（Web 界面 ⇄ CLI 单次任务）
[5] 退出
```

要跑 CLI 得先按 `[4]` 切模式、再按 `[1]` 启动——**绕一圈还容易忘**。
本质问题是：运行模式几乎总是「**这一次**」的选择，
却用「先改持久配置、下次生效」的交互去表达它。

**现在**：

```
[1] 启动 Web 界面（图形化，浏览器访问）
[2] 单次任务 CLI（输入一个 task，跑完打印答案后退出）
[3] 检查更新（程序与 dsh 版本）
[4] 重置（清配置数据，保留运行环境，无需下载）
[5] 退出
```

选完即执行。**不再有「当前处于哪个模式」的概念**，也就不存在忘记切换的问题。

- `config/launch.conf` **保留并继续维护**：它只在**不带参数直接启动**时作默认值。
  菜单选择**不写回**该文件——菜单选择是一次性动作，写回会让「上次点了什么」
  悄悄影响下次启动，反而更难预期。
- 移除已无调用者的 `Set-LaunchMode`（Windows）/ `set_launch_mode`（Linux）死代码。
- 状态面板「运行模式」改为「默认模式」，并注明「菜单直接选，无需切换」。

### 修复（菜单改号引发的文档错位）

菜单项编号平移（检查更新 `[2]`→`[3]`、重置 `[3]`→`[4]`）后，
仓库里散落的「菜单 `[N]` 会提示」类引用会**把用户指到错误的功能上**。已全部同步：

| 文件 | 修正处 |
|------|--------|
| `README.md` | 菜单块、功能列表、模式章节、目录树注释 |
| `scripts/COMMANDS.md` | 日常使用表、检查更新章、升级章、FAQ |
| `scripts/upgrade-windows.ps1` | 2 处提示语 |
| `scripts/upgrade-unix.sh` | 1 处提示语 |

### 新增（冒烟用例 11：菜单结构与文档菜单号引用合法性）

守护两件事：① 两个启动器菜单五项齐全、且不再残留「切换运行模式」项；
② 所有「菜单 `[N]`」引用的编号都落在 `1..5` 内。
**阴性对照已验证**：注入「菜单 `[9]`」后该用例正确报 FAIL。

> 冒烟结果：**用例总数 15，通过 14，失败 0，跳过 1，通过率 100%（已执行 14 项）**。

### 文档（澄清 CLI 单次任务的设计意图）

`README.md` 与 `scripts/COMMANDS.md` 补充说明 **CLI 为什么只能单次**——
这是上游 `headless` 档位的**有意设计**（给一个任务、拿一个答案、退出，便于脚本调用），
不是缺陷；想多轮持续对话请用 Web 界面，两者是同一个 agent 的两个外壳。

同时更正此前「上游没有交互式 TUI 档位」的**不准确表述**：
准确说法是上游**预留了 `tui` 档位接口但未出货**——
`dsh --help` 示例里的 `--profile tui` 自带限定条件
（`assuming the tui profile is installed`），官方出货 bundle 清单里没有 `tui`，
实测报 `profile "tui" does not exist`。
另注：npm 上的 `@deepseek-ai/dsh-terminal` **不是**终端界面，
那是给 agent 驱动 PTY 会话用的工具。

---

## [0.1.5-rc.2.5] — 2026-09-18

> **包装热修复**：不涉及上游 dsh 变更。修复 CLI 单次任务模式下
> **推理过程被渲染成满屏红字、把最终答案淹没**的问题。

### 修复（CLI 模式满屏红字 `NativeCommandError` —— 用户可感知）

- **现象**：CLI 模式跑任务时终端刷出红字
  ```
  node.exe : dsh: reasoning:
  + CategoryInfo : NotSpecified: (dsh: reasoning::String) [], RemoteException
  + FullyQualifiedErrorId : NativeCommandError
  ```
  **而实际上任务成功了** —— 答案就打在终端里，只是被红字盖住。
- **根因**：headless 档位按上游设计把输出分成两条流 ——
  *"stream reasoning to **stderr**, print the final assistant message [to stdout]"*。
  启动器原先用 `Invoke-Dsh --profile headless $task 2>>$CliErr | Tee-Object`，
  PowerShell 原生命令管道会把子进程的**每一行 stderr 包成 ErrorRecord 渲染成红字**。
  另外实测 `2>>` 重定向还会让 `dsh-cli.err.log` **写成 0 字节**，日志同时失效。
- **修复**：改用 .NET `System.Diagnostics.Process` 分别读取 stdout / stderr
  （两条流并发读，避免 pipe 缓冲区写满互相死锁）：
  - stdout → 「===== 最终答案 =====」区块正常回显
  - stderr → 仅提示已写入 `dsh-cli.err.log`，不刷屏
  - 退出码非 0 时才显示错误详情；识别到 `NO_ADAPTER` 时额外给出「去 Web 界面配模型」的指引
  - 等待期间给一句「dsh 正在思考…（推理过程属于正常输出，不是报错）」呼吸提示
- **Linux 同步**：`launch.sh` 的 `start_cli()` 同步改为 stdout/stderr 分流落盘
  （原先 `2>&1 | tee` 混流，推理与答案糊在一起分不清）。
- **实测证据**（用户真实模型配置）：
  ```
  stdout  7 字节   → 收到
  stderr 123 字节  → dsh: reasoning: …
  退出码 0
  ```

### 修复（冒烟统计口径 —— 报告自相矛盾）

- **现象**：摘要显示「失败 1」，但明细里找不到任何 `FAIL` 行。
- **根因**：`record()` 的统计是 `if PASS then PASS++ else FAIL++`，
  **`SKIP` 被算进了 FAIL**。这是引入三态判定时留下的口径漏洞。
- **修复**：改为四态分开计（`PASS` / `SKIP` / `FAIL` / `TIMEOUT`），
  通过率分母只取「已执行」的 `PASS + FAIL`，摘要同时列出用例总数与跳过数；
  结论只看 `FAIL`，但若有 `SKIP` 会显式提示「有 N 项因前置条件不足被跳过」，
  避免绿灯给得太满。

### 变更（冒烟用例 6 的断言口径：从「实现方式」改为「验收意图」）

用例 6 原本断言 `Start-Cli` 里存在 `Invoke-Dsh --profile headless` 这个**调用模式**。
本次改用 .NET `Process` 启动后该调用行消失，**断言立刻误报 FAIL，而实际行为更正确** ——
说明旧断言把「实现方式」当成了「验收条件」。
已改为：剥离注释与纯输出行后，在剩余可执行行里找 `--profile headless`
（与用例 9 同一套剥离逻辑）。**阴性对照已验证**：故意去掉 `headless` 时正确报 FAIL。

### 新增（冒烟用例 10：CLI 双流分离 —— 行为验证）

真实跑一个 headless 任务，断言 stdout 有内容、stderr 有内容、且 stderr 含 `reasoning`。
这是**行为验证**而非静态检查，直接覆盖本次缺陷。
无可用模型时记 `SKIP`（前置条件不足），不算失败。

> 冒烟结果：**用例总数 14，通过 13，失败 0，跳过 1，通过率 100%（已执行 13 项）**。
> 唯一 SKIP 是用例 10 —— 冒烟环境无模型凭据；已用**用户真实模型配置**单独验证该断言成立
> （stdout 7 B / stderr 123 B / 退出码 0）。

---

## [0.1.5-rc.2.4] — 2026-09-18

> **仓库维护**：不涉及任何代码或产物变更，**无需重新下载包**。
> 仅删除冗余的 `Release` 分支并确立单分支规范。

### 变更（分支规范：只保留 `main`）

- **删除远程与本地 `Release` 分支**。删除时两者与 `main` 同为 `7a5849e`，
  **自创建起从未分叉**，属零风险操作。
- **删除依据（逐项核查）**：

  | 检查项 | 结果 |
  |--------|------|
  | workflow 是否引用 `Release` | 无 |
  | 脚本/文档是否硬引用 `Release` | 无 |
  | Releases 的 `target_commitish` | 全部为 `main` |
  | 历史 tag 是否在 `main` 上 | `0.1.5-rc.2.2` / `.2.3` 均在 |
  | CI 触发条件 | `push: tags` + `workflow_dispatch`，与分支无关 |

- **删除后核验**：远程仅剩 `main`；**7 个 tag 全部完好**
  （`0.1.1-rc.2`、`0.1.1-rc.2.1`、`0.1.1-rc.2.2`、`0.1.5-rc.2`、
  `0.1.5-rc.2.1`、`0.1.5-rc.2.2`、`0.1.5-rc.2.3`）；Releases 页面不受影响。

### 新增（`docs/RELEASE_README_SYNC.md` §5.1 分支规范）

写明「只有 `main` 一个长期分支」及其依据：**Releases 挂在 tag 上而非分支上**、
CI 由 tag 触发、并行分支会造成"哪条才是发布线"的歧义。
并明确：确需发布前冻结时，用**短暂的** `hotfix/<版本>` 分支，合并回 `main` 后立即删除；
**切勿**再建 `Release` / `release` / `stable` 之类的并行长期分支。

> **历史记录不改写**：`docs/UPGRADE_REPORT_0.1.5-rc.2.md` 中关于双分支同步的内容
> 是当时的**事实存档**（当时的需求确实要求 `main` 与 `Release` 一致），保留原样。

---

## [0.1.5-rc.2.3] — 2026-08-31

> **包装热修复**：不涉及上游 dsh 变更。修复 `launch.sh`（Linux/macOS）
> **CLI 模式从未跟进 0.1.5 改造**的平台分支漂移缺陷，并把两个启动器的文案
> 与上游 dsh 术语对齐。

### 修复（`launch.sh` CLI 模式在 0.1.5 上必失败 —— 严重）

- **现象**：Linux/macOS 下选 `[1] 启动`（CLI 模式）直接报
  `error: --profile <name> is required`；而同一功能在 Windows 下正常。
- **根因**：`0.1.5-rc.2.1` 只改了 `scripts/launch-windows.ps1`，`launch.sh`
  **被漏掉**。它仍在调用裸 `dsh`——这是 0.1.5 之前的旧设计前提
  「不带子命令进入交互式 TUI」。该档位在 0.1.5 已不存在（上游档位只剩
  `web` / `acp` / `headless` / `sdk`），裸跑必然报错。
- **修复**：`start_cli()` 改为提示输入 task → 调用
  `dsh --profile headless "<task>"`，与 Windows 版语义完全一致。
- **教训**：这是典型的**平台分支漂移**——同一功能有两份实现，改动只落在一份上。
  原有冒烟用例 6 只检查 Windows 启动器的传参，因此全程绿灯。
  已补**用例 9**：对两个启动器做同一组语义断言，强制保持同步。

### 变更（CLI 模式文案与上游 dsh 对齐）

上游 `dsh --profile headless --help` 原文：

```
Usage: dsh --profile headless [options] [task...]
Arguments:
  task        the task text; multiple words are joined by spaces
Answer one task, stream reasoning to stderr, print the final assistant message, and exit.
```

据此把两个启动器的界面文案统一为**「任务 / task」**表述：

| 位置 | 原文案 | 新文案 |
|------|--------|--------|
| 模式标签（状态面板 / 主菜单） | `CLI（单次任务）` | `CLI（单次任务 task）` |
| 模式切换菜单 | `[2] CLI 单次任务（输入任务，跑完打印答案后退出）` | `[2] CLI 单次任务（输入一个 task，跑完打印答案后退出）` |
| 输入提示 | `任务:` | `task:`（并附「请输入任务内容 / task」） |
| 回显前缀 | `[执行] <task>` | `[task] <task>` |
| 功能说明 | （无） | 新增「等价命令: `dsh --profile headless "<task>"`」一行 |

`config/launch.conf` 的 `mode = cli` 取值**保持不变**（向后兼容，老配置无需改动）。

### 新增（冒烟用例 9：启动器一致性）

对 `scripts/launch-windows.ps1` 与 `launch.sh` 断言同一组语义：
①真实调用行带 `--profile headless`；②无残留的失效 TUI 文案；③采用上游 `task` 术语。

> **这个用例本身踩过一次坑（记录在案）**：初版断言写成
> `grep -qE -- '--profile[[:space:]]+headless'`，**阴性对照没抓到故意植入的 bug**——
> 因为函数体里那行给人看的提示 `echo "  等价命令: dsh --profile headless \"<task>\""`
> 本身就含 `--profile headless`，把断言喂饱了。这是**自我满足断言**：命中的是自己写的
> 文档字符串，不是被验的调用路径。已改为**先剥掉注释与 `echo`/`Write-Host` 行，
> 再在剩余可执行行里匹配**。修复后阴性对照（两个启动器分别植入 bug）均正确报 FAIL。

### 新增（README：启动速度说明）

补充实测数据与优化建议：便携 node 冷启动 ≈0.75 s、模块解析 ≈1.3 s、
**`dsh web` 冷启动到可响应 ≈8.3 s**、握手 ≈4 ms、带 cookie 取首页 ≈7 ms（28.5 KB）；
浏览器侧 41 个 UI 包共约 9.8 MB 是「感觉慢」的主因。
优化建议按性价比排序：包放本机硬盘、杀软白名单、Web 服务常驻、用 `127.0.0.1` 而非局域网 IP。

---

## [0.1.5-rc.2.2] — 2026-09-17

> **包装热修复**：不涉及上游 dsh 变更。修复 `0.1.5-rc.2.1` 产物中
> **Web 界面无法加载插件**的严重缺陷。**所有 `.1` 用户请升级到本版。**

### 修复（Web 页面 "Failed to load plugins" —— 严重）

- **现象**：打开 Web 页面显示
  ```
  Failed to load plugins
  @deepseek-ai/dsh-client-ui-permission-presets
  failed to apply loader entry 204619: (…): t is not defined
  ```
  浏览器控制台：`ReferenceError: t is not defined`。
- **根因**：`brand-patch/@deepseek-ai/dsh-client-ui-permission-presets/lib/client.js`
  是我们的定制文件。定制意图是把 locale 查找函数 `t` 贯穿到
  `permissionDefaultOf` 与控制器，以便**预设标签走本地化**；
  但只改了 3 处调用，**漏把 `t` 加进构造函数形参**：

  ```diff
  - constructor(describeFace, ctx, schema) {      // ← 形参没有 t
  + constructor(describeFace, ctx, schema, t) {
      this.describeFace = describeFace;
      this.ctx = ctx;
      this.schema = schema;
      this.t = t;                                 // ← 引用了不存在的主张
    }
  ```
  调用点也需同步补传：

  ```diff
  - new PermissionPresetSettingsController(ctx.settingsScope.describe(), ctx, ctx.settingsSchema)
  + new PermissionPresetSettingsController(ctx.settingsScope.describe(), ctx, ctx.settingsSchema, t)
  ```
- **影响面**：**仅影响 Web 界面**（该模块只在浏览器端加载）。
  CLI / headless 路径不加载此模块，因此 CLI 侧看起来一切正常——
  这也是它此前躲过全部检查的原因。

### 修复（三道既有检查为何都没拦住）

| 检查 | 为什么没拦住 |
|------|--------------|
| `node --check` 语法检查 | `ReferenceError` 是**运行时**语义错误，语法完全合法 |
| 补丁基线校验（17 项意图断言） | 只回答「定制意图在不在」，不回答「代码能不能跑」 |
| CLI 冒烟（--version / --help / headless） | **根本不加载浏览器端 bundle** |

- **新增用例 7「brand-patch 浏览器端模块可求值」**（本地冒烟，用例数 10 → 11）
  与对应 CI 步骤 **「补丁浏览器端模块可求值断言」**：
  用最小模块环境**真的把 `client.js` 求值一次**，让它自己跑出运行时错误。
- 新增工具 `.patch-tools/eval-client-module.mjs`，判定为三态：
  - `FAIL` —— `ReferenceError`（补丁自身引用了未声明的标识符）→ 必须修
  - `PASS` —— `apply()` 执行完成
  - `SKIP` —— 抛出 `TypeError`（检查工具的替身 ctx 能力不足，非补丁缺陷）
  
  三态设计是刻意的：把「工具自身的局限」和「被检代码的缺陷」分开，
  避免误报累积后工具被当成"狼来了"而失效。
- 已做**负对照验证**：对未修复的文件运行该工具，确实报
  `FAIL: apply() 抛 ReferenceError -> t is not defined`（精确复现用户症状）。

### 修复（README 补充"首次必须配模型"的说明）

- 明确写出**本项目不内置模型凭据**，首次使用需自行配置一次模型，属预期行为。
- 新增「还没配模型时会看到哪些'像报错'的提示」对照表，说明
  `NO_ADAPTER: no adapter registered for provider "deepseek"` 与 PowerShell 红字
  都属正常，**真正需要警惕的是浏览器出现 `Failed to load plugins`**。

### 验证

- 本地冒烟：**用例数 11 / 通过 11 / 失败 0 / 通过率 100%**。

---

## [0.1.5-rc.2.1] — 2026-09-17

> **包装热修复**：不涉及上游 dsh 变更，仅修复 `0.1.5-rc.2` 发布产物中的一个启动缺陷。
> 若你已下载 `0.1.5-rc.2` 的完整包并在 Windows 上使用 **CLI 单次任务**模式，
> 请改用本版；Web 界面用户不受影响。

### 修复（CLI 单次任务模式在 Windows 上 100% 失败）

- **现象**：Windows 上选 `[4]` 切到 CLI 模式后启动，立即报
  ```
  node.exe : error: --profile <name> is required
  所在位置 scripts/launch-windows.ps1:119 字符: 30
  +     if (Test-Path $DshCli) { & $NodeExe $DshCli @DshArgs }
  ```
- **根因**：`Start-Cli` 调用的是**裸 `dsh`**。dsh 0.1.5 起取消了「无默认执行档位」的行为，
  裸跑必然报错；且上游**不提供开箱即用的交互式终端对话档位**，自带档位仅有 `web` / `headless` / `acp` / `sdk`。
- **修复**：改为 `Invoke-Dsh --profile headless $task`，并补充任务输入、空输入（回车取消）、
  退出码与错误日志回显。该模式正式定位为「**单次任务**」：输入一个任务，
  dsh 跑完一次会话后打印答案并退出。
- **文案同步**：菜单、状态面板、提示语共 7 处由「CLI 命令行 / 终端内交互」更正为
  「CLI 单次任务」。`config/launch.conf` 里的取值仍保留 `cli`，老配置文件无需改动。

### 修复（冒烟测试漏检该缺陷）

- 原用例 5 直接调 `dsh --profile headless`，**绕过了启动器**——它验证的是
  「dsh 本身能跑 headless」，而不是「启动器的 CLI 模式可用」，因此上述缺陷从未被覆盖。
- 新增**用例 6「启动器 CLI 分支传参」**（本地冒烟）与对应 CI 步骤
  **「启动器 CLI 分支传参断言」**，检查 `Start-Cli` 的调用路径本身是否显式传了
  `--profile headless`。本地用例数 **9 → 10**。
- 已做**负对照验证**：把 `Start-Cli` 临时改回裸 `Invoke-Dsh`，断言确实 FAIL，
  证明该断言具备真实检出能力。

### 验证

- 本地冒烟：**用例数 10 / 通过 10 / 失败 0 / 通过率 100%**。
- CI（`smoke-test.yml`）：Run **#30** 全绿，两个 job 均通过，
  其中「启动器 CLI 分支传参断言」步骤实际执行且状态 success。

---

## [0.1.5-rc.2] — 2026-09-17

### 上游对齐（dsh `0.1.1-rc.2` → `0.1.5-rc.2`）

- **版本锁定同步**：`scripts/setup-windows.ps1` 的 `$DshVersion` 与 `scripts/setup-unix.sh`
  的 `DSH_VERSION` 同步为 `0.1.5-rc.2`；CI 正则解析的版本源保持不变（仍是单一数据源）。
- **brand-patch 全部 17 个文件按新基线重建**（关键）。此前 17 个补丁文件中有 **9 个**是
  `0.1.1-rc.2` 的**整文件快照**——整文件沿用会把这些文件在新版本里的**全部上游修复一起回滚**。
  本次改为「新上游基线 + 重新施加定制意图」重建，定制点逐条以**功能断言**校验。
  - 校验结果：**安全 17 / 需确认 0 / 阻断 0 / 异常 0**。
  - 定制清单（全部保留）：品牌标识与文案（8 处）、`--host 0.0.0.0` 放行、
    符号链接失败回退目录复制、默认模型 `provider: deepseek`、官方 `llm-deepseek` 禁用、
    权限模式中文化、Web 首页标题与 `crypto.randomUUID` polyfill 等。
- **peer 补齐清单重定：25 → 26 个**。dsh 子包互相声明 `peerDependencies` 而主包 bundle
  未包含，`--legacy-peer-deps` 会跳过它们 → 启动报 `ERR_MODULE_NOT_FOUND`。
  重定方法（对安装树里全部 `@deepseek-ai/*` 的 import 说明符逐个做模块解析）
  已写入 `docs/TROUBLESHOOTING.md`。实测 95 个说明符全部可解析、缺失 0。
  - 第三方包（`react@^18.3.1` 等）版本**不跟随** dsh 版本，按各自兼容范围锁定。

### 修复（补丁定制丢失导致 Web 无法启动 —— 严重）

- **根因**：`startup.js` 的定制是删除上游那句
  `program.error("error: --host 0.0.0.0 is intentionally not supported yet for safety ...")`。
  补丁重建时该文件被误判为「仅品牌改名」，删除动作未编码为意图 → 定制静默丢失 →
  `dsh web` 起不来。**而既有的三方校验工具报 OK**：它只比较「补丁 vs 上游」，
  无法回答「定制意图是否还在」。
- **修复**：新增 `allow_all_interfaces` 意图类型，以**字面量查找**确认拦截语句已被移除；
  若未逐字命中而文件里仍有 `0.0.0.0` 相关代码，则**报错退出**（绝不静默跳过），
  交由人工核对上游是否改了写法。
- **教训**：补丁重建后必须补一道**功能断言**，逐条验证定制点存在，不能只信三方差异校验。

### 新增（控制台 CLI 单次任务模式）

- 启动器新增 **[4] 切换运行模式**，可在 **Web 界面**（默认）与 **CLI 单次任务** 间切换。
  - Windows：`scripts/launch-windows.ps1` 新增 `Get-LaunchMode` / `Set-LaunchMode` /
    `Get-LaunchModeLabel` / `Start-Cli` / `Switch-LaunchMode`；菜单重新编号为
    `[1] 启动（当前模式）` `[2] 检查更新` `[3] 重置` `[4] 切换运行模式` `[5] 退出`。
  - Linux/macOS：`launch.sh` 新增同语义的 `get_launch_mode` / `set_launch_mode` /
    `mode_label` / `start_cli` / `switch_launch_mode`。
  - 新增 `config/launch.conf`（`mode = web | cli`），为运行模式**唯一持久化位置**，
    双端共用同一格式。
- **默认行为不变（硬约束）**：`config/launch.conf` 不存在、为空、或 `mode` 值无法识别时，
  一律按 `web` 处理——删除该文件即可恢复默认，且**任何既有默认行为均未改变**。
- 状态面板新增「运行模式」行，并显示当前模式；CLI 模式下不再显示监听地址。
- CLI 模式底层为 `dsh --profile headless`（dsh 0.1.5 起仅有 `web`/`acp`/`headless`/`sdk`），
  日志写入 `data/logs/dsh-cli.log`。

> **定位修正（2026-09-17 补记）**：本项最初按「交互式 TUI」设计，但 dsh 0.1.5 的
> 执行档位中**并不存在开箱即用的交互式 TUI**（`headless` = 跑一次任务、打印答案、退出）。
> 注：dsh 本身**是**一个 CLI（`bin: lib/bin.js`），只是它自带的档位里没有「终端多轮对话」这一种。
> 上游架构上支持通过 `--from-default-profile` 新建自定义档位，但**未发布 TUI 前端包**
> （已实测 `@deepseek-ai/dsh-client-tui` / `dsh-app-tui` 等均不存在于 npm）。
> 上游 help 里出现的 `--profile tui` 只是**演示如何新建档位**的示例文字，实测报
> `profile "tui" does not exist`。
> 因此该模式重新定位为「**CLI 单次任务**」：启动后提示输入任务，跑完打印答案即退出；
> 需要持续多轮对话请用 Web 界面。菜单、状态面板、提示文案已同步更正。

### 修复（CLI 模式必失败 —— 启动器漏传 `--profile`）

- **`launch-windows.ps1` 的 `Start-Cli` 原先调用裸 `dsh`**。dsh 0.1.5 起取消了默认执行档位，
  裸跑直接报 `error: --profile <name> is required`，**该路径 100% 失败**。
  现已改为 `Invoke-Dsh --profile headless $task`，并增加任务输入与空输入（回车即取消）处理。
- **漏检原因**：冒烟用例 5 虽跑了 `--profile headless`，但**绕过了启动器**直接调 dsh——
  测的是「dsh 能跑 headless」，而非「启动器的 CLI 模式可用」。
  现已补两条守护断言，覆盖**启动器调用路径本身**：
  - 本地：`.patch-tools/smoke-local.sh` 新增**用例 6「启动器 CLI 分支传参」**
    （已做负对照验证：还原为裸调用时判定 FAIL）
  - CI：`.github/workflows/smoke-test.yml` 新增同名步骤「启动器 CLI 分支传参断言」
  - 冒烟用例数 9 → **10**（10/10 通过）

### 变更（适配 dsh 0.1.5 的执行档位）

- dsh 0.1.5 起**没有默认 profile**：裸跑 `dsh` 直接报 `error: --profile <name> is required`。
  本项目的 CLI 模式已封装为 `--profile headless`，用户无需手敲。
- dsh 0.1.5 新增 `dsh.configTrees` 挂载机制，`agent-presets` 从发布包内 `config/` 迁出；
  本项目的 `brand-patch` 已随之调整落点。

### 文档

- `README.md`：版本锁定表、dsh 徽章、变更要点（重写为 `0.1.1-rc.2 → 0.1.5-rc.2`）、
  新增「运行模式」章节与 `config/launch.conf` 说明、目录结构、维护者升级步骤
  （新增「重定 peer 清单」与「跑冒烟测试」两步）。
- `docs/COMPATIBILITY.md`：验证表按 `0.1.5-rc.2` 复核并补充 6 项实测；
  新增 `0.1.1-rc.2 → 0.1.5-rc.2` 逐条变更追踪与**冲突差异表**（7 项定制逐条说明保留原因）；
  已知坑位补充「补齐清单必须逐版本重定」及「整文件沿用补丁的高危性」。
- `docs/TROUBLESHOOTING.md`：新增「peer 依赖补齐清单的重定方法」完整操作章节
  （含可直接运行的 `refscan-registry.py`）；症状表新增 4 条（`ERR_MODULE_NOT_FOUND`、
  `--profile is required`、`401`、`0.0.0.0` 拦截残留）。
- `docs/RELEASE_README_SYNC.md`：第 6 节扩写为「三方校验的检测边界」「按新基线 + 定制意图重建」
  三小节，并明确**默认按重做执行**；操作步骤与验收检查表同步补充。
- `scripts/COMMANDS.md`、`.github/RELEASE_NOTES.md`、`.github/workflows/release.yml`：同步更新。

### 验证

- **冒烟测试 9/9 通过（100%）**，退出码 0，无跳过、无注释、无屏蔽：
  依赖就绪 / 模块解析 / 补丁基线校验 / headless CLI / Web 启动 / 首页 HTTP / 首页标题 /
  静态资源 / 端口监听。
- `@deepseek-ai/*` 模块解析：95 个说明符全部可解析，缺失 0。
- Web 首页全链路：`token → 303 + Set-Cookie → cookie → 200`，`<title>USB Harness</title>`，
  4 个 JS/CSS 资源全部 HTTP 200；486 处 `deepseek` 均为 `@deepseek-ai/` 包名路径，品牌零泄漏。

---

## [0.1.1-rc.2.2] — 2026-08-31

### 修复（检查更新误报「没有可用更新」）

- **根因①：GitHub Release 检测无重试**。`api.github.com` 在国内网络下易一次超时，
  检测被静默跳过 → 只剩 dsh 检测（无更新）→ 误报「已是最新 / 没有可用更新」。
  - 修复：GitHub 检测重试 3 次（超时 8s、间隔 1s）；仍失败时明确提示
    「无法连接 GitHub（已重试 3 次）」并给出 Releases 页链接，不再静默。
- **根因②：版本比较只有字符串相等判断**，无排序兜底，也无法识别「本机高于线上」。
  - 修复：新增语义化版本比较 `Compare-Version`（Windows）/ `cmp_version`（Unix），
    支持 `x.y.z` 与 `x.y.z-rc.a[.b]`，正确处理 `0.1.1-rc.2 < 0.1.1-rc.2.1 < 0.1.1`、
    `rc.2.9 < rc.2.10`（数值段比较）。
  - 更新判定改为「线上 > 本机」才算有更新；本机高于线上时单独提示
    「可能线上被回滚或未同步」。

### 新增（控制台版本显示）

- 启动横幅（第一屏）新增 `版本 : v<版本号>`，配合原有状态面板「程序版本」行；
  统一读取 `.ready.flag` 的 `harness=` 行（回退 `HARNESS_VERSION` 文件），
  旧版包显示「未记录（旧版包）」。

### 验证

- `Compare-Version` / `cmp_version` 单测 9 用例（PS + bash 双端）全部通过。
- 冒烟测试（Windows 含 check-only 真实网络检测 + Linux RT job）全绿。

---

## [0.1.1-rc.2.1] — 2026-08-31

### 修复（根治「node 不是内部或外部命令」/ `Object.hasOwn` 插件加载失败）

- **上一轮修复只做了「把便携 node 提到 PATH 最前」的兜底，没有切断根因**：
  dsh 的 `dsh.cmd` / `.bin/dsh` 垫片（`#!/usr/bin/env node` 的 Windows 版）依然靠
  **PATH 找 node**。实测在装有旧系统 node 的机器上，`Show-Status` 显示正常
  （便携 node v22.23.2），但启动 Web 时插件树加载失败
  （`dsh: plugin tree failed to load`，源自 `dsh-app-boot/lib/index.js` 的 boot 抛错），
  即旧系统 node 仍会在某条路径上被垫片解析到。
- **根治方案：不再经过垫片，直调 CLI 入口**。
  - `launch-windows.ps1` / `upgrade-windows.ps1` / `launch.sh` / `upgrade-unix.sh`
    一律用**便携 node 的绝对路径**直调 `.cache/app/node_modules/@deepseek-ai/dsh/lib/bin.js`
    （新增 `Invoke-Dsh` / `dsh()` 统一入口；垫片仅作 bin.js 缺失时的回退）。
    从此「机器有没有 node、node 多旧」都与 dsh 的解析无关。
  - 启动 Web 时不再用 `2>&1 | Tee-Object`（PowerShell 会把 dsh 的每行 stderr 包成
    ErrorRecord 以整屏红块显示，真实错误被淹没）。改为 stdout 实时回显 + 记日志、
    stderr 落 `data/logs/dsh-web.err.log`，退出码非 0 时打印错误尾部，失败原因直接可见。

### 构建管线 / 回归测试

- **新增 RT（回归测试）`scripts/tests/test-node-resolution.ps1` / `.sh`**：
  在临时沙箱用真实 node + stub dsh，在两种受控 PATH 下断言 `launch status` 仍解析到
  便携 node——场景 A：PATH 无任何 node；场景 B：PATH 前置打印 `v14.0.0` 的旧 node。
  附两个负对照（垫片在这些 PATH 下必然被带偏 / 报 node 找不到），证明测试环境有效、
  且「有人把启动器改回垫片调用」时测试会立即变红。已接入 `smoke-test.yml`
  （Windows 步骤 + 新增 ubuntu-latest 回归 job）。
- `release.yml`：tag 校验放行包装补丁号——tag 须等于 dsh 版本，或在 dsh 版本后追加
  纯数字后缀（如 `0.1.1-rc.2.1`）。

---

## [0.1.1-rc.2] — 2026-08-30

### 变更

- **版本号体系切换**：由外壳自编号（v1.0.x）改为跟随适配的 dsh 版本。
  Release tag / HARNESS_VERSION / `.ready.flag` 的 `harness=` 行统一为 dsh 版本号。
- 内容与 v1.0.5 相同（含 v1.0.5 的 PATH 修复），仅版本标记改为新体系。
- `release.yml`：tag 过滤由 `v*` 改为 `[0-9]*`；新增硬校验
  **tag 名必须等于 setup 脚本锁定的 `$DshVersion`**，防止「打错 tag / 装错 dsh 版本」。

---

## [1.0.5] — 2026-08-30

### 修复

- **dsh 垫片 node 解析问题（两个症状一个根因）**：
  - 症状①：启动器 `Show-Status` / 检查更新报 `node 不是内部或外部命令`（干净机器无系统 node）。
  - 症状②：装了旧系统 node（<16.9，无 `Object.hasOwn`）的机器，Web 打开报
    `Failed to load plugins. Object.hasOwn is not a function`。
  - 根因：`dsh.cmd` / `.bin/dsh` 是 npm 生成的垫片，`.bin` 目录下没有 node.exe，**靠 PATH 找 node**；
    而启动器此前只有 `Start-Web` 预置了便携 node 的 PATH，`Show-Status`、`upgrade-*` 等路径没有。
  - 修复：`launch-windows.ps1` / `upgrade-windows.ps1` 脚本顶部统一把便携 node 目录提到 PATH 最前
    （`launch.sh` / `upgrade-unix.sh` 同步 `export PATH`），本进程内所有 dsh/node 调用
    （状态 / 启动 / 检查更新 / 升级自检 / 子进程 setup/upgrade/reset，自动继承）都命中便携 node 22.23.2，
    与系统是否装了 node、装了什么版本无关。
- 文档：`docs/TROUBLESHOOTING.md` 与 `scripts/COMMANDS.md` 新增两条排查指引
  （明确：请始终用 launch.bat / launch.sh 启动，不要命令行直接敲 dsh）。

---

## [1.0.4] — 2026-08-30

### 新增

- **启动器「检查更新 / 升级」功能**：
  - 菜单新增 `[2] 检查更新`（直通命令 `check-update` / `upgrade`），双层检测：
    ① 本项目新 Release（GitHub，主路径，提示浏览器下载，数据可沿用）；
    ② 上游 dsh 新版（npm，npmmirror 优先回退官方源，需项目适配后才会提供升级）。
  - 维护者可 `upgrade -DshVersion <v>` 强制升级：自动校验 `PeerFix` / `PEERS` 与目标版本
    一致（不一致直接阻断，退出码 4）；升级过程写 journal → `.cache/app` 改名备份 →
    重装 → 自检（版本 + 随机空闲端口 HTTP 探测 + 无模块缺失）→ 成功清理 / 失败自动回滚。
  - 升级只动 `.cache/`，**`data/dsh/`（配置/密钥/会话）自始至终零改动**。
  - 断电/中断自动裁决恢复：下次启动时以「app 能跑且版本与 flag 一致」为真值锚点，
    幂等处理残留（`.cache/app.bak-upgrade` + `.cache/upgrade.state`）。
- `scripts/upgrade-windows.ps1` / `scripts/upgrade-unix.sh`：检查更新 / 升级 / 回滚脚本（退出码 0-6）。
- `HARNESS_VERSION` 文件与 `.ready.flag` 的 `harness=` 行：记录程序版本，供检查更新比对。

### 修复

- **`scripts/setup-unix.sh` Linux/macOS 全新安装必崩**：`NODE_TARBALL` 在全新安装路径被
  引用但从未赋值（`set -u` 直接退出）。已补赋值与 `mkdir -p`。
- **`upgrade-windows.ps1` 在 Windows PowerShell 5.1 下无法解析**：文件缺 UTF-8 BOM
  （PS 5.1 按 ANSI/GBK 读取中文导致语法错乱），且误用 PS7 才有的 `??` 运算符。
  均已修复；`build-release.ps1` 同步补 BOM。

### 构建管线

- `release.yml`：打包前写 `HARNESS_VERSION`；`.ready.flag` 增加 `harness=` 行；
  压缩清单纳入两个文件。
- `smoke-test.yml`：新增「就绪标记生成走真实 setup 脚本路径」断言（flag 含 `harness=` 行
  且值正确）+「`upgrade -CheckOnly` 退出码 ∈ {0,1,2}」冒烟。

---

## [1.0.3] — 2026-08-30

### 修复

- **react 版本漂移**：peer 补齐列表里用的是 `react@latest` / `react-dom@latest` /
  `@types/react@latest`，当前会拉到 **react 19.x**，而 `dsh-web-frontend` 依赖的是
  `react@^18.2.0`——跨大版本，前端渲染存在实际风险。现已锁定为 `^18.3.1` /
  `@types/react@^18.3.12`，与 dsh 期望一致。
  - 影响：v1.0.2 及更早包可能装入了 react 19。**建议所有用户更新到 v1.0.3。**

### 构建管线（不影响包内功能，但消除后续升级的隐患）

- **peer 列表单一数据源**：CI 里的 25 个 peer 包此前是硬编码的 `^0.1.1-rc.2`，与安装脚本的
  `$DshVersion` 脱钩——将来升级 dsh 若只改脚本，CI 会装出新主包 + 旧 peer，静默产出坏包。
  现改为**从 `scripts/setup-windows.ps1` 解析 `$PeerFix` 列表**，并校验其中 `dsh-*` 的版本
  必须与 `DSH_VERSION` 一致，不一致即构建失败。
- **补丁基线断言进 CI**：新增构建步骤，断言 `brand-patch` 的改写基线等于本次安装的 dsh 版本。
  以后「升了版本号却没同步补丁」会在**构建阶段**失败，而不是等用户下载后才发现启动崩溃。
- 新增 `scripts/dsh_patch_compat_check.py`：补丁兼容性校验工具（基线判定 + 变更判定 + 基线断言），
  本地与 CI 共用。

---

## [1.0.2] — 2026-08-30

### 修复

- **补丁基线错配（关键）**：`brand-patch` 内 17 个补丁文件此前已按 dsh `0.1.1-rc.2` 改写，
  但两处版本变量仍锁定 `0.1.1-rc.1`。这会导致安装 rc.1 运行时、却覆盖 rc.2 补丁——
  `dsh-llm-deepseek` 引用了 rc.2 才有的 `deadline` / `withFileLock` / `writeFileAtomic` /
  `resolveDshHome` 等导出，**启动必然报 `ERR_MODULE_NOT_FOUND`**。
  现已将 `scripts/setup-windows.ps1` 与 `scripts/setup-unix.sh` 的版本锁定同步为 `0.1.1-rc.2`。
  - 已逐个对 17 个补丁文件做 `patch / rc.1 / rc.2` 三方 diff 验证，
    基线全部为 rc.2（与 rc.2 的差异仅 4~27 行品牌与中文本地化改动），**无需重做任何补丁**。

### 新增

- `docs/RELEASE_README_SYNC.md`：dsh 版本升级时 README 的同步规范。
  明确变更信息来源（上游无 CHANGELOG、不发 GitHub Release，只能取 tag 区间 compare、
  用户文档 diff、npm 元数据）、五类变更判定标准、README 必同步的 5 个区块、
  新旧用法对照写法与验收检查表。
- README：新增「dsh 0.1.1-rc.2 变更要点」（含失效配置项对照与适用边界）、
  「如何升级 dsh 版本（维护者）」；功能特性补充「图片输入（多模态）」。
- `docs/COMPATIBILITY.md`：新增「版本变更追踪」章节，逐条列出 rc.1→rc.2 变更并附 commit 证据。
- 本文件（`CHANGELOG.md`）。

### 变更

- 上游 dsh：`0.1.1-rc.1` → `0.1.1-rc.2`。
  破坏性变更包括 `maxRequestImageBytes` 拆分为 `maxRequestFilesBytes` + `maxInlineRequestImageBytes`、
  权限预设 Settings 命名空间 `permission` → `permissionPresets`、
  图片区域读取（image-region）移除。详见 README 与 COMPATIBILITY。

---

## [1.0.1] — 2026-08-24

### 新增

- **符号链接复制回退补丁**：dsh 在 `data/dsh/profiles/node_modules/` 下创建符号链接失败时，
  自动改为复制真实包目录，使 exFAT / FAT32 也能正常运行核心功能。
- 启动时提示「正在启动服务，浏览器将在就绪后自动打开」。
- 文档与视觉：README Banner（SVG）、GitHub 社交预览图（1280x640）、SEO 徽章与关键词。

### 修复

- 浏览器自动打开探测逻辑改为**连接探测**——原先的 `TcpListener` 绑定探测
  在 Windows 上会把被占用的端口误判为空闲。

### 变更

- **U 盘格式要求放宽**：由「必须 NTFS」改为「推荐 NTFS，exFAT / FAT32 亦可运行」
  （代价是 `profiles` 目录多占约几百 MB 空间）。

---

## [1.0.0] — 2026-08-22

首个公开版本。

- 便携外壳：便携 Node.js + 预置 dsh 依赖，U 盘即插即用，零宿主机污染。
- `DSH_HOME` 重定向到 `data/dsh/`，密钥 / 配置 / 会话随盘。
- 交互式启动器（中文菜单：启动 / 重置 / 退出），首启自动安装。
- 品牌改造（`brand-patch`）：去 DeepSeek 化 + 界面中文本地化。
- 中国网络适配：Node 走 npmmirror、npm 用 `registry.npmmirror.com`，失败自动回退官方源。
- U 盘预置离线安装包，重装不依赖网络。
