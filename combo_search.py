"""
Phase 2: k-limited combinatorial search (optimized).

Strategy:
- k=1: perturbation scores (all positions)
- k=2: exhaustive C(top_n, 2)
- k=3+: greedy extension from best previous-k results
- Budget doubles for sequences 5-7 (higher score weight)

Uses bitset BM for speed. Avoids exhaustive for k>=3 to stay fast.
"""

from __future__ import annotations

import argparse
import itertools
import random
import time
from pathlib import Path
from typing import Dict, List, Set, Tuple

from bitset_bm import (
    berlekamp_massey_bitset,
    validate_profile_bitset,
    bitseq_from_list,
    bitseq_to_list,
    BitsetBMProfile,
)
from scorer import _perturbation_scores
from scheme2_solver.sequence_io import (
    diff_positions,
    dump_json,
    ensure_dir,
    legal_score_estimate,
    load_all_sequences,
    poly_to_string,
    sequence_index,
)

repo_root = Path(__file__).resolve().parent


def _flip(seq_int: int, pos: int) -> int:
    return seq_int ^ (1 << pos)


def _flip_multi(seq_int: int, positions: Set[int]) -> int:
    mask = 0
    for p in positions:
        mask |= 1 << p
    return seq_int ^ mask


def _evaluate(
    seq_int: int,
    flips: Set[int],
    baseline_lc: int,
    seq_idx: int,
    n_len: int,
) -> Tuple[int, int, BitsetBMProfile, float] | None:
    """Returns (k+LC, LC, profile, score) or None if invalid."""
    flipped = _flip_multi(seq_int, flips)
    bits = bitseq_to_list(flipped, n_len)
    prof = berlekamp_massey_bitset(bits)
    k = len(flips)
    sc = legal_score_estimate(k, prof.lc, seq_idx, baseline_lc, validate_profile_bitset(bits, prof))
    if sc <= 0:
        return None
    return (k + prof.lc, prof.lc, prof, sc)


