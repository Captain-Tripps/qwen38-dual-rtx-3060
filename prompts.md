# Bench prompts

Same two prompts for every A/B in this repo. Thinking off.
`max_tokens=256`, `temperature=1`, OpenAI-compatible `/v1/chat/completions`.

## Warmup

```
Reply with the single word: pong
```

`max_tokens=16`. Discard for speed. Used only to load the model.

## Code

```
Write a Python function that implements a minimal hash table with set/get/delete. No comments. Code only.
```

## Prose

```
Explain how speculative decoding works in two short paragraphs.
```

Headline **tok/s** is `timings.predicted_per_second` from llama-server (decode only). Prefill on these short prompts is not a useful leaderboard number.
