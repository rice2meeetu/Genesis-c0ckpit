import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

from genesis.g4_pose_library import (
    load_g4_pose_items,
    load_g4_pose_records,
    render_g4_skeleton,
)


class G4PoseLibraryTests(unittest.TestCase):
    def test_all_226_source_ids_and_keypoints_are_retained(self):
        poses = load_g4_pose_records()
        self.assertEqual(len(poses), 226)
        self.assertEqual(len({pose["id"] for pose in poses}), 226)
        self.assertTrue(all(len(pose["keypoints"]) == 17 for pose in poses))
        self.assertEqual(poses[0]["id"], "ee_0000")

    def test_load_renders_skeletons_and_attaches_exact_prompt_links(self):
        with tempfile.TemporaryDirectory() as folder:
            rows = load_g4_pose_items(limit=3, cache_dir=folder)
            self.assertEqual(len(rows), 3)
            first = rows[0]
            self.assertEqual(first["poseId"], "g4:ee_0000")
            self.assertEqual(first["sourceKind"], "G4_KEYPOINTS")
            self.assertEqual(first["exactPromptCount"], 11)
            self.assertEqual(first["fuzzyPromptCount"], 44)
            self.assertEqual(first["prompt"], "")
            self.assertTrue(first["promptMapped"])
            self.assertNotIn("local_image", first["sourceMetadata"])
            self.assertNotIn("skeleton_preview", first["sourceMetadata"])
            self.assertTrue(first["source"].startswith("file://"))
            preview = Path(first["source"].removeprefix("file://"))
            self.assertTrue(preview.is_file())
            with Image.open(preview) as image:
                self.assertEqual(image.size, (256, 384))
                self.assertEqual(image.format, "PNG")

    def test_edge_clipped_group_pose_renders_without_changing_source_keypoints(self):
        pose = next(p for p in load_g4_pose_records() if p["id"] == "ee_0209")
        original_x = pose["keypoints"][0][0]
        self.assertLess(original_x, 0)
        with tempfile.TemporaryDirectory() as folder:
            path = render_g4_skeleton(pose, Path(folder) / "edge.png")
            self.assertTrue(path.is_file())
            self.assertEqual(pose["keypoints"][0][0], original_x)
            with Image.open(path) as image:
                self.assertEqual(image.size, (256, 384))

    def test_active_premium_ui_exposes_g4_prompts_and_exact_pose_links(self):
        qml = (ROOT / "genesis/qt_ui/MainPremiumLinux.qml").read_text(encoding="utf-8")
        launcher = (ROOT / "qt_cockpit_linux_premium.py").read_text(encoding="utf-8")
        self.assertIn('collection === "G4 Prompt Library"', qml)
        self.assertIn("Browse exact linked prompts", qml)
        self.assertIn('selectedPoseSourceKind === "G4_KEYPOINTS"', qml)
        self.assertIn("selectedPoseFuzzyPromptCount", qml)
        self.assertIn("modelData.sourceKind === \"G4_KEYPOINTS\"", qml)
        self.assertIn("pose_rows.extend(g4_pose_rows)", launcher)
        self.assertIn('"G4 Prompt Library"', launcher)
        self.assertIn('"G4 Camera Cues"', launcher)


    def test_limit_and_cache_paths_are_respected(self):
        with tempfile.TemporaryDirectory() as folder:
            rows = load_g4_pose_items(limit=2, cache_dir=folder)
            self.assertEqual(len(rows), 2)
            self.assertEqual(len(list(Path(folder).glob("*.png"))), 2)
        with self.assertRaises(ValueError):
            load_g4_pose_items(limit=-1, cache_dir=folder)


if __name__ == "__main__":
    unittest.main()
