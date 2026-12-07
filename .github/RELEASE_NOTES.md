## USB Harness 0.2.2-rc.5 — 完整包（含运行时，下载即用）

> 适配 dsh `0.2.2-rc.5`（npm `dist-tags.latest`），便携 Node `24.23.0` LTS Krypton。
>
> **破坏性变更**：dsh `engines.node` 收紧为 `>=24.9.0`，**Node 22.x / 23.x 不再支持**。
> 请下载本页完整包（内含新运行时），不要只替换 dsh 包。

### 本版有什么

- **上游对齐**：`@deepseek-ai/dsh` `0.1.5-rc.2` → `0.2.2-rc.5`；`brand-patch` 18 文件 / 12 包按新基线重建，校验安全 18 / 需确认 0 / 阻断 0 / 异常 0，4/4 浏览器端模块可求值、12/12 `node --check` 通过。
- **更快更省空间**：上游原生 symlink-free 启动，FAT32/exFAT 不再需要复制回退，`profiles/node_modules/` 不再多占数百 MB；Win11 冷启动到就绪 URL 约 **3.93 s**（旧版约 8.3 s）。
- **新参数**：`dsh web` 新增 `--public-url <url>` / `--tls-cert <file>` / `--tls-key <file>`（启动器默认不传，按需手动调用）。
- **Issue #5 已修复**：Win11 下启动 Web 只显示空白光标、不出现带 token 的 `dsh web:` 链接的问题；启动器改用 .NET 双流实时回显与落盘，8s/25s 心跳，Ctrl+C 彻底清理子进程树。
- **Issue #4 已修复**：局域网设备访问设置页报「settings are unavailable in this browser」或 401/403。`--host 0.0.0.0` 时默认自动信任本机非回环 IPv4，`(LAN: ...)` 改为打印带 token 的完整地址；VM NAT / WSL2 / 反代 / 主机名可在 `config/launch.conf` 配 `trusted_hosts` 或设 `DSH_TRUSTED_HOSTS`，启动器透传 `--trusted-host`。
- **离线双流实测**：用例 10 用本地 Mock LLM Server（生产 `llm-pi-ai` 链路）验证 stdout=最终答案、stderr=推理，本地冒烟 0 SKIP；CI 新增同款实测步骤与 LAN 信任围栏正/负对照。
- **仓库卫生**：`.gitignore` 排除 `.qoder/`，新增 `SECURITY.md` 与 `.github/ISSUE_TEMPLATE/`（bug_report / feature_request / config）。
- **定制保留**：`--host 0.0.0.0` 放行 + LAN 信任 + `(LAN: ...)` 带 token 提示、去 DeepSeek 品牌（自绘 USB SVG，含暗色图标）、官方 DeepSeek 通道全部禁用仅留自定义 OpenAI 兼容网关、权限预设中文化。

### 菜单（四项）

```
[1] 启动 Web 界面（图形化，浏览器访问）
[2] 命令模式（dsh --profile headless，执行完即退出）
[3] 重置（清配置数据，保留运行环境，无需下载）
[4] 退出
```

### 升级方式

1. 下载本页 `USB-Harness-with-runtime.zip`
2. 解压覆盖旧目录（或把旧包的 `data/` 拷进新包，配置 / 密钥 / 会话全部沿用）
3. Windows 双击 `launch.bat`；Linux/macOS 执行 `bash launch.sh`
4. 菜单选 `[1]` 启动 Web，等服务就绪后点控制台 `web:` 开头、带 token 的那行地址；
   局域网设备请点 `(LAN: http://<本机IP>:3080/?token=...)` 完整地址（不带 token 会 401）。
   在「设置 → 模型」配置自定义 OpenAI 兼容网关即可使用

> 旧包用户注意：Node 22.x / 23.x 已不满足 dsh `>=24.9.0`，**必须**用本完整包内的运行时。
> 本项目不内置自动升级：`brand-patch` 是整文件快照覆盖，原地升级 dsh 会静默覆盖定制。

### 验证

- Win11 实机 3.93 s 打印 `dsh web: http://127.0.0.1:3080/?token=...` 与 LAN 行；
  `token → 303 → cookie → 200` 且 `<title>USB Harness</title>`。
- 负对照：旧写法在 PS 5.1 下抛 `RemoteException`、err.log 0 B；新写法双流各归各位；
  Ctrl+C 后 3080 端口与 node 子进程零残留。
- 冒烟：`bash .patch-tools/smoke-local.sh` 退出码 0，全量 0 SKIP；用例 10 离线 Mock LLM 双流分离 PASS，用例 13 LAN 信任围栏正/负对照 PASS。
- CI：`smoke-test.yml` 含 LAN 信任围栏（303 非 Secure + `settings/describe` 200 + 401/403/403）与离线 Mock 双流两步。
- 品牌补丁：18 个文件基线全为 `0.2.2-rc.5`；`dsh --help` 实测 `DeepSeek=0 / USB Harness>=1`。
- 完整移植记录见 [docs/UPGRADE_REPORT_0.2.2-rc.5.md](../docs/UPGRADE_REPORT_0.2.2-rc.5.md)。
