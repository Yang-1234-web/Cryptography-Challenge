from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any, Dict, Iterable, List

from scheme2_solver.bm import berlekamp_massey_profile, validate_profile
from scheme2_solver.sequence_io import (
    diff_positions,
    dump_json,
    ensure_dir,
    hamming_distance,
    legal_score_estimate,
    load_all_sequences,
    load_json,
    poly_to_string,
    sequence_index,
)


def _display_path(path: Path, repo_root: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(repo_root))
    except ValueError:
        return str(resolved)


def _default_sources(repo_root: Path) -> List[Path]:
    roots = [repo_root / "scheme2_outputs", repo_root / "scheme3_outputs", repo_root / "test_runs"]
    sources: List[Path] = []
    for root in roots:
        if root.exists():
            sources.extend(sorted(root.rglob("step2_solutions.json")))
    return sources


def _iter_rows(sources: Iterable[Path]) -> Iterable[tuple[Path, Dict[str, Any]]]:
    for source in sources:
        data = load_json(source)
        for row in data.get("solutions", []):
            yield source, row


def _normalize_candidate(source: Path, row: Dict[str, Any], original: List[int], repo_root: Path) -> Dict[str, Any] | None:
    approx = row.get("approx_sequence")
    if not isinstance(approx, list) or len(approx) != len(original) or any(bit not in (0, 1) for bit in approx):
        return None

    name = row["name"]
    seq_idx = sequence_index(name)
    baseline = berlekamp_massey_profile(original)
    profile = berlekamp_massey_profile(approx)
    profile_valid = validate_profile(approx, profile)
    score = legal_score_estimate(
        hamming_distance(original, approx),
        profile.lc,
        seq_idx,
        baseline.lc,
        profile_valid,
    )
    if score <= 0:
        return None

    errors = diff_positions(original, approx)
    return {
        "name": name,
        "index": seq_idx,
        "length": len(original),
        "baseline_lc": baseline.lc,
        "k": len(errors),
        "final_lc": profile.lc,
        "objective_k_plus_l": len(errors) + profile.lc,
        "score_estimate": round(score, 6),
        "minimal_polynomial": poly_to_string(profile.coeffs),
        "minimal_polynomial_coeffs": profile.coeffs,
        "error_positions": errors,
        "profile_valid": profile_valid,
        "approximation_valid": profile_valid and profile.lc < baseline.lc,
        "init_state": approx[: profile.lc] if profile.lc > 0 else [],
        "approx_sequence": approx,
        "source_file": _display_path(source, repo_root),
    }


def _candidate_key(row: Dict[str, Any]) -> tuple[float, int, int]:
    return (float(row["score_estimate"]), -int(row["k"]), -int(row["final_lc"]))


def main() -> None:
    repo_root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Select the best valid result per sequence from existing runs.")
    parser.add_argument("--input-dir", type=Path, default=repo_root / "赛题一附件")
    parser.add_argument("--out-dir", type=Path, default=repo_root / "final_results")
    parser.add_argument("--source", type=Path, action="append", default=[], help="Specific step2_solutions.json to include.")
    args = parser.parse_args()

    seq_map = load_all_sequences(args.input_dir)
    sources = args.source if args.source else _default_sources(repo_root)

    best: Dict[str, Dict[str, Any]] = {}
    considered = 0
    valid = 0
    for source, row in _iter_rows(sources):
        considered += 1
        name = row.get("name")
        if name not in seq_map:
            continue
        normalized = _normalize_candidate(source, row, seq_map[name], repo_root)
        if normalized is None:
            continue
        valid += 1
        if name not in best or _candidate_key(normalized) > _candidate_key(best[name]):
            best[name] = normalized

    missing = sorted(set(seq_map) - set(best), key=sequence_index)
    if missing:
        raise SystemExit(f"Missing valid results for: {', '.join(missing)}")

    solutions = [best[name] for name in sorted(best, key=sequence_index)]
    total_score = round(sum(float(row["score_estimate"]) for row in solutions), 6)

    ensure_dir(args.out_dir)
    ensure_dir(args.out_dir / "approx_sequences")
    payload = {
        "method": "Best valid per-sequence selection from existing runs",
        "source_count": len(sources),
        "candidate_count": considered,
        "valid_candidate_count": valid,
        "sequence_count": len(solutions),
        "estimated_total_score": total_score,
        "solutions": solutions,
    }
    dump_json(args.out_dir / "final_results.json", payload)

    with (args.out_dir / "final_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "name",
                "index",
                "length",
                "baseline_lc",
                "k",
                "final_lc",
                "objective_k_plus_l",
                "score_estimate",
                "profile_valid",
                "approximation_valid",
                "minimal_polynomial",
                "source_file",
            ],
        )
        writer.writeheader()
        for row in solutions:
            writer.writerow({key: row[key] for key in writer.fieldnames})

    report_lines = [
        "Final selected valid results",
        f"estimated_total_score: {total_score}",
        "",
    ]
    for row in solutions:
        report_lines.extend(
            [
                f"{row['name']} (i={row['index']})",
                f"- baseline LC: {row['baseline_lc']}",
                f"- k: {row['k']}",
                f"- final LC: {row['final_lc']}",
                f"- k+l: {row['objective_k_plus_l']}",
                f"- score: {row['score_estimate']}",
                f"- errors: {', '.join(str(x) for x in row['error_positions'])}",
                f"- minimal polynomial: {row['minimal_polynomial']}",
                f"- source: {row['source_file']}",
                "",
            ]
        )
        (args.out_dir / "approx_sequences" / f"{row['name']}_approx.txt").write_text(
            f"{row['name']} 逼近序列，长度{row['length']}：\n{row['approx_sequence']}\n",
            encoding="utf-8",
        )
    (args.out_dir / "final_report.txt").write_text("\n".join(report_lines), encoding="utf-8")

    print(args.out_dir / "final_results.json")
    print(args.out_dir / "final_summary.csv")
    print(f"estimated_total_score={total_score}")


if __name__ == "__main__":
    main()
