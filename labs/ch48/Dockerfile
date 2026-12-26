# 第48章：索引・検索・回答の三つのサービスで使うイメージ。埋め込みのモデルも入れる
FROM python:3.12-slim
RUN pip install --no-cache-dir torch==2.16.0+cpu \
  --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir sentence-transformers==6.3.0 \
  transformers==5.27.1 sentencepiece==0.2.3 "psycopg[binary,pool]==3.3.11" \
  confluent-kafka==2.16.2 fastapi==0.168.5 uvicorn==0.58.0 httpx==0.29.0
# 埋め込みのモデル（Apache-2.0）。版を固定して、イメージに入れる
RUN python -c "from huggingface_hub import snapshot_download as d; \
  d('cl-nagoya/ruri-v3-30m', local_dir='/model', \
    revision='24899e5de370b56d179604a007c0d727bf144504')"
RUN useradd --uid 1000 --create-home rag
ENV PYTHONPATH=/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENV HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false TZ=Asia/Tokyo
USER rag
