from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from .bm import BMProfile, berlekamp_massey_profile


@dataclass
class SearchConfig:
    max_iters: int = 12
    candidate_radius: int = 3
    max_candidates: int = 40
    random_probe: int = 8
    seed: int = 20260515


@dataclass
class SearchResult:
    sequence: List[int]
    flips: List[int]
    profile: BMProfile
    history: List[Dict[str, int]]


def _objective(k: int, l_val: int) -> Tuple[int, int, int]:
    return (k + l_val, l_val, k)


def _build_candidates(
    n_len: int,
    profile: BMProfile,
    flips: Set[int],
    cfg: SearchConfig,
    rng: random.Random,
) -> List[int]:
    scores: Dict[int, int] = {}
    for pos in profile.jumps:
        for idx in range(max(0, pos - cfg.candidate_radius), min(n_len, pos + cfg.candidate_radius + 1)):
            scores[idx] = scores.get(idx, 0) + 1
        scores[pos] = scores.get(pos, 0) + 2

    step = max(1, len(profile.discrepancies) // max(1, cfg.max_candidates // 2))
    for i in range(0, len(profile.discrepancies), step):
        pos = profile.discrepancies[i]
        scores[pos] = scores.get(pos, 0) + 1

    for pos in flips:
        scores[pos] = scores.get(pos, 0) + 1

    ranked = sorted(scores.keys(), key=lambda x: (-scores[x], x))
    candidates = ranked[: cfg.max_candidates]

    needed = max(0, cfg.max_candidates + cfg.random_probe - len(candidates))
    if needed > 0:
        pool = [i for i in range(n_len) if i not in scores]
        if pool:
            picks = rng.sample(pool, min(needed, len(pool)))
            candidates.extend(picks)

    return candidates


def local_repair_search(original: List[int], cfg: SearchConfig) -> SearchResult:
    rng = random.Random(cfg.seed)
    seq = original[:]
    flips: Set[int] = set()
    history: List[Dict[str, int]] = []

    profile = berlekamp_massey_profile(seq)
    best_obj = _objective(0, profile.lc)

    for iteration in range(1, cfg.max_iters + 1):
        profile = berlekamp_massey_profile(seq)
        current_k = len(flips)
        current_obj = _objective(current_k, profile.lc)
        candidates = _build_candidates(len(seq), profile, flips, cfg, rng)

        best_move = None
        best_move_obj = None
        best_move_profile = None

        for pos in candidates:
            seq[pos] ^= 1
            cand_profile = berlekamp_massey_profile(seq)
            cand_k = current_k - 1 if pos in flips else current_k + 1
            cand_obj = _objective(cand_k, cand_profile.lc)
            seq[pos] ^= 1

            if best_move_obj is None or cand_obj < best_move_obj:
                best_move = pos
                best_move_obj = cand_obj
                best_move_profile = cand_profile

        if best_move is None or best_move_obj is None or best_move_profile is None:
            break

        allow_equal_obj_with_lower_lc = best_move_obj[0] == current_obj[0] and best_move_obj[1] < current_obj[1]
        if not (best_move_obj < current_obj or allow_equal_obj_with_lower_lc):
            break

        seq[best_move] ^= 1
        if best_move in flips:
            flips.remove(best_move)
        else:
            flips.add(best_move)

        history.append(
            {
                "iter": iteration,
                "flip_pos": best_move,
                "k": len(flips),
                "lc": best_move_profile.lc,
                "objective": len(flips) + best_move_profile.lc,
            }
        )
        best_obj = min(best_obj, _objective(len(flips), best_move_profile.lc))

    final_profile = berlekamp_massey_profile(seq)
    return SearchResult(
        sequence=seq,
        flips=sorted(flips),
        profile=final_profile,
        history=history,
    )

