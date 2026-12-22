# Consolidation audit — LoRA and Krea2

Scope: cleanup branch only. No runtime changes or deletions. Current target RTX 5060 Ti 16GB; old AMD results are historical, not CUDA verification.

## LoRA
- Mix-Studio lib/lora-compat.js: candidate family classification and warnings. Heuristics are not proof; do not silently approve unknowns.
- Mix-Studio lib/lora-context.js: prompt phrase and strength frequency suggestions from generation history. These are correlations, not verified trigger words.
- Genesis-2 docs/LORA_COMPATIBILITY_2026-10-18.md: preserve architecture evidence, explicit route, render and effect verification separately.
- Cockpit docs/MODEL_LORA_COMPATIBILITY.md: preserve runtime gates and model-specific validation. Historical AMD quarantine is not a CUDA test result.
- Proposed schema: file identity/hash, architecture evidence, checkpoint compatibility, sourced triggers, strength range, render receipts, visual effect status, device and workflow. Unknown stays unknown.
- Do not enable stacking or silently insert triggers without validation.

## Krea2
G4 docs/benchmarks/krea2-neutral-evaluation-2026-12-12.md: one warm 1080p neutral test, native 38.593s / 12.138 GiB, Lanczos 13.656s / 8.521 GiB, two-stage 22.719s / 8.461 GiB (PyTorch allocations). Model load 22.156s excluded. Native finer texture, Lanczos smoother, two-stage intermediate; composition differed. Single seed, fixed order, not a general performance guarantee.
- Candidate: optional fast Lanczos route, with native and two-stage alternatives. Benchmark repeatability before changing defaults.
- Next: inventory all November/December timing receipts and compare warm vs cold, dimensions, model, steps, device and output type.

## Scope exclusions
RunPod, AI Chat, Camera system, obsolete AMD configuration. Preserve historical evidence until reviewed; do not delete source repositories. Main remains untouched.
