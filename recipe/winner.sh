#!/usr/bin/env bash
# Dual NVIDIA RTX 3060 12GB — Qwen3.8-27B winner (26 Sep 2026)
# llama.cpp 0.4.1-dev b29c606e2, Unsloth UD-Q4_K_XL, text-only 131k.
# Long-context winner: ngram-mod + MTP n=3, batch=2048, ubatch=512.
# No mmproj. Do not stack DFLASH2 on top of MTP (one --spec-type only).

set -euo pipefail

MODEL="${MODEL:-/path/to/Qwen3.8-27B-UD-Q4_K_XL.gguf}"
BIN="${BIN:-./llama-server}"

export GGML_CUDA_ALLREDUCE=internal

exec "$BIN" \
  --model "$MODEL" \
  --n-gpu-layers 99 \
  --split-mode tensor \
  --tensor-split 1,1 \
  --ctx-size 131072 \
  --cache-type-k q4_0 \
  --cache-type-v q4_0 \
  --parallel 1 \
  --flash-attn on \
  --reasoning off \
  --jinja \
  --load-mode mmap \
  --ubatch-size 512 \
  --batch-size 2048 \
  --spec-type ngram-mod,draft-mtp \
  --spec-draft-n-max 3 \
  --metrics
