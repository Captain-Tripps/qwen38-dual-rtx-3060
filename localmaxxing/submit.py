#!/usr/bin/env python3
"""Dry-run then submit Localmaxxing speed-test + GFM report. Reads LOCALMAXXING_API_KEY."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LMX = ROOT / "localmaxxing"
BASE = "https://www.localmaxxing.com"


def key() -> str:
    raw = os.environ.get("LOCALMAXXING_API_KEY", "").strip()
    if not raw:
        p = LMX / ".api-key"
        if p.exists():
            raw = p.read_text(encoding="utf-8").strip()
    if not raw.startswith("bhk_"):
        raise SystemExit("Set LOCALMAXXING_API_KEY or localmaxxing/.api-key")
    return raw


def post(path: str, payload: dict, token: str) -> tuple[int, object]:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        BASE + path,
        data=data,
        method="POST",
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/128.0.0.0 Safari/537.36"
            ),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode()
            parsed: object
            try:
                parsed = json.loads(body)
            except json.JSONDecodeError:
                parsed = body[:800]
            return resp.status, parsed
    except urllib.error.HTTPError as e:
        err = e.read().decode(errors="replace")
        try:
            parsed = json.loads(err)
        except json.JSONDecodeError:
            parsed = err[:1200]
        return e.code, parsed


def get_agent_context(token: str) -> dict:
    req = urllib.request.Request(
        BASE + "/api/agent-context",
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/json",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/128.0.0.0 Safari/537.36"
            ),
        },
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        body = json.loads(response.read().decode())
    if not isinstance(body, dict):
        raise SystemExit("Localmaxxing /api/agent-context returned an unexpected response")
    return body


def main() -> None:
    token = key()
    thirty_five = "--35b" in sys.argv
    long_context = "--long-context" in sys.argv
    if thirty_five and long_context:
        raise SystemExit("Choose only one profile: --35b or --long-context")
    if long_context:
        speed_name, report_name, meta_name = (
            "speed-test-131k.json",
            "REPORT-131k.md",
            "report-meta-131k.json",
        )
    elif thirty_five:
        speed_name, report_name, meta_name = (
            "speed-test-35b-a3b.json",
            "REPORT-35b-a3b.md",
            "report-meta-35b-a3b.json",
        )
    else:
        speed_name, report_name, meta_name = (
            "speed-test-code.json",
            "REPORT.md",
            "report-meta.json",
        )
    speed = json.loads((LMX / speed_name).read_text(encoding="utf-8"))
    # Catalog model page is Qwen/Qwen3.8-27B; keep Unsloth quant in the payload.
    if "--qwen-base" in sys.argv:
        speed["hfId"] = (
            "Qwen/Qwen3.6-35B-A3B" if thirty_five else "Qwen/Qwen3.8-27B"
        )

    agent_context = get_agent_context(token)
    print("Fetched Localmaxxing agent context; response fields:", ", ".join(sorted(agent_context)))
    print("payload", speed_name, "hfId", speed.get("hfId"))
    print("=== DRY-RUN speed-test ===")
    code, body = post("/api/speed-tests/dry-run", speed, token)
    print(code, json.dumps(body, indent=2)[:5000])
    if code >= 400 or (isinstance(body, dict) and body.get("valid") is False):
        raise SystemExit("dry-run failed")

    if "--dry-run-only" in sys.argv:
        return

    verification = body.get("verification") if isinstance(body, dict) else None
    if (
        long_context
        and isinstance(verification, dict)
        and not verification.get("verified", False)
        and "--submit-unverified" not in sys.argv
    ):
        issues = "; ".join(verification.get("issues", []))
        raise SystemExit(
            "Refusing to publish this long-context row as unverified. "
            "Complete the required capture fields, or explicitly pass "
            f"--submit-unverified. Verifier issues: {issues}"
        )

    print("=== SUBMIT speed-test ===")
    code, body = post("/api/speed-tests", speed, token)
    print(code, json.dumps(body, indent=2)[:3000])
    if code >= 400:
        raise SystemExit("speed-test submit failed")

    run_id = None
    if isinstance(body, dict):
        run_id = body.get("id") or (body.get("run") or {}).get("id")

    meta = json.loads((LMX / meta_name).read_text(encoding="utf-8"))
    meta["content"] = (LMX / report_name).read_text(encoding="utf-8")
    if run_id:
        meta["benchmarkRunIds"] = [run_id]

    hf = speed["hfId"]
    print("=== SUBMIT report to", hf, "===")
    code, body = post("/api/models/" + hf + "/reports", meta, token)
    print(code, json.dumps(body, indent=2)[:3000] if not isinstance(body, str) else body)


if __name__ == "__main__":
    main()
