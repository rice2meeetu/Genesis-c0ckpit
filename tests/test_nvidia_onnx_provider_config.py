"""ONNX Runtime provider preference for the current GENESIS NVIDIA profile.

CUDA is preferred when available; ONNX Runtime retains CPU as a fallback.
No AMD/ROCm provider is configured in these local workers.
"""

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class NvidiaOnnxProviderTests(unittest.TestCase):
    def test_background_removal_prefers_cuda_then_cpu(self):
        source = (ROOT / "genesis/gpu_background_worker.py").read_text(encoding="utf-8")
        self.assertIn('("CUDAExecutionProvider", "CPUExecutionProvider")', source)
        self.assertNotIn("ROCMExecutionProvider", source)

    def test_face_analysis_prefers_cuda_then_cpu(self):
        source = (ROOT / "genesis/gpu_face_worker.py").read_text(encoding="utf-8")
        self.assertIn('("CUDAExecutionProvider", "CPUExecutionProvider")', source)
        self.assertNotIn("ROCMExecutionProvider", source)


if __name__ == "__main__":
    unittest.main()
