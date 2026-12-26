#!/usr/bin/env bash
# 第53章：文書に要る項目と、1 ページの説明の言葉を確かめる
cd "$(dirname "$0")/../.." || exit 1
python3 labs/ch53/check_docs.py
