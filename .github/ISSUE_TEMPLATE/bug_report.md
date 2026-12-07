---
name: 缺陷报告
about: 报告可复现的问题、报错或异常行为
title: "[Bug] "
labels: bug
---

## 环境信息

- 操作系统与版本：（Windows 10 / Windows 11 / Ubuntu <版本> / macOS <版本>）
- USB Harness 版本：（查看 `.ready.flag`，或对应的 Release 标签）
- 启动模式：（Web 本机 / Web 局域网或虚拟机 / CLI 命令模式）
- Node 版本 / dsh 版本（如已知）：

## 问题描述

简要说明出现了什么问题、在什么操作后出现。

## 复现步骤

1.
2.
3.

## 期望行为

描述你原本期望的结果。

## 实际报错信息

请粘贴**精确的**报错文本（含错误码与关键上下文），不要用「报错了」代替。

```
<在此粘贴报错原文，提交前请先脱敏>
```

## 脱敏日志片段

可提供 `data/logs/dsh-web.log` 或 `data/logs/dsh-web.err.log` 末尾的相关片段。

> ⚠️ **切勿粘贴 API Key 或访问 Token**，也不要粘贴 `data/dsh/.credentials.yaml` 的内容。
> 带 `?token=` 的完整 URL、会话 Cookie、内部地址请先删除或打码后再提交。

```text
<在此粘贴脱敏后的日志片段>
```

## 其他补充

截图请先打码隐私信息；其他有助于定位的说明可写在这里。
