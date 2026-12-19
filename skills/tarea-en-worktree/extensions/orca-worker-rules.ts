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
//   - git worktree add, git clone, gh repo clone, and defining git aliases (-c alias.*,
//     git config alias.*) or a git subcommand it cannot resolve;
//   - CPU stress (yes, stress, stress-ng);
//   - uv sync, npm ci (and its aliases) and pip install outside the worktree's own
//     environment, including through --project/--prefix/--target and their env variables;
//   - rm, rmdir, unlink, shred and find -delete / -exec rm on a path outside the worktree
//     and the session TMPDIR, or on a path it cannot resolve (removing a symlink inside
//     the worktree is fine; following it outside is not);
//   - a shell that reads its script from stdin (pipe, here-string, heredoc, -s);
//   - gh pr merge of a PR whose author is not trusted (the logged-in gh user and
//     ORCA_TRUSTED_AUTHORS), merging through gh api, and gh aliases or unknown gh commands;
//   - writing, moving or deleting a protected path (acceptance tests, checks, CI; default
//     PROTECTED below, or ORCA_PROTECTED_PATHS) through the edit/write tools, redirections,
//     mv, cp, ln, install, rsync, tee, sed -i/perl -i, truncate, dd of= or a deleter, unless
//     ORCA_PROTECTED_OK (set in pi's environment at launch, not by the command) names it.
//     Paths are compared case-insensitively after resolving ./, .. and symlinks.
//     Not covered for protected paths (outside #67's attack list): git rm/mv/checkout/restore/
//     apply, patch, touch, chmod, find -delete, archive extraction, a merge mutation read
//     from a file (gh api --input, -F query=@f), merge queue, encoded URLs, curl with a gh
//     token, and an empty ORCA_PROTECTED_PATHS set at launch (turns protection off).
// It understands lists and pipelines, compound statements (if/for/while/{ }/functions,
// whose bodies are checked where they are written), aliases, sh/bash -c, eval, source,
// command prefixes and runners (sudo, doas, env -S/-C, nice, timeout, stdbuf, ionice,
// nohup, busybox, watch, script, xargs, find -exec), cd, variables assigned in the same
// command, brace and tilde expansion, $(...), <(...) and redirections.
// It is not a sandbox and does not cover: an interpreter (python3 -c, node -e), a script
// file (bash x.sh, source x.sh), runners it does not list, or other ways to destroy data
// (mv, rsync --delete, truncate, > file). Known gaps found in independent verification
// (Xoje-Tech/skills#44), not closed on purpose: an unquoted variable or a glob as the
// command name ($x, /bin/r?), git's dashed binaries (git-worktree), `&>`/`>|` and failed
// cd confusing the tracked cwd, shells reading /dev/stdin, /dev/fd/0 or <(...) as their
// script, $(...) and function bodies judged with the cwd before a later cd, trap bodies,
// backslash-newline continuations, symlink/.. paths and links made in the same command,
// git --attr-source and aliases written to a config file, VIRTUAL_ENV, PIP_CONFIG_FILE,
// npm options with values before the subcommand. An error inside the guard blocks.
import { execFileSync } from "node:child_process";
import { realpathSync } from "node:fs";
import { homedir } from "node:os";
import { basename, dirname, isAbsolute, join, relative, resolve, sep } from "node:path";

