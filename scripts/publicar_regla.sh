#!/usr/bin/env bash
set -euo pipefail
# Push one rule commit's text to the public copy BEFORE its analysis runs (owner, D159 "a").
#
#   scripts/publicar_regla.sh --ref SHA [--path FILE]... [--dry-run]
#
# GitHub records the push time of the public commit, which cannot be backdated: it proves the rule came first.
# 1. List the files the rule commit SHA touches (or only the --path ones). Deleted files are refused.
# 2. Drop the ones listed in scripts/no_publicar.txt (the list at SHA, else this checkout's). None left: exit 3.
# 3. Take the rule commit's diff of those files (not whole files: the rule branch may lag the public text) and scan
#    the added lines for private addresses, paths and keys (same pattern as publicar_copia.sh). Hit: exit 3.
# 4. Clone the public repo and apply that diff on top of its tree; nothing else changes. Does not apply: exit 3.
#    The resulting files are scanned again. No change: "nothing to publish".
# 5. Commit as the owner with the GitHub noreply address; the Spanish message names the private rule SHA.
#    Normal push, never a force push. Print "public: <sha>" to record in the PR body.
# The next scripts/publicar_copia.sh run puts the full tree on top; this commit stays in the history.
#
# Env: PUBLIC_REMOTE overrides the SSH URL (the tests use a local bare repo).
# Exit codes: 1 usage or unknown ref, 2 missing tool or list, 3 scan or sanitize failure.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

PUBLIC_REPO="GabrielRuizVarela/vaca-muerta-en-datos"
PUBLIC_REMOTE="${PUBLIC_REMOTE:-git@github.com:${PUBLIC_REPO}.git}"
AUTHOR_NAME="Gabriel Ruiz Varela"
AUTHOR_EMAIL="54688063+GabrielRuizVarela@users.noreply.github.com"
# Each bracket keeps the pattern from matching its own source line when this script is scanned.
SCAN_PATTERN='100\.[0-9]+\.[0-9]+\.[0-9]+|/home/v[g]|ts\.[n]et|BEGIN [A-Z ]*PRIVATE KEY|gh[p]_'

usage() {
  echo "Usage: scripts/publicar_regla.sh --ref SHA [--path FILE]... [--dry-run]" >&2
  exit 1
}

REF=""
DRY_RUN=0
PATHS=()
while [ "$#" -gt 0 ]; do
  case "$1" in
    --ref) [ "$#" -ge 2 ] || usage; REF="$2"; shift 2 ;;
    --path) [ "$#" -ge 2 ] || usage; PATHS+=("$2"); shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    *) usage ;;
  esac
done
[ -n "$REF" ] || usage

command -v git >/dev/null 2>&1 || { echo "Missing git." >&2; exit 2; }

if ! SHA="$(git -C "$ROOT" rev-parse --verify -q "$REF^{commit}")"; then
  echo "Unknown ref: $REF" >&2
  exit 1
fi
SHORT="$(git -C "$ROOT" rev-parse --short=7 "$SHA")"

# 1. The files the rule commit touches (first parent for a merge; --root for a first commit).
mapfile -t TOUCHED < <(git -C "$ROOT" diff-tree --no-commit-id -r --root -m --first-parent --name-status "$SHA")
FILES=()
for row in "${TOUCHED[@]}"; do
  status="${row%%$'\t'*}"
  file="${row##*$'\t'}"
  if [ "${#PATHS[@]}" -gt 0 ]; then
    keep=0
    for p in "${PATHS[@]}"; do [ "$p" = "$file" ] && keep=1; done
    [ "$keep" -eq 1 ] || continue
  fi
  case "$status" in
    D*) echo "Refusing: the rule commit deletes $file; a rule push only adds text." >&2; exit 3 ;;
  esac
  FILES+=("$file")
done
if [ "${#PATHS[@]}" -gt 0 ] && [ "${#FILES[@]}" -ne "${#PATHS[@]}" ]; then
  echo "Refusing: a --path is not touched by $SHORT." >&2
  exit 1
fi

# 2. The never-publish list, as it stands at SHA.
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
LIST="$WORK/no_publicar.txt"
if ! git -C "$ROOT" show "$SHA:scripts/no_publicar.txt" >"$LIST" 2>/dev/null; then
  [ -f "$ROOT/scripts/no_publicar.txt" ] || { echo "Missing scripts/no_publicar.txt." >&2; exit 2; }
  cp "$ROOT/scripts/no_publicar.txt" "$LIST"