def combo_search(
    original: List[int],
    seq_idx: int,
    budget: int = 1,
) -> List[dict]:
    """
    budget=1: normal, budget=2: double search (for seq 5-7).
    """
    n_len = len(original)
    seq_int = bitseq_from_list(original)
    baseline = berlekamp_massey_bitset(original)
    baseline_lc = baseline.lc

    top_n = 40 * budget
    k3_extend = 25 * budget
    k4_extend = 20 * budget
    beam_width = 150 * budget
    max_k = 8 if budget >= 2 else 6

    # ── k=1: perturbation ──
    pert = _perturbation_scores(original, n_len)
    ranked = sorted(pert.keys(), key=lambda p: (-pert[p], p))
    top_positions = ranked[:top_n]

    best_per_k: Dict[int, Tuple[Set[int], int, int, BitsetBMProfile, float]] = {}
    all_results: List[Tuple[Set[int], int, int, BitsetBMProfile, float]] = []

    for pos, delta in pert.items():
        if delta <= 0:
            continue
        flips = {pos}
        result = _evaluate(seq_int, flips, baseline_lc, seq_idx, n_len)
        if result:
            obj, lc, prof, sc = result
            entry = (flips, obj, lc, prof, sc)
            all_results.append(entry)
            if 1 not in best_per_k or obj < best_per_k[1][1] or (obj == best_per_k[1][1] and lc < best_per_k[1][2]):
                best_per_k[1] = entry

    n_k1 = len(all_results)
    best_k1 = best_per_k.get(1, (set(), 9999, 0, baseline, 0))
    print(f"    k=1: {n_k1} valid, best k+LC={best_k1[1]}")

    # ── k=2: exhaustive over top positions ──
    top_k2 = top_positions[:min(top_n, 35 + 5 * budget)]
    for combo in itertools.combinations(top_k2, 2):
        flips = set(combo)
        result = _evaluate(seq_int, flips, baseline_lc, seq_idx, n_len)
        if result:
            obj, lc, prof, sc = result
            entry = (flips, obj, lc, prof, sc)
            all_results.append(entry)
            if 2 not in best_per_k or obj < best_per_k[2][1] or (obj == best_per_k[2][1] and lc < best_per_k[2][2]):
                best_per_k[2] = entry

    n_k2 = len(list(itertools.combinations(top_k2, 2)))
    best_k2 = best_per_k.get(2, (set(), 9999, 0, baseline, 0))
    print(f"    k=2: {n_k2} evaluated, best k+LC={best_k2[1]}")

    # ── k=3+: greedy extension ──
    prev_results = [v for v in all_results if len(v[0]) == 2]
    for k in range(3, max_k + 1):
        if not prev_results:
            break
        visited: Set[frozenset] = set()
        for flips, _, _, _, _ in prev_results:
            visited.add(frozenset(flips))

        candidates: List[Tuple[Set[int], int, int, BitsetBMProfile, float]] = []
        extend_from = top_positions[: (k3_extend if k == 3 else k4_extend)]

        for flips, _, _, _, _ in prev_results[:beam_width]:
            for pos in extend_from:
                if pos in flips:
                    continue
                new_flips = set(flips) | {pos}
                fset = frozenset(new_flips)
                if fset in visited:
                    continue
                visited.add(fset)
                result = _evaluate(seq_int, new_flips, baseline_lc, seq_idx, n_len)
                if result:
                    obj, lc, prof, sc = result
                    entry = (new_flips, obj, lc, prof, sc)
                    candidates.append(entry)
                    all_results.append(entry)

        if not candidates:
            break
        candidates.sort(key=lambda x: (x[1], x[2], len(x[0])))
        # Keep best (dedup by similar k+LC)
        kept: List[Tuple[Set[int], int, int, BitsetBMProfile, float]] = []
        seen_keys: Set[Tuple[int, int, int]] = set()
        for flips, obj, lc, prof, sc in candidates:
            key = (obj, lc, len(flips))
            if key in seen_keys:
                continue
            seen_keys.add(key)
            kept.append((flips, obj, lc, prof, sc))
            if len(kept) >= beam_width:
                break

        if kept:
            best_per_k[k] = kept[0]
            prev_results = kept
            print(f"    k={k}: {len(candidates)} evaluated, {len(kept)} kept, best k+LC={kept[0][1]}")
        else:
            break

    # ── Local refinement: for top results, try single-position mutations ──
    refined: List[Tuple[Set[int], int, int, BitsetBMProfile, float]] = []
    visited_refine: Set[frozenset] = set()
    for flips, obj, lc, prof, sc in all_results[:30]:
        # try removing each flip
        for p in flips:
            new_flips = set(flips) - {p}
            fset = frozenset(new_flips)
            if fset in visited_refine:
                continue
            visited_refine.add(fset)
            result = _evaluate(seq_int, new_flips, baseline_lc, seq_idx, n_len)
            if result and result[0] < obj:  # result[0] = new k+LC
                refined.append((new_flips,) + result)
        # try replacing each flip with neighbours
        for p in flips:
            for d in (-2, -1, 1, 2):
                nb = p + d
                if nb < 0 or nb >= n_len or nb in flips:
                    continue
                new_flips = (set(flips) - {p}) | {nb}
                fset = frozenset(new_flips)
                if fset in visited_refine:
                    continue
                visited_refine.add(fset)
                result = _evaluate(seq_int, new_flips, baseline_lc, seq_idx, n_len)
                if result and result[0] < obj:
                    refined.append((new_flips,) + result)

    if refined:
        refined.sort(key=lambda x: (x[1], x[2]))
        best_refined = refined[0]
        all_results.extend(refined)
        print(f"    refine: {len(refined)} improvements, best k+LC={best_refined[1]}")

    # ── Sort and dedup ──
    seen: Set[Tuple[int, int, int]] = set()
    unique: List[Tuple[Set[int], int, int, BitsetBMProfile, float]] = []
    all_results.sort(key=lambda x: (x[1], x[2], len(x[0])))
    for flips, obj, lc, prof, sc in all_results:
        key = (obj, lc, len(flips))
        if key in seen:
            continue
        seen.add(key)
        unique.append((flips, obj, lc, prof, sc))

    # ── Convert to output ──
    rows: List[dict] = []
    for flips, obj, lc, prof, sc in unique[:200]:
        rows.append({
            "k": len(flips),
            "lc": lc,
            "k_plus_lc": obj,
            "score": round(sc, 6),
            "flips": sorted(flips),
            "profile": prof,
            "approx": bitseq_to_list(_flip_multi(seq_int, flips), n_len),
        })
    return rows


