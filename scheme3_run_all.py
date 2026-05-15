from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run_step(script: str, args: list[str]) -> None:
    command = [sys.executable, script] + args
    proc = subprocess.run(command, check=False)
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Scheme 3 enhanced pipeline.")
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

    run_step(
        "scheme3_step1_embed_baseline.py",
        ["--input-dir", str(args.input_dir), "--out-dir", str(args.out_dir)],
    )
    run_step(
        "scheme3_step2_optimize.py",
        [
            "--input-dir",
            str(args.input_dir),
            "--out-dir",
            str(args.out_dir),
            "--max-iters",
            str(args.max_iters),
            "--max-candidates",
            str(args.max_candidates),
            "--radius",
            str(args.radius),
            "--random-probe",
            str(args.random_probe),
            "--start-temp",
            str(args.start_temp),
            "--end-temp",
            str(args.end_temp),
            "--seed",
            str(args.seed),
        ],
    )
    run_step(
        "scheme3_step3_report.py",
        ["--in-json", str(args.out_dir / "step2_solutions.json"), "--out-dir", str(args.out_dir)],
    )


if __name__ == "__main__":
    main()