fi
ENTRIES=()
while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in ''|'#'*) continue ;; esac
  case "$line" in /*|*..*) echo "Bad entry in no_publicar.txt: $line" >&2; exit 3 ;; esac
  ENTRIES+=("$line")
done < "$LIST"
[ "${#ENTRIES[@]}" -gt 0 ] || { echo "no_publicar.txt lists nothing." >&2; exit 3; }

listed() {
  local f="$1" e
  for e in "${ENTRIES[@]}"; do
    case "$e" in
      */) case "$f" in "$e"*) return 0 ;; esac ;;
      *) [ "$f" = "$e" ] && return 0 ;;
    esac
  done
  return 1
}

PUBLISH=()
for f in "${FILES[@]}"; do
  if listed "$f"; then
    echo "skip (no_publicar.txt): $f"
  else
    PUBLISH+=("$f")
  fi
done
[ "${#PUBLISH[@]}" -gt 0 ] || { echo "Refusing: $SHORT touches no publishable file." >&2; exit 3; }

# 3. The rule's diff (not whole files: the rule branch may be behind the public text). Scan what it adds.
PATCH="$WORK/regla.patch"
PARENT="$(git -C "$ROOT" rev-parse -q --verify "$SHA^" || git -C "$ROOT" hash-object -t tree /dev/null)"
git -C "$ROOT" diff --binary "$PARENT" "$SHA" -- "${PUBLISH[@]}" >"$PATCH"
HITS="$(grep -nE '^\+' "$PATCH" | grep -E "$SCAN_PATTERN" 2>&1)" && rc=0 || rc=$?
if [ "$rc" -ne 1 ]; then
  echo "Refusing: private patterns in the rule text, or the scan failed (rc=$rc) (patch line:text):" >&2
  echo "$HITS" >&2
  echo "Nothing was pushed." >&2
  exit 3
fi

# 4. Apply that diff on top of the public tree; nothing else changes.
PUB="$WORK/public"
git clone -q "$PUBLIC_REMOTE" "$PUB"
BRANCH="$(git -C "$PUB" symbolic-ref --short HEAD)"
if git -C "$PUB" apply --check --reverse --whitespace=nowarn "$PATCH" 2>/dev/null; then
  echo "nothing to publish (the rule text of $SHORT is already in the public copy)"
  exit 0
fi
if ! git -C "$PUB" apply --index --whitespace=nowarn "$PATCH"; then
  echo "Refusing: the rule diff of $SHORT does not apply to the public copy: publish the prior landing first, or it is an old rule already published with later edits." >&2
  exit 3
fi
# Same scan on the whole resulting files, as publicar_copia.sh would see them.
HITS="$(cd "$PUB" && grep -InE "$SCAN_PATTERN" -- "${PUBLISH[@]}" 2>&1)" && rc=0 || rc=$?
if [ "$rc" -ne 1 ]; then
  echo "Refusing: private patterns in the public rule files (rc=$rc):" >&2
  echo "$HITS" >&2
  exit 3
fi
if git -C "$PUB" diff --cached --quiet; then
  echo "nothing to publish"
  exit 0
fi

MSG="$WORK/msg.txt"
{
  echo "Regla fijada antes del análisis (commit privado $SHORT)"
  echo
  echo "Esta regla se publica antes de correr el análisis que la usa: la hora del push en GitHub"
  echo "muestra que la regla vino antes del resultado."
  echo
  echo "Commit privado de la regla: $SHA"
  echo "Archivos: ${PUBLISH[*]}"
} >"$MSG"

if [ "$DRY_RUN" -eq 1 ]; then
  echo "Dry run: would commit to $BRANCH of $PUBLIC_REMOTE, nothing pushed. Message:"
  sed 's/^/  /' "$MSG"
  echo "Changes:"
  git -C "$PUB" diff --cached --stat
  exit 0
fi

# 5. Commit as the owner with the noreply address, then a normal push.
git -C "$PUB" -c user.name="$AUTHOR_NAME" -c user.email="$AUTHOR_EMAIL" -c commit.gpgsign=false \
  commit -q -F "$MSG"
git -C "$PUB" push -q origin "HEAD:$BRANCH"
echo "public: $(git -C "$PUB" rev-parse HEAD)"
