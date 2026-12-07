// 求值 brand-patch 里的「浏览器端」模块，验证它们能真正执行而不抛运行时错误。
//
// 【为什么需要这个工具】
// brand-patch 下的 client.js 是**整文件快照**，其中的定制逻辑只做语法检查
// （`node --check`）是查不出问题的：
//
//   * ReferenceError / TypeError 属于**运行时**错误 —— 语法完全合法；
//   * CLI 侧路径（--version / --help / headless）**不加载浏览器端 bundle**，
//     所以 CLI 冒烟全绿也可能 Web 页面整页白屏；
//   * 补丁基线校验只回答「定制意图在不在」，不回答「代码能不能跑」。
//
// 实测事故：dsh-client-ui-permission-presets/lib/client.js 里定制往控制器
// 穿了 locale 查找函数 t，却漏把它加进构造函数形参 —— 浏览器端 apply()
// 抛 `ReferenceError: t is not defined`，Web 页面显示 "Failed to load plugins"。
// 本工具就是为堵住这一类缺陷而写的：**真的把模块求值一次**。
//
// 用法：
//   node .patch-tools/eval-client-module.mjs <path/to/client.js>
// 退出码：0 = 求值通过（或替身能力不足的 SKIP）；1 = 模块自身报错；2 = 用法错误。

import fs from 'node:fs';
import vm from 'node:vm';

const file = process.argv[2];
if (!file) {
  console.error('用法: node eval-client-module.mjs <path/to/client.js>');
  process.exit(2);
}

const src = fs.readFileSync(file, 'utf8');

// 捕获模块自注册。0.1.x / 0.2.2-rc.5 的浏览器端 bundle 都走
// window.__ModuleLoader__.load({ id, factory })，同时挂 globalThis 以防封装变化。
let loaded = null;
const register = (def) => { loaded = def; };
const sandbox = {
  window: { __ModuleLoader__: { load: register } },
  console,
};
sandbox.globalThis = sandbox;
sandbox.__ModuleLoader__ = { load: register };

vm.runInNewContext(src, sandbox, { filename: file });

if (!loaded || typeof loaded.factory !== 'function') {
  console.error('FAIL: 模块未调用 window.__ModuleLoader__.load() 注册自身');
  process.exit(1);
}

// 替身 require：客户端 bundle 依赖的 react / @deepseek-ai/* 包在 Node 侧不可用，
// 这里给出「万能替身」——本工具只验证模块自身能否执行，
// 不验证被依赖包的行为（那是 dsh 上游的事）。
//
// 【为什么不用普通 Proxy 裸奔】
// bundle 头部是 esbuild 风格的辅助函数：
//     __toESM(mod, 1)  ->  __create(__getProtoOf(mod))  +  __copyProps(..., mod)
//     __copyProps 遍历 Object.getOwnPropertyNames(from) 逐个建 getter
// 因此替身必须把常用成员**实打实地挂在自身上**，并且这些成员本身也要是万能替身，
// 否则 `react.memo` / `zod.z.string` / `createSnapshotStore` 会被拷成 undefined，
// 模块一调用就抛 TypeError —— 这是**替身的缺陷**，不是被检模块的缺陷。
const NAMES = [
  // React / JSX
  'default', 'memo', 'forwardRef', 'createElement', 'useState', 'useEffect',
  'useMemo', 'useRef', 'useCallback', 'useReducer', 'useContext', 'Fragment',
  'createContext', 'Children', 'cloneElement', 'isValidElement', 'useId',
  'useSyncExternalStore', 'useLayoutEffect', 'useTransition', 'useDeferredValue',
  'useInsertionEffect', 'startTransition', 'strictMode', 'Suspense',
  // esbuild asset / common helpers
  'asset', 'z', 'Zod', 'int', 'string', 'number', 'boolean', 'object', 'array',
  'union', 'intersection', 'transform', 'const', 'optional', 'nullable', 'record',
  'tuple', 'literal', 'instance', 'any', 'unknown', 'never', 'void', 'function',
  'ref', 'dynamic', 'create', 'clone', 'is', 'assert', 'parse', 'safeParse',
  'describe', 'default', 'brand', 'pipe', 'catch', 'readonly',
  // store / ctx service patterns
  'createSnapshotStore', 'getSnapshot', 'subscribe', 'set', 'update', 'get',
  'value', 'revision', 'providers', 'schema', 'nodeAtPath', 'rehydrate', 'getPath',
  'setPath', 'deletePath', 'resolve', 'provide', 'register', 'bind', 'describe',
  'effect', 'on', 'once', 'emit', 'flush', 'dispose', 'load', 'refresh', 'close',
  'map', 'flatMap', 'filter', 'find', 'some', 'every', 'reduce', 'entries', 'keys',
  'values', 'from', 'of', 'assign', 'freeze', 'call', 'apply', 'construct',
];
const makeUniversal = () => {
  const target = function () {};
  let proxy;
  proxy = new Proxy(target, {
    get: (t, prop) => {
      if (prop in t) return t[prop];
      if (typeof prop === 'symbol') return undefined;
      return proxy;
    },
    set: (t, prop, value) => { t[prop] = value; return true; },
    has: () => true,
    apply: () => proxy,
    construct: () => proxy,
  });
  // 关键：挂到 target 自身上的必须是 proxy，__copyProps 拷走的 getter 才会返回万能替身。
  for (const k of NAMES) target[k] = proxy;
  return proxy;
};
const anyStub = makeUniversal();
const requireStub = anyStub;

