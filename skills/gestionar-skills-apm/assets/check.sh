#!/bin/sh
# Audit deployed skills against apm.lock.yaml in a clean copy (never writes to the checkout).
set -eu
root=$(git rev-parse --show-toplevel)
origin_url=$(git -C "$root" remote get-url origin)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$root/apm.yml" "$root/apm.lock.yaml" "$tmp"/
cp -R "$root/.agents" "$tmp"/
[ -d "$root/.apm" ] && cp -R "$root/.apm" "$tmp"/
cd "$tmp"
git init -q
git remote add origin "$origin_url"
apm audit --ci
