from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any, Dict, List

from scheme2_solver.bm import berlekamp_massey_profile, validate_profile
from scheme2_solver.sequence_io import (
    diff_positions,
    hamming_distance,
    legal_score_estimate,
    load_all_sequences,
    load_json,
    poly_to_string,
    sequence_index,
)


def _validate_row(name: str, row: Dict[str, Any], original: List[int]) -> List[str]:
    errors: List[str] = []
    approx = row.get("approx_sequence")
    if not isinstance(approx, list) or any(bit not in (0, 1) for bit in approx):
        return [f"{name}: approx_sequence is missing or not binary"]
    if len(approx) != len(original):
        errors.append(f"{name}: length mismatch")

    baseline = berlekamp_massey_profile(original)
    profile = berlekamp_massey_profile(approx)
    actual_errors = diff_positions(original, approx)
    actual_k = hamming_distance(original, approx)
    seq_idx = sequence_index(name)
    actual_score = round(legal_score_estimate(actual_k, profile.lc, seq_idx, baseline.lc, True), 6)

    if row.get("baseline_lc") != baseline.lc:
        errors.append(f"{name}: baseline_lc mismatch, got {row.get('baseline_lc')}, expected {baseline.lc}")
    if row.get("k") != actual_k:
        errors.append(f"{name}: k mismatch, got {row.get('k')}, expected {actual_k}")
    if row.get("final_lc") != profile.lc:
        errors.append(f"{name}: final_lc mismatch, got {row.get('final_lc')}, expected {profile.lc}")
    if row.get("objective_k_plus_l") != actual_k + profile.lc:
        errors.append(f"{name}: objective mismatch")
    if row.get("error_positions") != actual_errors:
        errors.append(f"{name}: error_positions mismatch")
    if row.get("minimal_polynomial_coeffs") != profile.coeffs:
        errors.append(f"{name}: minimal_polynomial_coeffs mismatch")
    if row.get("minimal_polynomial") != poly_to_string(profile.coeffs):
        errors.append(f"{name}: minimal_polynomial string mismatch")
    if not validate_profile(approx, profile):
        errors.append(f"{name}: BM profile cannot regenerate approx_sequence")
    if profile.lc >= baseline.lc:
        errors.append(f"{name}: not a valid approximation, final_lc >= baseline_lc")
    if not math.isclose(float(row.get("score_estimate", -1)), actual_score, abs_tol=1e-6):
        errors.append(f"{name}: score mismatch, got {row.get('score_estimate')}, expected {actual_score}")

    return errors


def main() -> None:
    repo_root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Validate challenge result JSON.")
    parser.add_argument("--input-dir", type=Path, default=repo_root / "赛题一附件")
    parser.add_argument("--results-json", type=Path, default=repo_root / "final_results" / "final_results.json")
    args = parser.parse_args()

    seq_map = load_all_sequences(args.input_dir)
    data = load_json(args.results_json)
    rows = {row["name"]: row for row in data["solutions"]}

    all_errors: List[str] = []
    for name, original in sorted(seq_map.items(), key=lambda kv: sequence_index(kv[0])):
        if name not in rows:
            all_errors.append(f"{name}: missing result")
            continue
        all_errors.extend(_validate_row(name, rows[name], original))

    extra = sorted(set(rows) - set(seq_map))
    all_errors.extend(f"{name}: extra result" for name in extra)

    if all_errors:
        for err in all_errors:
            print(f"FAIL {err}")
        raise SystemExit(1)

    print(f"OK {args.results_json}")
    print(f"sequence_count={len(seq_map)}")
    print(f"estimated_total_score={data.get('estimated_total_score')}")


if __name__ == "__main__":
    main()
