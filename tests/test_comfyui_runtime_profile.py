"""Regression checks for the NVIDIA-ready ComfyUI service profile (no GPU jobs)."""

import configparser
import shlex
import unittest

from genesis import integrations
from pathlib import Path


class ComfyRuntimeProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        unit = configparser.ConfigParser(interpolation=None, strict=False)
        unit.read(root / "systemd/genesis-comfyui.service")
        cls.command = shlex.split(unit["Service"]["ExecStart"])
        cls.flags = cls.command[2:]

    def test_keeps_conservative_memory_flags(self):
        for flag in ("--lowvram", "--cache-none"):
            self.assertIn(flag, self.flags)
        self.assertEqual(self.flags[self.flags.index("--preview-method") + 1], "none")

    def test_qwen_gguf_uses_bf16_to_avoid_black_output(self):
        self.assertIn("--bf16-unet", self.flags)
        self.assertNotIn("--force-fp16", self.flags)
        self.assertNotIn("--fp16-unet", self.flags)

    def test_amd_specific_runtime_workarounds_are_removed(self):
        for flag in (
            "--disable-async-offload",
            "--disable-pinned-memory",
            "--disable-dynamic-vram",
            "--disable-mmap",
        ):
            self.assertNotIn(flag, self.flags)

    def test_does_not_force_gpu_residency_or_cpu_only_execution(self):
        for flag in ("--highvram", "--gpu-only", "--cpu", "--cache-classic"):
            self.assertNotIn(flag, self.flags)

    def test_pose_maker_does_not_force_amd_memory_workarounds(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "genesis/reference/pose_maker_app.py").read_text(encoding="utf-8")
        self.assertNotIn("--force-fp16", source)
        self.assertNotIn("--disable-mmap", source)
        self.assertNotIn("--disable-pinned-memory", source)
        self.assertNotIn("--disable-dynamic-vram", source)

    def test_comfy_and_llama_runtime_candidates_are_vendor_neutral(self):
        self.assertEqual(
            integrations.COMFYUI_PYTHON_CANDIDATES[0],
            integrations.COMFYUI_ROOT / ".venv/bin/python",
        )
        self.assertFalse(any("rocm" in str(path).casefold() for path in integrations.COMFYUI_PYTHON_CANDIDATES))
        self.assertIn("/build/bin/llama-server", str(integrations.LLAMA_BINARY))
        self.assertNotIn("build-rocm", str(integrations.LLAMA_BINARY))

    def test_obsolete_amd_warm_cache_unit_is_not_installed(self):
        root = Path(__file__).resolve().parents[1]
        self.assertFalse((root / "systemd/genesis-comfyui-rx9060xt-warm-cache.service").exists())
        self.assertTrue((root / "systemd/genesis-comfyui.service").is_file())

    def test_active_workflows_have_hardware_neutral_names(self):
        root = Path(__file__).resolve().parents[1]
        workflows = root / "genesis/reference/pose_workflows"
        self.assertTrue((workflows / "FLUXUP_IMG2IMG_LOCAL.json").is_file())
        self.assertTrue((workflows / "STAGE_3_REACTOR_UNVERIFIED.json").is_file())
        self.assertFalse((workflows / "FLUXUP_IMG2IMG_RX9060.json").exists())
        self.assertFalse((workflows / "STAGE_3_REACTOR_ROCM.json").exists())

    def test_runtime_and_local_endpoint_are_preserved(self):
        self.assertEqual(self.command[:2], [
            "%h/AI/ComfyUI/.venv/bin/python",
            "%h/AI/ComfyUI/main.py",
        ])
        self.assertEqual(self.flags[self.flags.index("--listen") + 1], "127.0.0.1")
        self.assertEqual(self.flags[self.flags.index("--port") + 1], "8188")


if __name__ == "__main__":
    unittest.main()
