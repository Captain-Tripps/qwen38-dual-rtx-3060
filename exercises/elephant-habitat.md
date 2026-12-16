# Exercise: one prompt, one habitat

Not an A/B. An applied run: one prompt goes in, one working file comes out, and the number that matters is whether the file works when you open it.

Date: 13 Dec 2026. A second dual-RTX-3060 box, not the machine in the main table: same GPU pair, different CPU and RAM.

## The prompt

Verbatim, unedited. The odd opening is from the source message.

```text
a detailed Please create one self-contained HTML file with Three.js from cdnjs showing an elephant rehabilitation habitat.

A broad sheltered yard connects water, shade, and feeding areas through accessible paths. Use the elephant's scale and movement clearance to guide the layout around the structures.

Render it as a deliberate 3D voxel model built from visible cubic blocks, with clear depth, readable silhouettes, and solid spatial relationships.
```

## Machine

| | |
| --- | --- |
| GPUs | 2x NVIDIA GeForce RTX 3060 12GB |
| Topology | PCIe, no NVLink |
| CPU | AMD Ryzen 7 9700X (8 cores, 16 threads) |
| RAM | 32 GB |
| OS | Ubuntu 24.04.5 LTS |
| Driver | 580.196.11 |

## Model and engine

| | |
| --- | --- |
| Model | Qwen4-35B-A3B abliterated (SC117), UD-Q3_K_XL dynamic 3-bit, 2-shard GGUF |
| Engine | llama.cpp master `d264076`, llama-server |
| Context | 131,072 tokens, q4_0 KV, flash-attn on |
| Split | tensor 1,1; batch 2048, ubatch 512 |
| Reasoning | on, budget 2048 |
| Spec | draft-mtp + ngram-mod, n=2 |
| Sampling | temp 1.0, top-p 0.95, top-k 20, min-p 0 |

## What it cost

| Metric | Value |
| --- | ---: |
| Input tokens | 926,715 |
| Output tokens | 390,850 |
| Total tokens | **1,317,565** |
| Cache reads | ~20.7M |
| Wall time | ~2 h, brief to final commit |

Token counts are from the agent session database, not server timings. They cover the whole session: planning, task briefs, probe runs, screenshots, fixes. This was not one generation.

## What shipped

One self-contained file, [`elephant-habitat.html`](elephant-habitat.html): Three.js 0.187.0 pinned from cdnjs, no build step.

- **8,534** baked voxels, **216,842** triangles, **1,037** draw calls
- **727 fps** synchronous render capacity (1.375 ms/frame over 200 full frames; a background tab's rAF counter reports the scheduler, not the scene)
- **0** console errors
- Animated adult + calf herd on a water / feed / shelter loop, rippling water, dust trails, mud wallow, enrichment features, caretaker station, layered vegetation

## Verification

Probe gate passed: voxel count inside 8,000-20,000, both elephants present and walking (76.7 units travelled), default view frames the whole yard including the station, water ripple motion confirmed over time, console clean.

## Watch it

[Post with a 20 s video](https://x.com/realjstaples/status/2132368559300870290)

## Limitations

- One run, one prompt, one model. No baseline A/B here.
- The fps figure is synchronous scene capacity on this box, not a promise for other machines.
- Wall time and token totals include every non-generation step of the session. They are the cost of the pipeline, not of a single completion.