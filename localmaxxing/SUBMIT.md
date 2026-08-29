# Submit to localmaxxing.com

Do **not** commit API keys. Create one after GitHub login: [localmaxxing.com](https://www.localmaxxing.com) → dashboard.

Posted 29 Aug 2026 (status `APPROVED`):

- Speed test `cmtejxs5b0014n0018r2he4nh` — 56.97 tok/s out, 2× RTX 3060 12GB
- Report `cmtejxsfx0017n001rwcqcy9k` on [unsloth/Qwen3.8-27B-GGUF](https://www.localmaxxing.com/en/models/unsloth/Qwen3.8-27B-GGUF)
- Profile: [Captain-Tripps](https://www.localmaxxing.com/en/user/Captain-Tripps)

Posted 29 Aug 2026, Qwen3.6-35B-A3B 88k (status `APPROVED`):

- Speed test `cmteqha6p0034n0016to5zgpe` — 129.43 tok/s out, 2× RTX 3060 12GB, ctx 90112
- Report `cmteqhagf0037n001gxswyf2g` on [unsloth/Qwen3.6-35B-A3B-GGUF](https://www.localmaxxing.com/en/models/unsloth/Qwen3.6-35B-A3B-GGUF)
- Payload: [`speed-test-35b-a3b.json`](speed-test-35b-a3b.json) / [`REPORT-35b-a3b.md`](REPORT-35b-a3b.md)

## Repeat later

```powershell
$env:LOCALMAXXING_API_KEY = 'bhk_...'
python localmaxxing/submit.py --dry-run-only   # validate 27B payload
python localmaxxing/submit.py                  # dry-run, then speed-test + report
python localmaxxing/submit.py --35b --dry-run-only
python localmaxxing/submit.py --35b            # Qwen3.6-35B-A3B 88k row
```

Python’s default User-Agent is blocked by Cloudflare (403 / Error 1010). `submit.py` sends a browser UA. Rate limit is one speed-test write per minute.

## 1. Speed test (leaderboard)

Payload: [`speed-test-code.json`](speed-test-code.json)

- `gpuName`: `RTX 3060`
- `gpuCount`: **2**
- `vramGb`: **12** (per card, not 24)
- `tokSOut`: **56.97** (29 Aug code decode, b10682 tensor+MTP)

Dry-run first:

```bash
export LOCALMAXXING_API_KEY='bhk_...'
curl -X POST https://www.localmaxxing.com/api/speed-tests/dry-run \
  -H "Authorization: Bearer $LOCALMAXXING_API_KEY" \
  -H "Content-Type: application/json" \
  -d @localmaxxing/speed-test-code.json
```

If `valid` is true:

```bash
curl -X POST https://www.localmaxxing.com/api/speed-tests \
  -H "Authorization: Bearer $LOCALMAXXING_API_KEY" \
  -H "Content-Type: application/json" \
  -d @localmaxxing/speed-test-code.json
```

Optional: a second submit with `tokSOut: 45.5` and notes that it is the prose prompt. Rate limit is one write per minute.

Official CLI: [LottoLottoLotto/localmaxxing-cli](https://github.com/LottoLottoLotto/localmaxxing-cli). Prefer their harness if you want a number that matches other leaderboard rows exactly. This repo’s 57 tok/s is **chat + MTP**, which is the setup we actually serve.

## 2. Model report (writeup)

GFM body: [`REPORT.md`](REPORT.md)

API docs example:

```bash
# After you have a key. Replace with the live model slug if the catalog name differs.
curl -X POST "https://www.localmaxxing.com/api/models/unsloth/Qwen3.8-27B-GGUF/reports" \
  -H "Authorization: Bearer $LOCALMAXXING_API_KEY" \
  -H "Content-Type: application/json" \
  -d @localmaxxing/report-request.json
```

Build the JSON body from the GFM file (PowerShell-friendly):

```bash
python3 -c "import json,pathlib; meta=json.loads(pathlib.Path('localmaxxing/report-meta.json').read_text()); meta['content']=pathlib.Path('localmaxxing/REPORT.md').read_text(); pathlib.Path('/tmp/lmx-report.json').write_text(json.dumps(meta))"
```

Or paste [`REPORT.md`](REPORT.md) in the site’s report studio. Title should say **dual RTX 3060 12GB**. Meta-only fields: [`report-meta.json`](report-meta.json).

Docs: https://www.localmaxxing.com/en/api-docs
