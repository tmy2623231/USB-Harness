# 安全说明

USB Harness 面向便携（U 盘）与可信局域网共享场景。使用前请了解以下安全边界。

## 凭据存储与目录边界

- 自定义模型网关的 API Key 以**明文**保存在本机 `data/dsh/.credentials.yaml`；会话 Cookie 的签名密钥也存放在该文件中。
- `data/` 已整体被 `.gitignore` 排除。**切勿提交、压缩打包或公开分享 `data/` 目录**——U 盘丢失或文件外发即等于凭据泄露。
- 建议对 U 盘启用 BitLocker / VeraCrypt 加密；Linux/macOS 下可执行 `chmod 600 data/dsh/.credentials.yaml`。
- 排查问题时只提供脱敏片段，不要贴出该文件内容、真实密钥或访问 Token。

## 局域网共享安全模型

本项目默认监听 `0.0.0.0:3080`（本机 + 同网段设备可访问），并**有意**放行该模式。其安全性依赖以下多层防线：

1. **一次性 launch token 鉴权**：裸地址访问返回 `401`；服务启动时打印的 `?token=…` 仅在首次握手使用一次，换取会话 Cookie 后即失效。token 每次启动都会重新生成，不要把带 token 的链接发到群里或截图公开。
2. **签名会话 Cookie**：会话 Cookie 经签名保护，并设置 `HttpOnly; SameSite=Strict`，降低脚本窃取与跨站请求伪造的风险；签名密钥持久保存在 `data/dsh/.credentials.yaml`。
3. **`trustedHosts` 防 DNS Rebinding**：绑定 `0.0.0.0` 时，本机非回环 IPv4 会被加入 `trustedHosts`，用于校验请求 Host，防止恶意站点借 DNS Rebinding 绕过同源边界访问本地 `/api`。
4. **`--trusted-host` 的边界**：仅在 NAT 端口转发、反向代理等**可控且已鉴权**的场景下谨慎追加信任主机；切勿把带管理能力的 Web UI 以无鉴权端口暴露到公网。该 Web UI 可在你的电脑上执行命令、读写文件、管理凭据，等价于一个远程 shell。

> 一句话：`0.0.0.0` 只用于可信内网；公网暴露不在支持范围内。

## 漏洞报告渠道

- **请勿在公开 Issue 中贴出**可复现的真实密钥、未脱敏的凭据文件、带 token 的完整链接或私有网络地址。
- 安全问题请通过 GitHub Security Advisories（仓库页面 "Security" → "Report a vulnerability"）私密报告；不方便使用时也可私信仓库维护者。
- 报告时请提供：影响版本、复现条件、脱敏后的最小复现说明，以及建议的修复方向。
