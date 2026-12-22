"""Read-only enrichment for locally available LoRA inventory entries."""
from pathlib import Path

from .lora_catalogue import catalogue_entry, read_lora_metadata


def inventory_lora_details(name: str, roots=()) -> dict:
    """Read a bounded header only from an explicitly supplied LoRA directory.

    Inventory names may contain subdirectories. Do not follow links outside
    the configured directory or guess paths when only remote names exist.
    """
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts:
        return catalogue_entry(name)
    for root in roots:
        try:
            base = Path(root).resolve()
            path = (base / relative).resolve()
            if not path.is_relative_to(base) or not path.is_file():
                continue
            metadata = read_lora_metadata(path)
            if metadata:
                return catalogue_entry(name, metadata)
        except (OSError, RuntimeError):
            continue
    return catalogue_entry(name)
