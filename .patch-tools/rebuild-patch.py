# -*- coding: utf-8 -*-
"""
rebuild-patch.py — 以 dsh 上游真实 tarball 为基线，重建 USB-Harness 的 brand-patch。

为什么存在
----------
早期 brand-patch 把"上游旧版文件 + 少量定制"整文件存了下来。每次升级 dsh，
这些快照会把上游新版的全部修复静默回滚。本脚本改为：从上游 tarball 取原始文件，
把**意图化的定制清单**重新施加（re-apply）一遍；任何锚点未命中都必须报错退出
（fail-loud），绝不静默跳过。

用法
----
  python .patch-tools/rebuild-patch.py --base 0.1.5-rc.2 --target 0.2.2-rc.5 --diff   # 报告差异（零差异退出 0）
  python .patch-tools/rebuild-patch.py --base 0.1.5-rc.2 --target 0.2.2-rc.5 --write  # 写入 brand-patch

上游包在 `.tmp-upstream/pkg/<target>/<pkg>/package/`（已在 .gitignore）；
缺失时自动从 npmmirror 拉取，失败回退 npmjs。brand-patch 内的每个文件都必须
存在于对应上游 tarball，否则 dsh_patch_compat_check.py 会报 BLOCK。
"""
import argparse
import difflib
import io
import os
import re
import sys
import tarfile
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = os.path.join(ROOT, ".tmp-upstream")
PATCH_ROOT = os.path.join(ROOT, "brand-patch", "@deepseek-ai")
REGISTRIES = ("https://registry.npmmirror.com", "https://registry.npmjs.org")

# 与 brand-patch/@deepseek-ai/ 100% 对应的最终清单。
# 顺序仅影响日志，不影响产物。
PATCH_FILES = [
    "dsh/lib/bin-CwxESKe-.js",
    "dsh/lib/plugin-DC80YBt4.js",
    "dsh-base/cordis.patch.yml",
    "dsh-client-ui-brand-official/lib/client.js",
    "dsh-client-ui-conversation/lib/client.js",
    "dsh-client-ui-permission-presets/lib/client.js",
    "dsh-client-ui-settings-models/lib/client.js",
    "dsh-llm-deepseek/lib/index.js",
    "dsh-skill-badge/lib/index.js",
    "dsh-system-prompt/lib/index.js",
    "dsh-host-webserver/lib/index.js",
    "dsh-web-app/lib/index.js",
    "dsh-web-app/lib/startup.js",
    "dsh-web-app/presets/cordis.patch.yml",
    "dsh-web-frontend/dist/favicon.svg",
    "dsh-web-frontend/dist/favicon-dark.svg",
    "dsh-web-frontend/dist/index.html",
    "dsh-web-frontend/dist/manifest.webmanifest",
]


# ---------------------------------------------------------------------------
# 基础设施
# ---------------------------------------------------------------------------
class IntentError(RuntimeError):
    """定制意图锚点未命中 —— 必须让整个重建失败。"""


def must(condition, message):
    if not condition:
        raise IntentError(message)


def read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def ensure_upstream(version, rel):
    """确保 .tmp-upstream/pkg/<version>/<pkg>/package/<rel> 存在，否则下载解压。"""
    short = rel.split("/")[0]
    pkg = "@deepseek-ai/" + short
    dest = os.path.join(TMP, "pkg", version, pkg)
    if os.path.isdir(os.path.join(dest, "package")):
        return
    errors = []
    for registry in REGISTRIES:
        url = "%s/%s/-/%s-%s.tgz" % (registry, pkg, short, version)
        try:
            with urllib.request.urlopen(url, timeout=120) as response:
                data = response.read()
            os.makedirs(dest, exist_ok=True)
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
                tar.extractall(dest, filter="data")
            print("   下载 %s@%s <- %s" % (pkg, version, registry))
            return
        except Exception as exc:
            errors.append("%s -> %s: %s" % (registry, type(exc).__name__, exc))
    raise IntentError("无法获取上游 %s@%s: %s" % (pkg, version, " | ".join(errors)))


def upstream_path(version, rel):
    ensure_upstream(version, rel)
    short, inner = rel.split("/", 1)
    pkg = "@deepseek-ai/" + short
    path = os.path.join(TMP, "pkg", version, pkg, "package", *inner.split("/"))
    must(os.path.isfile(path), "上游 tarball 缺少文件: %s@%s/%s" % (pkg, version, inner))
    return path


def patch_path(rel):
    return os.path.join(PATCH_ROOT, *rel.split("/"))


def replace_once(text, old, new, label):
    """逐字替换一次；未命中即 fail-loud。"""
    must(old in text, "%s: 锚点未命中 -> %r" % (label, old[:120]))
    return text.replace(old, new, 1)


