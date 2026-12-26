#!/usr/bin/env bash
# 第12章：labs/ch12/prompts/ の指示を、~/shiosai-tools で動く Claude Code に渡す（権限は第4章の ask.sh と同じ。git diff だけを足す）
#   labs/ch12/ask.sh <指示の名前>
set -euo pipefail
prompt=$(cat "$(dirname "$0")/prompts/$1.md")
cd ~/shiosai-tools
exec claude -p "$prompt" --model sonnet --setting-sources project --permission-mode acceptEdits \
  --allowedTools "Bash(python3 *)" "Bash(git diff *)" --disallowedTools 'Edit(/tests/**)' 'Edit(/SPEC*)' < /dev/null
