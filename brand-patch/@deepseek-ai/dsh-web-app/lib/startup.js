import { t as parsePublicUrl } from "./public-url-D_dMK-yI.js";
import { networkInterfaces } from "node:os";
import { Command } from "commander";
import { parseCmdline } from "@deepseek-ai/dsh-cmdline";
//#region lib/types/startup.js
/**
* The web app's command-line provider: it parses the `dsh --profile web` flag
* family (`--host`, `--port`, `--public-url`, `--trusted-host`, `--no-open`, TLS)
* and its `--help` text, then provides the immutable values as
* {@link WEB_STARTUP_SERVICE}. Ordinary rows inject that service before
* reading it from lazy config.
* @module @deepseek-ai/dsh-web-app/startup
*/
/** Stable Cordis plugin name. */
const name = "web-startup";
/** Services required before the flags can be resolved. */
const inject = ["cmdlineArgs"];
/** Service provided by this ordinary plugin and injected by flag-configured rows. */
const WEB_STARTUP_SERVICE = "webStartup";
/**
* This app's command: its flags, its description, and its help text.
* @returns a fresh program, so one process can parse more than once (tests).
*/
function webCommand() {
	return new Command().name("dsh --profile web").description("Serve the USB Harness browser UI.").helpOption("-h, --help", "show this help").option("--host <host>", "bind address: one IPv4/IPv6 literal of a local interface; 0.0.0.0 binds every interface (USB Harness LAN sharing)").option("--no-open", "do not open the Web UI in the default browser").option("--port <port>", "listen port; pass 0 to let the OS pick a free one").option("--public-url <url>", "advertise this HTTP(S) root in the printed, opened, runtime-context, and DSH_WEB_URL forms; grants no trust").option("--trusted-host <authority...>", "extra authority the /api browser-trust fence accepts (host or host:port; repeatable)").option("--tls-cert <file>", "PEM server certificate chain; requires --tls-key").option("--tls-key <file>", "unencrypted PEM private key; requires --tls-cert").addHelpText("after", `
Examples:
  dsh --profile web                          serve on the composed host and port
  dsh --profile web --no-open                serve without opening a browser
  dsh --profile web --port 8080              serve on another port
  dsh --profile web --host 10.0.0.7          bind one local interface address
  dsh --profile web --public-url https://app.example/ui/ --trusted-host app.example
                                             advertise a prefix-stripping HTTPS proxy entry and admit its authority
  dsh --profile web --tls-cert ./server-chain.pem --tls-key ./server-key.pem
                                             serve HTTPS with an existing certificate and key
`);
}
/**
* USB Harness: --host 0.0.0.0 时，把本机所有非回环 IPv4 地址加入信任围栏。
* 端口不写入：IP 字面量本身不可被 DNS rebinding，且 OS 分配端口在 bind 前不可知。
*/
function resolveLanTrustedHosts(bindHost, extra) {
	const lan = bindHost === "0.0.0.0" ? Object.values(networkInterfaces()).flat().filter((iface) => iface !== void 0 && iface.family === "IPv4" && !iface.internal).map((iface) => iface.address) : [];
	return [...lan, ...extra];
}
/**
* Parse and provide the Web invocation as an ordinary Cordis service. The
* command's action publishes the flags this invocation named. Invalid flags,
* including an unpaired TLS certificate or key, are usage errors; rejection
* and `--help` provide no service.
* @param ctx - plugin context carrying the command line.
*/
function apply(ctx) {
	const program = webCommand();
	program.action(() => {
		const options = program.opts();
		// USB Harness: 放行 --host 0.0.0.0 —— 本项目按 U 盘 / 局域网共享场景设计。
		if (options.port !== void 0 && !/^\d+$/.test(options.port)) program.error(`error: --port must be a number, got ${JSON.stringify(options.port)}`);
		let tls;
		if (options.tlsCert !== void 0 && options.tlsKey !== void 0) tls = {
			certFile: options.tlsCert,
			keyFile: options.tlsKey
		};
		else if (options.tlsCert !== void 0 || options.tlsKey !== void 0) program.error("error: --tls-cert and --tls-key must be supplied together");
		if (options.publicUrl !== void 0) try {
			parsePublicUrl(options.publicUrl, "--public-url");
		} catch (error) {
			program.error(`error: ${error.message}`);
		}
		ctx.provide(WEB_STARTUP_SERVICE, {
			openBrowser: options.open,
			...options.host !== void 0 && { host: options.host },
			...options.port !== void 0 && { port: Number(options.port) },
			...options.publicUrl !== void 0 && { publicUrl: options.publicUrl },
			...tls !== void 0 && { tls },
			trustedHosts: resolveLanTrustedHosts(options.host ?? "127.0.0.1", options.trustedHost ?? [])
		});
	});
	parseCmdline(ctx, program);
}
//#endregion
export { WEB_STARTUP_SERVICE, apply, inject, name };