def _build_solution_row(
    name: str, row: dict, original: List[int], source_label: str
) -> dict:
    prof: BitsetBMProfile = row["profile"]
    approx = row["approx"]
    errors = diff_positions(original, approx)
    seq_idx = sequence_index(name)
    baseline = berlekamp_massey_bitset(original)
    sc = legal_score_estimate(len(errors), prof.lc, seq_idx, baseline.lc, validate_profile_bitset(approx, prof))
    return {
        "name": name,
        "index": seq_idx,
        "length": len(original),
        "baseline_lc": baseline.lc,
        "k": len(errors),
        "final_lc": prof.lc,
        "objective_k_plus_l": len(errors) + prof.lc,
        "score_estimate": round(sc, 6),
        "minimal_polynomial": poly_to_string(prof.coeffs),
        "minimal_polynomial_coeffs": prof.coeffs,
        "error_positions": errors,
        "profile_valid": validate_profile_bitset(approx, prof),
        "approximation_valid": sc > 0,
        "init_state": approx[:prof.lc] if prof.lc > 0 else [],
        "approx_sequence": approx,
        "source_file": f"combo_search/{source_label}",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 2: combinatorial k-error search.")
    parser.add_argument("--input-dir", type=Path, default=repo_root / "赛题一附件")
    parser.add_argument("--out-dir", type=Path, default=repo_root / "combo_outputs")
    parser.add_argument("--seed", type=int, default=20260515)
    parser.add_argument("--sequences", type=str, default="", help="Comma-separated, empty=all")
    args = parser.parse_args()

    seq_map = load_all_sequences(args.input_dir)
    random.seed(args.seed)
    ensure_dir(args.out_dir)

    target = set(int(x) for x in args.sequences.split(",") if x.strip()) if args.sequences else set()
    items = sorted(seq_map.items(), key=lambda kv: sequence_index(kv[0]))

    solutions: List[dict] = []
    total_best = 0.0
    t0 = time.perf_counter()

    for name, original in items:
        seq_idx = sequence_index(name)
        if target and seq_idx not in target:
            continue

        baseline_lc = berlekamp_massey_bitset(original).lc
        budget = 2 if seq_idx >= 5 else 1

        print(f"\n{'='*50}")
        print(f"{name} (i={seq_idx}): baseline LC={baseline_lc}, budget={budget}")
        print(f"{'='*50}")

        t_seq = time.perf_counter()
        rows = combo_search(original, seq_idx, budget)
        elapsed = time.perf_counter() - t_seq

        if not rows:
            print(f"  No valid results ({elapsed:.1f}s)")
            continue

        best = rows[0]
        print(f"  >>> Best: k={best['k']}, LC={best['lc']}, k+LC={best['k_plus_lc']}, "
              f"score={best['score']:.6f}, time={elapsed:.1f}s")

        current_best = total_best  # will be recomputed
        for row in rows[:40]:  # top 40 per sequence
            sol = _build_solution_row(name, row, original, f"{name}_combo")
            solutions.append(sol)

        total_best += best["score"]

    total_time = time.perf_counter() - t0
    payload = {
        "method": "Combinatorial k-error search (Phase 2 optimized)",
        "config": {"seed": args.seed},
        "sequence_count": len(set(s["name"] for s in solutions)),
        "solution_count": len(solutions),
        "estimated_total_score": round(total_best, 6),
        "solutions": solutions,
    }
    out_path = args.out_dir / "step2_solutions.json"
    dump_json(out_path, payload)
    print(f"\n{'='*60}")
    print(f"Total time: {total_time:.1f}s")
    print(f"Estimated total score: {round(total_best, 6)}")
    print(f"Output: {out_path.resolve()}")


if __name__ == "__main__":
    main()
