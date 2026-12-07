import { t as parsePublicUrl } from "./public-url-D_dMK-yI.js";
import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import { dirname, join } from "node:path";
import z from "@deepseek-ai/schemastery";
import { auditStartupEntries } from "@deepseek-ai/dsh-app-boot";
import * as FrontendStatic from "@deepseek-ai/dsh-host-frontend-static";
import { networkInterfaces } from "node:os";
import { launchEnvironmentOf, launchedThroughSsh } from "@deepseek-ai/dsh-launch-environment";
import { scrubbedParentEnv } from "@deepseek-ai/dsh-subprocess";
//#region lib/types/index.js
/**
* @deepseek-ai/dsh-web-app — the browser-surface bundle's runtime glue plugin
* plus the bundle patch (`cordis.patch.yml`, declared by the `dsh.bundle.patch`
* manifest field). The plugin owns the browser-surface glue: it resolves
* the built frontend dist (workspace knowledge of this bundle, never user
* config), mounts the `frontend-static` fallback owner over it, registers the
* bash-visible web runtime variable, the process-token URL line, and the
* default-browser handoff, and provides the `webApp` service. An advertised
* `publicUrl` replaces the published bind-address URL. Non-loopback
* HTTP binds trigger an exposure warning. App command-line values arrive
* through the `webStartup` service expressions in the bundle patch.
* @module @deepseek-ai/dsh-web-app
*/
/** Stable Cordis plugin name. */
const name = "web-app";
const ANNOUNCED_ROOTS = /* @__PURE__ */ new WeakSet();
/** Services required before the web runtime can mount. */
const inject = ["webServer"];
const Config = z.object({
	openBrowser: z.boolean().default(true),
	printUrl: z.boolean().default(true),
	surfaceContext: z.boolean().default(true),
	publicUrl: z.transform(z.string(), (value) => parsePublicUrl(value).href)
});
/** Environment variable naming the advertised URL of this Web GUI. */
const DSH_WEB_URL = "DSH_WEB_URL";
/** USB Harness: 本地浏览器始终访问 loopback，即使监听在 0.0.0.0。 */
const LOOPBACK_HOST = "127.0.0.1";
/** 上游 webserver schema 的全网卡绑定字面量。 */
const ALL_INTERFACES_HOST = "0.0.0.0";
/** USB Harness: 承载 LAN 地址与信任 authorities 的运行时服务。 */
const WEB_RUNTIME_SERVICE = "webRuntime";
const BROWSER_OPENER_MODULE = import.meta.resolve("open");
const BROWSER_OPENER_PROGRAM = `
try {
  const { default: open } = await import(${JSON.stringify(BROWSER_OPENER_MODULE)})
  const launcher = await open(process.argv[1])
  if (process.platform === 'win32') {
    // open resolves at PowerShell spawn; keep it referenced until that launcher hands the URL to Windows.
    const code = launcher.exitCode ?? await new Promise((resolve, reject) => {
      function onError(error) {
        launcher.off('close', onClose)
        reject(error)
      }
      function onClose(code) {
        launcher.off('error', onError)
        resolve(code)
      }
      launcher.ref()
      launcher.once('error', onError)
      launcher.once('close', onClose)
    })
    if (code !== 0) throw new Error('browser operating-system launcher exited with code ' + String(code))
  }
  process.exitCode = 0
} catch (error) {
  // The parent turns this exit into the manual-URL warning.
  console.error(error)
  process.exitCode = 1
}
`;
/**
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
/**
* Dist location is workspace knowledge of this bundle: anchored on the
* frontend package manifest, not configured. Existence is a request-time
* concern — the fallback owner reads files per request, so a composition
* whose page never reaches the fallback seat (the static worker preview
* ships its own page and carries no dist) boots without one.
*/
function resolveDistIndex() {
	const require = createRequire(import.meta.url);
	try {
		return join(dirname(require.resolve("@deepseek-ai/dsh-web-frontend/package.json")), "dist", "index.html");
	} catch {
		/* v8 ignore next 2 -- reachable only when the frontend package is absent from the checkout */
		throw new Error("web-app: @deepseek-ai/dsh-web-frontend is not resolvable from this composition");
	}
}
/** Start the maintained platform opener without forwarding Harness credentials. */
function spawnBrowserLauncher(url) {
	return spawn(process.execPath, [
		"--input-type=module",
		"--eval",
		BROWSER_OPENER_PROGRAM,
		"--",
		url
	], {
		env: scrubbedParentEnv(),
		stdio: [
			"ignore",
			"inherit",
			"pipe"
		]
	});
}
/** Hand one URL to the operating system's default browser. */
async function openBrowser(url) {
	const launcher = spawnBrowserLauncher(url);
	let launcherStderr = "";
	launcher.stderr?.setEncoding("utf8");
	launcher.stderr?.on("data", (chunk) => {
		launcherStderr += chunk;
	});
	await new Promise((resolve, reject) => {
		function onError(error) {
			launcher.off("close", onClose);
			reject(error);
		}
		function onClose(code) {
			launcher.off("error", onError);
			if (code !== 0) {
				const firstLine = launcherStderr.trim().split(/\r?\n/u)[0];
				const reason = firstLine === void 0 || firstLine === "" ? `browser launcher exited with code ${String(code)}` : firstLine.replace(/^(?:[A-Za-z]*Error):\s*/u, "");
				reject(new Error(reason));
				return;
			}
			if (launcherStderr !== "") process.stderr.write(launcherStderr);
			resolve();
		}
		launcher.once("error", onError);
		launcher.once("close", onClose);
	});
}
/** Test hooks for the built dist and native browser handoff; production never mutates them. */
const internals = {
	resolveDistIndex,
	openBrowser
};
/**
* Mount the Web runtime: dist serving, the bash runtime variable, the URL
* line, and the default-browser handoff.
* @param ctx - plugin context carrying the webServer service.
* @param config - validated {@link Config}.
*/
function apply(ctx, config) {
	const publicUrl = config.publicUrl ?? void 0;
	const boundHost = ctx.webServer.host;
	// USB Harness: 0.0.0.0 / 局域网共享是核心场景，不再因通配绑定抛错或警告。
	const runtime = resolveLanTrust(boundHost, []);
	ctx.provide(WEB_RUNTIME_SERVICE, runtime);
	const handoffBrowser = config.openBrowser && !launchedThroughSsh(launchEnvironmentOf(ctx));
	/** The advertised root: the canonical `publicUrl`, or the listener's own origin. */
	// USB Harness: 默认广播 127.0.0.1:<port>（上游 getOrigin 在 0.0.0.0 下不可用）。
	const appRootUrl = () => publicUrl ?? localWebUrl(ctx);
	ctx.provide("webApp", { getAdvertisedUrl: appRootUrl });
	ctx.plugin(FrontendStatic, { distIndex: internals.resolveDistIndex() });
	if (config.surfaceContext) ctx.inject(["shellEnv"], (runtimeCtx) => {
		runtimeCtx.shellEnv.register({
			name: "web-runtime",
			variables: { [DSH_WEB_URL]: { description: "Canonical local URL of the USB Harness Web GUI serving this session." } },
			resolve: () => ({ [DSH_WEB_URL]: localWebUrl(runtimeCtx) })
		});
	});
	if (config.printUrl || handoffBrowser) ctx.inject(["connection"], (connectionCtx) => {
		const announceReady = () => {
			if (ANNOUNCED_ROOTS.has(connectionCtx.root)) return;
			const webUrl = localWebUrl(connectionCtx);
			const authenticatedUrl = connectionCtx.connection.authenticatedUrl(webUrl);
			const lanCandidate = runtime.lanAddresses[0];
			const port = connectionCtx.webServer.port;
			const lanUrl = lanCandidate === void 0 ? void 0 : connectionCtx.connection.authenticatedUrl(`http://${lanCandidate}:${String(port)}`);
			ANNOUNCED_ROOTS.add(connectionCtx.root);
			if (config.printUrl) console.log(`dsh web: ${authenticatedUrl}${lanUrl === void 0 ? "" : ` (LAN: ${lanUrl})`}`);
			if (handoffBrowser) {
				console.log("dsh web: opening the default browser; pass --no-open to disable");
				internals.openBrowser(authenticatedUrl).catch((error) => {
					const reason = error instanceof Error ? error.message : String(error);
					console.error(`web-app: could not open the default browser because ${reason}; use the dsh web URL printed at startup`);
				});
			}
		};
		const settled = connectionCtx.get("loader")?.await();
		if (settled === void 0) announceReady();
		else settled.then(async () => {
			await auditStartupEntries(connectionCtx.root, "dsh web", () => {});
			if (connectionCtx.get("webServer") !== void 0 && connectionCtx.get("connection") !== void 0) announceReady();
		}).catch(() => {});
	});
}
//#endregion
export { Config, apply, inject, internals, name };
