#!/usr/bin/env bash
# labs/ch04/prompts/ の指示を、別のディレクトリで動く Claude Code に渡す
#   labs/ch04/ask.sh <ディレクトリ> <指示の名前> [claude に足す引数…]
set -euo pipefail
prompt=$(cat "$(dirname "$0")/prompts/$2.md")
cd "$1"
exec claude -p "$prompt" "${@:3}" \
  --model sonnet \
  --setting-sources project \
  --permission-mode acceptEdits \
  --allowedTools "Bash(python3 *)" < /dev/null
