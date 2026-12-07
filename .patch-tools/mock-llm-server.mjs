#!/usr/bin/env node
// Zero-dependency local mock LLM HTTP server for offline USB Harness smoke tests.
// Only Node.js builtins are used. The file is intentionally LF-only (CR = 0).
import http from 'node:http';
import { openSync, writeSync, closeSync } from 'node:fs';

const REASONING_TEXT = 'mock-smoke-reasoning-step';
const ANSWER_TEXT = '收到';
const DEFAULT_MAX_SECONDS = 90;

function parseArgs(argv) {
  const opts = { port: 0, portFile: undefined, maxSeconds: DEFAULT_MAX_SECONDS };
  const valueOf = (arg, inline, index) => {
    if (inline !== undefined) return inline;
    const next = argv[index + 1];
    if (next === undefined || next.startsWith('--')) {
      throw new Error(`${arg} requires a value`);
    }
    return next;
  };
  for (let i = 0; i < argv.length; i++) {
    const raw = argv[i];
    const eq = raw.indexOf('=');
    const flag = eq === -1 ? raw : raw.slice(0, eq);
    const inline = eq === -1 ? undefined : raw.slice(eq + 1);
    if (flag === '--port') {
      const value = valueOf(flag, inline, i);
      if (!/^\d+$/.test(value)) throw new Error(`--port must be an integer, got ${JSON.stringify(value)}`);
      opts.port = Number(value);
      if (!Number.isInteger(opts.port) || opts.port < 0 || opts.port > 65535) {
        throw new Error(`--port out of range: ${value}`);
      }
      if (inline === undefined) i++;
    } else if (flag === '--port-file') {
      opts.portFile = valueOf(flag, inline, i);
      if (inline === undefined) i++;
    } else if (flag === '--max-seconds') {
      const value = valueOf(flag, inline, i);
      if (!/^\d+(?:\.\d+)?$/.test(value)) throw new Error(`--max-seconds must be a number, got ${JSON.stringify(value)}`);
      opts.maxSeconds = Number(value);
      if (!(opts.maxSeconds > 0)) throw new Error('--max-seconds must be positive');
      if (inline === undefined) i++;
    } else if (flag === '--help' || flag === '-h') {
      process.stdout.write(
        'Usage: node mock-llm-server.mjs [--port <n>] [--port-file <path>] [--max-seconds <n>]\n' +
        'Prints MOCK_LLM_PORT=<port> on stdout as soon as it is listening.\n'
      );
      process.exit(0);
    } else {
      throw new Error(`unknown argument: ${raw}`);
    }
  }
  return opts;
}

