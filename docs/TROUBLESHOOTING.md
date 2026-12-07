# USB Harness — 故障排查

## 症状 → 原因 → 处理

| 症状 | 可能原因 | 处理 |
|------|----------|------|
| 双击 launch.bat 闪退/无窗口 | 执行策略限制、PowerShell 未配置 | 右键「用 PowerShell 运行」；或运行 `powershell -ExecutionPolicy Bypass -File .\scripts\launch-windows.ps1` |
| `node: not found` / 找不到 node | 便携 Node 未就绪 | 运行 `.\scripts\setup-windows.ps1` |
| `node 不是内部或外部命令`（启动器显示状态时） | 系统 PATH 无 node，而 dsh.cmd 垫片靠 PATH 找 node | **`0.1.1-rc.2.1` 起已根治**：启动器用便携 node 绝对路径直调 dsh CLI 入口（`lib/bin.js`），不再经过垫片。若仍出现，确认 `.cache\app\node_modules\@deepseek-ai\dsh\lib\bin.js` 与 `.cache\runtimes\windows-x64\node\node.exe` 存在，必要时重跑 setup |
| 打开 Web 报「Failed to load plugins. Object.hasOwn is not a function」 | 旧版本号（≤0.1.1-rc.2）下 dsh 被垫片带到**旧系统 node**（<16.9，无 `Object.hasOwn`）上 | **`0.1.1-rc.2.1` 起已根治**（同上，直调便携 node）。若在用旧包，请下载新版；临时可用：通过 launch.bat / launch.sh 启动（会把便携 node 提到 PATH 最前），不要在命令行直接敲 `dsh` 命令 |
| 启动报 `ERR_MODULE_NOT_FOUND: Cannot find package '@deepseek-ai/dsh-xxx'` | **dsh 的 peer 依赖缺陷**：子包把彼此声明为 `peerDependencies`，主包 bundle 未包含，`--legacy-peer-deps` 会跳过它们 | 补齐清单**逐版本重算**，不是固定值（0.1.1-rc.2 为 25 个；0.1.5-rc.2 实测 71 个注册表 peer；**0.2.2-rc.5 为 86 项** = 84 注册表 peer + 2 第三方）。用 `python .patch-tools/refscan-registry.py --dsh-version <ver> --emit-ps1` 重算后写回 `scripts/setup-windows.ps1` 的 `$PeerFix` 与 `scripts/setup-unix.sh` 的 `PEERS`，再重跑 setup。**切勿用「扫安装树看缺哪个」的办法**，那是循环论证、会报「缺失 0 个」的假阳性（详见下节） |
| 裸跑 `dsh` 报 `error: --profile <name> is required` | 0.1.5 起 dsh 精简了执行档位，**没有**默认档 | 显式指定 profile（`web` / `acp` / `headless` / `sdk`）。本项目的「命令模式」即 `dsh --profile headless`，在启动器里用菜单 `[2]` 直接选即可，无需手敲 |
| 打开 Web 只显示 `401` | dsh 的 browser-trust fence：裸 URL 不携带 token | 正常行为。带服务端启动时打印的 `?token=xxx` 访问，会 `303` 重定向并种下会话 cookie，之后即为 `200`。用 `launch.bat` / `launch.sh` 启动会自动带上完整带 token 的地址 |
| 局域网设备打开设置页报「加载提供方目录失败: settings are unavailable in this browser」/ `403` | **GitHub Issue #4**：浏览器 Host 不在信任围栏（`0.1.5-rc.2.x` 的 `trustedHosts` 为空） | `0.2.2-rc.5` 已修复：默认自动信任本机非回环 IPv4；VM NAT / WSL2 / 反代 / 主机名另配 `trusted_hosts` / `DSH_TRUSTED_HOSTS`。详见下节 |
| **Win11 启动 Web 后控制台停在空白光标、不显示 `dsh web:` 带 token 链接（Ubuntu 正常）** | **GitHub Issue #5**：PS 5.1 在全局 `$ErrorActionPreference='Stop'` 下，旧 `Start-Web` 用 `2>>$ErrLog` 加 `Tee-Object` 管道接管子进程输出，stderr 每行被包装成终止性 `RemoteException`（NativeCommandError），管道中断、URL 行被吞 | **已修复**：`scripts/launch-windows.ps1` 的 `Start-Web` 改用 .NET `Process` + 并发 `ReadLineAsync()` 双流实时读取回显，stdout/stderr `AutoFlush` 落盘（`dsh web:` 绿色高亮、stderr 暗灰/黄可见），8s/25s 启动心跳，`try/finally` 中 `taskkill /T /F` 清理子进程树。下载 0.2.2-rc.5 完整包即可 |
| `dsh-web.err.log` 为 0 字节 / 日志里看不到 URL | 同上旧写法的副作用：stderr 被重定向包装后未真正落盘 | 新写法双流各归各位。实测 Win11 **3.93 s** 打印 `dsh web: http://127.0.0.1:3080/?token=...` 与 LAN 行，`dsh-web.log` 169 B 含完整 URL；负对照证实旧写法抛 `RemoteException`、err.log 为 0 B；Ctrl+C 后 3080 端口与 node 子进程零残留 |
| 启动报 `--host 0.0.0.0 is intentionally not supported` | `brand-patch` 对 `dsh-web-app/lib/startup.js` 的定制未生效（补丁基线错配） | 说明补丁没打到新版本上。按 [RELEASE_README_SYNC.md](./RELEASE_README_SYNC.md#6-brand-patch-基线校验不可跳过) 重做补丁；本项目**有意**放行 `0.0.0.0`（U 盘 / 局域网共享场景），该报错在本项目中不应出现 |
| `dsh: not found` / `.bin\dsh` 缺失 | dsh 未安装 | 运行 `.\scripts\setup-windows.ps1` |
| 报「requires Node >=24.9.0」 | Node 版本不符：dsh 0.2.2-rc.5 已收紧 `engines`，22.x / 23.x 均不支持 | 确认用 `.cache/runtimes/.../node.exe`（**24.23.0** LTS Krypton），勿用系统 Node 22/23；必要时下载含运行时的完整包 |
| 端口 3080 被占用，启动失败 | 其他程序占用 | `launch-windows.ps1 web` 会自动换端口；或设置环境变量后重启 |
| 插件列表大量显示「未启动/禁用」 | **dsh 架构设计，非故障** | agent 工具（tool-fs/tool-web/tool-todo 等）已从 host 平面移到 preset 层，会话启动时由默认 `standard` preset 挂载提供，功能正常；强行在 host 平面启用会重复注册冲突，勿动 |
| 配置的模型 401 / unknown model | API Key 错误 / 网关未暴露模型索引 | 核对 `baseURL` 与 key；网关无 `/models` 索引时手动填写模型 id |
| 浏览器打开空白/连不上 | 服务未起、只监听 loopback | 确认访问 `http://127.0.0.1:<port>`（不是局域网 IP）；看 `data/logs/` |
| `dsh plugin` 装插件报符号链接错误 | exFAT/FAT32 不支持符号链接（仅影响插件安装；核心运行已通过复制回退解决） | 改用 NTFS 或本地磁盘；见 DEPLOYMENT.md |
| 启动极慢 | USB 2.0 / 杀软实时扫描 | 换 USB 3.0/SSD；目录加入杀软排除 |
| 从 U 盘被拒绝执行 | 组策略禁止可移动介质运行 | 复制到本地磁盘运行；或 IT 放行 |
| 报路径过长（260 字符） | U 盘挂在深路径 | 放到盘符根目录；开启长路径支持 |

## 命令模式（`--profile headless`）验证与「像报错」的正常提示

启动器菜单 `[2]` 的命令模式底层就是 `dsh --profile headless "<命令>"`：它把推理过程写 stderr、
最终答案写 stdout，跑完即退出——这是上游的**有意设计**，不是缺陷
（`dsh --profile headless --help` 原文：*"Answer one task, stream reasoning to stderr,
print the final assistant message, and exit."*）。因此命令模式**没有独立于模型的验证方式**，
必须有一个可用模型才能跑出答案。

### 怎么验证命令模式真的能用

判据分两层：

| 现象 | 含义 |
|------|------|
| `dsh: NO_ADAPTER: no adapter registered for provider "deepseek"` | **插件树已加载成功，只是没配模型**。调用链路是通的，缺的只是模型凭据 |
| 打印出模型生成的答案 | 全链路可用 |

验证步骤：先在 **Web 界面 → 设置 → 模型** 里配好一个自定义 OpenAI 兼容提供方，
再回到命令模式发一条简单命令（例如 `1+1 等于几`）。能打印出答案即代表命令模式正常。

也可以绕过启动器直接测（最直接）：

```bash
export DSH_HOME="<解压目录>/data/dsh"
"<解压目录>/.cache/runtimes/windows-x64/node/node.exe" \
  "<解压目录>/.cache/app/node_modules/@deepseek-ai/dsh/lib/bin.js" \
  --profile headless "1+1 等于几"
```

> `NO_ADAPTER` 时报错走的是 stderr。后续包装热修复起启动器已能正确区分两条流，
> 不会再渲染成红字，且 `NO_ADAPTER` 被明确识别为「未配模型」并给出配置指引；
> 该进程退出码为 0，属正常终态。

### 没配模型时「看起来像报错」的正常提示

| 场景 | 现象 | 是否正常 |
|------|------|----------|
| 命令模式 | 提示 `NO_ADAPTER` / `no adapter registered for provider "deepseek"` | ✅ 正常。插件树已完整加载，只是没有可用的模型适配器 |
| Web 对话 | 发消息报模型不可用 / 无适配器 | ✅ 正常。同上，去「设置 → 模型」配好即可 |
| 启动阶段 | 控制台出现 `error:` 开头的红字（PowerShell 的 `NativeCommandError`） | ✅ 多数正常。Node 把 stderr 写警告时，PowerShell 会统一渲染成红字 |

**历史坑位**：早期包装版本（0.1.5 系列）用 PowerShell 的 `2>>file | Tee-Object` 接管道，
PowerShell 会把 Node 的每一行 stderr 当**错误流**解释，逐行渲染成红字：

```
node.exe : dsh: reasoning:
+ CategoryInfo : NotSpecified: (dsh: reasoning::String) [], RemoteException
+ FullyQualifiedErrorId : NativeCommandError
```

后果是**满屏红字把真正的答案淹没**——用户以为程序崩了，其实任务成功了；
而且 `2>>` 重定向还会让 `err.log` 写成 0 字节，日志同时失效。现已改用 .NET `Process`
对象分别读取两条流（实测 stdout 7 B / stderr 123 B 干净分离）。
**看到红字 `NativeCommandError` 不代表失败**——请以「最终答案」区块和退出码为准。
（Web 启动侧的同类红字问题见上文 Issue #5 / `dsh-web.err.log` 两行。）

> **判断口径**：只要 Web 首页能打开、插件列表能加载，就说明程序本身没问题，缺的只是模型配置。
> **真正需要警惕的是浏览器里出现 `Failed to load plugins`**——那说明某个补丁产物在浏览器端
> 执行时抛错了，属于**程序缺陷，请反馈**。

### `--profile tui` 档位不存在

`0.1.5+` 官方出厂自带的档位只有 **`web` / `acp` / `headless` / `sdk`** 四个。
`dsh --help` 的示例里会出现 `--profile tui`，但那份帮助**原文本身就写了限定条件**
（`assuming the tui profile is installed`）——官方出货的 bundle 清单里**没有 tui**，
实测 `dsh --profile tui` 会报 `profile "tui" does not exist`。即上游**预留了 tui 档位接口
但未出货**，需要时可自行用 `dsh plugin --profile tui add <包名>` 装第三方实现。

> 注：npm 上的 `@deepseek-ai/dsh-terminal` **不是**终端界面（TUI），它是给 agent 驱动
> PTY 会话用的工具，与「给人用的交互式终端 UI」是两回事。

## 局域网访问设置页报错「加载提供方目录失败: settings are unavailable in this browser」或 401/403（Issue #4）

### 症状

本机 `127.0.0.1:3080` 打开一切正常；换局域网设备（手机 / 平板 / 同事电脑）访问时：

- 只抄 `http://<本机IP>:3080` → `401 authentication required`；
- 设置页点开模型列表报 **「加载提供方目录失败: settings are unavailable in this browser」**，Network 面板里
  `POST /api/settings/describe` 返回 `403`；
- 虚拟机 NAT / WSL2 / 反向代理 / 主机名访问时更容易命中，即使用 token 握手成功也可能 403。

### 根因（`0.1.5-rc.2.x`）

浏览器向 `/api` 发 RPC 前，dsh 的 browser-trust fence 会校验 `Host` + 会话 cookie
（`dsh-client-connection/src/api-request-trust.ts`）。`0.1.5-rc.2.x` 下：

1. `--host 0.0.0.0` 虽被本项目放行，但 `trustedHosts` 列表**为空**，本机非回环 IPv4 不在其中；
2. 启动器打印的 `(LAN: ...)` **只是地址提示、不含 token**，用户只能自己把 `127.0.0.1` 换成 LAN IP，
   于是发起的是裸请求 → 401，或 Host 被判定为外来域名 → 403；
3. 前端把 `/api/settings/describe` 的 403 转述成「settings are unavailable in this browser」，
   看起来像浏览器兼容问题，实际是信任围栏拒绝。

### 修复（`0.2.2-rc.5`）

- `dsh-web-app/lib/startup.js` 在 `--host 0.0.0.0` 时通过 `resolveLanTrustedHosts()` 把**本机所有非回环 IPv4**
  自动加入 `trustedHosts`（端口不写入，IP 字面量不可被 DNS rebinding）；
- `dsh-web-app/lib/index.js` 把 `(LAN: ...)` 改为打印**带 token 的完整地址**，局域网设备直接 Ctrl+左键即可完成握手；
- 启动器把 `config/launch.conf` 的 `trusted_hosts` 与环境变量 `DSH_TRUSTED_HOSTS` 合并、去重、按顺序
  转成可重复的 `--trusted-host <host|host:port>` 透传给 dsh：Windows 是 `Get-TrustedHosts`，Unix 是 `get_trusted_hosts`；
- CI（`.github/workflows/smoke-test.yml`）与本地冒烟用例 13 都做了真实 HTTP 正/负对照，防回归。

### 401 与 403 的区别（判据）

| 状态 | 触发条件 | 处理 |
|------|----------|------|
| `401` | Host **已被信任**，但请求没有有效会话 cookie（`Host: 198.51.100.42:3080` + 无 Cookie 打 `/api` 必得 401） | 用控制台打印的**带 `?token=` 的完整地址**打开一次，完成 303 + Set-Cookie 握手 |
| `403` | Host **不在信任围栏**（如 `evil.example` 或未声明的 IP），即使带了有效 cookie 也被拒 | 用 `trusted_hosts` / `DSH_TRUSTED_HOSTS` 声明该 Host，再从 `(LAN: ...?token=...)` 重新握手 |
| `303` + `Set-Cookie`（非 `Secure`，HTTP 场景） | token 交换成功 | 正常；cookie 有效期默认 30 天，之后访问干净地址即可 |

> 负对照实测：可信 Host + 无 Cookie → `401`；有效 Cookie + `evil.example:3080` → `403`；
> 有效 Cookie + `198.51.100.99:3080` → `403`。三条缺一不可。

### VM NAT / WSL2 / 反向代理 / 主机名：配置额外信任 Host

仅当浏览器送来的 Host **不是本机网卡 IPv4 / 回环**时才需要配置，例如：

- 虚拟机 NAT 端口转发，经宿主机 IP 访问；
- WSL2 与 Windows 跨网段互访；
- Docker 容器、反向代理或统一域名入口；
- 局域网主机名 / mDNS（如 `my-host.local`）。

```ini
# config/launch.conf（Windows 与 Linux/macOS 共用）
mode = web
trusted_hosts = 198.51.100.10, my-host.local   # 仅格式演示（RFC 5737），按实际改
```

```powershell
# Windows：仅当前会话生效
$env:DSH_TRUSTED_HOSTS = '198.51.100.10, my-host.local'
```

```bash
# Linux/macOS：仅当前进程生效
DSH_TRUSTED_HOSTS='198.51.100.10, my-host.local' bash launch.sh
```

格式是 `host` 或 `host:port`；多条用逗号 / 空白分隔，与 `trusted_hosts` 合并去重。
留空时行为与旧版完全一致（默认不额外信任任何 Host）。直接调 `dsh web` 时可用可重复的
`--trusted-host <authority>` 达到同样效果。配置后务必从 `(LAN: http://<本机IP>:3080/?token=...)`
打开一次完成握手。**不要对公网开放**——这道围栏是放行 `0.0.0.0` 的前提。

## peer 依赖补齐清单的重定方法

> 触发场景：升级 dsh 版本后，`scripts/setup-windows.ps1` 的 `$PeerFix` / `scripts/setup-unix.sh`
> 的 `PEERS` 需要重定。**该清单必须逐版本重算，不能照抄上一版**。
>
> 权威工具：`.patch-tools/refscan-registry.py`

### 先说什么方法**不管用**（两代错误方法）

**第一代：跑一次看报错。** 绝大多数 `@deepseek-ai/*` 子模块是**懒加载**的——只有走到对应
功能才会 `import`。单次 `dsh --version` 或启动一次 Web 只能触达极小一部分，漏报的包会在
用户用到对应功能时才炸。实测只报出 1 个，而实际需要 86 个（0.2.2-rc.5；0.1.5-rc.2 为 71 个）。

**第二代：扫描已安装树找解析不到的 import**（旧 `refscan.mjs` 的做法，该文件已删除）。
这个方法**是循环论证，本质上不可能报全**：

```
没被装上的包  →  不会出现在安装树里  →  扫不到  →  报告「缺失 0 个」  →  但它是真缺
```

> 实测事故：该法报告「缺失 0 个」，CI 却在 `dsh-timeout` / `dsh-atomic-write` /
> `dsh-web-frontend` 上判定缺包失败——这三个包确实需要，只是从未被装上，
> 因此从未出现在被扫描的树里。**用安装结果去验证安装完整性，是自证。**

### 正确做法：遍历 npm 注册表依赖闭包

dsh 的打包缺陷本质是：**子包把彼此声明为 `peerDependencies`，但主包的 `dependencies`
未包含它们**。而 `--legacy-peer-deps` 会跳过全部 peer 解析。于是这些 peer 既不在主包
依赖树里，也不会被 npm 自动装上 → 运行期 `ERR_MODULE_NOT_FOUND`。

所以要补的集合 = **整个依赖闭包中所有 `peerDependencies` 的并集**
减去「已在主包 `dependencies` 里、会被 npm 自动装上的」。

> 注意：这个集合**与安装树无关**，只由注册表元数据决定。所以它不受
> 「装没装上」的干扰，是真正的前置推导。

```bash
# 查看完整推导结果（含每个 peer 的引用方）
python .patch-tools/refscan-registry.py --dsh-version 0.2.2-rc.5

# 直接生成可替换进 setup 脚本的片段
python .patch-tools/refscan-registry.py --dsh-version 0.2.2-rc.5 --emit-ps1   # → $PeerFix
python .patch-tools/refscan-registry.py --dsh-version 0.2.2-rc.5 --emit-sh    # → PEERS
```

脚本执行流程：

1. 从 `@deepseek-ai/dsh@<ver>` 出发，读其 `dependencies`（该集合算「已自动覆盖」）；
2. 沿 `dependencies` 递归展开闭包（上限 `max_nodes=800`、`depth<6` 防爆炸），对途经的每个
   `@deepseek-ai/*` 子包读取其 `peerDependencies`，并入候选集；
3. `need = 候选集 − 已自动覆盖`，即为必须显式补齐的清单。

> 实测数据（0.2.2-rc.5）：扫描 **314** 个子包，发现 **110** 个 peer 依赖，
> 其中 **26** 个已被主包 `dependencies` 覆盖，注册表需显式补齐 **84** 个
> （83 个 `@deepseek-ai/dsh-*` + 1 个 `@deepseek-ai/cordis-plugin-group@^1.1.0`），
> 加 2 个 `ws` optional 第三方包（`bufferutil@^4.0.1`、`utf-8-validate@^5.0.2`）合计 **86 项**。
> 旧版 0.1.5-rc.2 实测为 71 个注册表 peer（旧文档「26 个」是把自动覆盖数误当补齐数）。

### 版本号分组：按「版本范围」判，不是按包名前缀

推导出的清单要分成两组写进脚本：

| 组 | 判据 | 写法 |
|----|------|------|
| 跟随 dsh 版本 | peer 声明里的版本范围落在本次 dsh 版本族（`0.2.2-*`） | `"@deepseek-ai/dsh-xxx@$DshVersion"` |
| 独立版本 | 版本范围不在 dsh 版本族 | `'xxx@^1.0.2'`（保留其自身范围） |

> **坑位：不能只看 `@deepseek-ai/` 前缀。**
> 反例——`@deepseek-ai/cordis-plugin-group` 的版本号是 `1.x`（本次补齐声明为 `^1.1.0`），
> 与 dsh 的 `0.2.2-rc.5` 毫无关系。若按前缀当成 dsh 家族去装
> `@deepseek-ai/cordis-plugin-group@0.2.2-rc.5`，npm 直接报
> `ETARGET: No matching version found`，**整个 peer 补齐步骤失败**。
> 脚本的 `is_dsh_family()` 用版本范围判据做这个分类，`--emit-*` 会自动分好组。

- **第三方包**（本次仅 `bufferutil@^4.0.1`、`utf-8-validate@^5.0.2`，均为 `ws` 的 optional peer）
  版本独立于 dsh，不要跟着 dsh 版本改。
  全闭包 669 节点实测确认 `react` / `react-dom` / `@types/react` / `@cfworker/json-schema`
  **零声明**（前端已 Vite 预打包进 `dist/assets/vendor-*.js`），已从补齐清单与 CI `react 18` 断言中移除。
- **单一数据源**：CI（`.github/workflows/smoke-test.yml` / `release.yml`）直接从 setup 脚本
  正则解析 `$PeerFix`，用于两处——① 生成实际安装的包列表，② 生成完整性断言的对象。
  **CI 里不存在第二份硬编码包名清单。**
  > 历史事故：断言曾硬编码 5 个包名（`dsh-timeout` / `dsh-atomic-write` / `dsh-shell` /
  > `dsh-spill` / `dsh-web-frontend`），清单重定后其中 3 个已不在 `$PeerFix` 里，
  > 于是断言与安装行为脱节、把一次**正确**的安装判成了失败。
  > 改为派生后，这类「清单改了但断言没改」的失效模式在结构上不可能再出现。
- `$PeerFix` 内 dsh 子包用**双引号**（需插值 `$peerVer`）、第三方包用**单引号**。
  CI 的解析正则同时匹配两种，只匹配单引号会漏掉全部子包——这也是上述事故的成因之一。

---

## 快速定位

```powershell
# 1) 确认便携 Node 与 dsh 就绪
& .\.cache\runtimes\windows-x64\node\node.exe -v
& .\.cache\app\node_modules\.bin\dsh.cmd --version

# 2) 查看 web 子命令可用参数
$env:DSH_HOME = "$PWD\data\dsh"
& .\.cache\app\node_modules\.bin\dsh.cmd web --help

# 3) 打印合并后的配置（排查配置问题）
& .\.cache\app\node_modules\.bin\dsh.cmd web --dump-config
```

## 日志位置

- 启动日志：`data/logs/dsh-web.log`
- dsh 会话/事件流：`data/dsh/sessions/`、`data/dsh/storages/`

## 仍无法解决

- dsh 官方反馈：GitHub Discussions（`deepseek-ai/deepseek-harness/discussions`）
- 请同时提供：`node -v`、`dsh --version`、`dsh web --dump-config`（已脱敏）、
  `data/logs/dsh-web.log` 末尾片段。
