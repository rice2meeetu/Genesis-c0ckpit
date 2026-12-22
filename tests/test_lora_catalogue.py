import json
import struct
import tempfile
import unittest
from pathlib import Path

from genesis.lora_catalogue import catalogue_entry, read_lora_metadata


class CatalogueTests(unittest.TestCase):
    def test_header_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "test.safetensors"
            header = json.dumps({"__metadata__": {"base_model": "Krea 2", "trigger_words": "one, two"}}).encode()
            p.write_bytes(struct.pack("<Q", len(header)) + header)
            entry = catalogue_entry(p.name, read_lora_metadata(p))
            self.assertEqual(entry["metadata_hint"], "krea")
            self.assertEqual(entry["triggers"], ["one", "two"])

    def test_invalid_header(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.safetensors"
            for raw in (b"", struct.pack("<Q", 2**40), struct.pack("<Q", 20) + b"{}"):
                p.write_bytes(raw)
                self.assertEqual(read_lora_metadata(p), {})

    def test_tags_not_triggers(self):
        entry = catalogue_entry("unknown.safetensors", {"ss_tag_frequency": "portrait"})
        self.assertEqual(entry["triggers"], [])
        self.assertEqual(entry["metadata_hint"], "unknown")

    def test_known_trigger_fallback(self):
        entry = catalogue_entry("Flux2-Klein-9B-consistency-V2.safetensors")
        self.assertEqual(entry["triggers"], ["consistency"])


if __name__ == "__main__":
    unittest.main()
