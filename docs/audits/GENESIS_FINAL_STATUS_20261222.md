# GENESIS FINAL — status and handoff

Status: audit in progress; not a completed release. Main is unchanged.

## Target
Consolidate the best working features from all GENESIS repositories into Genesis-c0ckpit, on cleanup/genesis-consolidation-20261222. Target NVIDIA RTX 5060 Ti 16GB, 32GB RAM, Ryzen 5 5600GT (previously reported). CUDA, not ROCm.

## Scope
Exclude RunPod, AI Chat and Camera System. Remove obsolete AMD runtime dependencies after dependency review. Preserve unique features and source provenance; do not delete source repositories yet.

## Findings
- G4 pose index: 1,300 original prompts, 808 unique positive/negative pairs; duplicate provenance retained. Near-duplicates require review.
- Mix-Studio has LoRA classification and usage context; Genesis-2 has compatibility documentation; Cockpit has runtime validation. Compare and integrate rather than blindly overwrite.
- Krea2 G4 benchmark at 1920x1080: warm Lanczos 13.656s, two-stage 22.719s, native 38.593s. Single test, not a universal ranking.
- Genesis-2 recorded warm Aisha Klein 4B distilled 10.08s and Klein 9B-KV 12.16s; verify full conditions before ranking. Faster 3–4 second results still need recovery.

## Next steps
Recover November/December benchmarks, compare matching conditions, inventory unique features, integrate selected workflows and LoRA/pose data, test CUDA and regressions. No final performance claims or production deletions yet.

## Handoff
Review the consolidation plan and audit documents on this branch. Private source repositories may require separate access. Do not publish private data or secrets. No source repositories have been deleted.
