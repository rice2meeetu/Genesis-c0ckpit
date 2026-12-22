"""Read-only LoRA catalogue enrichment; hints never authorize loading."""
from __future__ import annotations

import json
import struct
from pathlib import Path

from .lora_metadata_hints import classify_lora_hint
from .model_compatibility import lora_family, lora_help, lora_trigger

MAX_HEADER = 16 * 1024 * 1024


def read_lora_metadata(path: Path) -> dict:
    """Read only the safetensors header, never tensor payloads."""
    try:
        with Path(path).open("rb") as handle:
            size = struct.unpack("<Q", handle.read(8))[0]
            if not 2 <= size <= MAX_HEADER:
                return {}
            raw = handle.read(size)
            if len(raw) != size:
                return {}
        header = json.loads(raw)
        metadata = header.get("__metadata__", {}) if isinstance(header, dict) else {}
        return metadata if isinstance(metadata, dict) else {}
    except (OSError, ValueError, struct.error, UnicodeError):
        return {}


def catalogue_entry(name: str, metadata: dict | None = None) -> dict:
    """Return descriptive evidence only; model_compatibility gates loading."""
    metadata = metadata if isinstance(metadata, dict) else {}
    words = []
    for key in ("modelspec.trigger_phrase", "trigger_words", "activation text"):
        value = metadata.get(key)
        if isinstance(value, str):
            words.extend(part.strip() for part in value.split(",") if part.strip())
    if not words and lora_trigger(name):
        words.append(lora_trigger(name))
    return {
        "name": name,
        "registered_family": lora_family(name),
        "metadata_hint": classify_lora_hint(metadata),
        "triggers": list(dict.fromkeys(words))[:12],
        "help": lora_help(name),
    }
