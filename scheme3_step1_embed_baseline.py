from __future__ import annotations

import argparse
from pathlib import Path

from scheme2_solver.bm import berlekamp_massey_profile
from scheme2_solver.sequence_io import dump_json, ensure_dir, load_all_sequences, poly_to_string, sequence_index
from scheme3_solver.enhanced_search import embed_to_power2, next_power_of_two


def main() -> None:
    parser = argparse.ArgumentParser(description="Step 1: finite-length + power2-embedded baseline.")
    parser.add_argument("--input-dir", type=Path, default=Path("赛题一附件"))
    parser.add_argument("--out-dir", type=Path, default=Path("scheme3_outputs"))
    args = parser.parse_args()

    ensure_dir(args.out_dir)
    seq_map = load_all_sequences(args.input_dir)
    rows = []
    for name, seq in sorted(seq_map.items(), key=lambda kv: sequence_index(kv[0])):
        prof_1000 = berlekamp_massey_profile(seq)
        p2_len = next_power_of_two(len(seq))
        emb = embed_to_power2(seq, p2_len)
        prof_p2 = berlekamp_massey_profile(emb)
        rows.append(
            {
                "name": name,
                "index": sequence_index(name),
                "length": len(seq),
                "power2_len": p2_len,
                "baseline_lc_1000": prof_1000.lc,
                "baseline_lc_power2": prof_p2.lc,
                "baseline_poly_1000": poly_to_string(prof_1000.coeffs),
                "baseline_poly_power2": poly_to_string(prof_p2.coeffs),
            }
        )
    payload = {
        "input_dir": str(args.input_dir),
        "sequence_count": len(rows),
        "baselines": rows,
    }
    out_path = args.out_dir / "step1_embed_baseline.json"
    dump_json(out_path, payload)
    print(str(out_path.resolve()))


if __name__ == "__main__":
    main()