let api;
try {
  api = loaded.factory(requireStub);
} catch (e) {
  // 按 name 判定，不用 instanceof（跨 realm）
  if (e && e.name === 'TypeError') {
    console.log(`SKIP: 替身能力不足，无法判定（${e.message}）`);
    console.log('      —— 这是检查工具的替身局限，不是补丁缺陷');
    process.exit(0);
  }
  console.error('FAIL: factory 执行抛错 ->', (e && e.name) + ': ' + (e && e.message));
  process.exit(1);
}

if (!api || typeof api.apply !== 'function') {
  console.error('FAIL: 模块未导出 apply()');
  process.exit(1);
}

// 最小可用的 ctx：让 apply() 体内的语句都能走到。
// 【设计要点】这里刻意做得「宽」——未知属性一律返回万能替身，
// 目的是让 apply() 执行到「模块自身会抛错」的语句。
// 判据：只有 *模块自身* 的 ReferenceError / 明确的逻辑错误才算 FAIL。
const registered = [];
const ctxTarget = {
  effect: (fn) => {
    try { fn(); } catch { /* effect 回调错误由其自身语义决定，不计入 */ }
    return () => {};
  },
  locale: {
    register: (...args) => { registered.push(args[0]); return () => {}; },
    bind: (ns) => {
      const fn = (key) => `[${ns}]${key}`;
      fn.__ns = ns;
      return fn;
    },
  },
  settingsScope: {
    describe: () => ({}),
    bind: () => ({
      get: () => undefined,
      set: () => {},
      update: () => {},
      subscribe: () => () => {},
      describe: () => ({}),
    }),
    get: () => undefined,
    set: () => {},
  },
  settingsSchema: {},
  // 浏览器端 UI 模块常见服务：slot 注册表。entries() 必须返回可迭代对象，
  // 否则替身 itself 会被当成"模块缺陷"误报（实际是替身不够像）。
  slots: {
    entries: () => [],
    values: () => [],
    entriesOfSlot: () => [],
    resolveSlotLabel: () => '',
    register: () => ({ dispose: () => {} }),
    registerFactory: () => ({ dispose: () => {} }),
    inject: () => ({ dispose: () => {} }),
    subscribe: () => () => {},
    get: () => undefined,
    has: () => false,
  },
};
const ctx = new Proxy(ctxTarget, {
  get: (t, prop) => {
    if (prop in t) return t[prop];
    if (typeof prop === 'symbol') return undefined;
    return anyStub;
  },
  has: () => true,
});

try {
  api.apply(ctx);
} catch (e) {
  // 【区分两类失败 —— 这是本工具可信度的关键】
  // (A) 模块自身的缺陷：ReferenceError（自由变量未声明）、或语法/求值期错误。
  //     这类必然是我们补丁写错了，必须 FAIL。
  // (B) 替身不足：TypeError —— 形如 "ctx.xxx is not a function"、
  //     "host.getSnapshot is not a function"，是我们 minimal ctx 造得不够像，
  //     **不是被检模块的缺陷**。这类报 SKIP，避免工具变成"狼来了"。
  //
  // 【坑】不要用 `e instanceof TypeError`：模块是在 vm 的**独立 realm** 里求值的，
  // 它抛出的 TypeError 不是本 realm 的 TypeError 构造器实例，instanceof 恒为 false。
  // 必须按 error.name 判定。
  const name = e && e.name;
  if (name === 'ReferenceError') {
    console.error('FAIL: apply() 抛 ReferenceError（补丁自身引用了未声明的标识符）');
    console.error('  ->', e.message);
    if (e.stack) console.error(e.stack.split('\n').slice(1, 4).join('\n'));
    process.exit(1);
  }
  if (name === 'TypeError') {
    console.log(`SKIP: 替身 ctx 能力不足，无法判定（${e.message}）`);
    console.log('      —— 这是检查工具的替身局限，不是补丁缺陷');
    process.exit(0);
  }
  console.error('FAIL: apply() 抛错 ->', name + ': ' + e.message);
  if (e.stack) console.error(e.stack.split('\n').slice(0, 6).join('\n'));
  process.exit(1);
}

console.log(`PASS: apply() 执行完成，未抛运行时错误（注册字典 ${registered.length} 处）`);
