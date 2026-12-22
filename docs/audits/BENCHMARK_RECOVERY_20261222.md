# Benchmark recovery — 2026-12-22

## Important distinction
Historical AMD/ROCm timings are not RTX 5060 Ti measurements. Keep as provenance only; exclude from CUDA rankings and runtime defaults.

## Recovered evidence
- docs/LOCAL_SPEED_VERIFICATION_20261014.md: SDXL DonutsDeliveryMix 512x512 8 steps warm 1.504–1.505 s; AMD RX 9060 XT, PreviewImage. 1024x1024 25 steps 23.55–24.24 s. Not comparable quality profiles.
- docs/KLEIN_9B_KV_RX9060XT_PROFILE.md: 9B KV 4 steps CFG 1, 512–1024 square, 74.7–85.7 s under historical AMD safety profile. Not a CUDA recommendation.
- g4/docs/benchmarks/krea2-neutral-evaluation-2026-12-12.md: RTX 5060 Ti 16GB, 1920x1080 warm Lanczos 13.656 s, two-stage 22.719 s, native 38.593 s. Single evaluation; quality differs.
- Genesis-2 historical Aisha Klein 4B distilled 10.08 s and Klein 9B-KV 12.16 s at 1920x1080; confirm complete conditions and source before ranking.

## Open
The requested 3–4 second warm CUDA runs have not yet been recovered. Search remaining commit history and untracked local outputs; do not substitute historical AMD timings or synthetic estimates.

## CUDA validation gate
Record model and hash, encoder, VAE, resolution, steps, sampler, precision, workflow, GPU, VRAM peak, cache state, seed, output type, wall time and quality. Separate cold load, warm generation, decode and save; repeat at least three times. Do not run GPU stress tests without access to the actual machine.

## Status
Evidence review only. No production configuration or source repositories changed.
