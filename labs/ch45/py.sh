#!/usr/bin/env bash
# 第45章の Python を、決めた版の部品で動かす。例：labs/ch45/py.sh labs/ch45/export.py cpu
exec uv run -q --python 3.12 --index https://download.pytorch.org/whl/cpu --with torch==2.16.0+cpu --with onnx --with onnxscript --with onnxconverter-common --with numpy==2.5.5 --with pyarrow==26.0.1 --with duckdb==2.0.1 --with scikit-learn==1.10.0 python "$@"
