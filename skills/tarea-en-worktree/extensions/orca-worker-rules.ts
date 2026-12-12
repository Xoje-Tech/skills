// orca-worker-rules: pi extension that enforces the house rules of Orca workers.
//
// Installed by the owner in ~/.pi/agent/extensions/ (outside every repo, so a worker cannot
// edit it); pi loads it in the worker and in every subagent the worker starts, and calls
// nested in codemode reach the same tool_call handler. It is active only when the session
// cwd is under the Orca workspaces root (ORCA_WORKSPACES_ROOT, default ~/orca/workspaces);
// the worktree is the first two levels below that root (<root>/<repo>/<worktree>).
//
// It reads the `command` of every tool call that has one (bash, bash_background, monitor)
// and blocks, with a reason the agent reads:
//   - git worktree add, git clone;
//   - CPU stress (yes, stress, stress-ng);
//   - uv sync, npm ci and pip install outside the worktree's own environment;
//   - rm, rmdir, unlink, shred and find -delete / -exec rm on a path outside the worktree
//     and the session TMPDIR, or on a path it cannot resolve.
// It understands sh/bash -c, eval, sudo/env/nohup prefixes, cd, variables assigned in the
// same command and $(...). It is not a sandbox: an interpreter (python3 -c, node -e) or a
// script file can still do anything the user can. An error inside the guard blocks.
import { realpathSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, isAbsolute, join, resolve, sep } from "node:path";

const NAME = "orca-worker-rules";
const HINT = "Regla de la casa de los workers de Orca (AGENTS.md del repo y skill tarea-en-worktree); si de verdad hace falta, pedíselo al orquestador.";
const SHELLS = new Set(["sh", "bash", "zsh", "dash", "ksh", "fish"]);
const PREFIXES = new Set(["sudo", "env", "nice", "nohup", "time", "command", "exec", "builtin", "caffeinate", "timeout"]);
const STRESS = new Set(["yes", "stress", "stress-ng"]);
const DELETERS = new Set(["rm", "rmdir", "unlink", "shred"]);
const MAX_DEPTH = 8;

type Word = string;
type Segment = Word[];
interface Parsed { segments: Segment[]; subs: string[] }
interface State { cwd: string | null; vars: Map<string, string | null> }
interface Ctx { worktree: string; roots: string[]; tmpdir: string | null; home: string }

class Blocked extends Error {}

function deny(msg: string): never { throw new Blocked(msg); }

// ---------- tokenizer: splits into segments of raw words, collects $(...) bodies ----------

function readBalanced(s: string, i: number, open: string, close: string): [string, number] {
	let depth = 1, j = i, quote = "";
	while (j < s.length) {
		const ch = s[j];
		if (quote) { if (ch === quote) quote = ""; else if (ch === "\\" && quote === '"') j++; }
		else if (ch === "'" || ch === '"') quote = ch;
		else if (ch === "\\") j++;
		else if (ch === open && open !== close) depth++;
		else if (ch === close && --depth === 0) return [s.slice(i, j), j + 1];
		j++;
	}
	return [s.slice(i), s.length];
}

