# Results log

Append a new JSON file per session. Do not rewrite old files.

| File | Date | Headline |
| --- | --- | --- |
| [2026-08-23-147k.json](2026-08-23-147k.json) | 23 Aug 2026 | Tensor+MTP 44.8 / 35.3 tok/s at 147k on b10413 |
| [2026-08-29-64k.json](2026-08-29-64k.json) | 29 Aug 2026 | Tensor+MTP 57.0 / 45.5 tok/s at 64k on b10682 |
| [2026-08-29-35b-a3b-88k.json](2026-08-29-35b-a3b-88k.json) | 29 Aug 2026 | Qwen3.6-35B-A3B tensor+MTP 129.4 / 104.4 tok/s at 88k |
| [2026-09-26-131k-context.json](2026-09-26-131k-context.json) | 26 Sep 2026 | Qwen3.8-27B: 129k synthetic prompt, 497.8 prefill / 42.7 decode tok/s mean; 3/3 canaries twice |
| [2026-12-13-elephant-habitat.json](2026-12-13-elephant-habitat.json) | 13 Dec 2026 | Applied exercise: Qwen4-35B-A3B abliterated, 1,317,565 tokens over ~2 h, one working HTML file |

Filename: `YYYY-MM-DD-<short-id>.json`. Keep hardware as **2x RTX 3060 12GB** in every record.
