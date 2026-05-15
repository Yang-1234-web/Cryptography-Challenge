from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run_step(script: str, args: list[str]) -> None:
    cmd = [sys.executable, script] + args
    proc = subprocess.run(cmd, check=False)
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Scheme 2 pipeline (step1 -> step2 -> step3).")
    parser.add_argument("--input-dir", type=Path, default=Path("赛题一附件"))
    parser.add_argument("--out-dir", type=Path, default=Path("scheme2_outputs"))
    parser.add_argument("--max-iters", type=int, default=12)
    parser.add_argument("--radius", type=int, default=3)
    parser.add_argument("--max-candidates", type=int, default=40)
    parser.add_argument("--random-probe", type=int, default=8)
    parser.add_argument("--seed", type=int, default=20260515)
    args = parser.parse_args()

    run_step(
        "scheme2_step1_baseline.py",
        ["--input-dir", str(args.input_dir), "--out-dir", str(args.out_dir)],
    )
    run_step(
        "scheme2_step2_optimize.py",
        [
            "--input-dir",
            str(args.input_dir),
            "--out-dir",
            str(args.out_dir),
            "--max-iters",
            str(args.max_iters),
            "--radius",
            str(args.radius),
            "--max-candidates",
            str(args.max_candidates),
            "--random-probe",
            str(args.random_probe),
            "--seed",
            str(args.seed),
        ],
    )
    run_step(
        "scheme2_step3_report.py",
        ["--in-json", str(args.out_dir / "step2_solutions.json"), "--out-dir", str(args.out_dir)],
    )


if __name__ == "__main__":
    main()

