"""Conservative LoRA metadata hints. Runtime validation remains authoritative."""
import re


def classify_lora_hint(metadata):
    """Return a model-family hint, or unknown/conflict; never authorizes loading.

    Accepts a metadata mapping. Only explicit base-model fields are considered;
    generic tensor keys and filenames are deliberately not compatibility proof.
    """
    fields = ("ss_base_model_version", "modelspec.architecture", "base_model")
    hints = set()
    for field in fields:
        value = str(metadata.get(field, "")).lower()
        value = re.sub(r"[^a-z0-9]+", " ", value)
        if not value.strip():
            continue
        if "klein" in value:
            hints.add("klein")
        elif "krea" in value:
            hints.add("krea")
        elif "qwen" in value:
            hints.add("qwen")
        elif "sdxl" in value or "stable diffusion xl" in value:
            hints.add("sdxl")
        elif "flux" in value:
            hints.add("flux")
    if len(hints) > 1:
        return "conflict"
    return next(iter(hints), "unknown")
