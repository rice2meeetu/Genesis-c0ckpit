# LoRA import review

Source: Mix-Studio/lib/lora-compat.js and lib/lora-context.js.

## Candidates
- classifyLora: filename/metadata and tensor-key heuristic; useful as a suggestion, not proof of compatibility.
- buildLoraContext: historical prompt phrase and strength frequency, with recency tie-break. Consider porting into the existing Python service rather than importing a second runtime.
- Preserve Cockpit runtime validation as the authority; keep unknown classifications visible and require confirmation. Do not silently load unknown LoRAs.

## Risks to resolve before port
- The source classifier checks generic Qwen transformer keys before Klein and Krea markers; overlapping keys can misclassify. Prefer explicit base-model metadata and flag conflicts.
- Prompt phrases are split on punctuation, not verified trigger words. Label suggestions as observed phrases, not official triggers. Require user confirmation or authoritative model metadata for trigger keywords.
- The source allows unknown categories in every context. Do not interpret unknown as compatible.
- Usage frequency is not a quality benchmark; do not claim a preferred strength is optimal.
- Keep local history private; avoid exporting prompts or personal metadata in public commits.

## Acceptance tests
Explicit model markers, conflicting metadata, unknown files, incompatible base models, missing triggers, duplicate phrases, strength rounding, and no regression to existing runtime validation.

Status: review only; no production code changed.
