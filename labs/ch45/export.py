"""第45章：PyTorch のモデルを ONNX に変え、Triton のモデル置き場を作る。export.py cpu,cpu4 または export.py gpu,trt,flag16,half

    置き場は ~/shiosai-ml/serving/repo。モデルごとに、設定 config.pbtxt と、版の番号のフォルダー 1/ を置く
"""
import logging
import sys
import warnings
from pathlib import Path

import onnx
import torch
from onnxconverter_common import float16

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)
D = Path.home() / "shiosai-ml/serving"

CPU = "instance_group { kind: KIND_CPU count: 1 }"
GPU = "instance_group { kind: KIND_GPU count: 1 }"
TRT = GPU + """
optimization { execution_accelerators { gpu_execution_accelerator: [ {
  name: "tensorrt"
  parameters { key: "precision_mode" value: "%s" }
  parameters { key: "trt_engine_cache_enable" value: "1" }
  parameters { key: "trt_engine_cache_path" value: "/cache" }
} ] } }"""
FOUR = CPU + """
parameters { key: "intra_op_thread_count" value: { string_value: "4" } }"""
KINDS = {"cpu": CPU, "cpu4": FOUR, "gpu": GPU, "trt": TRT % "FP32", "flag16": TRT % "FP16",
         "half": TRT % "FP32"}             # half は、モデルそのものを 16 ビットに変えて置く
CONFIG = """backend: "onnxruntime"
max_batch_size: 1024
input { name: "x" data_type: TYPE_FP32 dims: [ 16 ] }
output { name: "p" data_type: TYPE_FP32 dims: [ 1 ] }
%s
%s
"""
WAIT = "dynamic_batching { max_queue_delay_microseconds: %d }"


class Column(torch.nn.Module):
    """答えを、1 列の表にする。Triton は、まとめた答えを、行の数で切り分ける"""

    def __init__(self, scorer):
        super().__init__()
        self.scorer = scorer

    def forward(self, x):
        return self.scorer(x).unsqueeze(-1)


def place(name, source, kind, batching=""):
    folder = D / "repo" / name
    (folder / "1").mkdir(parents=True, exist_ok=True)
    if kind == "half":                      # 重みと計算を 16 ビットに。入口と出口は 32 ビットのまま
        onnx.save(float16.convert_float_to_float16(onnx.load(D / f"{source}.onnx"), keep_io_types=True), folder / "1/model.onnx")
    else:
        (folder / "1/model.onnx").write_bytes((D / f"{source}.onnx").read_bytes())
    (folder / "config.pbtxt").write_text(CONFIG % (KINDS[kind], batching))


for source in ("small", "large"):
    net = Column(torch.export.load(D / f"{source}.pt2").module())
    torch.onnx.export(net, (torch.zeros(2, 16),), D / f"{source}.onnx", input_names=["x"], output_names=["p"],
                      dynamic_shapes={"x": {0: torch.export.Dim("rows", max=1024)}}, external_data=False, verbose=False)
    print(f"{source:<6} 重み {sum(p.numel() for p in net.parameters()):>9,} 個  ONNX {(D / f'{source}.onnx').stat().st_size:>10,} バイト")
    for kind in sys.argv[1].split(","):
        place(f"{source}-{kind}", source, kind)
for kind in {"cpu4", "trt"} & set(sys.argv[1].split(",")):      # まとめて処理する設定。Step 3 で使う
    for wait in (0, 500, 2000):
        place(f"large-{kind}-wait{wait}", "large", kind, WAIT % wait)
print("モデル置き場：", *sorted(p.name for p in (D / "repo").iterdir()))
