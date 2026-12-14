# Qwen3.8-27B on dual RTX 3060 12GB

**Hardware: two NVIDIA GeForce RTX 3060 12GB cards (24GB combined, no NVLink).**

This is a public log of local llama.cpp tuning for **Qwen3.8-27B** (Unsloth `UD-Q4_K_XL`) on that exact GPU pair. Not a 1x3060 guide. Not a 4090 guide. Two Ampere 12GB cards on PCIe.

Current daily driver (26 Sep 2026):

- **42.7 output tok/s** while retrieving facts from a 129,000-token prompt; **497.8 prompt-eval tok/s**
- llama.cpp **0.4.1-dev**, commit `b29c606e2`
- `--split-mode tensor --tensor-split 1,1 --spec-type ngram-mod,draft-mtp --spec-draft-n-max 3`
- 131,072-token configured context, q4_0 KV, **text-only** (no mmproj)
- ~11.1 GB (about 10.9 GiB) VRAM per card

The largest tested prompt was 129,000 tokens (98.42% of configured context), plus a 190-token answer. Both near-limit runs returned all three exact canary facts and had identical prompt/output hashes. See the [long-context report](results/2026-09-26-131k-context.json) and [reproduction harness](benchmarks/long_context_recall.py).

Copy-paste recipe: [`recipe/winner.sh`](recipe/winner.sh). Session log: [`results/`](results/).

Also locked on the same cards (29 Aug 2026): **Qwen3.6-35B-A3B** Unsloth `UD-Q4_K_XL`, **88k**, tensor + MTP, draft KV q4_0 — **129 tok/s code / 104 tok/s prose**, ~11.6 GB/card. Recipe: [`recipe/winner-35b-a3b.sh`](recipe/winner-35b-a3b.sh). 96k+MTP does not fit.

## Why tensor split, not DFLASH2

On two 12GB cards, the second GPU only helps decode if both cards work **every token**. Tensor split does that. Layer split pipelines layers, so one card sits idle.

DFLASH2 (Inco / z-lab block-diffusion draft, ~1.14GB Q4_K_M) is real and merged in llama.cpp **b10658+**. It still **cannot use `--split-mode tensor`** ([#27819](https://github.com/ggml-org/llama.cpp/issues/27819)). On layer split it lost to tensor+MTP, especially on prose.

Do not stack MTP and DFLASH2. llama.cpp takes one `--spec-type`.

## Long-context prefill and recall (26 Sep 2026)

Synthetic operations notes with exact facts placed early, in the middle, and near the end. Each row is one run; the 129k point was repeated twice. `prompt tok/s` and `output tok/s` are separate llama-server timing fields.

| Actual prompt tokens | Prompt tok/s | Output tok/s | Wall time | Exact recall |
| ---: | ---: | ---: | ---: | :---: |
| 4,072 | 664.95 | 77.53 | 10.6 s | 3/3 |
| 16,360 | 692.61 | 62.52 | 27.2 s | 3/3 |
| 32,743 | 652.35 | 57.02 | 57.4 s | 3/3 |
| 65,510 | 594.79 | 52.81 | 114.7 s | 3/3 |
| 98,280 | 537.50 | 45.09 | 188.6 s | 3/3 |
| 122,855 | 503.28 | 43.85 | 251.9 s | 3/3 |
| 129,000 | 497.83 mean (2 runs) | 42.70 mean | 264.6 s mean | 3/3 both |

From 16.36k to 129k, prompt-eval throughput declined **28.1%**. All tested prompts completed without overlap or truncation. The test uses deterministic synthetic retrieval prompts, so recall here is a reproducibility check rather than a broad quality evaluation. The 65.5k profile comparison found MTP-only essentially tied on prefill; reducing ubatch from 512 to 256 was about 6% slower and saved ~220 MiB/card. Keep the current ngram+MTP3, ubatch-512 profile for this workload. Full details and limitations are in the result JSON.

## Applied exercise: one prompt, one habitat (13 Dec 2026)

Qwen4-35B-A3B abliterated UD-Q3_K_XL on a second dual-RTX-3060 box, thinking on. One prompt in, one self-contained HTML file out: **8,534 voxels, 727 fps synchronous capacity, 0 console errors**, at **1,317,565 tokens** over **~2 h** of agent pipeline. Writeup and the artifact: [`exercises/elephant-habitat.md`](exercises/elephant-habitat.md).

## Historical A/B (29 Aug 2026, 64k, no vision)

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

For the synthetic long-context sweep, keep the server idle and run:

```bash
python3 benchmarks/long_context_recall.py \
  --base-url http://127.0.0.1:8080 \
  --context-length 131072 \
  --sizes 4096,16384,32768,65536,98304,122880,129024 \
  --output results/long-context-results.json
```

The harness refuses to start if llama-server reports active/deferred requests, monitors for overlap during each sample, and writes results after every completed size. It needs the server’s metrics endpoint enabled.

## Localmaxxing

Draft speed-test payload and a GFM writeup live in [`localmaxxing/`](localmaxxing/). Hardware is tagged **2× RTX 3060**, `gpuCount: 2`, `vramGb: 12` (per-card, per their API).

Submitting to [localmaxxing.com](https://www.localmaxxing.com) needs your own API key (GitHub login → dashboard). The key does not belong in this repo. The long-context submission is drafted separately in [`localmaxxing/REPORT-131k.md`](localmaxxing/REPORT-131k.md) and [`localmaxxing/speed-test-131k.json`](localmaxxing/speed-test-131k.json). Its schema dry-run passed, but the site's verifier flags this capture as unverified; see [`localmaxxing/SUBMIT.md`](localmaxxing/SUBMIT.md) for the missing evidence.

These runs are **chat decode tok/s with native MTP**, not a vanilla `llama-bench` with speculation off. Say that when you post.

## Tracking progress

Add a new file under `results/` for each session. Do not edit old JSON. Update the table in this README and `CHANGELOG.md`.

## Out of scope

Homelab proxy config, hostnames, IPs, and secrets stay private. This repo is the recipe and the numbers.
