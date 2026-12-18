"""Prepare a local, additive CoReBT supplement. Never writes to the base pool."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from recovery import additions, SUPPLEMENT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--pool", type=Path, default=Path("data/cases.json"))
    args = parser.parse_args()
    cases = json.loads(args.pool.read_text())["cases"]
    reports = {}
    for line in args.predictions.read_text().splitlines():
        row = json.loads(line)
        sid = row["subject_id"]
        if sid in reports:
            parser.error(f"Repeated subject {sid}")
        reports[sid] = row["predicted_report"]
    for case in cases:
        if case["candidate_id"] == "medprimitives" and case["meta"]["split"] == "train":
            if reports.get(case["study_id"]) != case["candidate"]["text"]:
                parser.error(f"Existing report differs or is absent: {case['id']}")
    new = additions(cases, reports)
    if len(reports) != 171 or len(new) != 53:
        parser.error("Expected 171 predictions and 53 new candidates for this snapshot")
    path = args.pool.with_name(SUPPLEMENT)
    with path.open("x", encoding="utf-8") as f:
        json.dump({c["study_id"]: c["candidate"]["text"] for c in new}, f, ensure_ascii=False)
    print(f"Prepared {len(new)} additional reports in {path}")


if __name__ == "__main__":
    main()
