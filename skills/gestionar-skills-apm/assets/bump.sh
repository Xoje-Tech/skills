#!/bin/sh
# Bump every Xoje-Tech/skills pin in apm.yml to the tip of its main branch.
# Installs in a clean temp dir, audits there, and copies back only apm.yml, apm.lock.yaml
# and the bumped skills. Fails if any other deployed skill would change.
# Prints "skills-bump: up to date" or "skills-bump: <old> -> <new>"; under GitHub Actions
# it also writes bumped/from/to to $GITHUB_OUTPUT.
# Env: SKILLS_REPO (default Xoje-Tech/skills), SKILLS_REF (default main),
#      SKILLS_REMOTE (default https://github.com/$SKILLS_REPO, any git URL or path).
set -eu
repo=${SKILLS_REPO:-Xoje-Tech/skills}
ref=${SKILLS_REF:-main}
remote=${SKILLS_REMOTE:-https://github.com/$repo}
root=$(git rev-parse --show-toplevel)
cd "$root"

out() { [ -n "${GITHUB_OUTPUT:-}" ] && echo "$1" >>"$GITHUB_OUTPUT"; return 0; }

new=$(GIT_TERMINAL_PROMPT=0 git ls-remote "$remote" "refs/heads/$ref" | cut -f1)
case "$new" in
[0-9a-f]*) [ ${#new} -eq 40 ] || { echo "skills-bump: bad SHA for $repo $ref: $new" >&2; exit 1; } ;;
*) echo "skills-bump: cannot resolve $repo $ref" >&2; exit 1 ;;
esac

pin_re="$repo/[^#[:space:]]+#[0-9a-f]{40}"
old=$(grep -oE "$pin_re" apm.yml | sed 's/.*#//' | sort -u | tr '\n' ' ' | sed 's/ $//')
if [ -z "$old" ]; then
  echo "skills-bump: apm.yml has no $repo pins"
  out bumped=false
  exit 0
fi
if [ "$old" = "$new" ]; then
  echo "skills-bump: up to date ($new)"
  out bumped=false
  exit 0
fi

# Skills that come from $repo: the last path segment of each pinned dependency.
names=$(grep -oE "$pin_re" apm.yml | sed 's/#.*//; s|.*/||' | sort -u)

tmp=$(mktemp -d)
trap 'rm -rf "${tmp:?}"' EXIT
cp apm.lock.yaml "$tmp"/
[ -d .apm ] && cp -R .apm "$tmp"/
sed -E "s|($repo/[^#[:space:]]+)#[0-9a-f]{40}|\\1#$new|" apm.yml >"$tmp/apm.yml"
origin_url=$(git remote get-url origin 2>/dev/null || true)
(
  cd "$tmp"
  git init -q
  [ -n "$origin_url" ] && git remote add origin "$origin_url"
  apm install --no-trust-bin
  apm audit --ci
)

# Every deployed skill that is not from $repo must stay byte for byte identical.
if [ -d .agents/skills ]; then
  for dir in .agents/skills/*/; do
    name=$(basename "$dir")
    printf '%s\n' "$names" | grep -qx "$name" && continue
    if [ -d "$tmp/.agents/skills/$name" ] && ! diff -r "$dir" "$tmp/.agents/skills/$name" >/dev/null; then
      echo "skills-bump: $name changed although it is not from $repo; stopping" >&2
      exit 1
    fi
  done
fi

mkdir -p .agents/skills
for name in $names; do
  rm -rf ".agents/skills/${name:?}"
  if [ -d "$tmp/.agents/skills/$name" ]; then
    cp -R "$tmp/.agents/skills/$name" ".agents/skills/$name"
  else
    echo "skills-bump: warning: $name is pinned but $repo $ref does not deploy it" >&2
  fi
done
cp "$tmp/apm.yml" "$tmp/apm.lock.yaml" .

echo "skills-bump: $old -> $new"
out bumped=true
out "from=$old"
out "to=$new"
