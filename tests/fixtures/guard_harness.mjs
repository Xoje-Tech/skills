// Drives the guard extension through its public interface: the default export registers
// a tool_call handler on a fake `pi`; each case is one tool_call event.
// Reads {"extension": path, "cases": [...]} as JSON on stdin and prints one result per
// case: {"block": bool, "reason": string|null}.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const input = JSON.parse(readFileSync(0, "utf8"));
const handlers = [];
const fakePi = { on: (name, fn) => { if (name === "tool_call") handlers.push(fn); } };
const mod = await import(pathToFileURL(input.extension).href);
mod.default(fakePi);
if (handlers.length !== 1) throw new Error(`expected 1 tool_call handler, got ${handlers.length}`);

const results = [];
for (const c of input.cases) {
  const saved = { ...process.env };
  Object.assign(process.env, c.env ?? {});
  const event = { type: "tool_call", toolName: c.tool ?? "bash", toolCallId: c.toolCallId ?? "call_1", input: {} };
  if (c.throwing) Object.defineProperty(event.input, "command", { enumerable: true, get() { throw new Error("boom"); } });
  else event.input = { ...(c.input ?? { command: c.command }) };
  const out = await handlers[0](event, { cwd: c.cwd });
  results.push({ block: Boolean(out?.block), reason: out?.reason ?? null });
  for (const k of Object.keys(process.env)) if (!(k in saved)) delete process.env[k];
  Object.assign(process.env, saved);
}
process.stdout.write(JSON.stringify(results));
