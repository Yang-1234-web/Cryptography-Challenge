from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List

from scheme2_solver.sequence_io import ensure_dir, load_json


def _format_errors(errors: List[int], limit: int = 120) -> str:
    if len(errors) <= limit:
        return ", ".join(str(x) for x in errors)
    head = ", ".join(str(x) for x in errors[:limit])
    return f"{head}, ... (total={len(errors)})"


def main() -> None:
    parser = argparse.ArgumentParser(description="Step 3: format solution report for reading/submission drafting.")
    parser.add_argument("--in-json", type=Path, default=Path("scheme2_outputs/step2_solutions.json"))
    parser.add_argument("--out-dir", type=Path, default=Path("scheme2_outputs"))
    args = parser.parse_args()

    ensure_dir(args.out_dir)
    data = load_json(args.in_json)
    solutions: List[Dict[str, Any]] = data["solutions"]

    lines: List[str] = []
    lines.append("方案二（滑动窗口 + B-M 局部修复）结果草案")
    lines.append("")
    lines.append(f"序列条数: {data['sequence_count']}")
    lines.append(f"估计总分: {data['estimated_total_score']}")
    lines.append(f"参数: {data['config']}")
    lines.append("")

    for row in solutions:
        lines.append(f"{row['name']} (i={row['index']}, N={row['length']})")
        lines.append(f"- baseline LC: {row['baseline_lc']}")
        lines.append(f"- k: {row['k']}")
        lines.append(f"- final LC: {row['final_lc']}")
        lines.append(f"- objective k+l: {row['objective_k_plus_l']}")
        lines.append(f"- estimated score: {row['score_estimate']}")
        lines.append(f"- profile valid: {row['profile_valid']}")
        lines.append(f"- approximation valid: {row.get('approximation_valid', row['final_lc'] < row['baseline_lc'])}")
        lines.append(f"- minimal polynomial: {row['minimal_polynomial']}")
        lines.append(f"- error positions: {_format_errors(row['error_positions'])}")
        lines.append("")

    report_path = args.out_dir / "step3_report.txt"
    report_path.write_text("\n".join(lines), encoding="utf-8")

    csv_lines = [
        "name,index,length,baseline_lc,k,final_lc,objective_k_plus_l,score_estimate,profile_valid,approximation_valid,minimal_polynomial"
    ]
    for row in solutions:
        poly = str(row["minimal_polynomial"]).replace('"', '""')
        csv_lines.append(
            f"{row['name']},{row['index']},{row['length']},{row['baseline_lc']},{row['k']},{row['final_lc']},"
            f"{row['objective_k_plus_l']},{row['score_estimate']},{row['profile_valid']},"
            f"{row.get('approximation_valid', row['final_lc'] < row['baseline_lc'])},\"{poly}\""
        )
    csv_path = args.out_dir / "step3_summary.csv"
    try:
        csv_path.write_text("\n".join(csv_lines), encoding="utf-8")
    except PermissionError:
        # Common on Windows if the CSV is open in Excel/WPS.
        from datetime import datetime

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = args.out_dir / f"step3_summary_{stamp}.csv"
        csv_path.write_text("\n".join(csv_lines), encoding="utf-8")

    print(str(report_path.resolve()))
    print(str(csv_path.resolve()))


if __name__ == "__main__":
    main()
