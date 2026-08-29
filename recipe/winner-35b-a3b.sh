#!/usr/bin/env bash
# Dual NVIDIA RTX 3060 12GB — Qwen3.6-35B-A3B winner (29 Aug 2026)
# llama.cpp b10682, Unsloth UD-Q4_K_XL, 88k (90112), native MTP.
# Main KV and MTP draft KV both q4_0. 96k + MTP does not fit on 2x12GB.

set -euo pipefail

MODEL="${MODEL:-/path/to/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf}"
BIN="${BIN:-./llama-server}"

export GGML_CUDA_ALLREDUCE=internal

exec "$BIN" \
  --model "$MODEL" \
  --n-gpu-layers 99 \
  --split-mode tensor \
  --tensor-split 1,1 \
  --ctx-size 90112 \
  --cache-type-k q4_0 \
  --cache-type-v q4_0 \
  --cache-type-k-draft q4_0 \
  --cache-type-v-draft q4_0 \
  --parallel 1 \
  --flash-attn on \
  --reasoning off \
  --jinja \
  --load-mode mmap \
  --ubatch-size 256 \
  --batch-size 2048 \
  --spec-type draft-mtp \
  --spec-draft-n-max 2
