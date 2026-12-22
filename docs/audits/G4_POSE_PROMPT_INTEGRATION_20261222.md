# GENESIS FINAL — G4 pose prompt integration
Date: 22 December 2026
Branch: `cleanup/genesis-consolidation-20261222`

## Imported source
Source: `rice2meeetu/g4`, `g4_pose_browser/pose_prompt_index.json`
The index was imported to `genesis/reference/prompt_maps/G4_UNIFIED_POSE_PROMPT_INDEX_20261209.json` without changing its record content.

## Reconciled prompt data
- 1,300 original prompt versions represented.
- 808 canonical exact positive/negative prompt pairs.
- 492 duplicate source records preserved under `duplicate_sources`; their source IDs resolve to the canonical prompt.
- 761 canonical G3-recovered records and 47 canonical Grok records.
- 18 camera-angle/composition cues.
- 5 negative-prompt presets.
- 226 G4 pose IDs: 128 have one or more candidate links; 98 remain unmatched.
- 937 pose-to-prompt links: 74 exact and 863 fuzzy-review links. Fuzzy links are never auto-selected.
- 467 canonical prompts do not appear in the pose-match links; they remain searchable in the prompt catalogue.

## Active Cockpit integration
- `genesis/g4_pose_prompt_index.py` validates the schema, canonical IDs, duplicate source IDs, unique exact pairs, content hashes and count reconciliation.
- The premium launcher exposes the prompt rows, camera cues and negative presets to QML.
- Create now has a searchable Prompt Library with search across name/category/platform/camera/prompt text.
- A selected prompt can replace or append to the positive prompt; Apply Both loads its negative only on non-Qwen routes.
- Camera cues append independently.
- Negative presets are not applied on Qwen routes because those routes zero negative conditioning.
- The existing pose image library and existing Grok/Klein pose map are retained. No source image is removed or replaced.

## Deliberate limits
- G4's 226 `poses.json` entries reference Windows-local source images and skeleton previews. Those paths were not treated as assets in this repository, so no missing image files were fabricated or imported.
- The 98 unmatched G4 pose IDs remain unmatched.
- The 863 fuzzy prompt suggestions remain review-only.
- Historical prompt records and labels are searchable source material, not proof that a prompt/LoRA works with every model or that it produces a particular visual result.
- The prompt catalogue does not change the active model's generation workflow, LoRA compatibility gate, or reference-image routing.

## Verification
GitHub Actions:
- Catalogue/data-integrity workflow: successful.
- Premium Linux UI workflow: successful, including Python compilation, premium UI contract tests, LoRA profile integration test, G4 catalogue tests and QML shell screenshot smoke test.

Current UI run: https://github.com/rice2meeetu/Genesis-c0ckpit/actions/runs/51051100891
Current catalogue run: https://github.com/rice2meeetu/Genesis-c0ckpit/actions/runs/51051117611
