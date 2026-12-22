import unittest
from genesis.lora_metadata_hints import classify_lora_hint


class MetadataHintTests(unittest.TestCase):
    def test_explicit_family(self):
        self.assertEqual(classify_lora_hint({"base_model": "FLUX.1 Klein"}), "klein")
        self.assertEqual(classify_lora_hint({"modelspec.architecture": "SDXL"}), "sdxl")
        self.assertEqual(classify_lora_hint({"base_model": "Krea 2"}), "krea")

    def test_conflict(self):
        self.assertEqual(classify_lora_hint({"base_model": "Qwen", "ss_base_model_version": "SDXL"}), "conflict")

    def test_unknown(self):
        self.assertEqual(classify_lora_hint({}), "unknown")
        self.assertEqual(classify_lora_hint({"filename": "klein.safetensors"}), "unknown")

    def test_specific_family_over_parent(self):
        self.assertEqual(classify_lora_hint({"base_model": "Flux Klein"}), "klein")


if __name__ == "__main__":
    unittest.main()
