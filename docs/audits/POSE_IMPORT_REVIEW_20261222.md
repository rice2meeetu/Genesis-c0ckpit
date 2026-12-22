# Pose import review

## Existing Cockpit components
- genesis/pose_library.py: local read-only browser, search/category filters, pagination and send-to destinations.
- genesis/pose_prompt_profiles.py: stable template IDs, model-family negative handling, fallback and review flags.
- genesis/pose_preset_payload.py: model-family instructions for authored presets and source metadata handling.

## Selection rules
Keep the existing browser and model-aware prompt layer as the integration target, not a second competing UI. Import G4's unique prompt pairs with source IDs and provenance; do not delete duplicate source images based on prompt equality. Identical text does not mean identical pose image.

The current Klein map explicitly flags lying/768512/lying009 as unmapped. Preserve fallback rather than fabricating a prompt. Review shared negative prompts across distinct positive templates; source map flags this condition.

## Proposed acceptance checks
- Preserve all source pose IDs and image references even when prompt text is deduplicated.
- Resolve missing map entries explicitly; report missing files.
- Keep model-specific negative handling and identity/pose references separate.
- Verify prompt/LoRA compatibility per selected model; distinguish authored prompts from tested outputs.
- Check search, filters, pagination, selection and send-to against existing tests.

## Status
Review only. No pose assets deleted or production code changed.
