from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

from scheme2_solver.bm import berlekamp_massey_profile, validate_profile
from scheme2_solver.search import SearchConfig, local_repair_search
from scheme2_solver.sequence_io import (
    diff_positions,
    dump_json,
    ensure_dir,
    hamming_distance,
    is_valid_approximation,
    legal_score_estimate,
    load_all_sequences,
    poly_to_string,
    sequence_index,
    summarize_solution_row,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Step 2: local repair search (Scheme 2).")
    parser.add_argument("--input-dir", type=Path, default=Path("赛题一附件"))
    parser.add_argument("--out-dir", type=Path, default=Path("scheme2_outputs"))
    parser.add_argument("--max-iters", type=int, default=12)
    parser.add_argument("--radius", type=int, default=3)
    parser.add_argument("--max-candidates", type=int, default=40)
    parser.add_argument("--random-probe", type=int, default=8)
    parser.add_argument("--seed", type=int, default=20260515)
    args = parser.parse_args()

    ensure_dir(args.out_dir)
    ensure_dir(args.out_dir / "approx_sequences")
    seq_map = load_all_sequences(args.input_dir)
    cfg = SearchConfig(
        max_iters=args.max_iters,
        candidate_radius=args.radius,
        max_candidates=args.max_candidates,
        random_probe=args.random_probe,
        seed=args.seed,
    )

    results: List[Dict[str, object]] = []
    total_score = 0.0

    for name, original in sorted(seq_map.items(), key=lambda kv: sequence_index(kv[0])):
        seq_idx = sequence_index(name)
        baseline = berlekamp_massey_profile(original)
        found = local_repair_search(original, cfg)

        errors = diff_positions(original, found.sequence)
        k = hamming_distance(original, found.sequence)
        final_lc = found.profile.lc
        minimal_poly = poly_to_string(found.profile.coeffs)
        is_valid = validate_profile(found.sequence, found.profile)

        row = summarize_solution_row(
            name=name,
            seq_idx=seq_idx,
            n=len(original),
            baseline_lc=baseline.lc,
            final_lc=final_lc,
            k=k,
            poly=minimal_poly,
            errors=errors,
        )
        row["profile_valid"] = is_valid
        row["approximation_valid"] = is_valid_approximation(baseline.lc, final_lc, is_valid)
        row["score_estimate"] = round(legal_score_estimate(k, final_lc, seq_idx, baseline.lc, is_valid), 6)
        row["history"] = found.history
        row["improvement_lc"] = baseline.lc - final_lc
        # Provide machine-readable data for reproduction.
        row["minimal_polynomial_coeffs"] = found.profile.coeffs
        row["init_state"] = found.sequence[: final_lc] if final_lc > 0 else []
        row["approx_sequence"] = found.sequence

        # Also dump the approximating sequence to a per-sequence text file for quick copy/paste.
        approx_path = args.out_dir / "approx_sequences" / f"{name}_approx.txt"
        approx_path.write_text(
            f"{name} 逼近序列，长度{len(found.sequence)}：\n{found.sequence}\n",
            encoding="utf-8",
        )
        total_score += float(row["score_estimate"])
        results.append(row)

    payload = {
        "config": {
            "max_iters": cfg.max_iters,
            "candidate_radius": cfg.candidate_radius,
            "max_candidates": cfg.max_candidates,
            "random_probe": cfg.random_probe,
            "seed": cfg.seed,
        },
        "sequence_count": len(results),
        "estimated_total_score": round(total_score, 6),
        "solutions": results,
    }
    out_path = args.out_dir / "step2_solutions.json"
    dump_json(out_path, payload)
    print(str(out_path.resolve()))


if __name__ == "__main__":
    main()
