from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple


def load_sequence_from_txt(path: Path) -> List[int]:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"\[(.*?)\]", text, flags=re.S)
    if not match:
        raise ValueError(f"Cannot find sequence list in: {path}")
    raw_values = [x.strip() for x in match.group(1).split(",") if x.strip()]
    seq = [int(x) for x in raw_values]
    if any(bit not in (0, 1) for bit in seq):
        raise ValueError(f"Non-binary value found in: {path}")
    return seq


def load_all_sequences(input_dir: Path) -> Dict[str, List[int]]:
    files = sorted(input_dir.glob("序列*.txt"))
    if not files:
        raise FileNotFoundError(f"No input files matched '序列*.txt' in {input_dir}")
    data: Dict[str, List[int]] = {}
    for path in files:
        name = path.stem
        data[name] = load_sequence_from_txt(path)
    return data


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def dump_json(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def sequence_index(name: str) -> int:
    match = re.search(r"(\d+)$", name)
    if not match:
        raise ValueError(f"Cannot parse sequence index from: {name}")
    return int(match.group(1))


def poly_to_string(coeffs: List[int]) -> str:
    l_val = len(coeffs) - 1
    if l_val < 0:
        return "0"
    if l_val == 0:
        return "1"
    terms: List[str] = [f"x^{l_val}" if l_val > 1 else "x"]
    for i in range(1, l_val + 1):
        if coeffs[i] == 0:
            continue
        exp = l_val - i
        if exp > 1:
            terms.append(f"x^{exp}")
        elif exp == 1:
            terms.append("x")
        else:
            terms.append("1")
    return " + ".join(terms)


def hamming_distance(a: List[int], b: List[int]) -> int:
    if len(a) != len(b):
        raise ValueError("Sequence length mismatch")
    return sum((x ^ y) for x, y in zip(a, b))


def diff_positions(a: List[int], b: List[int]) -> List[int]:
    if len(a) != len(b):
        raise ValueError("Sequence length mismatch")
    return [i for i, (x, y) in enumerate(zip(a, b)) if x != y]


def score_estimate(k: int, l_val: int, seq_idx: int) -> float:
    if k + l_val <= 0:
        return 0.0
    return ((1000.0 / (k + l_val)) - 1.5) * seq_idx


def is_valid_approximation(baseline_lc: int, final_lc: int, profile_valid: bool = True) -> bool:
    return profile_valid and final_lc < baseline_lc


def legal_score_estimate(k: int, l_val: int, seq_idx: int, baseline_lc: int, profile_valid: bool = True) -> float:
    if not is_valid_approximation(baseline_lc, l_val, profile_valid):
        return 0.0
    return score_estimate(k, l_val, seq_idx)


def summarize_solution_row(
    name: str,
    seq_idx: int,
    n: int,
    baseline_lc: int,
    final_lc: int,
    k: int,
    poly: str,
    errors: List[int],
) -> Dict[str, object]:
    return {
        "name": name,
        "index": seq_idx,
        "length": n,
        "baseline_lc": baseline_lc,
        "k": k,
        "final_lc": final_lc,
        "objective_k_plus_l": k + final_lc,
        "approximation_valid": is_valid_approximation(baseline_lc, final_lc),
        "score_estimate": round(legal_score_estimate(k, final_lc, seq_idx, baseline_lc), 6),
        "minimal_polynomial": poly,
        "error_positions": errors,
    }

