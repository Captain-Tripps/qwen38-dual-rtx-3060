# Changelog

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
