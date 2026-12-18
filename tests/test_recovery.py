"""Run with python -m unittest discover -s tests."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from assignment import _ordered_candidates
from recovery import additions, notice_counts


class RecoveryTest(unittest.TestCase):
    def test_add_only_once_and_keep_order(self):
        base = [dict(id=f"A__{model}", study_id="A", candidate_id=model,
                     modality="mri", reference={"text": "reference"},
                     meta={"split": "train"}) for model in ("one", "two", "three")]
        snapshot = copy.deepcopy(base)
        reports = {"A": "new", "unassigned": "no reference"}
        new = additions(base, reports)
        self.assertEqual(base, snapshot)
        self.assertEqual([c["id"] for c in new], ["A__medprimitives"])
        self.assertEqual(additions(base + new, reports), [])
        for slug in ("first", "second"):
            before = _ordered_candidates(slug, "A", base)
            after = _ordered_candidates(slug, "A", base + new)
            self.assertEqual(before, [c for c in after if c in base])

    def test_notice_uses_assigned_phases_only(self):
        phases = {"training": 1, "required": 2}
        added = [{"study_id": sid} for sid in ("A", "C", "D", "E")]
        self.assertEqual(notice_counts(["T", "A", "B", "C"], phases, added), (1, 1))
        self.assertEqual(notice_counts([], phases, added), (0, 0))

    def test_paused_required_study_keeps_optional_study_optional(self):
        import assignment
        from unittest.mock import patch
        ids = ["training", "paused", "required", "optional"]
        data = {"reader": ids, "_quota": {"reader": {"mri": 4}},
                "_study_phases": {"reader": {"mri": {"training": 1, "required": 2}}}}
        cases = [{"study_id": sid, "modality": "mri"}
                 for sid in ["training", "required", "optional", "spare"]]
        with patch.object(assignment, "PAUSED_MRI_STUDIES", {"paused"}), \
             patch.object(assignment, "load", side_effect=lambda: copy.deepcopy(data)), \
             patch.object(assignment, "_save") as save:
            view = assignment.active_assignments()
            self.assertEqual(view["_study_phases"]["reader"]["mri"], {"training": 1, "required": 1})
            self.assertEqual(view["reader"], ["training", "required", "optional"])
            self.assertEqual(assignment.studies_for("reader", cases, "mri"), view["reader"])
            save.assert_not_called()

    def test_two_reports_for_one_study_and_one_test_report(self):
        import json
        from tempfile import TemporaryDirectory
        from recovery import load_additions, SUPPLEMENT
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "raw").mkdir()
            (root / SUPPLEMENT).write_text(json.dumps({"CoReBT-0205": "one"}))
            cases = []
            for split, ids in (("train", ["0205", "0219"]), ("test", ["0020", "0026"])):
                rows = {"CoReBT-" + n: {"Predicted Report": "two"} for n in ids}
                (root / "raw" / f"btreport_{split}_missing.json").write_text(json.dumps(rows))
                cases.extend(dict(id=sid+"__original", study_id=sid, modality="mri",
                                  reference={"text":"ref"}, meta={"split":split}) for sid in rows)
            new = load_additions(root / "cases.json", cases)
            self.assertEqual(len(new), 4)
            self.assertFalse(any(c["study_id"] == "CoReBT-0026" for c in new))
            self.assertEqual(notice_counts(["CoReBT-0205", "CoReBT-0020"],
                                           {"training":0, "required":1}, new), (2, 1))
            self.assertEqual(load_additions(root / "cases.json", cases + new), [])
