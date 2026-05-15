from __future__ import annotations

import argparse
from pathlib import Path

from scheme2_solver.bm import berlekamp_massey_profile
from scheme2_solver.sequence_io import dump_json, ensure_dir, load_all_sequences, poly_to_string, sequence_index


def main() -> None:
    parser = argparse.ArgumentParser(description="Step 1: baseline BM profile for all sequences.")
    parser.add_argument("--input-dir", type=Path, default=Path("赛题一附件"))
    parser.add_argument("--out-dir", type=Path, default=Path("scheme2_outputs"))
    args = parser.parse_args()

    ensure_dir(args.out_dir)
    seq_map = load_all_sequences(args.input_dir)

    rows = []
    for name, seq in sorted(seq_map.items(), key=lambda kv: sequence_index(kv[0])):
        prof = berlekamp_massey_profile(seq)
        rows.append(
            {
                "name": name,
                "index": sequence_index(name),
                "length": len(seq),
                "baseline_lc": prof.lc,
                "baseline_minimal_polynomial": poly_to_string(prof.coeffs),
                "jump_count": len(prof.jumps),
                "discrepancy_count": len(prof.discrepancies),
            }
        )

    output = {
        "input_dir": str(args.input_dir),
        "sequence_count": len(rows),
        "baselines": rows,
    }
    out_path = args.out_dir / "step1_baseline.json"
    dump_json(out_path, output)
    print(str(out_path.resolve()))


if __name__ == "__main__":
    main()