function tokenize(s: string): Parsed {
	const segments: Segment[] = [], subs: string[] = [];
	let seg: Segment = [], word = "", inWord = false, skipNext = false, i = 0;
	const endWord = () => {
		if (inWord) { if (skipNext) skipNext = false; else seg.push(word); }
		word = ""; inWord = false;
	};
	const endSeg = () => { endWord(); if (seg.length) segments.push(seg); seg = []; };
	while (i < s.length) {
		const ch = s[i];
		if (ch === "'") { const j = s.indexOf("'", i + 1); const end = j < 0 ? s.length : j + 1; word += s.slice(i, end); inWord = true; i = end; continue; }
		if (ch === '"') {
			let j = i + 1;
			while (j < s.length && s[j] !== '"') {
				if (s[j] === "\\") j++;
				else if (s[j] === "$" && s[j + 1] === "(") { const [body, end] = readBalanced(s, j + 2, "(", ")"); subs.push(body); j = end; continue; }
				else if (s[j] === "`") { const [body, end] = readBalanced(s, j + 1, "`", "`"); subs.push(body); j = end; continue; }
				j++;
			}
			word += s.slice(i, j + 1); inWord = true; i = j + 1; continue;
		}
		if (ch === "\\") { word += s.slice(i, i + 2); inWord = true; i += 2; continue; }
		if (ch === "$" && s[i + 1] === "(") { const [body, end] = readBalanced(s, i + 2, "(", ")"); subs.push(body); word += s.slice(i, end); inWord = true; i = end; continue; }
		if (ch === "`") { const [body, end] = readBalanced(s, i + 1, "`", "`"); subs.push(body); word += s.slice(i, end); inWord = true; i = end; continue; }
		if (ch === "#" && !inWord) { while (i < s.length && s[i] !== "\n") i++; continue; }
		if (";&|\n()".includes(ch)) {
			if (ch === "&" && (s[i - 1] === ">" || s[i - 1] === "<")) { i++; continue; }
			endSeg(); i++; continue;
		}
		if (ch === ">" || ch === "<") {
			if (inWord && /^\d+$/.test(word)) { word = ""; inWord = false; } else endWord();
			while (s[i + 1] === ">" || s[i + 1] === "&") i++;
			if (s[i + 1] && /\d/.test(s[i + 1]) && s[i] === "&") i++;
			skipNext = true; i++; continue;
		}
		if (/\s/.test(ch)) { endWord(); i++; continue; }
		word += ch; inWord = true; i++;
	}
	endSeg();
	return { segments, subs };
}

// ---------- word expansion: string, or null when it cannot be resolved statically ----------

function lookup(name: string, st: State): string | null {
	if (st.vars.has(name)) return st.vars.get(name) ?? null;
	if (name === "PWD") return st.cwd;
	const v = process.env[name];
	return v === undefined ? null : v;
}

function substitution(body: string, ctx: Ctx): string | null {
	const first = body.trim().split(/\s+/)[0];
	if (first === "mktemp" && ctx.tmpdir) return join(ctx.tmpdir, "mktemp.XXXXXX");
	return null;
}

function expand(raw: Word, st: State, ctx: Ctx): string | null {
	let out = "", i = 0;
	if (raw === "~" || raw.startsWith("~/")) { out = ctx.home; i = 1; }
	const dollar = (dq: boolean): string | null => {
		const rest = raw.slice(i + 1);
		if (rest.startsWith("(")) { const [body, end] = readBalanced(raw, i + 2, "(", ")"); i = end; return substitution(body, ctx); }
		if (rest.startsWith("{")) {
			const close = raw.indexOf("}", i + 2);
			if (close < 0) return null;
			const inner = raw.slice(i + 2, close); i = close + 1;
			const m = /^([A-Za-z_][A-Za-z0-9_]*)(?::?([-?=+])(.*))?$/.exec(inner);
			if (!m) return null;
			const v = lookup(m[1], st);
			if (m[2] === "-" || m[2] === "=") return v === null || v === "" ? expand(m[3] ?? "", st, ctx) : v;
			if (m[2] === "+") return null;
			return v;
		}
		const m = /^[A-Za-z_][A-Za-z0-9_]*/.exec(rest);
		if (!m) { i++; return dq || rest === "" ? "$" : null; }
		i += 1 + m[0].length;
		return lookup(m[0], st);
	};
	while (i < raw.length) {
		const ch = raw[i];
		if (ch === "'") { const j = raw.indexOf("'", i + 1); const end = j < 0 ? raw.length : j; out += raw.slice(i + 1, end); i = end + 1; continue; }
		if (ch === '"') {
			i++;
			while (i < raw.length && raw[i] !== '"') {
				if (raw[i] === "\\") { out += raw[i + 1] ?? ""; i += 2; continue; }
				if (raw[i] === "$") { const v = dollar(true); if (v === null) return null; out += v; continue; }
				if (raw[i] === "`") return null;
				out += raw[i]; i++;
			}
			i++; continue;
		}
		if (ch === "\\") { out += raw[i + 1] ?? ""; i += 2; continue; }
		if (ch === "$") { const v = dollar(false); if (v === null) return null; out += v; continue; }
		if (ch === "`") { const [body, end] = readBalanced(raw, i + 1, "`", "`"); i = end; const v = substitution(body, ctx); if (v === null) return null; out += v; continue; }
		out += ch; i++;
	}
	return out;
}