const NAME = "orca-worker-rules";
const HINT = "Regla de la casa de los workers de Orca (AGENTS.md del repo y skill tarea-en-worktree); si de verdad hace falta, pedíselo al orquestador.";
const SHELLS = new Set(["sh", "bash", "zsh", "dash", "ksh", "fish"]);
const STRESS = new Set(["yes", "stress", "stress-ng"]);
const DELETERS = new Set(["rm", "rmdir", "unlink", "shred"]);
const NPM_CI = new Set(["ci", "ic", "clean-install", "install-clean", "isntall-clean", "cit", "clean-install-test", "install-clean-test", "sit"]);
const RESERVED = new Set(["if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "{", "}", "esac", "coproc"]);
// A word that never resolves: stands for input the guard cannot see (<(...), xargs input, find's {}).
const UNRESOLVED = "$(\u0000)";
const MAX_DEPTH = 8;
const MAX_BRACE = 256;
// Paths that decide what passes, relative to the worktree, lowercase: a trailing / is a directory.
const PROTECTED = [".github/", "tests/acceptance/", "features/", "scripts/check_"];
const GH_COMMANDS = new Set(["api", "attestation", "auth", "browse", "cache", "codespace", "completion", "config", "extension", "gist", "gpg-key", "help", "issue", "label", "org", "pr", "project", "release", "repo", "ruleset", "run", "search", "secret", "ssh-key", "status", "variable", "workflow", "alias", "version"]);
const WRITE_TOOLS = new Set(["edit", "write"]);

// Prefixes that run the rest of the words as a command: short options and long options
// that take a separate value.
interface Prefix { short: string; long: string[] }
const PREFIXES = new Map<string, Prefix>([
	["sudo", { short: "ugphCDrtUT", long: ["--user", "--group", "--host", "--prompt", "--close-from", "--chdir", "--role", "--type", "--other-user", "--command-timeout"] }],
	["doas", { short: "uCa", long: [] }],
	["env", { short: "uCSP", long: ["--unset", "--chdir", "--split-string"] }],
	["nice", { short: "n", long: ["--adjustment"] }],
	["timeout", { short: "sk", long: ["--signal", "--kill-after"] }],
	["stdbuf", { short: "ioe", long: ["--input", "--output", "--error"] }],
	["ionice", { short: "cnp", long: ["--class", "--classdata", "--pid"] }],
	["time", { short: "of", long: ["--output", "--format"] }],
	["exec", { short: "a", long: [] }],
	["caffeinate", { short: "tw", long: [] }],
	["nohup", { short: "", long: [] }],
	["command", { short: "", long: [] }],
	["builtin", { short: "", long: [] }],
	["setsid", { short: "", long: [] }],
	["unbuffer", { short: "", long: [] }],
	["busybox", { short: "", long: [] }],
]);
const RUNNERS = new Set(["watch", "script", "xargs"]);

type Word = string;
type Segment = Word[];
interface Parsed { segments: Segment[]; subs: string[] }
interface State { cwd: string | null; vars: Map<string, string | null>; aliases: Map<string, string | null> }
interface Ctx { worktree: string; roots: string[]; tmpdir: string | null; home: string }

class Blocked extends Error {}

// Segment markers: a subshell opens and closes, and pipeline/background members run in their
// own subshell, so a cd or assignment there does not reach the next command.
const OPEN: Segment = [], CLOSE: Segment = [];
const FORKED = new WeakSet<Segment>();
// Output redirection targets (`> file`, `>> file`) of each segment.
const REDIRS = new WeakMap<Segment, Word[]>();

function deny(msg: string): never { throw new Blocked(msg); }

function fork(st: State): State {
	return { cwd: st.cwd, vars: new Map(st.vars), aliases: new Map(st.aliases) };
}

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

function substitutionsIn(text: string, subs: string[]): void {
	for (let j = 0; j < text.length; j++) {
		if (text[j] === "\\") { j++; continue; }
		if (text[j] === "$" && text[j + 1] === "(") { const [body, end] = readBalanced(text, j + 2, "(", ")"); subs.push(body); j = end - 1; }
		else if (text[j] === "`") { const [body, end] = readBalanced(text, j + 1, "`", "`"); subs.push(body); j = end - 1; }
	}
}

interface Heredoc { delim: string; quoted: boolean; strip: boolean }

function tokenize(s: string): Parsed {
	const segments: Segment[] = [], subs: string[] = [], heredocs: Heredoc[] = [];
	let seg: Segment = [], word = "", inWord = false, skipNext = false, redirOut = false, piped = false, i = 0;
	let redirs: Word[] = [];
	const endWord = () => {
		if (inWord) {
			if (skipNext) { skipNext = false; if (redirOut) redirs.push(word); }
			else seg.push(word);
		}
		word = ""; inWord = false;
	};
	const endSeg = (forked = false) => {
		endWord(); skipNext = false;
		if (redirs.length) REDIRS.set(seg, redirs);
		if (seg.length || redirs.length) { if (forked || piped) FORKED.add(seg); segments.push(seg); piped = false; }
		seg = []; redirs = [];
	};
	// Heredoc bodies are data: skipped, except for the $(...) an unquoted one expands.
	const readHeredocs = () => {
		for (const h of heredocs) {
			for (;;) {
				const nl = s.indexOf("\n", i);
				const line = s.slice(i, nl < 0 ? s.length : nl);
				i = nl < 0 ? s.length : nl + 1;
				if ((h.strip ? line.replace(/^\t+/, "") : line) === h.delim) break;
				if (!h.quoted) substitutionsIn(line, subs);
				if (nl < 0) break;
			}
		}
		heredocs.length = 0;
	};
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
		if ((ch === "<" || ch === ">") && s[i + 1] === "(") {
			// Process substitution: the body runs; the word is a /dev/fd path nobody can read here.
			const [body, end] = readBalanced(s, i + 2, "(", ")"); subs.push(body); word += UNRESOLVED; inWord = true; i = end; continue;
		}
		if (ch === "#" && !inWord) { while (i < s.length && s[i] !== "\n") i++; continue; }
		if (";&|\n()".includes(ch)) {
			if (ch === "&" && (s[i - 1] === ">" || s[i - 1] === "<")) { i++; continue; }
			if ((ch === "&" || ch === "|") && s[i + 1] === ch) { endSeg(); i += 2; continue; } // && ||
			if (ch === "|") { endSeg(true); piped = true; i += s[i + 1] === "&" ? 2 : 1; continue; }
			endSeg(ch === "&");
			if (ch === "(") segments.push(OPEN);
			if (ch === ")") segments.push(CLOSE);
			i++;
			if (ch === "\n" && heredocs.length) readHeredocs();
			continue;
		}
		if (ch === "<" && s[i + 1] === "<" && s[i + 2] !== "<") {
			if (inWord && /^\d+$/.test(word)) { word = ""; inWord = false; } else endWord();
			i += 2;
			const strip = s[i] === "-";
			if (strip) i++;
			while (s[i] === " " || s[i] === "\t") i++;
			let delim = "", quoted = false;
			while (i < s.length && !/[\s;&|<>()]/.test(s[i])) {
				if (s[i] === "'" || s[i] === '"') { const q = s[i]; const j = s.indexOf(q, i + 1); const end = j < 0 ? s.length : j; delim += s.slice(i + 1, end); quoted = true; i = end + 1; continue; }
				if (s[i] === "\\") { delim += s[i + 1] ?? ""; quoted = true; i += 2; continue; }
				delim += s[i]; i++;
			}
			heredocs.push({ delim, quoted, strip });
			continue;
		}
		if (ch === ">" || ch === "<") {
			if (inWord && /^\d+$/.test(word)) { word = ""; inWord = false; } else endWord();
			redirOut = ch === ">" || s[i + 1] === ">";
			while (s[i + 1] === ">" || s[i + 1] === "<" || s[i + 1] === "&" || (s[i] === ">" && s[i + 1] === "|")) i++;
			// `>&2`, `2>&1`, `<&-` duplicate or close a descriptor and take no file word.
			if (s[i] === "&" && s[i + 1] !== undefined && /[\d-]/.test(s[i + 1])) { i++; while (/\d/.test(s[i + 1] ?? "")) i++; i++; continue; }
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

/** An environment variable as the command sees it: undefined when unset, null when unknown. */
function envVar(name: string, st: State, ignoreCase = false): string | null | undefined {
	const match = (k: string) => (ignoreCase ? k.toLowerCase() === name.toLowerCase() : k === name);
	for (const [k, v] of st.vars) if (match(k)) return v;
	for (const [k, v] of Object.entries(process.env)) if (match(k)) return v;
	return undefined;
}

function truthy(v: string | null | undefined): boolean {
	return v !== undefined && (v === null || !/^(|0|false|no|off|n|f)$/i.test(v.trim()));
}

function substitution(body: string, st: State, ctx: Ctx): string | null {
	const words = body.trim().split(/\s+/);
	if (words[0] === "mktemp" && ctx.tmpdir && words.slice(1).every((a) => /^-[dqut]+$/.test(a) || (!a.startsWith("-") && !a.includes("/")))) {
		return join(ctx.tmpdir, "mktemp.XXXXXX");
	}
	if (/^pwd( -[LP])?$/.test(words.join(" "))) return st.cwd;
	if (words.join(" ") === "git rev-parse --show-toplevel" && inWorktree(st.cwd, ctx)) return ctx.worktree;
	return null;
}

function expand(raw: Word, st: State, ctx: Ctx): string | null {
	let out = "", i = 0;
	const tilde = /^~([^/]*)/.exec(raw);
	if (tilde) {
		if (tilde[1] === "") out = ctx.home;
		else if (tilde[1] === "+" && st.cwd !== null) out = st.cwd;
		else return null; // ~user, ~-: someone else's home or the previous directory
		i = tilde[0].length;
	}
	const dollar = (dq: boolean): string | null => {
		const rest = raw.slice(i + 1);
		if (rest.startsWith("(")) { const [body, end] = readBalanced(raw, i + 2, "(", ")"); i = end; return substitution(body, st, ctx); }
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
		if (/^[0-9@*#?$!-]/.test(rest)) { i += 2; return null; } // positional and special parameters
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
		if (ch === "`") { const [body, end] = readBalanced(raw, i + 1, "`", "`"); i = end; const v = substitution(body, st, ctx); if (v === null) return null; out += v; continue; }
		out += ch; i++;
	}
	return out;
}

/** Bash brace expansion of one raw word ({a,b}, {1..3}); null when it grows too large. */
function braces(raw: Word, budget: { left: number }): Word[] | null {
	let quote = "";
	for (let i = 0; i < raw.length; i++) {
		const ch = raw[i];
		if (quote) { if (ch === quote) quote = ""; else if (ch === "\\" && quote === '"') i++; continue; }
		if (ch === "'" || ch === '"') { quote = ch; continue; }
		if (ch === "\\") { i++; continue; }
		if (ch === "$" && (raw[i + 1] === "{" || raw[i + 1] === "(")) {
			const open = raw[i + 1], [, end] = readBalanced(raw, i + 2, open, open === "{" ? "}" : ")"); i = end - 1; continue;
		}
		if (ch !== "{") continue;
		let depth = 1, q = "", close = -1;
		const commas: number[] = [];
		for (let j = i + 1; j < raw.length; j++) {
			const c = raw[j];
			if (q) { if (c === q) q = ""; else if (c === "\\" && q === '"') j++; continue; }
			if (c === "'" || c === '"') { q = c; continue; }
			if (c === "\\") { j++; continue; }
			if (c === "{") depth++;
			else if (c === "}" && --depth === 0) { close = j; break; }
			else if (c === "," && depth === 1) commas.push(j);
		}
		if (close < 0) continue;
		const inner = raw.slice(i + 1, close);
		let alts: string[] = [];
		if (commas.length) {
			let from = i + 1;
			for (const c of [...commas, close]) { alts.push(raw.slice(from, c)); from = c + 1; }
		} else {
			const m = /^(-?\d+|[A-Za-z])\.\.(-?\d+|[A-Za-z])(\.\.-?\d+)?$/.exec(inner);
			if (!m) continue;
			alts = [m[1], m[2]];
		}
		const out: Word[] = [];
		for (const alt of alts) {
			if (--budget.left < 0) return null;
			const more = braces(raw.slice(0, i) + alt + raw.slice(close + 1), budget);
			if (more === null) return null;
			out.push(...more);
		}
		return out;
	}
	return [raw];
}

// ---------- paths ----------

function real(p: string): string {
	// Resolves symlinks in the longest existing ancestor, so a link inside the worktree
	// that points outside does not count as inside. `p` keeps its `..` so the kernel
	// resolves them after the links, as rm would.
	let head = p;
	const tail: string[] = [];
	for (;;) {
		try { return join(realpathSync(head), ...tail); } catch { /* not there yet */ }
		const up = dirname(head);
		if (up === head) return resolve(p);
		tail.unshift(basename(head));
		head = up;
	}
}

/** The path a delete acts on: the link itself when the last component is not followed. */
function physical(p: string, followLast: boolean): string {
	const name = basename(p);
	if (followLast || p.endsWith("/") || name === "." || name === "..") return real(p);
	return join(real(dirname(p)), name);
}

function under(p: string, root: string, orEqual: boolean, followLast = true): boolean {
	const check = (a: string, b: string) => (orEqual && a === b) || a.startsWith(b.endsWith(sep) ? b : b + sep);
	return check(resolve(p), resolve(root)) && check(physical(p, followLast), real(resolve(root)));
}

function absFrom(v: string | null | undefined, st: State): string | null {
	if (v === null || v === undefined || v.includes("\u0000")) return null;
	if (isAbsolute(v)) return resolve(v);
	return st.cwd === null ? null : resolve(st.cwd, v);
}

function absolute(raw: Word, st: State, ctx: Ctx): string | null {
	return absFrom(expand(raw, st, ctx), st);
}

function checkDelete(raw: Word, st: State, ctx: Ctx, what: string, followLast = true): void {
	let v = expand(raw, st, ctx);
	if (v === null) deny(`${what}: no se puede resolver la ruta ${raw}; usá rutas literales dentro del worktree o de $TMPDIR`);
	const glob = v.search(/[*?[]/);
	const orEqual = glob >= 0;
	if (glob >= 0) v = v.slice(0, glob).replace(/[^/]*$/, "") || ".";
	if (!isAbsolute(v) && st.cwd === null) deny(`${what}: no se puede resolver la ruta ${raw} (cd a un directorio desconocido)`);
	// Kept unnormalized (`lnk/../x`) so symlinks resolve before `..`, as the kernel does.
	const p = isAbsolute(v) ? v : `${st.cwd as string}/${v}`;
	if (!ctx.roots.some((r) => under(p, r, orEqual, followLast))) {
		deny(`${what} de ${resolve(p)}: está fuera del worktree (${ctx.worktree}) y de $TMPDIR`);
	}
}

function listEnv(name: string, fallback: string[]): string[] {
	const v = process.env[name];
	return v === undefined ? fallback : v.split(",").map((x) => x.trim().toLowerCase()).filter(Boolean);
}

/** Blocks a write to a protected path; `raw` is a shell word, or a literal path when st is given as literal. */
function checkProtected(v: string | null, cwd: string | null, ctx: Ctx, what: string): void {
	if (v === null || v.includes("\u0000")) deny(`${what}: no se puede resolver la ruta; usá rutas literales`);
	if (v === "" || /^\/dev\//.test(v)) return;
	const glob = v.search(/[*?[]/);
	// With a glob, check its directory and match the globbed component against protected names.
	const cut = glob >= 0 ? v.lastIndexOf("/", glob) + 1 : v.length;
	const path = glob >= 0 ? v.slice(0, cut) || "." : v;
	const pattern = glob >= 0 ? new RegExp("^" + v.slice(cut).split("/")[0].replace(/[.+^${}()|\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\?/g, ".") + "$", "i") : null;
	if (!isAbsolute(path) && cwd === null) deny(`${what}: no se puede resolver la ruta ${v} (cd a un directorio desconocido)`);
	const abs = isAbsolute(path) ? path : `${cwd as string}/${path}`;
	const rels = [relative(resolve(ctx.worktree), resolve(abs)), relative(real(resolve(ctx.worktree)), physical(abs, true))];
	const allowed = listEnv("ORCA_PROTECTED_OK", []);
	for (const r of rels) {
		if (r.startsWith("..") || isAbsolute(r)) continue;
		const rel = r.split(sep).join("/").toLowerCase();
		const dirPrefix = rel === "" ? "" : rel + "/";
		const hit = listEnv("ORCA_PROTECTED_PATHS", PROTECTED).find((p) => {
			if (pattern !== null) {
				if (rel.startsWith(p)) return true;
				if (!p.startsWith(dirPrefix)) return false;
				const next = p.slice(dirPrefix.length).split("/")[0];
				// A prefix entry like scripts/check_ matches any name that starts with it.
				return pattern.test(next) || (!p.endsWith("/") && p.slice(dirPrefix.length) === next && pattern.test(next + "x"));
			}
			return rel.startsWith(p) || rel === p.replace(/\/$/, "") || (rel !== "" && p.startsWith(rel + "/"));
		});
		if (hit === undefined) continue;
		if (allowed.some((a) => rel === a.replace(/\/$/, "") || rel.startsWith(a.endsWith("/") ? a : a + "/"))) continue;
		deny(`${what} de ${r}: es una ruta protegida (${hit}: tests de aceptación, checks o CI); sólo se toca con autorización en el traspaso (ORCA_PROTECTED_OK)`);
	}
}

function protectWord(raw: Word, st: State, ctx: Ctx, what: string): void {
	checkProtected(expand(raw, st, ctx), st.cwd, ctx, what);
}

function ghMerge(args: Word[], repo: string | undefined, st: State): void {
	const { rest } = options(args, new Set(["-t", "--subject", "-b", "--body", "-F", "--body-file", "--match-head-commit", "-A", "--author-email"]));
	const sel = rest[0];
	for (const name of ["GH_REPO", "GH_HOST"]) if (st.vars.has(name)) deny(`gh pr merge con ${name} en el comando: el guard no puede leer el autor de ese PR; mergealo a mano`);
	if (sel?.includes("\u0000") || repo?.includes("\u0000")) deny("gh pr merge: no se puede resolver el PR");
	const gh = (a: string[]) => execFileSync("gh", a, { cwd: st.cwd ?? undefined, encoding: "utf8", timeout: 15000, stdio: ["ignore", "pipe", "ignore"] }).trim();
	let author: string, user: string;
	try {
		author = gh(["pr", "view", ...(sel ? [sel] : []), ...(repo ? ["-R", repo] : []), "--json", "author", "--jq", ".author.login"]);
		user = gh(["api", "user", "--jq", ".login"]);
	} catch { deny("gh pr merge: no se pudo leer el autor del PR; mergealo a mano"); }
	const trusted = new Set([user, ...listEnv("ORCA_TRUSTED_AUTHORS", [])].map((x) => x.toLowerCase()).filter(Boolean));
	if (!author || !trusted.has(author.toLowerCase())) deny(`gh pr merge de un PR cuyo autor (${author || "desconocido"}) no es de confianza: lo mergea el dueño (regla de merge de estandar-proyecto/references/entrega.md)`);
}

function ghCheck(args: Word[], st: State): void {
	const { flags, rest } = options(args, new Set(["-R", "--repo", "--hostname"]));
	if (rest[0]?.includes("\u0000") || (rest[0] === "repo" && (rest[1] === "clone" || rest[1]?.includes("\u0000")))) deny("gh repo clone: no clones otro repo; leelo por su ruta");
	if (rest[0] === undefined) return;
	if (!GH_COMMANDS.has(rest[0])) deny(`gh ${rest[0]}: alias o extensión de gh que el guard no puede revisar`);
	if (rest[0] === "alias" && (rest[1] === "set" || rest[1] === "import")) deny("gh alias set: no se definen alias de gh para saltarse las reglas");
	if (rest[0] === "api" && args.some((a) => /\/pulls\/[^/]+\/merge\b|mergePullRequest|enablePullRequestAutoMerge|\u0000/i.test(a))) deny("gh api para mergear un PR (o con argumentos que no se pueden resolver): usá gh pr merge");
	if (rest[0] === "pr" && rest[1] === "merge") ghMerge(rest.slice(2), flags.get("-R") ?? flags.get("--repo"), st);
}

/** Writes of mv, cp, ln, install, rsync, tee, sed/perl -i, truncate and dd to protected paths. */
function writeCheck(cmd: string, raw: Word[], args: Word[], st: State, ctx: Ctx): void {
	const vals = (w: Set<string>) => {
		const { flags, rest } = options(raw, w);
		return { flags, rest };
	};
	if (cmd === "mv" || cmd === "tee" || cmd === "truncate" || ((cmd === "sed" || cmd === "perl") && args.some((a) => /^-[a-zA-Z]*i|^--in-place/.test(a)))) {
		const { flags, rest } = vals(new Set(["-t", "--target-directory", "-s", "--size", "-e", "-f", "-S"]));
		for (const t of rest) protectWord(t, st, ctx, cmd);
		for (const k of ["-t", "--target-directory"]) if (flags.has(k)) protectWord(flags.get(k) as Word, st, ctx, cmd);
		return;
	}
	if (cmd === "cp" || cmd === "ln" || cmd === "install" || cmd === "rsync") {
		const { flags, rest } = vals(new Set(["-t", "--target-directory", "-m", "--mode", "-o", "-g", "-S", "--suffix", "-e"]));
		const target = flags.get("-t") ?? flags.get("--target-directory") ?? rest[rest.length - 1];
		if (target !== undefined && (rest.length > 1 || flags.has("-t") || flags.has("--target-directory"))) protectWord(target, st, ctx, cmd);
		return;
	}
	if (cmd === "dd") for (const a of raw) if (/^of=/.test(a)) protectWord(a.slice(3), st, ctx, "dd");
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

/** Leading options of a runner (getopt style: clusters, attached or separate values). */
function leading(w: Word[], spec: Prefix, st: State, ctx: Ctx): { opts: [string, string | null][]; i: number } {
	const opts: [string, string | null][] = [];
	let i = 0;
	for (; i < w.length; i++) {
		const a = expand(w[i], st, ctx);
		if (a === null || a === "-" || !a.startsWith("-")) break;
		if (a === "--") { i++; break; }
		if (a.startsWith("--")) {
			const eq = a.indexOf("=");
			if (eq > 0) opts.push([a.slice(0, eq), a.slice(eq + 1)]);
			else if (spec.long.includes(a)) opts.push([a, w[i + 1] === undefined ? null : expand(w[++i], st, ctx)]);
			else opts.push([a, null]);
			continue;
		}
		for (let j = 1; j < a.length; j++) {
			if (!spec.short.includes(a[j])) { opts.push(["-" + a[j], null]); continue; }
			const value = j + 1 < a.length ? a.slice(j + 1) : w[i + 1] === undefined ? null : expand(w[++i], st, ctx);
			opts.push(["-" + a[j], value]);
			break;
		}
	}
	return { opts, i };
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
	// A venv's bin/python is a symlink to the base interpreter: judge the link, not its target.
	if (exe === null || !under(exe, ctx.worktree, true, false)) deny("pip install fuera del entorno del worktree: usá el de la .venv del worktree (.venv/bin/pip, uv pip install o uv add)");
	if (flags.has("--user") || truthy(envVar("PIP_USER", st))) deny("pip install --user (o PIP_USER) instala fuera del worktree");
	for (const [k, v] of flags) {
		if (/^-t./.test(k) && !inWorktree(absFrom(k.slice(2), st), ctx)) deny("pip install -t apunta fuera del worktree");
		if (["--target", "-t", "--prefix", "--root"].includes(k) && !inWorktree(absFrom(v, st), ctx)) deny(`pip install ${k} apunta fuera del worktree`);
	}
	for (const name of ["PIP_TARGET", "PIP_PREFIX", "PIP_ROOT"]) {
		const v = envVar(name, st);
		if (v !== undefined && !inWorktree(absFrom(v, st), ctx)) deny(`pip install con ${name} fuera del worktree`);
	}
}

function gitCheck(args: Word[], st: State): void {
	for (const name of st.vars.keys()) if (name.startsWith("GIT_CONFIG")) deny(`git con ${name}: no se cambia la configuración de git por variables de entorno`);
	for (let i = 0; i < args.length; i++) {
		const a = args[i];
		const key = a === "-c" || a === "--config-env" ? args[i + 1] ?? "" : a.startsWith("--config-env=") ? a.slice(13) : null;
		if (key !== null && (key.includes("\u0000") || /^(alias|include)/i.test(key))) deny("git -c alias/include: no se definen alias de git para saltarse las reglas");
	}
	const { rest } = options(args, new Set(["-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"]));
	if (rest[0] === undefined) return;
	if (rest[0].includes("\u0000")) deny("git con un subcomando que no se puede resolver");
	if (rest[0] === "clone") deny("git clone: no clones otro repo; leelo por su ruta");
	if (rest[0] === "worktree" && rest[1]?.includes("\u0000")) deny("git worktree con un subcomando que no se puede resolver");
	if (rest[0] === "worktree" && rest[1] === "add") deny("git worktree add: los worktrees los crea el orquestador (lanzar-worker), no el worker");
	if (rest[0] === "config") {
		const pos = rest.slice(1).filter((a) => a !== "set");
		const k = pos.findIndex((a) => a.includes("\u0000") || /^(alias|include)/i.test(a));
		if (k >= 0 && pos.length > k + 1) deny("git config alias/include: no se definen alias de git para saltarse las reglas");
	}
}

function runShell(cmd: string, raw: Word[], args: Word[], st: State, ctx: Ctx, depth: number): void {
	let i = 0, hasC = false, stdin = false;
	for (; i < args.length; i++) {
		const a = args[i];
		if (a === "--") { i++; break; }
		if (a === "-") { stdin = true; i++; break; }
		if (a === "--version" || a === "--help") return;
		if (a.startsWith("--command=")) { evaluateString(a.slice(10), cmd, st, ctx, depth); return; }
		if (a === "--command") { hasC = true; continue; }
		if (a.startsWith("--")) { if (a === "--rcfile" || a === "--init-file") i++; continue; }
		if (/^[-+][A-Za-z]+$/.test(a)) {
			if (a[0] === "-" && a.includes("c")) hasC = true;
			if (a[0] === "-" && a.includes("s")) stdin = true;
			if (/[oO]/.test(a)) i++;
			continue;
		}
		break;
	}
	const operands = raw.slice(i);
	if (hasC) {
		if (operands[0] === undefined) return;
		evaluateString(expand(operands[0], st, ctx), cmd + " -c", st, ctx, depth);
		return;
	}
	if (stdin || operands.length === 0) deny(`${cmd} leyendo el script por stdin (pipe, here-string, heredoc o -s): no se puede revisar; pasalo con -c o como comandos directos`);
	// A script file is not read: not covered (documented in the header and the skill).
}

function evaluateString(script: string | null, what: string, st: State, ctx: Ctx, depth: number): void {
	if (script === null) deny(`${what} con un script que no se puede resolver`);
	evaluate(script, fork(st), ctx, depth + 1);
}

function runFind(raw: Word[], args: Word[], st: State, ctx: Ctx, depth: number): void {
	// Global options come before the start paths: -P -H -L, -D debugopts, -Olevel.
	let k = 0;
	while (k < args.length) {
		if (/^-([PHL]|O\d*)$/.test(args[k])) k++;
		else if (args[k] === "-D") k += 2;
		else break;
	}
	let end = k;
	while (end < args.length && !(args[end].startsWith("-") || args[end] === "(" || args[end] === "!" || args[end] === ")")) end++;
	const starts = raw.slice(k, end), expr = args.slice(end), exprRaw = raw.slice(end);
	let deletes = expr.includes("-delete");
	for (let i = 0; i < expr.length; i++) {
		const kind = expr[i];
		if (!["-exec", "-execdir", "-ok", "-okdir"].includes(kind)) continue;
		let j = i + 1;
		while (j < expr.length && !(expr[j] === ";" || (expr[j] === "+" && expr[j - 1] === "{}"))) j++;
		const words = exprRaw.slice(i + 1, j), vals = expr.slice(i + 1, j);
		i = j;
		if (!words.length) continue;
		const cs = fork(st);
		if (kind === "-execdir" || kind === "-okdir") cs.cwd = null; // runs in each match's directory
		if (DELETERS.has(base(vals[0]))) {
			// {} stands for paths under the start paths, checked below.
			deletes = true;
			const { rest } = options(words.slice(1).filter((w) => !w.includes("{}")), new Set(["-n", "--iterations", "-s", "--size"]));
			for (const t of rest) checkDelete(t, cs, ctx, `find ${kind} ${base(vals[0])}`);
			continue;
		}
		runSegment(words.map((w) => (w.includes("{}") ? UNRESOLVED : w)), cs, ctx, depth + 1);
	}
	if (deletes) {
		// find also deletes inside the start path, so the start path itself may be the worktree.
		for (const s of starts.length ? starts : ["."]) checkDelete(`${s}/*`, st, ctx, "find con borrado");
	}
}

function runXargs(raw: Word[], st: State, ctx: Ctx, depth: number): void {
	const spec = { short: "nPLIadEsJRS", long: ["--max-args", "--max-procs", "--max-lines", "--arg-file", "--delimiter", "--eof", "--max-chars", "--process-slot-var"] };
	const { opts, i } = leading(raw, spec, st, ctx);
	const repl = opts.find(([k]) => ["-I", "-J", "-i", "--replace"].includes(k));
	const token = repl === undefined ? null : repl[1] ?? "{}";
	// With -I, the input replaces the token wherever it appears, even inside an sh -c script.
	const rest = raw.slice(i).map((w) => (token && w.includes(token) ? UNRESOLVED : w));
	if (!rest.length) return;
	const name = base(expand(rest[0], st, ctx) ?? "");
	if (DELETERS.has(name) || name === "find") deny(`xargs ${name}: no se pueden resolver las rutas que recibe`);
	// The command also gets the words xargs reads, which nobody can see here.
	runSegment([...rest, UNRESOLVED], fork(st), ctx, depth + 1);
}

/** Strips one prefix/runner; returns the words left to run, or null when it is fully handled. */
function runPrefix(p: string, w: Word[], st: State, ctx: Ctx, depth: number): { w: Word[]; st: State } | null {
	if (p === "watch") {
		const { i } = leading(w, { short: "nq", long: ["--interval"] }, st, ctx);
		const parts = w.slice(i).map((a) => expand(a, st, ctx));
		if (parts.some((a) => a === null)) deny("watch con un comando que no se puede resolver");
		evaluateString(parts.join(" "), "watch", st, ctx, depth);
		return null;
	}
	if (p === "script") {
		const { opts, i } = leading(w, { short: "ctTIOBEm", long: ["--command", "--timing", "--log-io", "--log-in", "--log-out", "--echo"] }, st, ctx);
		const c = opts.find(([k]) => k === "-c" || k === "--command");
		if (c) evaluateString(c[1], "script -c", st, ctx, depth);
		const cmdWords = w.slice(i + 1);
		if (cmdWords.length) runSegment(cmdWords, fork(st), ctx, depth + 1);
		return null;
	}
	if (p === "xargs") { runXargs(w, st, ctx, depth); return null; }
	const { opts, i } = leading(w, PREFIXES.get(p) as Prefix, st, ctx);
	let rest = w.slice(i);
	let cs = st;
	if (p === "env") {
		for (const [k, v] of opts) {
			if (k === "-C" || k === "--chdir") { cs = fork(cs); cs.cwd = absFrom(v, cs); }
			if (k === "-S" || k === "--split-string") {
				if (v === null) deny("env -S con un comando que no se puede resolver");
				rest = [...tokenize(v).segments.flat(), ...rest];
			}
		}
	}
	if (p === "timeout") rest = rest.slice(1); // the duration
	if (p === "ionice" && opts.some(([k]) => k === "-p" || k === "--pid")) return null;
	return { w: rest, st: cs };
}

function runSegment(words: Segment, st: State, ctx: Ctx, depth: number): void {
	if (depth > MAX_DEPTH) deny("comando demasiado anidado (sh -c / eval) para revisarlo");
	for (const t of REDIRS.get(words) ?? []) protectWord(t, st, ctx, "redirección");
	const budget = { left: MAX_BRACE };
	let w: Word[] = [];
	for (const word of words) {
		if (/^[A-Za-z_][A-Za-z0-9_]*=/.test(word)) { w.push(word); continue; }
		const alts = braces(word, budget);
		w.push(...(alts ?? [UNRESOLVED]));
	}
	const seenAliases = new Set<string>();
	// Reserved words, leading assignments, aliases and prefixes.
	for (;;) {
		if (!w.length) return;
		if (RESERVED.has(w[0])) { w = w.slice(1); continue; }
		if (w[0] === "function") { w = w.slice(2); continue; }
		if (w[0] === "case") return;
		if (w[0] === "for" || w[0] === "select") {
			// `for VAR in ITEM`: VAR is that item; several items or none, unknown.
			const items = w[2] === "in" ? w.slice(3) : [];
			if (w[1] !== undefined) st.vars.set(w[1], items.length === 1 ? expand(items[0], st, ctx) : null);
			return;
		}
		const m = /^([A-Za-z_][A-Za-z0-9_]*)=(.*)$/s.exec(w[0]);
		if (m) { st.vars.set(m[1], expand(m[2], st, ctx)); w = w.slice(1); continue; }
		const h = expand(w[0], st, ctx);
		if (h !== null && st.aliases.has(h) && !seenAliases.has(h)) {
			seenAliases.add(h);
			const value = st.aliases.get(h);
			if (value === null || value === undefined) deny(`alias ${h} con un valor que no se puede resolver`);
			const parsed = tokenize(value);
			for (const body of parsed.subs) evaluate(body, fork(st), ctx, depth + 1);
			const segs = parsed.segments;
			for (const s of segs.slice(0, -1)) runSegment(s, st, ctx, depth + 1);
			w = [...(segs[segs.length - 1] ?? []), ...w.slice(1)];
			continue;
		}
		const p = base(h ?? "");
		if (h !== null && (PREFIXES.has(p) || RUNNERS.has(p))) {
			const next = runPrefix(p, w.slice(1), st, ctx, depth);
			if (next === null) return;
			w = next.w; st = next.st;
			continue;
		}
		break;
	}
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
	if (cmd === "unset") { for (const a of args) if (/^[A-Za-z_][A-Za-z0-9_]*$/.test(a)) st.vars.set(a, ""); return; }
	if (cmd === "read" || cmd === "mapfile" || cmd === "readarray" || cmd === "getopts" || (cmd === "printf" && args[0] === "-v")) {
		for (const a of args) if (/^[A-Za-z_][A-Za-z0-9_]*$/.test(a)) st.vars.set(a, null);
		return;
	}
	if (cmd === "alias") {
		for (const a of args) { const m = /^([^=\s]+)=(.*)$/s.exec(a); if (m) st.aliases.set(m[1], a.includes("\u0000") ? null : m[2]); }
		return;
	}
	if (cmd === "cd" || cmd === "pushd" || cmd === "popd") {
		const target = raw.find((a) => !a.startsWith("-") || a === "-");
		const cdpath = envVar("CDPATH", st);
		if (cmd === "popd" || (cmd === "pushd" && target === undefined) || target === "-") st.cwd = null;
		else if (target === undefined) st.cwd = ctx.home;
		else {
			const v = expand(target, st, ctx);
			const relative = v !== null && !isAbsolute(v) && !/^\.\.?(\/|$)/.test(v);
			st.cwd = v === null || /[*?[]/.test(v) || (relative && cdpath) ? null : absFrom(v, st);
		}
		return;
	}
	if (SHELLS.has(cmd)) { runShell(cmd, raw, args, st, ctx, depth); return; }
	if (cmd === "eval") {
		const parts = raw.map((a) => expand(a, st, ctx));
		if (parts.some((p) => p === null)) deny("eval con argumentos que no se pueden resolver");
		evaluate(parts.join(" "), st, ctx, depth + 1);
		return;
	}
	if (cmd === "source" || cmd === ".") {
		if (!args.length || args.some((a) => a.includes("\u0000"))) deny(`${cmd} de un archivo que no se puede resolver (<(...), variables desconocidas o stdin)`);
		return; // a script file is not read: not covered
	}
	if (STRESS.has(cmd)) deny(`${cmd}: prohibidas las pruebas de estrés de CPU, la máquina la comparten varios workers`);

	if (cmd === "git") { gitCheck(args, st); return; }
	if (cmd === "gh") { ghCheck(args, st); return; }
	writeCheck(cmd, raw, args, st, ctx);
	if (cmd === "uv") {
		const { flags, rest } = options(args, new Set(["--project", "--directory", "--python", "-p", "--config-file", "--cache-dir", "--with", "--extra", "--group", "--package", "--index", "--index-url", "--target", "--prefix", "-t"]));
		if (rest[0] === "sync") {
			const project = flags.get("--project") ?? envVar("UV_PROJECT", st);
			const dir = project === undefined ? envDir(flags.get("--directory"), st, ctx) : absFrom(project, st);
			if (!inWorktree(dir, ctx)) deny(`uv sync fuera del worktree (${dir ?? "ruta desconocida"}): sólo se sincroniza el entorno del propio worktree`);
			const venv = envVar("UV_PROJECT_ENVIRONMENT", st);
			if (venv !== undefined && !inWorktree(venv === null || dir === null ? null : resolve(dir, venv), ctx)) deny("uv sync con UV_PROJECT_ENVIRONMENT fuera del worktree");
			if (flags.has("--active") && !inWorktree(absFrom(envVar("VIRTUAL_ENV", st), st), ctx)) deny("uv sync --active con un VIRTUAL_ENV fuera del worktree");
		}
		if (rest[0] === "pip" && (rest[1] === "install" || rest[1] === "sync")) {
			if (flags.has("--system") || truthy(envVar("UV_SYSTEM_PYTHON", st))) deny("uv pip install --system (o UV_SYSTEM_PYTHON) instala fuera del worktree");
			for (const f of ["--target", "-t", "--prefix"]) if (flags.has(f) && !inWorktree(absFrom(flags.get(f), st), ctx)) deny(`uv pip install ${f} apunta fuera del worktree`);
			const py = flags.get("--python") ?? flags.get("-p") ?? envVar("UV_PYTHON", st);
			if (py !== undefined && !inWorktree(absFrom(py, st), ctx)) deny("uv pip install --python apunta fuera del worktree");
			if (!inWorktree(envDir(flags.get("--project") ?? flags.get("--directory"), st, ctx), ctx)) deny("uv pip install fuera del worktree");
		}
		return;
	}
	if (cmd === "npm") {
		const { flags, rest } = options(args, new Set(["--prefix", "-C"]));
		if (NPM_CI.has(rest[0])) {
			const prefix = flags.get("--prefix") ?? flags.get("-C") ?? envVar("npm_config_prefix", st, true);
			const dir = prefix === undefined ? st.cwd : absFrom(prefix, st);
			if (!inWorktree(dir, ctx)) deny(`npm ${rest[0]} fuera del worktree (${dir ?? "ruta desconocida"})`);
		}
		return;
	}
	if (/^pip(\d+(\.\d+)?)?$/.test(cmd)) {
		const { flags, rest } = options(args, new Set(["-t", "--target", "--prefix", "--root", "-r", "-c", "-i", "--index-url"]));
		if (rest[0] === "install") pipInstall(w[0], st, ctx, flags);
		return;
	}
	if (/^python(\d+(\.\d+)?)?$/.test(cmd)) {
		for (let i = 0; i < args.length; i++) {
			const a = args[i];
			if (a === "-W" || a === "-X") { i++; continue; }
			const m = /^-[bBdEhiIOPqsSuvx]*m(.*)$/.exec(a);
			if (!m) { if (a.startsWith("-") && a !== "-c" && a !== "-") continue; break; }
			if ((m[1] || args[i + 1]) === "pip") {
				const { flags, rest } = options(args.slice(m[1] ? i + 1 : i + 2), new Set(["-t", "--target", "--prefix", "--root", "-r", "-c", "-i", "--index-url"]));
				if (rest[0] === "install") pipInstall(w[0], st, ctx, flags);
			}
			break;
		}
		return;
	}
	if (DELETERS.has(cmd)) {
		const { rest } = options(raw, new Set(["-n", "--iterations", "-s", "--size"]));
		// rm/unlink/rmdir remove a symlink itself, not its target; shred writes through it.
		for (const target of rest) { checkDelete(target, st, ctx, cmd, cmd === "shred"); protectWord(target, st, ctx, cmd); }
		return;
	}
	if (cmd === "find") runFind(raw, args, st, ctx, depth);
}

function evaluate(command: string, st: State, ctx: Ctx, depth: number): void {
	if (depth > MAX_DEPTH) deny("comando demasiado anidado (sh -c / eval) para revisarlo");
	const { segments, subs } = tokenize(command);
	for (const body of subs) evaluate(body, fork(st), ctx, depth + 1);
	const outer: State[] = [];
	for (const seg of segments) {
		if (seg === OPEN) { outer.push(st); st = fork(st); continue; }
		if (seg === CLOSE) { st = outer.pop() ?? st; continue; }
		runSegment(seg, FORKED.has(seg) ? fork(st) : st, ctx, depth);
	}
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

/** Decides one edit/write tool call on `path`; returns the block reason, or null to allow. */
export function checkEdit(path: string, cwd: string): string | null {
	const ctx = context(cwd);
	if (ctx === null) return null;
	try {
		checkProtected(path.replace(/^@/, ""), resolve(cwd), ctx, "edición"); // pi strips a leading @
		return null;
	} catch (e) {
		if (e instanceof Blocked) return `${NAME}: ${e.message}. ${HINT}`;
		throw e;
	}
}

/** Decides one command run from `cwd`; returns the block reason, or null to allow. */
export function check(command: string, cwd: string): string | null {
	const ctx = context(cwd);
	if (ctx === null) return null;
	try {
		evaluate(command, { cwd: resolve(cwd), vars: new Map(), aliases: new Map() }, ctx, 0);
		return null;
	} catch (e) {
		if (e instanceof Blocked) return `${NAME}: ${e.message}. ${HINT}`;
		throw e;
	}
}

export default function (pi: { on: (event: "tool_call", handler: (event: any, ctx: any) => unknown) => void }) {
	pi.on("tool_call", async (event, ctx) => {
		try {
			const cwd = ctx?.cwd ?? process.cwd();
			const path = event?.input?.path;
			if (WRITE_TOOLS.has(event?.toolName) && typeof path === "string") {
				const reason = checkEdit(path, cwd);
				return reason === null ? undefined : { block: true, reason };
			}
			const command = event?.input?.command;
			if (typeof command !== "string") return undefined;
			const reason = check(command, cwd);
			return reason === null ? undefined : { block: true, reason };
		} catch (e) {
			return { block: true, reason: `${NAME}: error interno del guard (${e instanceof Error ? e.message : String(e)}); bloqueo por seguridad. Avisá al orquestador.` };
		}
	});
}
