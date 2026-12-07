# .patch-tools — 上游版本升级工具

跟进上游 `deepseek-ai/deepseek-harness`（dsh）新版本时使用的工具。
**不是运行时组件**，不参与安装、打包与 CI 构建。

完整升级流程见 [docs/RELEASE_README_SYNC.md](../docs/RELEASE_README_SYNC.md)。

## 工具一览

| 工具 | 作用 | 状态 |
|------|------|------|
| `rebuild-patch.py` | 品牌补丁重建（旧快照 → 新基线 + 定制意图） | **在用** |
| `refscan-registry.py` | 遍历注册表依赖闭包，重定 peer 补齐清单 | **在用（权威方法）** |
| `eval-client-module.mjs` | 逐个求值 `brand-patch` 下的浏览器端 `client.js`，查运行时 `ReferenceError` 等缺陷 | **在用**（CI 与本地冒烟均调用） |
| `mock-llm-server.mjs` | 零依赖本地 Mock LLM HTTP 服务：OS 分配端口、`/health`、`/v1/chat/completions` 双流发射；供用例 10 离线验证 headless 双流分离 | **在用**（用例 10 专用） |
| `smoke-local.sh` | 本地端到端冒烟测试（13 用例） | **在用** |

> 历史工具 `refscan.mjs`（扫描已安装树找缺失 import）**已从仓库删除**——
> 它的方法属循环论证，会给出「缺失 0 个」的假阳性结果（见下文 §refscan.mjs 为何不可信）。

---

## rebuild-patch.py — 品牌补丁重建

把 `brand-patch/` 的每个文件从「旧版上游文件的整文件快照」重建为
「**新版上游基线 + 重新施加定制意图**」。

### 为什么必须重建，不能整文件沿用

`brand-patch/` 里的文件本质是「某版本上游文件的整文件副本 + 定制改动」。
升级时若直接沿用上一版的补丁产物，等于把该文件在**新版本里的全部上游修复一起回滚**。

> 实测：本仓库 17 个补丁文件里，曾有 **9 个**属于这种整文件快照。
> 沿用它们会静默回滚上游修复，且**不会被三方差异校验发现**。

### 用法

```bash
python .patch-tools/rebuild-patch.py \
  --base   0.1.5-rc.2 \
  --target 0.2.2-rc.5 \
  --diff                # 只看 diff，不落盘
```

```bash
python .patch-tools/rebuild-patch.py \
  --base   0.1.5-rc.2 \
  --target 0.2.2-rc.5 \
  --write               # 写回 brand-patch/
```

### 定制意图类型

定制不是靠「逐行 diff 猜测」，而是显式声明为**意图**，逐个在新基线上施加。
**任何意图找不到锚点都会报错退出**，绝不静默跳过——静默跳过正是定制丢失的根源。

| 意图 | 语义 | 失败行为 |
|------|------|----------|
| `sub` | 字面量替换（品牌改名、文案改写等） | 目标串不存在 → 报错 |
| `anchor` | 在指定锚点插入代码块 | 锚点找不到 → 报错 |
| `block_or_fail` | 整块替换（导入语句等结构性改动） | 结构不匹配 → 报错 |
| `yaml_usb_base` | `cordis.patch.yml` 的配置改动 | 键位不匹配 → 报错 |
| `allow_all_interfaces` | 移除上游对 `--host 0.0.0.0` 的拦截 | 未逐字命中且文件里仍有 `0.0.0.0` → **报错**（上游改了写法，需人工核对） |
| `usb_brand_icon` | 自绘 USB SVG 标识替换官方 logo | — |
| `permission_preset_i18n` | 权限模式文案中文化 | — |
| `onboarding_custom_provider` | 引导页改写为添加自定义提供方 | — |
| `web_index_html` / `web_manifest` / `web_favicon` | Web 首页 / manifest / 图标 | — |

### 校验不通过怎么办

