// Drives the cupo-ia extension through its public interface: the default export registers
// an after_provider_response handler on a fake `pi`; each case is one response's headers.
// Reads {"extension": path, "cases": [{headers}...]} on stdin; CUPO_IA_FILE comes from env.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const input = JSON.parse(readFileSync(0, "utf8"));
const handlers = [];
const mod = await import(pathToFileURL(input.extension).href);
mod.default({ on: (name, fn) => { if (name === "after_provider_response") handlers.push(fn); } });
if (handlers.length !== 1) throw new Error(`expected 1 handler, got ${handlers.length}`);
for (const c of input.cases) await handlers[0]({ status: 200, headers: c.headers });
