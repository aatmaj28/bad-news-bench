#!/usr/bin/env bash
# Fail if an API key is in any file git would commit, or anywhere in the git history.
cd "$(dirname "$0")/.." || exit 1
pattern='sk-(or|ant|proj)-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}'
if [ -f .env ]; then
  key=$(sed -n 's/^OPENROUTER_API_KEY=//p' .env | tr -d "\"' ")
  [ -n "$key" ] && pattern="$pattern|$key"
fi
bad=0
if git ls-files -co --exclude-standard -z | xargs -0 grep -lIE "$pattern" 2>/dev/null; then echo "Key found in a file."; bad=1; fi
if git rev-parse -q --verify HEAD >/dev/null && git log --all -p | grep -qE "$pattern"; then echo "Key found in the git history."; bad=1; fi
if git log --all --name-only --format= 2>/dev/null | grep -qx ".env"; then echo ".env is in the git history."; bad=1; fi
[ $bad = 0 ] && echo "No keys found."
exit $bad