// ---------- paths ----------

function real(p: string): string {
	// Resolves symlinks in the longest existing ancestor, so a link inside the worktree
	// that points outside does not count as inside.
	let head = p;
	const tail: string[] = [];
	for (;;) {
		try { return join(realpathSync(head), ...tail); } catch { /* not there yet */ }
		const up = dirname(head);
		if (up === head) return p;
		tail.unshift(basename(head));
		head = up;
	}
}

function under(p: string, root: string, orEqual: boolean): boolean {
	const check = (a: string, b: string) => (orEqual && a === b) || a.startsWith(b.endsWith(sep) ? b : b + sep);
	return check(resolve(p), resolve(root)) && check(real(resolve(p)), real(resolve(root)));
}

function absolute(raw: Word, st: State, ctx: Ctx): string | null {
	const v = expand(raw, st, ctx);
	if (v === null || v.includes("\u0000")) return null;
	if (isAbsolute(v)) return resolve(v);
	return st.cwd === null ? null : resolve(st.cwd, v);
}

function checkDelete(raw: Word, st: State, ctx: Ctx, what: string): void {
	let v = expand(raw, st, ctx);
	if (v === null) deny(`${what}: no se puede resolver la ruta ${raw}; usá rutas literales dentro del worktree o de $TMPDIR`);
	const glob = v.search(/[*?[]/);
	const orEqual = glob >= 0;
	if (glob >= 0) v = v.slice(0, glob).replace(/[^/]*$/, "") || ".";
	if (!isAbsolute(v) && st.cwd === null) deny(`${what}: no se puede resolver la ruta ${raw} (cd a un directorio desconocido)`);
	const p = isAbsolute(v) ? resolve(v) : resolve(st.cwd as string, v);
	if (!ctx.roots.some((r) => under(p, r, orEqual))) {
		deny(`${what} de ${p}: está fuera del worktree (${ctx.worktree}) y de $TMPDIR`);
	}
}

// ---------- commands ----------

function options(args: Word[], withValue: Set<string>): { flags: Map<string, Word>; rest: Word[] } {
	const flags = new Map<string, Word>(), rest: Word[] = [];
	for (let i = 0; i < args.length; i++) {
		const a = args[i];
		if (a === "--") { rest.push(...args.slice(i + 1)); break; }
		if (a.startsWith("-") && a.length > 1) {
			const eq = a.indexOf("=");
			if (eq > 0) flags.set(a.slice(0, eq), a.slice(eq + 1));
			else if (withValue.has(a)) flags.set(a, args[++i] ?? "");
			else flags.set(a, "");
		} else rest.push(a);
	}
	return { flags, rest };
}

function envDir(raw: Word | undefined, st: State, ctx: Ctx): string | null {
	return raw === undefined ? st.cwd : absolute(raw, st, ctx);
}

function inWorktree(dir: string | null, ctx: Ctx): boolean {
	return dir !== null && under(dir, ctx.worktree, true);
}

function base(word: string): string { return word.slice(word.lastIndexOf("/") + 1); }

function pipInstall(cmdWord: Word, st: State, ctx: Ctx, flags: Map<string, Word>): void {
	const exe = cmdWord.includes("/") ? absolute(cmdWord, st, ctx) : null; // cmdWord is raw
	if (exe === null || !inWorktree(exe, ctx)) deny("pip install fuera del entorno del worktree: usá el de la .venv del worktree (.venv/bin/pip, uv pip install o uv add)");
	if (flags.has("--user")) deny("pip install --user instala fuera del worktree");
	for (const f of ["--target", "-t", "--prefix", "--root"]) {
		if (flags.has(f) && !inWorktree(absolute(flags.get(f) ?? "", st, ctx), ctx)) deny(`pip install ${f} apunta fuera del worktree`);
	}
}

function runSegment(words: Segment, st: State, ctx: Ctx, depth: number): void {
	let w = words;
	// Leading assignments and prefixes.
	for (;;) {
		const m = w.length ? /^([A-Za-z_][A-Za-z0-9_]*)=(.*)$/s.exec(w[0]) : null;
		if (m) { st.vars.set(m[1], expand(m[2], st, ctx)); w = w.slice(1); continue; }
		if (w.length && PREFIXES.has(base(expand(w[0], st, ctx) ?? ""))) {
			const p = base(expand(w[0], st, ctx) ?? ""); w = w.slice(1);
			while (w.length && (w[0].startsWith("-") || (p === "timeout" && /^\d/.test(w[0])))) w = w.slice(w[0] === "-u" || w[0] === "-g" ? 2 : 1);
			continue;
		}
		break;
	}
	if (!w.length) return;
	// Names and subcommands are matched after quote removal (`\git`, `"git"`, `g''it`);
	// paths keep their raw words, expanded where they are checked.
	const head = expand(w[0], st, ctx);
	if (head === null) deny(`no se puede resolver el comando ${w[0]}`);
	const cmd = base(head), raw = w.slice(1);
	const args = raw.map((a) => expand(a, st, ctx) ?? "\u0000");

	if (["export", "declare", "local", "readonly", "typeset"].includes(cmd)) {
		for (const a of args) { const m = /^([A-Za-z_][A-Za-z0-9_]*)=(.*)$/s.exec(a); if (m) st.vars.set(m[1], expand(m[2], st, ctx)); }
		return;
	}
	if (cmd === "cd" || cmd === "pushd") {
		const target = raw.find((a) => !a.startsWith("-"));
		st.cwd = target === undefined ? ctx.home : absolute(target, st, ctx);
		return;
	}
	if (SHELLS.has(cmd)) {
		const c = args.findIndex((a) => /^-[a-z]*c[a-z]*$/.test(a));
		if (c >= 0 && raw[c + 1] !== undefined) {
			const script = expand(raw[c + 1], st, ctx);
			if (script === null) deny(`${cmd} -c con un script que no se puede resolver`);
			evaluate(script, { cwd: st.cwd, vars: new Map(st.vars) }, ctx, depth + 1);
		}
		return;
	}
	if (cmd === "eval") {
		const parts = raw.map((a) => expand(a, st, ctx));
		if (parts.some((p) => p === null)) deny("eval con argumentos que no se pueden resolver");
		evaluate(parts.join(" "), st, ctx, depth + 1);
		return;
	}
	if (cmd === "xargs") {
		const rest = raw.filter((a) => !a.startsWith("-"));
		if (rest.length && (DELETERS.has(base(rest[0])) || base(rest[0]) === "find")) deny(`xargs ${base(rest[0])}: no se pueden resolver las rutas que recibe`);
		if (rest.length) runSegment(rest, st, ctx, depth);
		return;
	}
	if (STRESS.has(cmd)) deny(`${cmd}: prohibidas las pruebas de estrés de CPU, la máquina la comparten varios workers`);

	if (cmd === "git") {
		const { flags, rest } = options(args, new Set(["-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"]));
		void flags;
		if (rest[0] === "clone") deny("git clone: no clones otro repo; leelo por su ruta");
		if (rest[0] === "worktree" && rest[1] === "add") deny("git worktree add: los worktrees los crea el orquestador (lanzar-worker), no el worker");
		return;
	}
	if (cmd === "uv") {
		const { flags, rest } = options(args, new Set(["--project", "--directory", "--python", "-p", "--config-file", "--cache-dir", "--with", "--extra", "--group", "--package", "--index", "--index-url"]));
		if (rest[0] === "sync") {
			const dir = envDir(flags.get("--project") ?? flags.get("--directory"), st, ctx);
			if (!inWorktree(dir, ctx)) deny(`uv sync fuera del worktree (${dir ?? "ruta desconocida"}): sólo se sincroniza el entorno del propio worktree`);
		}
		if (rest[0] === "pip" && rest[1] === "install") {
			if (flags.has("--system")) deny("uv pip install --system instala fuera del worktree");
			const py = flags.get("--python") ?? flags.get("-p");
			if (py !== undefined && !inWorktree(absolute(py, st, ctx), ctx)) deny("uv pip install --python apunta fuera del worktree");
			if (!inWorktree(envDir(flags.get("--project") ?? flags.get("--directory"), st, ctx), ctx)) deny("uv pip install fuera del worktree");
		}
		return;
	}
	if (cmd === "npm") {
		const { flags, rest } = options(args, new Set(["--prefix", "-C"]));
		if (rest[0] === "ci") {
			const dir = envDir(flags.get("--prefix") ?? flags.get("-C"), st, ctx);
			if (!inWorktree(dir, ctx)) deny(`npm ci fuera del worktree (${dir ?? "ruta desconocida"})`);
		}
		return;
	}
	if (/^pip(\d+(\.\d+)?)?$/.test(cmd)) {
		const { flags, rest } = options(args, new Set(["-t", "--target", "--prefix", "--root", "-r", "-c", "-i", "--index-url"]));
		if (rest[0] === "install") pipInstall(w[0], st, ctx, flags);
		return;
	}
	if (/^python(\d+(\.\d+)?)?$/.test(cmd)) {
		const m = args.indexOf("-m");
		if (m >= 0 && args[m + 1] === "pip") {
			const { flags, rest } = options(args.slice(m + 2), new Set(["-t", "--target", "--prefix", "--root", "-r", "-c", "-i", "--index-url"]));
			if (rest[0] === "install") pipInstall(w[0], st, ctx, flags);
		}
		return;
	}
	if (DELETERS.has(cmd)) {
		const { rest } = options(raw, new Set(["-n", "--iterations", "-s", "--size"]));
		for (const target of rest) checkDelete(target, st, ctx, cmd);
		return;
	}
	if (cmd === "find") {
		const exprStart = args.findIndex((a) => a.startsWith("-") || a === "(" || a === "!");
		const starts = exprStart < 0 ? raw : raw.slice(0, exprStart);
		const expr = exprStart < 0 ? [] : args.slice(exprStart);
		const deletes = expr.includes("-delete") || expr.some((a, i) => ["-exec", "-execdir", "-ok", "-okdir"].includes(a) && DELETERS.has(base(expr[i + 1] ?? "")));
		if (deletes) {
			// find also deletes inside the start path, so the start path itself may be the worktree.
			for (const s of starts.length ? starts : ["."]) checkDelete(`${s}/*`, st, ctx, "find con borrado");
		}
	}
}

function evaluate(command: string, st: State, ctx: Ctx, depth: number): void {
	if (depth > MAX_DEPTH) deny("comando demasiado anidado (sh -c / eval) para revisarlo");
	const { segments, subs } = tokenize(command);
	for (const body of subs) evaluate(body, { cwd: st.cwd, vars: new Map(st.vars) }, ctx, depth + 1);
	for (const seg of segments) runSegment(seg, st, ctx, depth);
}

function context(cwd: string): Ctx | null {
	const home = process.env.HOME || homedir();
	const root = resolve(process.env.ORCA_WORKSPACES_ROOT || join(home, "orca", "workspaces"));
	const here = resolve(cwd);
	if (!under(here, root, true)) return null;
	const parts = (real(here).startsWith(real(root)) ? real(here).slice(real(root).length) : here.slice(root.length)).split(sep).filter(Boolean);
	const worktree = parts.length >= 2 ? join(root, parts[0], parts[1]) : here;
	const tmp = process.env.TMPDIR?.trim();
	const tmpdir = tmp && isAbsolute(tmp) ? resolve(tmp) : null;
	return { worktree, roots: tmpdir ? [worktree, tmpdir] : [worktree], tmpdir, home };
}

/** Decides one command run from `cwd`; returns the block reason, or null to allow. */
export function check(command: string, cwd: string): string | null {
	const ctx = context(cwd);
	if (ctx === null) return null;
	try {
		evaluate(command, { cwd: resolve(cwd), vars: new Map() }, ctx, 0);
		return null;
	} catch (e) {
		if (e instanceof Blocked) return `${NAME}: ${e.message}. ${HINT}`;
		throw e;
	}
}

export default function (pi: { on: (event: "tool_call", handler: (event: any, ctx: any) => unknown) => void }) {
	pi.on("tool_call", async (event, ctx) => {
		try {
			const command = event?.input?.command;
			if (typeof command !== "string") return undefined;
			const reason = check(command, ctx?.cwd ?? process.cwd());
			return reason === null ? undefined : { block: true, reason };
		} catch (e) {
			return { block: true, reason: `${NAME}: error interno del guard (${e instanceof Error ? e.message : String(e)}); bloqueo por seguridad. Avisá al orquestador.` };
		}
	});
}
