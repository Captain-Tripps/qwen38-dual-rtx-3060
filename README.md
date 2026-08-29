# Qwen3.8-27B on dual RTX 3060 12GB

**Hardware: two NVIDIA GeForce RTX 3060 12GB cards (24GB combined, no NVLink).**

This is a public log of local llama.cpp tuning for **Qwen3.8-27B** (Unsloth `UD-Q4_K_XL`) on that exact GPU pair. Not a 1x3060 guide. Not a 4090 guide. Two Ampere 12GB cards on PCIe.

Current daily driver (29 Aug 2026):

- **57 tok/s code / 46 tok/s prose** decode
- llama.cpp **b10682**
- `--split-mode tensor --tensor-split 1,1 --spec-type draft-mtp --spec-draft-n-max 2`
- 64k context, q4_0 KV, **text-only** (no mmproj)
- ~9.8 GB VRAM per card

Copy-paste recipe: [`recipe/winner.sh`](recipe/winner.sh). Session log: [`results/`](results/).

Also locked on the same cards (29 Aug 2026): **Qwen3.6-35B-A3B** Unsloth `UD-Q4_K_XL`, **88k**, tensor + MTP, draft KV q4_0 — **129 tok/s code / 104 tok/s prose**, ~11.6 GB/card. Recipe: [`recipe/winner-35b-a3b.sh`](recipe/winner-35b-a3b.sh). 96k+MTP does not fit.

## Why tensor split, not DFLASH2

On two 12GB cards, the second GPU only helps decode if both cards work **every token**. Tensor split does that. Layer split pipelines layers, so one card sits idle.

DFLASH2 (Inco / z-lab block-diffusion draft, ~1.14GB Q4_K_M) is real and merged in llama.cpp **b10658+**. It still **cannot use `--split-mode tensor`** ([#27819](https://github.com/ggml-org/llama.cpp/issues/27819)). On layer split it lost to tensor+MTP, especially on prose.

Do not stack MTP and DFLASH2. llama.cpp takes one `--spec-type`.

## Latest A/B (29 Aug 2026, 64k, no vision)

Same prompts, thinking off, 256 max tokens. Metric: llama-server `timings.predicted_per_second`.

| Config | Code tok/s | Prose tok/s | VRAM (MiB) |
| --- | ---: | ---: | --- |
| b10413 tensor + MTP n=2 | 51.1 | 43.4 | 9825 + 9825 |
| **b10682 tensor + MTP n=2** | **57.0** | **45.5** | **9779 + 9779** |
| b10682 layer + DFLASH2 n=7 | 36.3 | 16.1 | 11601 + 9691 |

Earlier 147k numbers (23 Aug, b10413): layer+MTP 37.6/24.0 → tensor+MTP **44.8/35.3**. Most of the later jump is shorter context (64k, vision off). b10682 then added ~11% on code.

## Machine

| | |
| --- | --- |
| GPUs | 2× NVIDIA GeForce RTX 3060 12GB |
| Combined VRAM | 24 GB |
| NVLink | No |
| CPU | Intel Xeon E5-2690 v4 @ 2.60 GHz |
| RAM | 64 GB |
| OS | Ubuntu 24.04.4 LTS |
| Driver | 580.173.02 |
| Model | [unsloth/Qwen3.8-27B-GGUF](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) `Qwen3.8-27B-UD-Q4_K_XL.gguf` |

Full dump: [`hardware.json`](hardware.json). Prompts: [`prompts.md`](prompts.md).

## Reproduce

1. Two RTX 3060 12GB (or the same 24GB / no-NVLink topology).
2. llama.cpp CUDA build **b10682 or newer** (Ampere `sm_86`).
3. Unsloth `Qwen3.8-27B-UD-Q4_K_XL.gguf`.
4. Run [`recipe/winner.sh`](recipe/winner.sh). Set `MODEL` and `BIN`.
5. Hit `/v1/chat/completions` with the prompts in `prompts.md`.

Need `LD_LIBRARY_PATH` pointing at that build’s `bin/` if `libggml-*.so` is not on the default path.

## Localmaxxing

Draft speed-test payload and a GFM writeup live in [`localmaxxing/`](localmaxxing/). Hardware is tagged **2× RTX 3060**, `gpuCount: 2`, `vramGb: 12` (per-card, per their API).

Submitting to [localmaxxing.com](https://www.localmaxxing.com) needs your own API key (GitHub login → dashboard). The key does not belong in this repo. See [`localmaxxing/SUBMIT.md`](localmaxxing/SUBMIT.md).

These runs are **chat decode tok/s with native MTP**, not a vanilla `llama-bench` with speculation off. Say that when you post.

## Tracking progress

Add a new file under `results/` for each session. Do not edit old JSON. Update the table in this README and `CHANGELOG.md`.

## Out of scope

Homelab proxy config, hostnames, IPs, and secrets stay private. This repo is the recipe and the numbers.
