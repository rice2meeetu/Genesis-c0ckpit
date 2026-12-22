# GENESIS FINAL — consolidation plan

Target: Genesis-c0ckpit. Work on cleanup/genesis-consolidation-20261222; do not change main or delete source repositories during audit.

## Objective
Select the best working implementation from all repositories, not a wholesale merge. Preserve unique capabilities and evidence. Prioritise measured efficiency, correctness, compatibility and maintainability on RTX 5060 Ti 16GB (CUDA).

## Source inventory
- Genesis-c0ckpit (integration target)
- genesis-cockpit
- Genesis-2
- g4
- GENESIS-Photo-Studio
- Mix-Studio
- MUNGBEAN
- genesis-keep-walking-allan (empty as previously inspected)

## Exclusions
RunPod, AI Chat, Camera System; obsolete AMD/ROCm runtime paths and flags. Preserve historical benchmark provenance separately where useful; do not treat AMD timings as CUDA measurements. No source repo deletion until user approves and unique assets are verified.

## Selection gates
1. Inventory feature, source path, dependency, test coverage and integration conflicts.
2. Compare equivalent implementations; retain best working version, merge unique capabilities.
3. Rank measured performance only with matching model, resolution, steps, precision, cache state, hardware and output quality.
4. Validate CUDA memory use, warm and cold latency, cancellation and output correctness.
5. Preserve prompt/pose provenance, LoRA compatibility and trigger evidence; do not infer triggers from names alone.
6. Deduplicate exact records; review near-duplicates before removal.
7. Test each integrated feature and record source commits, results and rollback points.

## Priority work
- Recover November/December benchmark evidence, especially 3–4 second warm generations; distinguish preview from final output.
- Model and workflow routing, efficient ComfyUI graphs and CUDA configuration.
- Pose library, prompt helper, LoRA database and compatibility.
- Krea 2 and image-edit workflows; compare quality and speed.
- Media tools and useful unique features from older repos.
- Remove excluded integrations only after dependency mapping.

## Status
Planning and audit only. No production code removal, repo deletion, GPU tests or main-branch changes in this commit. Benchmark and feature selection remain incomplete.
