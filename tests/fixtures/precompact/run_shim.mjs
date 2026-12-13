// One node harness for both precompact shims (SPEC R6, R7; D-18).
//
// Usage: node run_shim.mjs <host> <shim path> <fixture path> [mode]
//   host pi-tool  — loads an advisor/reminder shim, captures its tool_result
//                   handler and prints the composed result (or null).
//   host pi       — loads the shim, fakes the pi extension API, calls the
//                   registered `session_before_compact` handler with the
//                   fixture's preparation (fileOps arrays rebuilt as Sets),
//                   an AbortController signal (pre-aborted in mode `abort`)
//                   and a ctx from the fixture; prints the result JSON (or
//                   `null`). Mode `exports` prints the module's export names.
//   host opencode — loads the plugin, fakes the SDK client (mode `array`:
//                   bare array result; `throw`: rejects; `hang`: never
//                   settles) and the output object, calls the
//                   `experimental.session.compacting` hook once (twice in
//                   mode `twice`); prints `{output, promptSet}`.
// AI_KIT_SHIM_TIME_SCALE=<factor> (hang tests only) multiplies every setTimeout delay, so a
// hang waits a fraction of a shim's real deadline. It wraps setTimeout before the shim loads;
// no shim reads it (TestShimDeadlinePins in tests/test_precompact_shims_e2e.py).
// No test starts a real pi or opencode process.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const timeScale = Number(process.env.AI_KIT_SHIM_TIME_SCALE ?? "1");
if (Number.isFinite(timeScale) && timeScale > 0 && timeScale !== 1) {
  const realSetTimeout = globalThis.setTimeout;
  globalThis.setTimeout = (callback, delay = 0, ...args) =>
    realSetTimeout(callback, delay * timeScale, ...args);
}

const [host, shimPath, fixturePath, mode = ""] = process.argv.slice(2);
const fixture = JSON.parse(readFileSync(fixturePath, "utf-8"));
const mod = await import(pathToFileURL(shimPath).href);

if (mode === "exports") {
  console.log(JSON.stringify(Object.keys(mod)));
  process.exit(0);
}

if (host === "pi-tool") {
  const handlers = {};
  const pi = { on(name, fn) { handlers[name] = fn; } };
  mod.default(pi);
  if (mode === "events") {
    console.log(JSON.stringify(Object.keys(handlers).sort()));
  } else {
    const ctx = { sessionManager: {
      getSessionId: () => fixture.ctx.sessionId,
      getCwd: () => fixture.ctx.cwd,
    } };
    const result = await handlers.tool_result(fixture.event, ctx);
    console.log(JSON.stringify(result ?? null));
  }
} else if (host === "pi") {
  const handlers = {};
  const entries = [];
  const pi = { on(name, fn) { handlers[name] = fn; },
    appendEntry(type, data) { entries.push({ type, data }); } };
  mod.default(pi);
  const handler = handlers.session_before_compact;
  const controller = new AbortController();
  if (mode === "abort") controller.abort();
  const ops = fixture.preparation.fileOps;
  const fileOps = {
    read: new Set(ops.read),
    written: new Set(ops.written),
    edited: new Set(ops.edited),
  };
  const event = { preparation: { ...fixture.preparation, fileOps }, signal: controller.signal };
  const ctx = {
    getContextUsage: () => fixture.ctx.contextWindow == null ? undefined :
      { contextWindow: fixture.ctx.contextWindow },
    sessionManager: {
      getSessionId: () => fixture.ctx.sessionId,
      getSessionName: () => fixture.ctx.sessionName,
      getCwd: () => fixture.ctx.cwd,
    },
  };
  const result = await handler(event, ctx);
  if (mode.startsWith("metrics")) {
    if (mode === "metrics-abort") controller.abort();
    if (mode === "metrics-failed") await handlers.session_compact_failed?.({}, ctx);
    if (mode === "metrics-shutdown") await handlers.session_shutdown?.({}, ctx);
    if (mode === "metrics-other-session") fixture.ctx.sessionId = "other-session";
    await handlers.session_compact?.({}, ctx);
    if (mode === "metrics-other-session") fixture.ctx.sessionId = "pi-sess-1";
    await handlers.session_compact?.({}, ctx);
    console.log(JSON.stringify({ result: result ?? null, entries }));
  } else {
    console.log(JSON.stringify(result ?? null));
  }
} else if (host === "opencode") {
  let client;
  if (mode === "throw") {
    client = { session: { messages: () => Promise.reject(new Error("backend down")) } };
  } else if (mode === "hang") {
    client = { session: { messages: () => new Promise(() => {}) } };
  } else {
    client = {
      session: {
        messages: (args) => {
          void args;
          return mode === "array" ? fixture.messages : Promise.resolve({ data: fixture.messages });
        },
      },
    };
  }
  const plugin = await mod.AiKitPrecompact({ client, directory: fixture.directory });
  const hook = plugin["experimental.session.compacting"];
  const output = { context: [...(fixture.existingContext ?? [])] };
  const times = mode === "twice" ? 2 : 1;
  for (let index = 0; index < times; index += 1) {
    await hook({ sessionID: fixture.sessionID }, output);
  }
  console.log(JSON.stringify({
    output,
    promptSet: Object.hasOwn(output, "prompt"),
  }));
} else {
  console.error(`unknown host: ${host}`);
  process.exit(2);
}
