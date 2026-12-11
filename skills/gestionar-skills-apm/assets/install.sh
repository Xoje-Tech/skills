#!/bin/sh
# Rebuild .agents/skills/ from apm.lock.yaml only when absent; otherwise just audit.
set -eu
root=$(git rev-parse --show-toplevel)
if [ -d "$root/.agents/skills" ]; then
  echo ".agents/skills/ exists: auditing instead of installing (drift is never fixed silently)."
  exec sh "$root/scripts/skills/check.sh"
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$root/apm.yml" "$root/apm.lock.yaml" "$tmp"/
[ -d "$root/.apm" ] && cp -R "$root/.apm" "$tmp"/
(cd "$tmp" && git init -q && apm install --frozen --no-trust-bin)
mkdir -p "$root/.agents"
cp -R "$tmp/.agents/skills" "$root/.agents/skills"
