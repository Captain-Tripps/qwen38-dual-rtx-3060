# Changelog

## 2026-12-13

- Applied exercise: one prompt (verbatim in `exercises/elephant-habitat.md`) run end to end on Qwen4-35B-A3B abliterated UD-Q3_K_XL on a second dual-RTX-3060 box. **1,317,565 tokens** over **~2 h** of agent pipeline produced one self-contained HTML file: 8,534 voxels, 216,842 triangles, 727 fps synchronous capacity, 0 console errors. Record: `results/2026-12-13-elephant-habitat.json`.

## 2026-09-26

- Re-tested Qwen3.8-27B on llama.cpp 0.4.1-dev (`b29c606e2`) at a configured **131,072-token context**.
- Best tested profile: dual-GPU tensor split, q4_0 KV, ngram-mod + MTP n=3, batch 2048 / ubatch 512.
- Reached **129,000 prompt tokens** (98.42% of configured context): mean **497.8 prompt tok/s**, **42.7 output tok/s**, and 3/3 exact canary recall on both runs.
- Prompt-eval throughput fell 28.1% from 16.36k to 129k tokens. At 65.5k, ubatch 256 was ~6% slower than 512; MTP-only was effectively tied on prefill.
- Added the long-context result record and a reproducible synthetic-retrieval harness. Synthetic recall is not a general model-quality claim.

## 2026-08-29

- Locked **Qwen3.6-35B-A3B** at **88k** (90112): b10682 tensor + MTP, main and draft KV q4_0. **129.4 / 104.4** tok/s. 96k+MTP OOM; 96k without MTP loads.
- Side-built llama.cpp **b10682** (DFLASH2 merged since b10658).
- Fair A/B at **64k**, text-only, dual RTX 3060 12GB.
- Tensor + MTP: **51.1 → 57.0** code tok/s, **43.4 → 45.5** prose vs b10413.
- Official DFLASH2 + layer split: **36.3 / 16.1** tok/s. Still loses. Tensor+DFLASH2 still broken upstream.
- Production moved to b10682 tensor + MTP. Vision left off for VRAM.

## 2026-08-23

- First live sweep on two RTX 3060 12GB.
- Layer + MTP n=3 at 147k: 37.6 / 24.0 tok/s.
- Tensor + MTP n=2 at 147k: **44.8 / 35.3** tok/s. Became the daily driver.
- Lab DFLASH2 on PR #27342 (b10499), layer split, 32k: 39.9 / 20.4 tok/s. Lost to tensor+MTP.
