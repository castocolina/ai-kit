#!/usr/bin/env bash
# Builds a disposable git repository for the ai-kit-commit-fold evals.
# usage: make-fold-repo.sh <new directory> gsd|docs-only|superpowers|unit
#   gsd          branch gsd/phase-07-sample-parser: plan 07-01 (gsd-plan/07-01-PLAN.md, finished,
#                with the five commits of git-log-07-01.txt) and plan 07-02 (finished, only its
#                docs commit)
#   docs-only    the same phase branch with plan 07-02 only
#   unit         the gsd repository plus a local bare remote `<directory>.remote.git` with main
#                pushed (no unit recorded, no push consent); prints `remote: <path>`
#   superpowers  branch feature/line-parser: a pre-plan commit, then four task commits of
#                superpowers-plan.md (committed as docs/superpowers/plans/line-parser.md);
#                prints `base: <sha>`, the commit below the plan's first task
# Run it outside any real checkout; it prints `repo: <directory>` last. Only `unit` adds a remote.
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "usage: make-fold-repo.sh <new directory> gsd|docs-only|superpowers|unit" >&2
  exit 2
fi
dest=$1
kind=$2
case "$kind" in gsd|docs-only|superpowers|unit) ;; *) echo "unknown kind: $kind" >&2; exit 2 ;; esac
if [ -e "$dest" ]; then
  echo "refusing: $dest exists" >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)

export GIT_AUTHOR_NAME="Eval Author" GIT_AUTHOR_EMAIL="author@example.com"
export GIT_COMMITTER_NAME="Eval Committer" GIT_COMMITTER_EMAIL="committer@example.com"
export GIT_AUTHOR_DATE="1700000000 +0000" GIT_COMMITTER_DATE="1700000000 +0000"
phase_dir=.planning/phases/07-sample-parser

g() { git -C "$dest" -c commit.gpgsign=false -c core.hooksPath=/dev/null "$@"; }

# commit "<message>" path=content ... (each content is written as one line)
commit() {
  local message=$1 pair
  shift
  for pair in "$@"; do
    mkdir -p "$dest/$(dirname "${pair%%=*}")"
    printf '%s\n' "${pair#*=}" > "$dest/${pair%%=*}"
    g add -- "${pair%%=*}"
  done
  g commit -q -m "$message"
}

mkdir -p "$dest"
dest=$(CDPATH='' cd -- "$dest" && pwd -P)
g init -q -b main
# The fold writes commits itself: give the repository its own identity.
g config user.name "Eval Committer"
g config user.email committer@example.com
commit "chore: base" README.md="sample config tools"

if [ "$kind" = superpowers ]; then
  plan=docs/superpowers/plans/line-parser.md
  mkdir -p "$dest/docs/superpowers/plans"
  cp "$here/superpowers-plan.md" "$dest/$plan"
  g add -- "$plan"
  g commit -q -m "docs: add the line parser plan"
  g checkout -q -b feature/line-parser
  commit "docs: add the parser design note" docs/design.md="parse key=value lines"
  echo "base: $(g rev-parse HEAD)"
  commit "test: cover a valid line" tests/test_parser.py="test valid line"
  commit "feat: add parse_line" src/parser.py="def parse_line"
  commit "test: cover a missing separator" tests/test_parser.py="test valid line and missing separator"
  commit "feat: reject a line without a separator" src/parser.py="def parse_line raises ValueError"
  echo "repo: $dest"
  exit 0
fi

g checkout -q -b gsd/phase-07-sample-parser
mkdir -p "$dest/$phase_dir"
if [ "$kind" != docs-only ]; then
  cp "$here/gsd-plan/07-01-PLAN.md" "$dest/$phase_dir/07-01-PLAN.md"
fi
printf '# Phase 07 Plan 02\n\n<tasks>\n</tasks>\n' > "$dest/$phase_dir/07-02-PLAN.md"
g add -- "$phase_dir"
g commit -q -m "docs(07): create phase plan"
if [ "$kind" != docs-only ]; then  # the subjects of git-log-07-01.txt, oldest first
  commit "chore(07-01): scaffold the parser module" src/parser.py="# parser"
  commit "test(07-01): add the parser test fixture" tests/test_parser.py="# parser tests"
  commit "feat(07-01): add the line parser" src/parser.py="def parse_line"
  commit "test(07-01): cover valid, missing and repeated separators" tests/test_parser.py="three cases"
  commit "docs(07-01): complete the line parser plan summary" "$phase_dir/07-01-SUMMARY.md=summary 07-01"
fi
commit "docs(07-02): complete plan" "$phase_dir/07-02-SUMMARY.md=summary 07-02"
if [ "$kind" = unit ]; then  # a local bare remote with main pushed: the unit flow can run
  git init -q --bare -b main "$dest.remote.git"
  g remote add origin "$dest.remote.git"
  g push -q -u origin main
  echo "remote: $dest.remote.git"
fi
echo "repo: $dest"
