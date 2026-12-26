#!/usr/bin/env bash
# 第54章：labs/ch54/prompts/ の指示を、別のディレクトリーで動く Claude Code に渡す
#   labs/ch54/ask.sh review      ~/shiosai-review で、差分を読むだけ
#   labs/ch54/ask.sh implement   ~/shiosai-daily で、実装する
set -euo pipefail
prompt=$(cat "$(dirname "$0")/prompts/$1.md")
case $1 in
  review)    cd ~/shiosai-review
             rule=(--allowedTools "Bash(git diff *)" "Bash(git show *)" "Bash(git log *)" --disallowedTools Edit Write) ;;
  implement) cd ~/shiosai-daily
             rule=(--permission-mode acceptEdits --allowedTools "Bash(python3 *)" "Bash(git diff *)") ;;
esac
exec claude -p "$prompt" --model sonnet --setting-sources project "${rule[@]}" < /dev/null
