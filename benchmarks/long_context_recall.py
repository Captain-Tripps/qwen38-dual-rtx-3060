#!/usr/bin/env python3
"""Measure long-prompt prefill/decode speed and exact fact recall on llama.cpp."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import threading
import time
import urllib.request
from pathlib import Path

SYSTEM = (
    "You are an operations analyst. Treat the supplied report as evidence "
    "and copy identifiers and values exactly."
)
DEFAULT_SIZES = "4096,16384,32768,65536,98304,122880,129024"
TEMPLATES = [
    "At {time} UTC, the {component} group on {node} observed {metric} move from {old} to {new} {unit}. Operator {person} linked the change to {cause}; the next review was assigned to {team}.",
    "A review note for ticket {ticket} says {component} behaved {adjective} in {zone}. Load held near {load} requests per second, p95 delay reached {latency} ms, and retries counted {retries}; mitigation was {mitigation}.",
    "Field record {ticket}: during {window}, {component} crossed {threshold}, then returned to {after}. The explanation remains {uncertain}; engineers compared {artifact1} with {artifact2} before closing the incident.",
    "In {region}, a {system} test paired {backend1} against {backend2}. The measured {metric} was {value}; the operator preserved {result} for the morning report, with follow-up owned by {team}.",
    "An engineer in {zone} marked {component} as {adjective} after {cause}. The run sampled {load} requests per second for {duration}; median latency was {latency} ms and the recovery action was {mitigation}.",
]
WORDS = {
    "component": ["scheduler", "KV cache monitor", "batch planner", "request router", "CUDA allocator", "token sampler", "retrieval worker", "stream adapter", "attention kernel", "queue watcher", "model loader", "cache warmer"],
    "node": ["atlas-a", "atlas-b", "gpu-east", "gpu-west", "worker-03", "worker-11", "rack-c2", "rack-d4"],
    "metric": ["queue delay", "prefill rate", "cache hit ratio", "retry interval", "token latency", "page faults", "decode cadence", "buffer occupancy"],
    "unit": ["ms", "tokens/s", "percent", "MiB", "events/min"],
    "person": ["Mira", "Jon", "Sal", "Priya", "Evan", "Tess", "Noor", "Kai"],
    "cause": ["a rolling restart", "a stale shard map", "a thermal limit", "a burst of retries", "an allocator change", "a long prompt", "a missing index", "a delayed health check"],
    "team": ["runtime", "serving", "data", "platform", "inference", "reliability"],
    "ticket": ["INC-731", "OPS-284", "TRACE-91", "RUN-662", "CASE-508", "NOTE-117"],
    "adjective": ["stable", "noisy", "intermittent", "improved", "degraded", "inconclusive"],
    "zone": ["west-2", "north-1", "edge-c", "lab-4", "storage-b", "compute-7"],
    "mitigation": ["a staggered reload", "a smaller microbatch", "a cache flush", "a retry budget", "a pinned worker", "a queue cap"],
    "window": ["the first sampling interval", "the overnight replay", "the controlled canary", "the second rolling window", "the cold-start pass"],
    "uncertain": ["under review", "not independently confirmed", "consistent with older traces", "sensitive to prompt shape", "still being reproduced"],
    "artifact1": ["the request ledger", "a profiler capture", "the queue trace", "the nightly summary", "the allocator report"],
    "artifact2": ["a device timeline", "the model manifest", "a router snapshot", "the cache export", "a fresh replay"],
    "region": ["zone-c", "the west rack", "the staging pool", "the primary cluster", "the isolated lab"],
    "system": ["prefill", "decode", "routing", "memory pressure", "cache reuse", "batch scheduling"],
    "backend1": ["engine-4", "the previous build", "a clean worker", "the reference route"],
    "backend2": ["engine-7", "the canary build", "a warm worker", "the split route"],
    "result": ["a signed digest", "a short trace", "the raw counters", "the test manifest"],
}


def request(base_url: str, path: str, payload: dict, timeout: int = 120) -> dict:
    req = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=json.dumps(payload, separators=(",", ":")).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)


def metric_snapshot(base_url: str) -> dict[str, float]:
    with urllib.request.urlopen(base_url.rstrip("/") + "/metrics", timeout=10) as response:
        lines = response.read().decode().splitlines()
    names = ("llamacpp:requests_processing", "llamacpp:requests_deferred")
    return {
        name: float(next((line.split()[1] for line in lines if line.startswith(name + " ")), "0"))
        for name in names
    }


def check_idle(base_url: str) -> None:
    metrics = metric_snapshot(base_url)
    if any(metrics.values()):
        raise RuntimeError(f"server is busy; refusing to benchmark: {metrics}")


def tokenize(base_url: str, text: str) -> list[int]:
    return request(base_url, "/tokenize", {"content": text}, timeout=180)["tokens"]


def detokenize(base_url: str, tokens: list[int]) -> str:
    return request(base_url, "/detokenize", {"tokens": tokens}, timeout=180)["content"]


def make_event(rng: random.Random) -> str:
    fields = {key: rng.choice(values) for key, values in WORDS.items()}
    fields.update(
        time=f"{rng.randrange(24):02d}:{rng.randrange(60):02d}:{rng.randrange(60):02d}",
        old=f"{rng.uniform(0.2, 95):.3f}",
        new=f"{rng.uniform(0.2, 95):.3f}",
        load=f"{rng.uniform(0.5, 38):.2f}",
        latency=f"{rng.uniform(1, 900):.2f}",
        retries=rng.randrange(0, 37),
        threshold=f"{rng.uniform(10, 99):.2f}",
        after=f"{rng.uniform(0.1, 10):.3f}",
        value=f"{rng.uniform(0.1, 500):.3f}",
        duration=f"{rng.randrange(2, 90)} minutes",
    )
    return TEMPLATES[rng.randrange(len(TEMPLATES))].format(**fields)


def make_segment(base_url: str, budget: int, rng: random.Random) -> list[int]:
    if budget <= 0:
        return []
    count = max(20, int(budget / 32 * 1.35))
    lines = [make_event(rng) for _ in range(count)]
    tokens = tokenize(base_url, "\n".join(lines) + "\n")
    while len(tokens) < budget:
        lines.extend(make_event(rng) for _ in range(300))
        tokens = tokenize(base_url, "\n".join(lines) + "\n")
    return tokens[:budget]


def build_prompt(base_url: str, target: int, seed: int) -> tuple[str, list[dict], int]:
    rng = random.Random(seed + target)
    facts = [
        {
            "id": f"LC-{target}-{label}-{rng.randrange(10000, 99999)}",
            "queue_ms": f"{rng.uniform(0.1, 80):.3f}",
            "checksum": hashlib.sha1(f"{target}-{label}-atlas".encode()).hexdigest()[:10],
        }
        for label in ("EARLY", "MIDDLE", "LATE")
    ]
    anchor_tokens = [
        tokenize(
            base_url,
            f"\nRetained measurement: id={fact['id']}; queue_ms={fact['queue_ms']}; checksum={fact['checksum']}.\n",
        )
        for fact in facts
    ]
    suffix = (
        "\n\nRetrieval check: return one compact JSON object with keys early, middle, late. "
        "Each value must contain the exact id, queue_ms, and checksum for the corresponding "
        "retained measurement. Copy every value exactly. JSON only, no commentary."
    )
    suffix_tokens = tokenize(base_url, suffix)
    document_budget = target - 60 - len(suffix_tokens) - sum(map(len, anchor_tokens))
    if document_budget <= 0:
        raise ValueError("target size is too small")
    fractions = (0.04, 0.46, 0.46, 0.04)
    budgets = [int(document_budget * fraction) for fraction in fractions[:3]]
    budgets.append(document_budget - sum(budgets))
    tokens: list[int] = []
    for index, budget in enumerate(budgets):
        tokens.extend(make_segment(base_url, budget, rng))
        if index < 3:
            tokens.extend(anchor_tokens[index])
    tokens.extend(suffix_tokens)
    user_content = detokenize(base_url, tokens)
    return user_content, facts, len(tokenize(base_url, user_content))


def parse_answer(text: str):
    stripped = text.strip()
    fence = chr(96) * 3
    if stripped.startswith(fence):
        lines = stripped.splitlines()
        if lines and lines[0].startswith(fence):
            lines = lines[1:]
        if lines and lines[-1].startswith(fence):
            lines = lines[:-1]
        stripped = "\n".join(lines).strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        start, end = stripped.find("{"), stripped.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(stripped[start : end + 1])
            except json.JSONDecodeError:
                return None
        return None


def matches(actual, expected: dict) -> bool:
    if not isinstance(actual, dict):
        return False
    try:
        same_value = float(actual.get("queue_ms")) == float(expected["queue_ms"])
    except (TypeError, ValueError):
        return False
    return (
        actual.get("id") == expected["id"]
        and same_value
        and actual.get("checksum") == expected["checksum"]
    )


def save(path: Path, metadata: dict, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**metadata, "rows": rows}, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8080", help="llama.cpp server URL")
    parser.add_argument("--model", default="qwen3.8-27b")
    parser.add_argument("--profile", default="describe the active server flags")
    parser.add_argument("--context-length", type=int, default=131072)
    parser.add_argument("--sizes", default=DEFAULT_SIZES)
    parser.add_argument("--seed", type=int, default=20260926)
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--warmup-size", type=int, default=12000)
    parser.add_argument("--output", type=Path, default=Path("long-context-results.json"))
    args = parser.parse_args()
    sizes = [int(value) for value in args.sizes.split(",")]
    metadata = {
        "model": args.model,
        "profile": args.profile,
        "configured_context_tokens": args.context_length,
        "seed": args.seed,
        "sizes": sizes,
        "settings": {
            "temperature": 0,
            "cache_prompt": False,
            "max_tokens": args.max_tokens,
            "response_format": "json_object",
        },
    }
    rows: list[dict] = []
    check_idle(args.base_url)
    warmup, _, _ = build_prompt(args.base_url, args.warmup_size, args.seed)
    request(
        args.base_url,
        "/v1/chat/completions",
        {
            "model": args.model,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": warmup}],
            "max_tokens": args.max_tokens,
            "temperature": 0,
            "seed": args.seed,
            "cache_prompt": False,
            "response_format": {"type": "json_object"},
        },
        timeout=900,
    )
    for target in sizes:
        check_idle(args.base_url)
        user_content, facts, user_tokens = build_prompt(args.base_url, target, args.seed)
        check_idle(args.base_url)
        overlap = threading.Event()
        stop = threading.Event()

        def monitor() -> None:
            while not stop.wait(0.5):
                try:
                    current = metric_snapshot(args.base_url)
                    if current["llamacpp:requests_deferred"] > 0 or current["llamacpp:requests_processing"] > 1:
                        overlap.set()
                except Exception:
                    overlap.set()

        watcher = threading.Thread(target=monitor, daemon=True)
        watcher.start()
        payload = {
            "model": args.model,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user_content}],
            "max_tokens": args.max_tokens,
            "temperature": 0,
            "seed": args.seed,
            "cache_prompt": False,
            "response_format": {"type": "json_object"},
        }
        started = time.monotonic()
        try:
            data = request(args.base_url, "/v1/chat/completions", payload, timeout=900)
        finally:
            stop.set()
            watcher.join(timeout=2)
        wall = time.monotonic() - started
        text = data["choices"][0]["message"]["content"]
        parsed = parse_answer(text)
        expected = {fact["id"]: fact for fact in facts}
        recall = isinstance(parsed, dict) and all(
            matches(parsed.get(label.lower()), expected[facts[index]["id"]])
            for index, label in enumerate(("EARLY", "MIDDLE", "LATE"))
        )
        usage = data.get("usage", {})
        timings = data.get("timings", {})
        after = metric_snapshot(args.base_url)
        overlapped = overlap.is_set() or any(after.values())
        row = {
            "target_prompt_tokens": target,
            "user_content_tokens": user_tokens,
            "actual_prompt_tokens": timings.get("prompt_n", usage.get("prompt_tokens")),
            "prompt_tps": timings.get("prompt_per_second"),
            "generated_tokens": timings.get("predicted_n", usage.get("completion_tokens")),
            "generation_tps": timings.get("predicted_per_second"),
            "wall_seconds": round(wall, 3),
            "finish_reason": data["choices"][0].get("finish_reason"),
            "recall_3_of_3": bool(recall),
            "prompt_sha256": hashlib.sha256(user_content.encode()).hexdigest(),
            "output_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "overlap": overlapped,
            "facts": facts,
            "answer": parsed,
        }
        rows.append(row)
        save(args.output, metadata, rows)
        print(json.dumps(row, separators=(",", ":")), flush=True)
        if overlapped:
            raise SystemExit("overlapping request detected; sample marked invalid")
        if row["actual_prompt_tokens"] + row["generated_tokens"] > args.context_length:
            raise SystemExit("prompt plus output exceeded configured context")


if __name__ == "__main__":
    main()
