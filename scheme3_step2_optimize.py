from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

from scheme2_solver.bm import berlekamp_massey_profile, validate_profile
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
)
from scheme3_solver.enhanced_search import EnhancedConfig, enhanced_salagean_stamp_search


def main() -> None:
    parser = argparse.ArgumentParser(description="Step 2: Scheme 3 enhanced optimization.")
    parser.add_argument("--input-dir", type=Path, default=Path("赛题一附件"))
    parser.add_argument("--out-dir", type=Path, default=Path("scheme3_outputs"))
    parser.add_argument("--max-iters", type=int, default=40)
    parser.add_argument("--max-candidates", type=int, default=120)
    parser.add_argument("--radius", type=int, default=4)
    parser.add_argument("--random-probe", type=int, default=24)
    parser.add_argument("--start-temp", type=float, default=1.2)
    parser.add_argument("--end-temp", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=20260515)
    args = parser.parse_args()

    ensure_dir(args.out_dir)
    ensure_dir(args.out_dir / "approx_sequences")

    cfg = EnhancedConfig(
        max_iters=args.max_iters,
        max_candidates=args.max_candidates,
        radius=args.radius,
        random_probe=args.random_probe,
        start_temp=args.start_temp,
        end_temp=args.end_temp,
        seed=args.seed,
    )

    seq_map = load_all_sequences(args.input_dir)
    rows: List[Dict[str, object]] = []
    total_score = 0.0

    for name, original in sorted(seq_map.items(), key=lambda kv: sequence_index(kv[0])):
        seq_idx = sequence_index(name)
        baseline = berlekamp_massey_profile(original)
        result = enhanced_salagean_stamp_search(original, cfg)

        errors = diff_positions(original, result.best_sequence)
        k = hamming_distance(original, result.best_sequence)
        final_lc = result.best_profile_1000.lc
        minimal_poly = poly_to_string(result.best_profile_1000.coeffs)
        valid = validate_profile(result.best_sequence, result.best_profile_1000)
        approx_valid = is_valid_approximation(baseline.lc, final_lc, valid)
        score = legal_score_estimate(k, final_lc, seq_idx, baseline.lc, valid)
        total_score += score

        row = {
            "name": name,
            "index": seq_idx,
            "length": len(original),
            "power2_len": result.power2_len,
            "baseline_lc": baseline.lc,
            "k": k,
            "final_lc": final_lc,
            "objective_k_plus_l": k + final_lc,
            "score_estimate": round(score, 6),
            "minimal_polynomial": minimal_poly,
            "minimal_polynomial_coeffs": result.best_profile_1000.coeffs,
            "error_positions": errors,
            "profile_valid": valid,
            "approximation_valid": approx_valid,
            "history": result.history,
            "power2_lc_final": result.best_profile_p2.lc,
            "init_state": result.best_sequence[:final_lc] if final_lc > 0 else [],
            "approx_sequence": result.best_sequence,
        }
        rows.append(row)

        approx_path = args.out_dir / "approx_sequences" / f"{name}_approx.txt"
        approx_path.write_text(
            f"{name} 逼近序列，长度{len(result.best_sequence)}：\n{result.best_sequence}\n",
            encoding="utf-8",
        )

    payload = {
        "method": "Scheme3 (Stamp-Martin guided + Salagean-style embedding)",
        "config": {
            "max_iters": cfg.max_iters,
            "max_candidates": cfg.max_candidates,
            "radius": cfg.radius,
            "random_probe": cfg.random_probe,
            "start_temp": cfg.start_temp,
            "end_temp": cfg.end_temp,
            "seed": cfg.seed,
        },
        "sequence_count": len(rows),
        "estimated_total_score": round(total_score, 6),
        "solutions": rows,
    }
    out_path = args.out_dir / "step2_solutions.json"
    dump_json(out_path, payload)
    print(str(out_path.resolve()))


if __name__ == "__main__":
    main()