function readBody(req, limit = 16 * 1024 * 1024) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (chunk) => {
      size += chunk.length;
      if (size > limit) {
        reject(new Error('request body too large'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

function sendJson(res, status, value) {
  const body = JSON.stringify(value);
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'content-length': Buffer.byteLength(body),
  });
  res.end(body);
}

function chatCompletionBody(stream) {
  const created = Math.floor(Date.now() / 1000);
  const common = {
    id: 'mock-smoke-chat-completion',
    object: 'chat.completion.chunk',
    created,
    model: 'deepseek-chat',
  };
  if (stream === false) {
    return {
      id: 'mock-smoke-chat-completion',
      object: 'chat.completion',
      created,
      model: 'deepseek-chat',
      choices: [{
        index: 0,
        message: {
          role: 'assistant',
          reasoning_content: REASONING_TEXT,
          content: ANSWER_TEXT,
        },
        finish_reason: 'stop',
      }],
      usage: { prompt_tokens: 1, completion_tokens: 2, total_tokens: 3 },
    };
  }
  const chunks = [
    // 1) reasoning: pi-ai reads delta.reasoning_content and emits thinking_delta,
    //    which dsh-llm-pi-ai maps to a reasoning-delta event (stderr in headless).
    { ...common, choices: [{ index: 0, delta: { role: 'assistant', reasoning_content: REASONING_TEXT }, finish_reason: null }] },
    // 2) final answer: pi-ai emits text_delta, rendered on stdout by headless.
    { ...common, choices: [{ index: 0, delta: { content: ANSWER_TEXT }, finish_reason: null }] },
    // 3) terminal chunk with finish_reason and usage.
    {
      ...common,
      choices: [{ index: 0, delta: {}, finish_reason: 'stop' }],
      usage: { prompt_tokens: 1, completion_tokens: 2, total_tokens: 3 },
    },
  ];
  return chunks;
}

async function handleChatCompletion(req, res) {
  let request;
  try {
    const raw = await readBody(req);
    request = raw.length === 0 ? {} : JSON.parse(raw);
  } catch (error) {
    sendJson(res, 400, { error: { message: `invalid JSON body: ${error.message}` } });
    return;
  }
  if (request !== null && typeof request !== 'object' || Array.isArray(request)) {
    sendJson(res, 400, { error: { message: 'body must be a JSON object' } });
    return;
  }
  if (request.stream === false) {
    sendJson(res, 200, chatCompletionBody(false));
    return;
  }
  res.writeHead(200, {
    'content-type': 'text/event-stream; charset=utf-8',
    'cache-control': 'no-cache, no-transform',
    connection: 'keep-alive',
    'x-accel-buffering': 'no',
  });
  for (const chunk of chatCompletionBody(true)) {
    if (res.destroyed) return;
    res.write(`data: ${JSON.stringify(chunk)}\n\n`);
  }
  if (!res.destroyed) res.write('data: [DONE]\n\n');
  res.end();
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  const sockets = new Set();
  let shuttingDown = false;

  const server = http.createServer((req, res) => {
    const url = new URL(req.url ?? '/', 'http://127.0.0.1');
    if (req.method === 'GET' && url.pathname === '/health') {
      sendJson(res, 200, { ok: true });
      return;
    }
    if (req.method === 'POST' && (url.pathname === '/v1/chat/completions' || url.pathname === '/chat/completions')) {
      handleChatCompletion(req, res).catch((error) => {
        if (!res.headersSent) sendJson(res, 500, { error: { message: String(error?.message ?? error) } });
        else res.end();
      });
      return;
    }
    sendJson(res, 404, { error: { message: 'not found' } });
  });

  server.on('connection', (socket) => {
    sockets.add(socket);
    socket.on('close', () => sockets.delete(socket));
  });

  const shutdown = (code) => {
    if (shuttingDown) return;
    shuttingDown = true;
    clearTimeout(watchdog);
    for (const socket of sockets) socket.destroy();
    server.close(() => process.exit(code));
    setTimeout(() => process.exit(code), 250).unref();
  };

  const watchdog = setTimeout(() => {
    process.stderr.write(`mock-llm-server: watchdog fired after ${opts.maxSeconds}s, shutting down\n`);
    shutdown(0);
  }, opts.maxSeconds * 1000);
  watchdog.unref();

  process.on('SIGINT', () => shutdown(0));
  process.on('SIGTERM', () => shutdown(0));

  server.on('error', (error) => {
    process.stderr.write(`mock-llm-server: listen failed: ${error.message}\n`);
    clearTimeout(watchdog);
    process.exit(1);
  });

  server.listen(opts.port, '127.0.0.1', () => {
    const address = server.address();
    if (address === null || typeof address === 'string') {
      process.stderr.write('mock-llm-server: failed to resolve listening port\n');
      process.exit(1);
      return;
    }
    const port = address.port;
    if (opts.portFile !== undefined) {
      try {
        // Explicit open/write/close so readers never race a live write handle.
        const fd = openSync(opts.portFile, 'w', 0o600);
        try {
          writeSync(fd, String(port), 'utf8');
        } finally {
          closeSync(fd);
        }
      } catch (error) {
        process.stderr.write(`mock-llm-server: cannot write port file: ${error.message}\n`);
        process.exit(1);
        return;
      }
    }
    process.stdout.write(`MOCK_LLM_PORT=${port}\n`);
  });
}

main();
