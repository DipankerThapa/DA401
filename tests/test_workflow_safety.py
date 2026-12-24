"""Small fixtures test failure modes without fitting models or using private data."""
import sys
import tempfile
import unittest
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from workflow_safety import validate_cohort, prepare_output_directory, protect_review_sheets


class CohortValidation(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame({"code": ["001", "002"], "category": ["bars", "bars"],
                                  "nutriscore_grade": ["a", "e"], "organic_cue": [0, 1],
                                  "no_added_sugar_cue": [1, 0]})

    def test_valid_codes_preserve_leading_zeros(self):
        validate_cohort(self.data, {"bars": 2})
        self.assertEqual(self.data.code.tolist(), ["001", "002"])

    def test_rejects_duplicate_codes(self):
        self.data.loc[1, "code"] = "001"
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_cohort(self.data, {"bars": 2})

    def test_rejects_missing_and_malformed_codes(self):
        for code in [None, "", " 001", 1]:
            with self.subTest(code=code):
                self.data.loc[0, "code"] = code
                with self.assertRaises(ValueError):
                    validate_cohort(self.data, {"bars": 2})

    def test_rejects_changed_category_counts(self):
        with self.assertRaisesRegex(ValueError, "Category counts"):
            validate_cohort(self.data, {"bars": 3})

    def test_rejects_invalid_grades_and_tags(self):
        for field, value in [("nutriscore_grade", "unknown"), ("organic_cue", 2), ("no_added_sugar_cue", None)]:
            with self.subTest(field=field):
                changed = self.data.copy()
                changed.loc[0, field] = value
                with self.assertRaises(ValueError):
                    validate_cohort(changed, {"bars": 2})

    def test_rejects_missing_columns(self):
        with self.assertRaisesRegex(ValueError, "Missing cohort columns"):
            validate_cohort(self.data.drop(columns="code"), {"bars": 2})


class OutputSafety(unittest.TestCase):
    def test_existing_run_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = prepare_output_directory(root / "results" / "one", root)
            artifact = run / "result.csv"
            artifact.write_text("original")
            with self.assertRaises(FileExistsError):
                prepare_output_directory(run, root)
            self.assertEqual(artifact.read_text(), "original")

    def test_archived_paths_and_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data").mkdir()
            (root / "alias").symlink_to(root / "data", target_is_directory=True)
            for path in [root, root / "data" / "new", root / "alias" / "new"]:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    prepare_output_directory(path, root)

    def test_review_work_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            review = Path(tmp) / "reviewer_1.csv"
            review.write_text("code,organic_outcome\n001,present\n")
            with self.assertRaises(FileExistsError):
                protect_review_sheets(tmp)
            self.assertIn("present", review.read_text())


if __name__ == "__main__":
    unittest.main()