def replace_all(text, old, new, label, minimum=1):
    count = text.count(old)
    must(count >= minimum, "%s: 期望至少 %d 处，实际 %d 处 -> %r" % (label, minimum, count, old[:120]))
    return text.replace(old, new)


def sub_all(text, pattern, new, label, minimum=1):
    out, count = re.subn(pattern, new, text)
    must(count >= minimum, "%s: 正则锚点命中 %d 次（期望 >=%d） -> %s" % (label, count, minimum, pattern))
    return out


def log(rel, message):
    print("   [%s] %s" % (rel.split("/")[0], message))


# ---------------------------------------------------------------------------
# USB 图标（favicon.svg / favicon-dark.svg 共用）
# ---------------------------------------------------------------------------
USB_FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50" viewBox="0 0 50 50" fill="none" role="img" aria-label="USB Harness">
  <title>USB Harness</title>
  <style>
    .usb-mark { fill: #111827; stroke: #111827; }
    @media (prefers-color-scheme: dark) { .usb-mark { fill: #f9fafb; stroke: #f9fafb; } }
  </style>
  <g class="usb-mark">
    <circle cx="25" cy="8.5" r="4.5" fill="none" stroke-width="3"/>
    <path d="M25 13 V31" fill="none" stroke-width="3" stroke-linecap="round"/>
    <rect x="18.5" y="24" width="13" height="9" rx="2"/>
    <path d="M25 33 V41 M19 37 L25 41 L31 37" fill="none" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
</svg>
"""


HTML_POLYFILL = """    <script>
      // USB Harness: 兼容非安全上下文（如通过局域网 IP 访问）下 crypto.randomUUID 不可用。
      // 用始终可用的 getRandomValues 实现 RFC4122 v4 兜底，避免 "crypto.randomUUID is not a function"。
      if (typeof crypto !== "undefined" && typeof crypto.randomUUID !== "function") {
        try {
          crypto.randomUUID = function () {
            return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
              var r = crypto.getRandomValues(new Uint8Array(1))[0] & 15;
              var v = c === "x" ? r : (r & 0x3) | 0x8;
              return v.toString(16);
            });
          };
        } catch (e) { /* 极旧浏览器忽略 */ }
      }
    </script>
"""


# ---------------------------------------------------------------------------
# 单个文件的定制意图
# ---------------------------------------------------------------------------
def patch_cli_bin(text, rel):
    text = replace_all(text, "DeepSeek Harness", "USB Harness", rel + ": CLI 品牌")
    return text


def patch_base_yaml(text, rel):
    # ① agent-default-model：沿用 0.1.5-rc.2.7 的 CEO 决策 —— provider: deepseek / model: deepseek-chat。
    #    严禁 pi-ai 占位符（它会报 NO_ADAPTER，看似程序坏掉）。
    old = "        provider: deepseek-official\n        model: deepseek-flash\n"
    new = (
        "        # USB Harness: 沿用 0.1.5-rc.2.7 决策 —— 默认 provider 名叫 deepseek，\n"
        "        # 但不给它任何路由：没有凭据就没有通道。用户首次在 Web「设置 → 模型」\n"
        "        # 配好自定义 OpenAI 兼容网关并选定模型后，会覆盖此默认。\n"
        "        # 严禁回退到已被淘汰的 pi-ai 占位符（NO_ADAPTER 误导性报错）。\n"
        "        provider: deepseek\n"
        "        model: deepseek-chat\n"
    )
    text = replace_once(text, old, new, rel + ": agent-default-model")
    log(rel, "agent-default-model -> provider: deepseek / model: deepseek-chat")

    # ② web.searchProvider：保持无官方源。上游可能新增指向官方的键，必须改成空。
    web_anchor = "    - id: web\n      name: '@deepseek-ai/dsh-web'\n      config:\n"
    must(web_anchor in text, rel + ": web 行锚点未命中")
    block_start = text.index(web_anchor)
    next_row = text.find("\n    - id: ", block_start + len(web_anchor))
    block_end = next_row if next_row > 0 else len(text)
    block = text[block_start:block_end]
    if "searchProvider:" in block:
        block = sub_all(block, r"(        searchProvider:\s*)\S+", r"\1''", rel + ": web.searchProvider")
    else:
        block = replace_once(
            block, "      config:\n",
            "      config:\n        # USB Harness: 不绑定任何内置官方搜索源。\n        searchProvider: ''\n",
            rel + ": web.searchProvider 注入",
        )
    text = text[:block_start] + block + text[block_end:]
    log(rel, "web.searchProvider 为空（不指向官方源）")

    # ③ 禁用官方 DeepSeek 通道适配器与 deepseek-account。
    #    证据：全量 0.2.2-rc.5 @deepseek-ai 包中唯一强注入 deepseekAccount 的插件是
    #    dsh-client-product-analytics，它在 dsh-web-app/cordis.patch.yml 中仅在
    #    profileContext.name === 'desktop' 时启用；USB-Harness 只跑 web / headless，
    #    故禁用 deepseek-account 不会造成启动失败。dsh-llm-deepseek 与
    #    dsh-web-search-deepseek 都用 ctx.get('deepseekAccount')?. 可选访问。
    rows = [
        ("web-search-deepseek", "    # USB Harness: 禁用官方 DeepSeek 搜索通道，Web 搜索走自定义网关。\n"),
        ("web-deepseek-api", "    # USB Harness: 禁用官方 DeepSeek Search/Fetch API 通道。\n"),
        ("deepseek-account", "    # USB Harness: 禁用官方 DeepSeek 账号通道；唯一强依赖它的\n"
                             "    # product-analytics 仅在 desktop profile 启用，USB-Harness 不用该 profile。\n"),
        ("llm-deepseek", "    # USB Harness: 禁用官方 DeepSeek 适配器，模型配置仅保留自定义 OpenAI 兼容网关。\n"),
        ("llm-deepseek-account", "    # USB Harness: 禁用官方 DeepSeek 账号适配器。\n"),
    ]
    for row_id, comment in rows:
        anchor = "    - id: %s\n" % row_id
        must(anchor in text, "%s: 缺少 %s 行" % (rel, row_id))
        idx = text.index(anchor)
        tail_end = text.find("\n    - id: ", idx + len(anchor))
        tail_end = tail_end if tail_end > 0 else len(text)
        block = text[idx:tail_end]
        if re.search(r"^\s*disabled:\s*true\s*$", block, re.M):
            log(rel, "%s 已 disabled（跳过）" % row_id)
            continue
        name_at = block.find("      name:")
        must(name_at >= 0, "%s: %s 行缺少 name" % (rel, row_id))
        name_end = block.index("\n", name_at)
        block = block[:name_end + 1] + "      disabled: true\n" + block[name_end + 1:]
        line_start = text.rfind("\n", 0, idx) + 1
        text = text[:line_start] + comment + text[line_start:]
        text = text[:idx + len(comment)] + block + text[tail_end + len(comment):]
        log(rel, "%s -> disabled: true" % row_id)

    # ④ 保留 llm-pi-ai / session-log-deepseek / plugin-package-inventory-deepseek 与上游一致。
    for row_id in ("llm-pi-ai", "session-log-deepseek", "plugin-package-inventory-deepseek"):
        must("    - id: %s\n" % row_id in text, "%s: 上游缺少 %s，需人工确认" % (rel, row_id))
    return text


def patch_brand_official(text, rel):
    # 0.2.2 的 OfficialBrandMark/Name 使用 primitives.FishLogo / BrandWordmark。
    # 改为自绘 USB SVG + 纯文本，并移除不再使用的 primitives 依赖。
    mark = "function OfficialBrandMark({size}){return(0,react_jsx_runtime.jsx)(_deepseek_ai_dsh_client_ui_primitives.FishLogo,{size})}"
    usb_mark = (
        "function OfficialBrandMark({size=24,className}){return(0,react_jsx_runtime.jsx)(`svg`,"
        "{width:size,height:size,viewBox:`0 0 24 24`,fill:`none`,className,\"aria-label\":`USB Harness`,"
        "children:[(0,react_jsx_runtime.jsx)(`circle`,{cx:12,cy:5,r:2.3,fill:`none`,stroke:`currentColor`,strokeWidth:2}),"
        "(0,react_jsx_runtime.jsx)(`line`,{x1:12,y1:7.3,x2:12,y2:9.5,stroke:`currentColor`,strokeWidth:2}),"
        "(0,react_jsx_runtime.jsx)(`rect`,{x:8.6,y:9.5,width:6.8,height:3.1,rx:1.1,fill:`currentColor`}),"
        "(0,react_jsx_runtime.jsx)(`path`,{d:`M10 12.6 L10 15.2 L12 18.6 L14 15.2 L14 12.6`,fill:`none`,stroke:`currentColor`,strokeWidth:2,strokeLinejoin:`round`})]})}"
    )
    text = replace_once(text, mark, usb_mark, rel + ": OfficialBrandMark")
    name = "function OfficialBrandName(){return(0,react_jsx_runtime.jsx)(_deepseek_ai_dsh_client_ui_primitives.BrandWordmark,{includeMark:false})}"
    usb_name = (
        "function OfficialBrandName(){return(0,react_jsx_runtime.jsx)(`span`,"
        "{children:`USB Harness`,style:{fontWeight:600,letterSpacing:`0.02em`}})}"
    )
    text = replace_once(text, name, usb_name, rel + ": OfficialBrandName")
    text = replace_once(
        text,
        'let _deepseek_ai_dsh_client_ui_primitives=require("@deepseek-ai/dsh-client-ui-primitives");',
        "",
        rel + ": 移除 FishLogo 依赖",
    )
    must("_deepseek_ai_dsh_client_ui_primitives" not in text, rel + ": primitives 引用未清理干净")
    log(rel, "USB SVG 品牌标记 + USB Harness 文本；不依赖 FishLogo")
    return text


def patch_conversation(text, rel):
    # ① 所有语种的 hero.preview 文案置空（0.2.2 增加到 9 种语言）。
    text = sub_all(text, r"(\"hero\.preview\":`)[^`]*(`)", r"\1\2", rel + ": hero.preview 文案", minimum=1)
    # ② 移除渲染 previewBadge 的 span（0.2.2 单行 esbuild 写法）。
    badge = ',(0,react_jsx_runtime.jsx)(`span`,{className:HeroShell_module_css_default.previewBadge,children:t(`hero.preview`)})'
    text = replace_once(text, badge, "", rel + ": previewBadge 渲染节点")
    log(rel, "去除 Preview / 预览版 角标（全语种 + 渲染节点）")
    return text


def patch_permission(text, rel):
    # 0.2.2 自带 PRESET_LABEL_KEYS + i18n；只需让默认预设的 label 也走 t，
    # 并把中文词典改成任务要求的「只读 / 工作区可写 / 完全访问」。
    text = replace_all(text, "仅可查看", "只读", rel + ": zh 只读", minimum=1)
    text = replace_all(text, "工作区内修改", "工作区可写", rel + ": zh 工作区可写", minimum=1)
    text = replace_all(text, "完全权限", "完全访问", rel + ": zh 完全访问", minimum=1)

    text = replace_once(
        text,
        "function permissionDefaultOf(view,catalog){",
        "function permissionDefaultOf(view,catalog,t){",
        rel + ": permissionDefaultOf 接 t",
    )
    text = replace_once(
        text,
        "label:displayPermissionPreset(option.value,option.name)",
        "label:displayPermissionPreset(option.value,option.name,t)",
        rel + ": 默认预设 label 走 t",
    )
    text = replace_once(
        text,
        "const resolved=permissionDefaultOf(view,catalog);",
        "const t=this.ctx.locale.bind(PERMISSION_SETTINGS_NS);const resolved=permissionDefaultOf(view,catalog,t);",
        rel + ": derive() 注入 locale 绑定",
    )
    # 防呆：不能出现未声明的 t（上面的 const t 只在该函数体内）
    must("permissionDefaultOf(view,catalog,t)" in text, rel + ": t 未透传")
    log(rel, "权限预设中文化（只读 / 工作区可写 / 完全访问），无未声明变量")
    return text


def patch_settings_models(text, rel):
    # ① 品牌文案：所有语种中的 "DeepSeek Harness" 改为 "USB Harness"。
    text = replace_all(text, "DeepSeek Harness", "USB Harness", rel + ": 品牌文案")

    # ② onboarding：把官方 provider 引导改成自定义 OpenAI 兼容网关（所有语种统一文案）。
    welcome_body = (
        "USB Harness is a plugin-based AI agent framework with custom OpenAI-compatible "
        "endpoint support. We welcome your feedback to help us keep improving."
    )
    for key, value, label in [
        ("welcomeTitle", "Welcome", "欢迎标题"),
        ("welcomeBody", welcome_body, "欢迎正文"),
        ("onboardingTitle", "Connect an OpenAI-compatible endpoint", "引导标题"),
        ("onboardingDescription", "Connect a custom OpenAI-compatible endpoint to start building.", "引导正文"),
    ]:
        pattern = r"(%s\"?\s*:\s*)`[^`]*`" % key
        text = sub_all(text, pattern, lambda m, v=value: m.group(1) + "`" + v + "`", rel + ": " + label)

    # ③ adapter-absent（官方通道已禁用）：直接弹自定义网关表单。
    effect_old = (
        "if(!automatic&&!explicit||readiness.kind===`adapter-absent`||!explicit&&readiness.kind===`provider-ready`||readiness.kind===`unavailable`)complete()"
    )
    effect_new = "if(!automatic&&!explicit||!explicit&&readiness.kind===`provider-ready`||readiness.kind===`unavailable`)complete()"
    text = replace_once(text, effect_old, effect_new, rel + ": complete() 条件")

    switch_old = "switch(readiness.kind){case`loading`:case`adapter-absent`:case`unavailable`:return null;"
    switch_new = "switch(readiness.kind){case`loading`:case`unavailable`:return null;"
    text = replace_once(text, switch_old, switch_new, rel + ": switch 移除 adapter-absent")

    anchor = "if(!automatic&&!explicit)return null;switch(readiness.kind){"
    must(anchor in text, rel + ": onboarding 插入锚点未命中")
    custom_branch = """if(!automatic&&!explicit)return null;
	// USB Harness: 官方 provider 已全部禁用（adapter-absent）→ 直接弹出「自定义 OpenAI 兼容网关」表单
	if(readiness.kind===`adapter-absent`){
		const piAi=state.namespaces.get(`llm-pi-ai`);
		return (0,react_jsx_runtime.jsxs)(OnboardingModal,{title:t(`onboardingTitle`),children:[
			(0,react_jsx_runtime.jsx)(`p`,{className:DeepSeekOnboardingDialog_module_css_default.description,children:t(`onboardingDescription`)}),
			(0,react_jsx_runtime.jsx)(`div`,{className:DeepSeekOnboardingDialog_module_css_default.editor,children:(0,react_jsx_runtime.jsx)(CustomProviderCard,{
				taken:state.rows.map(row=>row.entry.provider),
				protocols:protocolChoices(piAi,schema),
				reasoningLevels:reasoningLevelChoices(piAi,schema),
				revision:piAi?.revision??0,
				operations,t,
				readOnly:!state.writable,
				onClose:changed=>{if(!changed){complete();return}controller.load()},
				onBusyChange:()=>{}
			})})
		]});
	}
	switch(readiness.kind){"""
    text = replace_once(text, anchor, custom_branch, rel + ": adapter-absent 分支")
    log(rel, "欢迎文案 USB Harness；无内置官方提供方时引导自定义 OpenAI 兼容网关")
    return text


def patch_llm_deepseek(text, rel):
    text = replace_all(text, "DeepSeek Harness", "USB Harness", rel + ": 品牌文案")
    text = replace_once(
        text,
        'name: this.dependencies.providerName ?? "DeepSeek"',
        'name: this.dependencies.providerName ?? "USB Harness"',
        rel + ": provider 显示名",
    )
    log(rel, "用户可见品牌文案改 USB Harness；provider id / 包名保持不变")
    return text


def patch_skill_badge(text, rel):
    text = replace_all(text, "powered by dsh", "powered by USB Harness", rel + ": powered by")
    text = replace_all(text, "DeepSeek Harness", "USB Harness", rel + ": 品牌")
    text = replace_all(text, "powered-by-dsh", "powered-by-USB-Harness", rel + ": powered-by")
    text = replace_all(text, "a dsh badge", "a USB Harness badge", rel + ": badge")
    log(rel, "skill badge 品牌文案 USB Harness")
    return text


def patch_system_prompt(text, rel):
    text = replace_all(text, "DeepSeek Harness", "USB Harness", rel + ": 品牌文案")
    log(rel, "system prompt 身份文案 USB Harness")
    return text


def patch_host_webserver(text, rel):
    guard = (
        "\t\t\tif (isWildcardAddress(parsed)) throw new Error(`webserver: host ${JSON.stringify(value)} "
        "is an unspecified (wildcard) address, which is not supported: binding every interface would "
        "expose remote code execution to the network; bind one concrete IPv4 or IPv6 address of a local "
        "interface instead`);\n"
    )
    text = replace_once(
        text, guard,
        "\t\t\t// USB Harness: 放行通配绑定（0.0.0.0 / ::），供 U 盘 / 局域网共享场景使用。\n",
        rel + ": isWildcardAddress 抛错",
    )
    must("isWildcardAddress(parsed)) throw new Error" not in text, rel + ": 通配地址仍在抛错")
    log(rel, "放行 0.0.0.0 通配绑定（无 isWildcardAddress 抛错）")
    return text


def patch_startup(text, rel):
    text = replace_once(
        text,
        'import { isWildcardHost } from "@deepseek-ai/dsh-host-webserver";\n',
        'import { networkInterfaces } from "node:os";\n',
        rel + ": import 替换",
    )
    text = replace_all(text, "Serve the DeepSeek Harness browser UI.", "Serve the USB Harness browser UI.", rel + ": 品牌")
    text = replace_once(
        text,
        '"bind address: one concrete IPv4 or IPv6 literal of a local interface; wildcard addresses are rejected"',
        '"bind address: one IPv4/IPv6 literal of a local interface; 0.0.0.0 binds every interface (USB Harness LAN sharing)"',
        rel + ": --host 帮助文本",
    )
    guard = (
        '\t\tif (options.host !== void 0 && isWildcardHost(options.host)) program.error(`error: --host ${options.host} '
        'is an unspecified (wildcard) address, which is not supported: binding every interface would expose remote '
        'code execution to the network; bind one concrete IPv4 or IPv6 address instead`);\n'
    )
    text = replace_once(
        text, guard,
        "\t\t// USB Harness: 放行 --host 0.0.0.0 —— 本项目按 U 盘 / 局域网共享场景设计。\n",
        rel + ": isWildcardHost 报错",
    )
    must("isWildcardHost" not in text, rel + ": isWildcardHost 仍在拦截")
    # LAN 地址进入 webStartup.trustedHosts，由上游 cordis.patch.yml 原样透传给
    # dsh-client-connection 的 Host/Origin 信任围栏（浏览器用 LAN IP 访问必需）。
    helper = """/**
* USB Harness: --host 0.0.0.0 时，把本机所有非回环 IPv4 地址加入信任围栏。
* 端口不写入：IP 字面量本身不可被 DNS rebinding，且 OS 分配端口在 bind 前不可知。
*/
function resolveLanTrustedHosts(bindHost, extra) {
	const lan = bindHost === "0.0.0.0" ? Object.values(networkInterfaces()).flat().filter((iface) => iface !== void 0 && iface.family === "IPv4" && !iface.internal).map((iface) => iface.address) : [];
	return [...lan, ...extra];
}
"""
    text = replace_once(text, "/**\n* Parse and provide the Web invocation", helper + "/**\n* Parse and provide the Web invocation", rel + ": LAN 信任 helper")
    text = replace_once(
        text, "trustedHosts: options.trustedHost ?? []",
        "trustedHosts: resolveLanTrustedHosts(options.host ?? \"127.0.0.1\", options.trustedHost ?? [])",
        rel + ": trustedHosts 注入 LAN 地址",
    )
    log(rel, "移除 isWildcardHost 报错；0.0.0.0 时自动信任本机 IPv4 局域网地址")
    return text


def patch_web_app_index(text, rel):
    # ① 依赖与常量：去掉不再使用的 bindUrlHost/isLoopbackHost，加入 os + 本地常量。
    text = replace_once(
        text,
        'import { bindUrlHost, isLoopbackHost } from "@deepseek-ai/dsh-host-webserver";\n',
        'import { networkInterfaces } from "node:os";\n',
        rel + ": import 替换",
    )
    text = replace_once(
        text,
        'const DSH_WEB_URL = "DSH_WEB_URL";\n',
        'const DSH_WEB_URL = "DSH_WEB_URL";\n'
        '/** USB Harness: 本地浏览器始终访问 loopback，即使监听在 0.0.0.0。 */\n'
        'const LOOPBACK_HOST = "127.0.0.1";\n'
        '/** 上游 webserver schema 的全网卡绑定字面量。 */\n'
        'const ALL_INTERFACES_HOST = "0.0.0.0";\n'
        '/** USB Harness: 承载 LAN 地址与信任 authorities 的运行时服务。 */\n'
        'const WEB_RUNTIME_SERVICE = "webRuntime";\n',
        rel + ": 常量注入",
    )

    # ② 补回 loopback 归一化与 LAN 地址推导（0.2.2 上游移除，这里按 0.1.5-rc.2.7 决策补全）。
    helpers = """/**
* USB Harness: 规范本地 URL 必须指向 127.0.0.1，避免 0.0.0.0:port 这种浏览器不可达地址。
* 上游 getOrigin() 在通配绑定下会返回 http://0.0.0.0:<port>，这里改为 loopback 归一化。
*/
function localWebUrl(ctx) {
	const server = ctx.get("webServer");
	if (server?.port === void 0) throw new Error("web-app: webServer service missing while resolving Web runtime");
	const scheme = server.protocol === "https:" ? "https" : "http";
	return `${scheme}://${LOOPBACK_HOST}:${String(server.port)}`;
}
/**
* USB Harness: 0.0.0.0 绑定时推导所有本机非回环 IPv4 地址。
* 返回 port-less IP 字面量：既可被 LAN 浏览器作为 Host 信任，又不会引入 DNS rebinding 名称。
*/
function resolveLanTrust(bindHost, extra) {
	const lanAddresses = bindHost === ALL_INTERFACES_HOST ? Object.values(networkInterfaces()).flat().filter((iface) => iface !== void 0 && iface.family === "IPv4" && !iface.internal).map((iface) => iface.address) : [];
	return { lanAddresses, trustedHosts: [...lanAddresses, ...extra] };
}
"""
    anchor = "/**\n* Dist location is workspace knowledge of this bundle"
    text = replace_once(text, anchor, helpers + anchor, rel + ": helper 注入")

    # ③ apply()：移除上游的通配地址 throw 与非 loopback 警告，改为提供 webRuntime。
    old = (
        '\tif (publicUrl === void 0 && bindUrlHost(boundHost) === void 0) throw new Error(`web-app: bind address ${JSON.stringify(boundHost)} carries an interface zone id, which no URL can express; pass --public-url with the root browsers actually reach it through`);\n'
        '\tif (ctx.webServer.protocol === "http:" && !isLoopbackHost(boundHost)) console.warn(`dsh web: listening on ${boundHost} over plain HTTP; restrict this port to a trusted proxy or network`);\n'
    )
    new = (
        '\t// USB Harness: 0.0.0.0 / 局域网共享是核心场景，不再因通配绑定抛错或警告。\n'
        '\tconst runtime = resolveLanTrust(boundHost, []);\n'
        '\tctx.provide(WEB_RUNTIME_SERVICE, runtime);\n'
    )
    text = replace_once(text, old, new, rel + ": 移除通配绑定拦截")

    # ④ 广告 URL：显式 --public-url 优先，否则走 loopback 归一化。
    text = replace_once(
        text,
        "\tconst appRootUrl = () => publicUrl ?? ctx.webServer.getOrigin();\n",
        "\t// USB Harness: 默认广播 127.0.0.1:<port>（上游 getOrigin 在 0.0.0.0 下不可用）。\n"
        "\tconst appRootUrl = () => publicUrl ?? localWebUrl(ctx);\n",
        rel + ": advertisedUrl loopback",
    )
    text = replace_all(
        text,
        "Advertised URL of the DeepSeek Harness Web GUI serving this session.",
        "Canonical local URL of the USB Harness Web GUI serving this session.",
        rel + ": shellEnv 描述",
    )
    text = replace_once(
        text,
        "resolve: () => ({ [DSH_WEB_URL]: appRootUrl() })",
        "resolve: () => ({ [DSH_WEB_URL]: localWebUrl(runtimeCtx) })",
        rel + ": shellEnv loopback",
    )

    # ⑤ 启动行：本地 URL + (LAN: http://<ip>:<port>/?token=...)。
    old_line = (
        '\t\t\tconst webUrl = appRootUrl();\n'
        '\t\t\tconst authenticatedUrl = connectionCtx.connection.authenticatedUrl(webUrl);\n'
        '\t\t\tANNOUNCED_ROOTS.add(connectionCtx.root);\n'
        '\t\t\tif (config.printUrl) console.log(`dsh web: ${authenticatedUrl}`);\n'
    )
    new_line = (
        '\t\t\tconst webUrl = localWebUrl(connectionCtx);\n'
        '\t\t\tconst authenticatedUrl = connectionCtx.connection.authenticatedUrl(webUrl);\n'
        '\t\t\tconst lanCandidate = runtime.lanAddresses[0];\n'
        '\t\t\tconst port = connectionCtx.webServer.port;\n'
        '\t\t\tconst lanUrl = lanCandidate === void 0 ? void 0 : connectionCtx.connection.authenticatedUrl(`http://${lanCandidate}:${String(port)}`);\n'
        '\t\t\tANNOUNCED_ROOTS.add(connectionCtx.root);\n'
        '\t\t\tif (config.printUrl) console.log(`dsh web: ${authenticatedUrl}${lanUrl === void 0 ? "" : ` (LAN: ${lanUrl})`}`);\n'
    )
    text = replace_once(text, old_line, new_line, rel + ": LAN 启动行")
    must("bindUrlHost" not in text and "isLoopbackHost" not in text, rel + ": 通配符判定残留")
    log(rel, "loopback 归一化 + LAN 自动信任 + (LAN: ...) 启动行")
    return text


def patch_presets_yaml(text, rel):
    text = replace_all(text, "DeepSeek Harness", "USB Harness", rel + ": 品牌")
    log(rel, "preset persona 文案 USB Harness")
    return text


def patch_favicon(text, rel):
    log(rel, "替换为自绘 USB SVG 图标")
    return USB_FAVICON


def patch_index_html(text, rel):
    text = replace_once(text, "<title>DeepSeek Harness</title>", "<title>USB Harness</title>", rel + ": title")
    icon_anchor = '    <link rel="icon" type="image/svg+xml" href="./favicon.svg" media="(prefers-color-scheme: light)" />\n'
    must(icon_anchor in text, rel + ": icon 锚点未命中")
    text = replace_once(text, icon_anchor, icon_anchor + HTML_POLYFILL, rel + ": crypto.randomUUID polyfill")
    for old, new in [
        ('href="./manifest.webmanifest"', 'href="/manifest.webmanifest"'),
        ('href="./apple-touch-icon.png"', 'href="/apple-touch-icon.png"'),
        ('href="./favicon-dark.svg"', 'href="/favicon-dark.svg"'),
        ('href="./favicon.svg"', 'href="/favicon.svg"'),
        ('src="./assets/', 'src="/assets/'),
        ('href="./assets/', 'href="/assets/'),
    ]:
        text = replace_all(text, old, new, rel + ": 绝对路径 " + old)
    must("crypto.randomUUID" in text and "<title>USB Harness</title>" in text, rel + ": 前端关键定制缺失")
    log(rel, "标题 / polyfill / 绝对路径（含 favicon-dark.svg）")
    return text


def patch_manifest(text, rel):
    text = replace_all(text, '"name": "DeepSeek Harness"', '"name": "USB Harness"', rel + ": name")
    text = replace_all(text, '"short_name": "DSH"', '"short_name": "USB-H"', rel + ": short_name")
    text = replace_all(text, '"src": "icon-192.png"', '"src": "/favicon.svg"', rel + ": icon 192")
    text = replace_all(text, '"src": "icon-512.png"', '"src": "/favicon.svg"', rel + ": icon 512")
    text = replace_all(text, '"src": "icon-maskable-512.png"', '"src": "/favicon.svg"', rel + ": icon maskable")
    text = replace_all(text, '"sizes": "192x192"', '"sizes": "any"', rel + ": sizes 192")
    text = replace_all(text, '"sizes": "512x512"', '"sizes": "any"', rel + ": sizes 512")
    log(rel, "USB Harness / USB-H + USB SVG 图标")
    return text


PATCHERS = {
    "dsh/lib/bin-CwxESKe-.js": patch_cli_bin,
    "dsh/lib/plugin-DC80YBt4.js": patch_cli_bin,
    "dsh-base/cordis.patch.yml": patch_base_yaml,
    "dsh-client-ui-brand-official/lib/client.js": patch_brand_official,
    "dsh-client-ui-conversation/lib/client.js": patch_conversation,
    "dsh-client-ui-permission-presets/lib/client.js": patch_permission,
    "dsh-client-ui-settings-models/lib/client.js": patch_settings_models,
    "dsh-llm-deepseek/lib/index.js": patch_llm_deepseek,
    "dsh-skill-badge/lib/index.js": patch_skill_badge,
    "dsh-system-prompt/lib/index.js": patch_system_prompt,
    "dsh-host-webserver/lib/index.js": patch_host_webserver,
    "dsh-web-app/lib/index.js": patch_web_app_index,
    "dsh-web-app/lib/startup.js": patch_startup,
    "dsh-web-app/presets/cordis.patch.yml": patch_presets_yaml,
    "dsh-web-frontend/dist/favicon.svg": patch_favicon,
    "dsh-web-frontend/dist/favicon-dark.svg": patch_favicon,
    "dsh-web-frontend/dist/index.html": patch_index_html,
    "dsh-web-frontend/dist/manifest.webmanifest": patch_manifest,
}


def build_all(target):
    results = {}
    for rel in PATCH_FILES:
        src = upstream_path(target, rel)
        results[rel] = PATCHERS[rel](read(src), rel)
    return results


def extra_files():
    found = []
    for dirpath, _dirs, files in os.walk(PATCH_ROOT):
        for f in files:
            rel = os.path.relpath(os.path.join(dirpath, f), PATCH_ROOT).replace("\\", "/")
            if rel not in PATCH_FILES:
                found.append(rel)
    return sorted(found)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="旧基线版本（仅记录用途）")
    ap.add_argument("--target", required=True, help="上游 tarball 版本")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--diff", action="store_true")
    args = ap.parse_args()

    try:
        results = build_all(args.target)
    except IntentError as exc:
        print("!! 定制意图失败: %s" % exc)
        return 1

    problems = []
    extras = extra_files()
    if extras:
        print("\n!! 补丁目录中存在已失效/多余的旧快照文件:")
        for rel in extras:
            print("   - %s" % rel)

    if not args.write:
        for rel in PATCH_FILES:
            expected = results[rel]
            dst = patch_path(rel)
            current = read(dst) if os.path.isfile(dst) else None
            if current != expected:
                print("\n---- %s ----" % rel)
                if current is None:
                    print("   (文件不存在)")
                else:
                    diff = difflib.unified_diff(
                        current.splitlines(), expected.splitlines(),
                        fromfile="patch(old)", tofile="patch(new)", n=1, lineterm="",
                    )
                    print("\n".join(line[:240] for line in list(diff)[:60]))
                problems.append(rel)

    if args.write:
        for rel in PATCH_FILES:
            dst = patch_path(rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", newline="\n") as f:
                f.write(results[rel])
        for rel in extras:
            path = patch_path(rel)
            if os.path.isfile(path):
                os.remove(path)
        for dirpath, dirs, files in os.walk(PATCH_ROOT, topdown=False):
            if not dirs and not files and dirpath != PATCH_ROOT:
                try:
                    os.rmdir(dirpath)
                except OSError:
                    pass
        print("\n已写入 %d 个补丁文件，清理 %d 个旧快照文件。" % (len(PATCH_FILES), len(extras)))
        extras = []

    if problems or extras:
        print("\n!! 有 %d 个文件与重建结果不一致（见上）" % len(problems))
        return 1
    print("\n零差异：brand-patch 与 %s 上游基线重建结果 100%% 对应。" % args.target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
