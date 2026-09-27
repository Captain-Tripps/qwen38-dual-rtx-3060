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

## Long-context draft (26 Sep 2026)

Prepared but **not submitted**: [`speed-test-131k.json`](speed-test-131k.json) and [`REPORT-131k.md`](REPORT-131k.md). It reports the workload-specific 42.70 output tok/s and 497.83 prefill tok/s means at 129,000 actual prompt tokens, with 131,072 configured context. The report explains the synthetic retrieval method and comparison limits. Keep this distinct from the older short-prompt leaderboard entry. `submit.py` fetches the current API agent context, validates with the dry-run endpoint, then submits only when run without `--dry-run-only`.

Dry-run checked 27 Sep 2026: schema is valid, but Localmaxxing marks this run **unverified** because the captured answer is 190 tokens (its verification minimum is 256), and the original capture lacks the required prompt hash/sample, full raw engine timing blob, and speculative draft/accepted-token counters. `submit.py --long-context` now refuses to publish this row while unverified unless `--submit-unverified` is explicitly supplied. Do not describe it as a verified leaderboard run.

## Repeat later

```powershell
$env:LOCALMAXXING_API_KEY = 'bhk_...'
python localmaxxing/submit.py --dry-run-only   # validate 27B payload
python localmaxxing/submit.py                  # dry-run, then speed-test + report
python localmaxxing/submit.py --35b --dry-run-only
python localmaxxing/submit.py --35b            # Qwen3.6-35B-A3B 88k row
python localmaxxing/submit.py --long-context --dry-run-only
python localmaxxing/submit.py --long-context   # only submits if verifier passes
# Explicitly allow the current unverified row only if you want that status:
python localmaxxing/submit.py --long-context --submit-unverified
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
