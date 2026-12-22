import unittest

from genesis.g4_pose_prompt_index import G4PosePromptIndex


class G4PosePromptIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = G4PosePromptIndex.load()

    def test_all_original_prompt_versions_are_preserved(self):
        index = self.catalogue
        self.assertEqual(len(index.by_id), 808)
        self.assertEqual(index.duplicate_source_count, 492)
        self.assertEqual(index.original_prompt_count, 1300)
        self.assertEqual(len(index.alias_to_canonical), 492)
        self.assertEqual(len(index.ui_rows()), 808)

    def test_duplicate_source_id_resolves_to_canonical_prompt(self):
        index = self.catalogue
        canonical_id = index.resolve_prompt_id("R0162")
        self.assertEqual(canonical_id, "R0001")
        duplicate = index.prompt_for_id("R0162")
        canonical = index.prompt_for_id("R0001")
        self.assertEqual(duplicate["positive"], canonical["positive"])
        self.assertEqual(duplicate["negative"], canonical["negative"])

    def test_exact_pose_matches_are_separate_from_fuzzy_review(self):
        index = self.catalogue
        exact = index.exact_matches_for_pose("ee_0000")
        fuzzy = index.fuzzy_matches_for_pose("ee_0000")
        self.assertEqual(len(exact), 11)
        self.assertEqual(len(fuzzy), 44)
        self.assertTrue(all(row["score"] == 100 for row in exact))
        self.assertTrue(all(row["review_required"] for row in fuzzy))
        exact_ids = {row["prompt"]["id"] for row in exact}
        fuzzy_ids = {row["prompt"]["id"] for row in fuzzy}
        self.assertTrue(exact_ids.isdisjoint(fuzzy_ids))

    def test_camera_and_negative_presets_are_preserved(self):
        self.assertEqual(len(self.catalogue.camera_angles), 18)
        self.assertEqual(len(self.catalogue.negative_presets), 5)


if __name__ == "__main__":
    unittest.main()
