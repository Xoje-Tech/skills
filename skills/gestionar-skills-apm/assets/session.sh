#!/bin/sh
# Session-start skills check, called from the worktree setup hook.
# 1. Installs .agents/skills/ from the frozen lock when absent, otherwise audits it (install.sh).
# 2. Warns when the Xoje-Tech/skills pin in apm.yml is behind the tip of main.
# Never fails the session: every problem is a "skills-session: warning:" line and exit is 0.
# Env: SKILLS_SESSION_TIMEOUT (seconds for install/audit, default 300),
#      SKILLS_REMOTE_TIMEOUT (seconds for the pin lookup, default 15),
#      SKILLS_REPO, SKILLS_REF, SKILLS_REMOTE (as in bump.sh).
set -u
dir=$(cd "$(dirname "$0")" && pwd)
repo=${SKILLS_REPO:-Xoje-Tech/skills}
ref=${SKILLS_REF:-main}
remote=${SKILLS_REMOTE:-https://github.com/$repo}
export GIT_TERMINAL_PROMPT=0

warn() { echo "skills-session: warning: $*" >&2; }

# Run "$@" with a time limit in seconds ($1); returns 124 on timeout. Portable (no timeout(1)).
# The command runs in its own process group so the timeout also stops its children (apm, git).
limited() {
  secs=$1
  shift
  set -m
  "$@" &
  pid=$!
  set +m
  (sleep "$secs" && kill -TERM -- "-$pid") >/dev/null 2>&1 &
  watcher=$!
  wait "$pid"
  rc=$?
  if kill "$watcher" 2>/dev/null; then
    wait "$watcher" 2>/dev/null
    return "$rc"
  fi
  return 124
}

root=$(git rev-parse --show-toplevel 2>/dev/null) || { warn "not inside a git checkout"; exit 0; }
cd "$root" || exit 0

if ! command -v apm >/dev/null 2>&1; then
  warn "apm not on PATH; skills not installed or audited (version: $(cat .apm-version 2>/dev/null || echo unknown))"
else
  limited "${SKILLS_SESSION_TIMEOUT:-300}" sh "$dir/install.sh"
  case $? in
  0) echo "skills-session: skills installed and audited" ;;
  124) warn "install/audit timed out after ${SKILLS_SESSION_TIMEOUT:-300}s (no network?)" ;;
  *) warn "install/audit failed (see output above); run skills:check before trusting the skills" ;;
  esac
fi

pins=$(grep -oE "$repo/[^#[:space:]]+#[0-9a-f]{40}" apm.yml 2>/dev/null | sed 's/.*#//' | sort -u)
[ -n "$pins" ] || exit 0
tip=$(limited "${SKILLS_REMOTE_TIMEOUT:-15}" git ls-remote "$remote" "refs/heads/$ref" 2>/dev/null | cut -f1)
if [ -z "$tip" ]; then
  warn "cannot reach $repo; pin freshness not checked"
elif [ "$pins" != "$tip" ]; then
  warn "$repo pin is behind $ref ($(echo "$pins" | cut -c1-7 | tr '\n' ' ')-> $(echo "$tip" | cut -c1-7)); the skills-bump workflow will propose it, or run scripts/skills/bump.sh"
else
  echo "skills-session: $repo pin is current"
fi
exit 0
