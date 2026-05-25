"""
Phase 1: Candidate position scoring via perturbation + multi-signal BM.

Core method: flip each position, run bitset BM, measure LC delta.
This directly measures "how much does flipping this bit help."
Supplemented by BM-profile signals and known-error neighbourhoods.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Dict, List, Tuple

from bitset_bm import berlekamp_massey_bitset, BitsetBMProfile
from scheme2_solver.sequence_io import load_all_sequences, load_json


def _perturbation_scores(
    original: List[int], n_len: int, budget: int | None = None
) -> Dict[int, float]:
    """
    Flip each position, measure LC delta. Positive = LC drops (good).
    If budget is set, sample that many random positions (for speed).
    Returns dict position → delta_LC.
    """
    baseline = berlekamp_massey_bitset(original)
    scores: Dict[int, float] = {}

    positions = list(range(n_len))
    if budget is not None and budget < n_len:
        rng = random.Random(42)
        positions = rng.sample(positions, budget)

    for i in positions:
        original[i] ^= 1
        prof = berlekamp_massey_bitset(original)
        original[i] ^= 1
        scores[i] = float(baseline.lc - prof.lc)

    return scores


def _bm_signal_scores(
    profile: BitsetBMProfile, n_len: int, weight: float
) -> Dict[int, float]:
    scores: Dict[int, float] = {}
    for pos in profile.jumps:
        scores[pos] = scores.get(pos, 0.0) + 2.0 * weight
        for d in (-2, -1, 1, 2):
            nb = pos + d
            if 0 <= nb < n_len:
                scores[nb] = scores.get(nb, 0.0) + 0.5 * weight
    for pos in profile.discrepancies:
        scores[pos] = scores.get(pos, 0.0) + 1.0 * weight
    return scores


def _neighbourhood_scores(
    positions: List[int], n_len: int, weight: float
) -> Dict[int, float]:
    scores: Dict[int, float] = {}
    for p in positions:
        for d in (-2, -1, 0, 1, 2):
            nb = p + d
            if 0 <= nb < n_len:
                scores[nb] = scores.get(nb, 0.0) + weight
    return scores


def _merge_weighted(*weighted_dicts: Tuple[Dict[int, float], float]) -> Dict[int, float]:
    out: Dict[int, float] = {}
    for d, w in weighted_dicts:
        for k, v in d.items():
            out[k] = out.get(k, 0.0) + v * w
    return out


def build_candidate_set(
    original: List[int],
    best_approx: List[int] | None,
    rng: random.Random,
) -> Tuple[List[int], List[int], List[int]]:
    """Returns (H80, H60, H40) sorted by descending score."""
    n_len = len(original)

    # ── 1. Perturbation: flip each position, measure LC delta ──
    pert = _perturbation_scores(original, n_len)

    # ── 2. BM signal on original (fwd + rev) ──
    prof_fwd = berlekamp_massey_bitset(original)
    bm_fwd = _bm_signal_scores(prof_fwd, n_len, 1.0)
    rev = original[::-1]
    prof_rev = berlekamp_massey_bitset(rev)
    bm_rev_raw = _bm_signal_scores(prof_rev, n_len, 1.0)
    bm_rev: Dict[int, float] = {}
    for j, sc in bm_rev_raw.items():
        bm_rev[n_len - 1 - j] = bm_rev.get(n_len - 1 - j, 0.0) + sc

    # ── 3. BM signal on best approx ──
    bm_approx: Dict[int, float] = {}
    if best_approx is not None:
        prof_approx = berlekamp_massey_bitset(best_approx)
        bm_approx = _bm_signal_scores(prof_approx, n_len, 1.0)

    # ── 4. Neighbourhood of known errors ──
    nb_scores: Dict[int, float] = {}
    if best_approx is not None:
        errors = [i for i in range(n_len) if original[i] != best_approx[i]]
        nb_scores = _neighbourhood_scores(errors, n_len, 2.0)

    # ── 5. Random fill ──
    random_fill: Dict[int, float] = {}
    all_known = set(pert) | set(bm_fwd) | set(bm_rev) | set(bm_approx) | set(nb_scores)
    unscored = [i for i in range(n_len) if i not in all_known]
    if unscored:
        for i in rng.sample(unscored, min(20, len(unscored))):
            random_fill[i] = 0.01

    # Merge: perturbation is the dominant signal.
    merged = _merge_weighted(
        (pert, 1.0),
        (bm_fwd, 0.3),
        (bm_rev, 0.2),
        (bm_approx, 0.3),
        (nb_scores, 0.5),
        (random_fill, 1.0),
    )

    ranked = sorted(merged.keys(), key=lambda x: (-merged[x], x))
    H80 = ranked[:80]
    H60 = ranked[:60]
    H40 = ranked[:40]
    return H80, H60, H40


def coverage(positions: List[int], H: List[int]) -> float:
    h_set = set(H)
    return sum(1 for p in positions if p in h_set) / max(1, len(positions))


def main() -> None:
    repo_root = Path(__file__).resolve().parent
    input_dir = repo_root / "赛题一附件"
    seq_map = load_all_sequences(input_dir)

    final_json = repo_root / "final_results" / "final_results.json"
    best_map: Dict[str, Tuple[List[int], BitsetBMProfile]] = {}
    if final_json.exists():
        data = load_json(final_json)
        for row in data["solutions"]:
            name = row["name"]
            approx = row["approx_sequence"]
            prof = berlekamp_massey_bitset(approx)
            best_map[name] = (approx, prof)

    rng = random.Random(20260515)

    print("sequence | H40 cov | H60 cov | H80 cov | top-5 H80 positions (score)")
    print("-" * 85)
    for name, original in sorted(seq_map.items()):
        best_approx, best_prof = best_map.get(name, (None, None))
        H80, H60, H40 = build_candidate_set(original, best_approx, rng)

        pert = _perturbation_scores(original, len(original))

        if best_approx is not None:
            errors = [i for i in range(len(original)) if original[i] != best_approx[i]]
            c40 = coverage(errors, H40)
            c60 = coverage(errors, H60)
            c80 = coverage(errors, H80)
        else:
            errors = []
            c40 = c60 = c80 = 0.0

        top5 = [(p, round(pert.get(p, 0), 1)) for p in H80[:5]]
        print(f" {name:4s}  | {c40:.2f}     | {c60:.2f}     | {c80:.2f}     | {top5}")

    print()
    print("Note: coverage measures overlap of H with CURRENT best error positions.")
    print("0% coverage does NOT mean H is bad — new solutions may use different errors.")
    print("Perturbation score is the dominant signal (flip → LC delta).")


if __name__ == "__main__":
    main()
