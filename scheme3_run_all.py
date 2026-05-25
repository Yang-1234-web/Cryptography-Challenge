from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def resolve_path(path: Path, repo_root: Path) -> Path:
    return path if path.is_absolute() else repo_root / path


def run_step(script: Path, args: list[str], repo_root: Path) -> None:
    command = [sys.executable, str(script)] + args
    proc = subprocess.run(command, check=False, cwd=repo_root)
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
    repo_root = Path(__file__).resolve().parent
    input_dir = resolve_path(args.input_dir, repo_root)
    out_dir = resolve_path(args.out_dir, repo_root)

    run_step(
        repo_root / "scheme3_step1_embed_baseline.py",
        ["--input-dir", str(input_dir), "--out-dir", str(out_dir)],
        repo_root,
    )
    run_step(
        repo_root / "scheme3_step2_optimize.py",
        [
            "--input-dir",
            str(input_dir),
            "--out-dir",
            str(out_dir),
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
        repo_root,
    )
    run_step(
        repo_root / "scheme3_step3_report.py",
        ["--in-json", str(out_dir / "step2_solutions.json"), "--out-dir", str(out_dir)],
        repo_root,
    )


if __name__ == "__main__":
    main()