| 报错 | 含义 | 动作 |
|------|------|------|
| `anchor not found` / 目标串不存在 | 上游改了这段代码的写法 | 打开新旧两版上游文件比对，更新意图里的字面量锚点 |
| `allow_all_interfaces: ... 的 0.0.0.0 拦截未能移除` | 上游重写了拦截语句 | 人工读 `dsh-web-app/lib/startup.js`，找到新的拦截写法并更新断言 |

---

## refscan-registry.py — 重定 peer 依赖补齐清单（**权威方法**）

确定 `scripts/setup-windows.ps1` 的 `$PeerFix` 与 `scripts/setup-unix.sh` 的 `PEERS`
里应该写哪些包。

### 为什么清单必须逐版本重定

dsh 的多个子包把彼此声明为 `peerDependencies`，而主包 `dependencies` 未包含它们；
`--legacy-peer-deps` 会跳过这些 peer → 启动报 `ERR_MODULE_NOT_FOUND`。
**缺失集合随版本变化**：`0.1.1-rc.2` 下为 25 个，`0.1.5-rc.2` 下为 71 个，`0.2.2-rc.5` 下为 86 个（其中跟随 dsh 版本 83 个 + 独立版本 3 个）。

### 方法：遍历 npm 注册表依赖闭包

要补的集合 = **整个依赖闭包中所有 `peerDependencies` 的并集**
减去「已在主包 `dependencies` 里、会被 npm 自动装上的」。

该集合**只由注册表元数据决定，与安装树无关**，因此不受「装没装上」干扰。

```bash
python .patch-tools/refscan-registry.py --dsh-version 0.2.2-rc.5            # 完整推导结果
python .patch-tools/refscan-registry.py --dsh-version 0.2.2-rc.5 --emit-ps1 # → $PeerFix 片段
python .patch-tools/refscan-registry.py --dsh-version 0.2.2-rc.5 --emit-sh  # → PEERS 片段
python .patch-tools/refscan-registry.py --dsh-version 0.2.2-rc.5 --json     # 供其它工具消费
```

输出示例：

```
扫描子包 … 个；发现 peer 依赖 … 个
主包 dependencies 自动覆盖 … 个；必须显式补齐 86 个（其中跟随 dsh 版本 83 个、独立版本 3 个）
```

加 `--who` 可看到每个 peer 被哪些子包引用（诊断用）。

### 版本号分组：按「版本范围」判，不是按包名前缀

`--emit-*` 会把清单自动分成两组：

| 组 | 判据 | 输出形态 |
|----|------|----------|
| 跟随 dsh 版本 | peer 声明的版本范围落在本次 dsh 版本族 | `"@deepseek-ai/dsh-xxx@$peerVer"` |
| 独立版本 | 版本范围不在 dsh 版本族 | `'@deepseek-ai/cordis-plugin-group@^1.1.0'` |

> **坑位：不能只看 `@deepseek-ai/` 前缀。**
> `@deepseek-ai/cordis-plugin-group` 的版本是 `1.1.x`，与 dsh 的
> `0.2.2-rc.5` 无关。按前缀当成 dsh 家族去写 `@0.2.2-rc.5`，npm 直接
> `ETARGET: No matching version found`，**整个 peer 补齐步骤失败**。
> 判据函数 `is_dsh_family()` 用的是版本范围，不是包名。

### ⚠️ refscan.mjs 为何不可信（已删除）

> **该文件已从仓库移除**，此节保留为方法论记录，说明为什么「扫描安装结果」
> 这一类做法必然不可靠。

旧工具 `refscan.mjs` 扫描的是**已安装的 `node_modules` 树**，找「被 import 但解析不到」
的包。这个逻辑是自证的：

```
没被装上的包  →  不在安装树里  →  扫不到  →  报告「缺失 0 个」
```

> **实测事故**：`refscan.mjs` 报告「缺失 0 个」，而 CI 的安装完整性断言在
> `dsh-timeout` / `dsh-atomic-write` / `dsh-web-frontend` 上判定缺包失败。
> 这三个包确实需要，只是从未被装上，因此从未出现在被扫描的树里。
> **用安装结果验证安装完整性，必然漏报。**

