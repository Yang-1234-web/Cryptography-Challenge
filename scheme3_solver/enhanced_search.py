from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from scheme2_solver.bm import BMProfile, berlekamp_massey_profile


def next_power_of_two(n_len: int) -> int:
    out = 1
    while out < n_len:
        out <<= 1
    return out


def embed_to_power2(seq: List[int], target_len: int) -> List[int]:
    if target_len < len(seq):
        raise ValueError("target_len must be >= original length")
    if target_len == len(seq):
        return seq[:]
    out = seq[:]
    idx = 0
    while len(out) < target_len:
        out.append(seq[idx % len(seq)])
        idx += 1
    return out


def objective(k: int, lc: int) -> Tuple[int, int, int]:
    return (k + lc, lc, k)


@dataclass
class EnhancedConfig:
    max_iters: int = 40
    max_candidates: int = 120
    radius: int = 4
    random_probe: int = 24
    start_temp: float = 1.2
    end_temp: float = 0.05
    seed: int = 20260515


@dataclass
class EnhancedResult:
    best_sequence: List[int]
    best_flips: List[int]
    best_profile_1000: BMProfile
    best_profile_p2: BMProfile
    history: List[Dict[str, float]]
    power2_len: int


def _positions_from_profile(profile: BMProfile, radius: int) -> Dict[int, int]:
    score: Dict[int, int] = {}
    for pos in profile.jumps:
        for idx in range(max(0, pos - radius), pos + radius + 1):
            score[idx] = score.get(idx, 0) + 1
        score[pos] = score.get(pos, 0) + 3
    for pos in profile.discrepancies:
        score[pos] = score.get(pos, 0) + 1
    return score


def _build_candidates(
    seq: List[int],
    prof_p2: BMProfile,
    flips: Set[int],
    cfg: EnhancedConfig,
    rng: random.Random,
) -> List[int]:
    n_len = len(seq)
    score_p2 = _positions_from_profile(prof_p2, cfg.radius)
    score: Dict[int, int] = {}

    # Map p2 indices back to first n_len positions by modulo projection.
    for idx, sc in score_p2.items():
        j = idx % n_len
        score[j] = score.get(j, 0) + sc

    for pos in flips:
        score[pos] = score.get(pos, 0) + 2

    ranked = sorted(score.keys(), key=lambda x: (-score[x], x))
    candidates = ranked[: cfg.max_candidates]

    need = max(0, cfg.max_candidates + cfg.random_probe - len(candidates))
    if need > 0:
        remaining = [i for i in range(n_len) if i not in set(candidates)]
        if remaining:
            candidates.extend(rng.sample(remaining, min(need, len(remaining))))
    return candidates


def enhanced_salagean_stamp_search(original: List[int], cfg: EnhancedConfig) -> EnhancedResult:
    rng = random.Random(cfg.seed)
    n_len = len(original)
    p2_len = next_power_of_two(n_len)

    current = original[:]
    current_flips: Set[int] = set()
    history: List[Dict[str, float]] = []

    best_seq = current[:]
    best_flips: Set[int] = set()
    best_prof_1000 = berlekamp_massey_profile(current)
    best_prof_p2 = berlekamp_massey_profile(embed_to_power2(current, p2_len))
    best_obj = objective(0, best_prof_1000.lc)

    for iteration in range(1, cfg.max_iters + 1):
        temp = cfg.start_temp + (cfg.end_temp - cfg.start_temp) * (iteration - 1) / max(1, cfg.max_iters - 1)
        prof_1000 = berlekamp_massey_profile(current)
        prof_p2 = berlekamp_massey_profile(embed_to_power2(current, p2_len))
        current_obj = objective(len(current_flips), prof_1000.lc)
        candidates = _build_candidates(current, prof_p2, current_flips, cfg, rng)

        if not candidates:
            break

        local_best = None
        local_best_obj = None
        local_best_prof1000 = None
        local_best_profp2 = None

        for pos in candidates:
            current[pos] ^= 1
            cand_prof1000 = berlekamp_massey_profile(current)
            cand_profp2 = berlekamp_massey_profile(embed_to_power2(current, p2_len))
            cand_k = len(current_flips) - 1 if pos in current_flips else len(current_flips) + 1

            # Blend finite-length objective with power2-domain guidance.
            blended_lc = cand_prof1000.lc + int(round(0.15 * cand_profp2.lc))
            cand_obj = (cand_k + blended_lc, cand_prof1000.lc, cand_k)
            current[pos] ^= 1

            if local_best_obj is None or cand_obj < local_best_obj:
                local_best = pos
                local_best_obj = cand_obj
                local_best_prof1000 = cand_prof1000
                local_best_profp2 = cand_profp2

        if local_best is None or local_best_obj is None:
            break

        # Simulated annealing style acceptance: always accept better; maybe accept slightly worse.
        delta = local_best_obj[0] - (current_obj[0] + int(round(0.15 * prof_p2.lc)))
        accept = delta <= 0
        if not accept:
            prob = math.exp(-delta / max(temp, 1e-6))
            accept = rng.random() < prob

        if not accept:
            history.append(
                {
                    "iter": float(iteration),
                    "accepted": 0.0,
                    "flip_pos": float(local_best),
                    "k": float(len(current_flips)),
                    "lc_1000": float(prof_1000.lc),
                    "lc_p2": float(prof_p2.lc),
                    "objective": float(len(current_flips) + prof_1000.lc),
                }
            )
            continue

        current[local_best] ^= 1
        if local_best in current_flips:
            current_flips.remove(local_best)
        else:
            current_flips.add(local_best)

        new_prof1000 = local_best_prof1000 if local_best_prof1000 is not None else berlekamp_massey_profile(current)
        new_profp2 = local_best_profp2 if local_best_profp2 is not None else berlekamp_massey_profile(embed_to_power2(current, p2_len))
        new_obj = objective(len(current_flips), new_prof1000.lc)

        if new_obj < best_obj:
            best_obj = new_obj
            best_seq = current[:]
            best_flips = set(current_flips)
            best_prof_1000 = new_prof1000
            best_prof_p2 = new_profp2

        history.append(
            {
                "iter": float(iteration),
                "accepted": 1.0,
                "flip_pos": float(local_best),
                "k": float(len(current_flips)),
                "lc_1000": float(new_prof1000.lc),
                "lc_p2": float(new_profp2.lc),
                "objective": float(len(current_flips) + new_prof1000.lc),
            }
        )

    return EnhancedResult(
        best_sequence=best_seq,
        best_flips=sorted(best_flips),
        best_profile_1000=best_prof_1000,
        best_profile_p2=best_prof_p2,
        history=history,
        power2_len=p2_len,
    )
