import json
import struct
import tempfile
import unittest
from pathlib import Path

from genesis.lora_inventory_details import configured_lora_roots, inventory_lora_details


class InventoryDetailsTests(unittest.TestCase):
    def test_local_header(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "nested" / "test.safetensors"
            p.parent.mkdir()
            header = json.dumps({"__metadata__": {"base_model": "Krea 2", "trigger_words": "alpha, beta"}}).encode()
            p.write_bytes(struct.pack("<Q", len(header)) + header)
            entry = inventory_lora_details("nested/test.safetensors", [d])
            self.assertEqual(entry["metadata_hint"], "krea")
            self.assertEqual(entry["triggers"], ["alpha", "beta"])

    def test_missing_and_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("missing.safetensors", "../outside.safetensors", "/absolute.safetensors"):
                entry = inventory_lora_details(name, [d])
                self.assertEqual(entry["metadata_hint"], "unknown")

    def test_configured_roots(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            (base / "loras").mkdir()
            roots = configured_lora_roots([base, base / "missing"])
            self.assertEqual(roots, ((base / "loras").resolve(),))

    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "loras"
            root.mkdir()
            outside = Path(d) / "outside.safetensors"
            header = json.dumps({"__metadata__": {"trigger_words": "outside"}}).encode()
            outside.write_bytes(struct.pack("<Q", len(header)) + header)
            (root / "link.safetensors").symlink_to(outside)
            self.assertEqual(inventory_lora_details("link.safetensors", [root])["triggers"], [])


if __name__ == "__main__":
    unittest.main()
