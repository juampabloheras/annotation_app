"""Optional, private supplement for the December CoReBT reader study."""
import json
from collections import Counter
from pathlib import Path

SUPPLEMENT = "cases_medprimitives_train_recovery.json"


def additions(cases, reports, system="medprimitives", split="train"):
    """Build new candidates only for existing studies in this split. Never edit a base case."""
    existing = {c["id"] for c in cases}
    sources = {c["study_id"]: c for c in cases
               if c.get("modality") == "mri" and c.get("meta", {}).get("split") == split}
    added = []
    for sid, text in sorted(reports.items()):
        cid = f"{sid}__{system}"
        if cid in existing or sid not in sources:
            continue
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Empty recovery report for {sid}")
        added.append(dict(id=cid, study_id=sid, candidate_id=system, modality="mri",
                          reference=sources[sid]["reference"], candidate={"text": text}, links=[],
                          meta=dict(subject_id=sid, split=split, candidate_split=split,
                                    recovered=True)))
    return added


def load_additions(path: Path, cases):
    if path.name != "cases.json":
        return []
    supplement = path.with_name(SUPPLEMENT)
    added = []
    if supplement.is_file():
        added.extend(additions(cases, json.loads(supplement.read_text(encoding="utf-8"))))

    # Only the three verified, required recoveries. Never read reference text from the export.
    for split, ids in (("train", ("CoReBT-0205", "CoReBT-0219")), ("test", ("CoReBT-0020",))):
        export = path.parent / "raw" / f"btreport_{split}_missing.json"
        if not export.is_file():
            continue
        records = json.loads(export.read_text(encoding="utf-8"))
        reports = {}
        for sid in ids:
            predictions = [v for k, v in (records.get(sid) or {}).items()
                           if k.startswith("Predicted Report") and isinstance(v, str) and v.strip()]
            if len(predictions) != 1:
                raise ValueError(f"Expected one BTReport prediction for {sid} in {export.name}")
            reports[sid] = predictions[0]
        added.extend(additions(cases, reports, system="btreport", split=split))
    return added


def notice_counts(studies, phases, added):
    # Multiple systems can contribute a new report to the same assigned study.
    counts = Counter(case["study_id"] for case in added)
    required_end = phases["training"] + phases["required"] if phases else len(studies)
    return (sum(counts[sid] for sid in set(studies[:required_end])),
            sum(counts[sid] for sid in set(studies[required_end:])))
