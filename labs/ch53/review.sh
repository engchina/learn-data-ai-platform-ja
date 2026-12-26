#!/usr/bin/env bash
# 第53章：設計文書と ADR を、AI に読ませて、質問を三つもらう。直させない
cd "$(dirname "$0")" || exit 1
claude -p "$(cat design.md adr-0007.md)

あなたは、この設計を承認する立場の、別のチームのエンジニアです。上の設計文書と ADR を読み、承認する前に聞きたいことを、大事な順に三つ、書いてください。
- 一つの質問は、二文まで。何の話か（文書の何節か）と、なぜ聞くのかを入れる
- 文書に答えが書いてあることは、聞かない
- ほめ言葉、まとめ、直し方の提案は、書かない" --model sonnet --setting-sources project --tools "" < /dev/null | fold -s -w 74