> 注：`refscan.mjs` 时代还存在第二个坑——「跑一次看报错」只能报出 1 个缺失包
> （子模块懒加载），因此当时把静态扫描当作改进。但静态扫描只是把「漏报」从
> 懒加载变成了循环论证，仍未解决根本问题。

正确做法是 `refscan-registry.py`：期望清单从**独立的元数据源**
（npm registry 的依赖闭包）推导，而不是从安装结果反推。

---

## smoke-local.sh — 本地冒烟测试

升级后的端到端验证。**必须全绿才能发版**，任何失败都不得跳过、注释或屏蔽。

### 设计要点

1. **每一步都有 `timeout` 包裹**，绝不允许无限等待
2. **每步开始/结束都打时间戳**，进度实时可见
3. 所有网络/服务操作都带 `--max-time` / `--connect-timeout`
4. 结果汇总为 **用例数 / 通过数 / 通过率**
5. 任何一步超时都**不静默跳过**，标记为 FAIL/TIMEOUT 并计入统计

### 用法

```bash
bash .patch-tools/smoke-local.sh           # 全部 13 个用例（含用例 10 离线 Mock、用例 13 LAN 信任围栏）
bash .patch-tools/smoke-local.sh --quick   # 跳过 web 相关用例（快速回归）
```

### 用例清单

| # | 用例 | 判定依据 |
|---|------|----------|
| 1 | `dsh --version` | 输出等于 `setup-windows.ps1` 锁定的 `$DshVersion`（当前 `0.2.2-rc.5`） |
| 2 | `dsh --help` 品牌 | `DeepSeek` 出现 0 次、`USB Harness` 出现 ≥1 次 |
| 3 | `$PeerFix` 清单一致性 | 从 setup 脚本解析出的 86 项全部落地（双引号 + 单引号两种写法） |
| 4 | 补丁基线校验 | `dsh_patch_compat_check.py --base/--target/--expect-base` 均为锁定版本，判定为「阻断 0 / 需确认 0」 |
| 5 | headless CLI 模式 | 插件树加载成功（无 API Key 时止于模型派发） |
| 6 | 启动器 CLI 分支传参 | `Start-Cli` 真实调用行显式带 `--profile headless`，且未混流 |
| 7 | brand-patch 浏览器端模块可求值 | `brand-patch/@deepseek-ai/**/lib/client.js` 全部求值，任一 FAIL 即整项 FAIL |
| 8 | web 服务启动与 HTTP 响应 | 服务端打印含 token 的 URL；`token → 303 + Set-Cookie → cookie → 200`；标题与静态资源校验 |
| 9 | 启动器 CLI 语义与文案一致 | 两启动器均带 `--profile headless`、无过期 TUI 文案 / 旧措辞「单次任务」、未混流 |
| 10 | CLI 双流分离 | 离线 Mock LLM + 生产 `llm-pi-ai`：退出码 0、stdout 含「收到」且不含 `mock-smoke-reasoning-step`、stderr 含 `reasoning` 与该标记；**全量模式 0 SKIP，前置不满足即 FAIL** |
| 11 | 启动器菜单结构与文档引用 | 两启动器菜单 `[1]..[4]` 齐全、无已取消项，文档菜单号均在 1..4 |
| 12 | 启动器 Web 分支双流实时输出 | `Start-Web` 用 .NET Process 双流分离 + AutoFlush，保留 `--host 0.0.0.0 --no-open`（Issue #5 防回归） |
| 13 | 局域网访问与信任围栏 E2E | 真实 HTTP：token→303+非 `Secure` Cookie→`POST /api/settings/describe` 得 200 + `ok:true` + `namespaces`；无 Cookie 401、伪造 Host/未授权 IP 403；LAN IP 自动派生信任；启动器透传 `--trusted-host`（Issue #4 防回归） |

### 用例 10：为什么必须用离线 Mock（消除 SKIP）

旧版把「有没有 API Key」当前置条件：无 Key 时 headless 停在 `NO_ADAPTER`，
用例 10 只能记 SKIP——**双流分离这条核心行为从未被真正验证**，
而全量跑测因此永远不可能做到 0 SKIP。

