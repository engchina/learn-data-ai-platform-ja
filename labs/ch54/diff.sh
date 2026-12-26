#!/usr/bin/env bash
# 第54章：before/ から after/ への差分を、変えた後の行の番号を付けて出す
cd "$(dirname "$0")"
git diff --no-index --no-color -U1 before after | awk '
  /^(diff|index|---) /   { next }
  /^\+\+\+ /             { sub(/^.*after\//, ""); print "== " $0; n = 0; next }
  /^@@/                  { split($3, a, /[+,]/); if (n) print "   …"; n = a[2]; next }
  /^-/                   { print "     " $0; next }
                         { printf "%3d  %s\n", n++, $0 }'
