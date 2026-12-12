// cupo-ia: pi extension that writes how much of the Claude 5-hour usage window is spent to
// a file, so scripts outside pi (`ritmo`, and `lanzar-worker` through `ritmo --cupo`) can
// read it.
//
// Installed by the owner in ~/.pi/agent/extensions/; pi loads it in every session, workers
// included, so the file follows the latest response of any of them. It computes nothing:
// pi-claude-bridge passes Claude's usage as the Anthropic unified rate-limit headers
// (anthropic-ratelimit-unified-5h-utilization, a 0..1 fraction, and
// anthropic-ratelimit-unified-5h-reset, Unix seconds), the same ones Gentle Shell shows.
//
// File: CUPO_IA_FILE, default ~/.cache/xoje/cupo-ia.json, written atomically as
//   {"usado": <0..1>, "renueva": <unix s>, "actualizado": <unix s>}
// A response without those headers leaves the file as it is. It never throws: usage is
// informative and must not break a session.
import { mkdirSync, renameSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";

const PREFIX = "anthropic-ratelimit-unified-5h-";

export function cupoPath(): string {
  return process.env.CUPO_IA_FILE || join(homedir(), ".cache", "xoje", "cupo-ia.json");
}

export function writeCupo(headers: Record<string, string> | undefined, now = Date.now()): boolean {
  if (!headers) return false;
  const usado = Number.parseFloat(headers[`${PREFIX}utilization`] ?? "");
  const renueva = Number.parseInt(headers[`${PREFIX}reset`] ?? "", 10);
  if (!Number.isFinite(usado) || !Number.isFinite(renueva)) return false;
  const path = cupoPath();
  try {
    mkdirSync(dirname(path), { recursive: true });
    const tmp = `${path}.${process.pid}.tmp`;
    writeFileSync(tmp, JSON.stringify({ usado, renueva, actualizado: Math.floor(now / 1000) }) + "\n");
    renameSync(tmp, path);
    return true;
  } catch {
    return false;
  }
}

export default function (pi: { on: (event: string, handler: (event: any) => void) => void }) {
  pi.on("after_provider_response", (event) => {
    writeCupo(event?.headers);
  });
}