现在的做法：

1. 启动 `.patch-tools/mock-llm-server.mjs`（`--port-file` 由 OS 分配空闲端口，`--max-seconds 90` 自毁兜底），轮询端口文件并以 `GET /health` 确认就绪；
2. 写入临时 `DSH_HOME/.credentials.yaml`（**必须 `version: 1` + `refs:`**，旧扁平格式会被 `dsh-credentials-local` 拒绝）；
3. 渲染临时 `--patch` 叠加层：headless profile 默认禁用了 `credentials`，必须同时 `disabled: false` 恢复它，并配置生产已挂载的 `llm-pi-ai` 指向 Mock 的 `/v1`；
4. **绝不重新启用已禁用的 `llm-deepseek` / `@deepseek-ai/dsh-llm-deepseek-api-key`**——只复用 `cordis.patch.yml` 里的 `llm-pi-ai`；
5. Mock 发两段流：`delta.reasoning_content = "mock-smoke-reasoning-step"`（必须只进 stderr）与 `delta.content = "收到"`（必须只进 stdout），四重断言全过才 PASS。

Mock Server 与用例 13 的 web 服务都由 bash 直接拉起并登记 PID，
脚本有全局 `cleanup()` + `trap EXIT/INT/TERM` 兜底清理，Ctrl+C 或异常退出也不留孤儿进程。

### 用例 13：LAN 信任围栏 E2E（Issue #4）

独立端口 **3098**（与用例 8 的 3099 不冲突），用隔离 `DSH_HOME` 启动
`dsh web --port 3098 --host 0.0.0.0 --no-open --trusted-host 198.51.100.42`。
断言覆盖：

- 启动日志的主 URL（以及存在时的 `(LAN: ...)` URL）必须带 `?token=`；
- `--trusted-host` 与真实网卡 IP（`resolveLanTrustedHosts()` 自动派生）两条正对照：
  `303` + `Set-Cookie` **不含 `; Secure`**（HTTP 局域网访问若带 Secure，浏览器不会回传 Cookie）→ `POST /api/settings/describe` 返回 `200`，响应含 `ok:true` 与 `namespaces`；
- 三条负对照必须全部拦截：信任 Host 但无 Cookie → `401`；有效 Cookie 但伪造 Host `evil.example` → `403`；有效 Cookie 但未授权 IP `198.51.100.99` → `403`；
- `scripts/launch-windows.ps1` 的 `Get-TrustedHosts` / `--trusted-host` 与 `launch.sh` 的 `get_trusted_hosts` / `--trusted-host` 均已透传；
- 停服后复验 3098 已释放。

> **RPC  bodies 注意**：`settings/describe` 的 envelope 为
> `{"type":"client-request","rpcId":"smoke-lan-1","method":"settings/describe","payload":{"args":{}}}`。
> 网关 `remoteRequest()` 要求 `payload` 恰好是一个 plain-object `args` 字段；
> 写成 `payload: []` 会返回 `ok:false` / `Remote payload must contain exactly one plain-object args field`。

### 两个环境陷阱（排障时首先怀疑）

1. **`/usr/bin` 可能不在 PATH**（Git Bash 环境）→ `grep`/`head`/`sed`/`ps`/`dirname`
   全部找不到，脚本管道静默无输出。脚本已在开头兜底
   `export PATH="/usr/bin:/bin:$PATH"`。

2. **POSIX 路径不能传给原生 Windows 程序** → `node.exe /d/...` 静默退出且只打印
   `Node.js vX.Y.Z`（无报错正文）；`curl.exe -o /d/...` 静默写不出文件（返回 `000`）。
   脚本同时维护 `ROOT`（POSIX，给 bash 用）与 `ROOT_W`（`pwd -W` 得到的 `D:/...`，给原生程序用）。

> 另注：WorkBuddy 的 safe-delete 垫片会拦截 `fs.rm`，破坏 dsh 的 `.lock` 清理。
> 脚本在测试进程里已 `unset CODEBUDDY_SAFE_DELETE_BULK_STATE_DIR` 等变量规避。
