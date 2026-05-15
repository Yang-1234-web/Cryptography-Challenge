from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class BMProfile:
    lc: int
    coeffs: List[int]
    jumps: List[int]
    discrepancies: List[int]


def berlekamp_massey_profile(bits: List[int]) -> BMProfile:
    n_len = len(bits)
    c = [0] * (n_len + 1)
    b = [0] * (n_len + 1)
    c[0] = 1
    b[0] = 1

    l_val = 0
    m = -1
    jumps: List[int] = []
    discrepancies: List[int] = []

    for n in range(n_len):
        d = bits[n]
        for i in range(1, l_val + 1):
            if c[i]:
                d ^= bits[n - i]

        if d == 1:
            discrepancies.append(n)
            t = c[:]
            shift = n - m
            max_i = n_len - shift
            for i in range(max_i + 1):
                if b[i]:
                    c[shift + i] ^= 1

            if 2 * l_val <= n:
                jumps.append(n)
                l_val = n + 1 - l_val
                b = t
                m = n

    return BMProfile(
        lc=l_val,
        coeffs=c[: l_val + 1],
        jumps=jumps,
        discrepancies=discrepancies,
    )


def generate_sequence_from_lfsr(coeffs: List[int], init: List[int], n_len: int) -> List[int]:
    l_val = len(coeffs) - 1
    if l_val == 0:
        return [0] * n_len
    if len(init) != l_val:
        raise ValueError("init length must equal L")
    out = init[:] + [0] * max(0, n_len - l_val)
    for i in range(l_val, n_len):
        nxt = 0
        for j in range(1, l_val + 1):
            if coeffs[j]:
                nxt ^= out[i - j]
        out[i] = nxt
    return out[:n_len]


def validate_profile(bits: List[int], profile: BMProfile) -> bool:
    l_val = profile.lc
    if l_val == 0:
        return all(bit == 0 for bit in bits)
    regen = generate_sequence_from_lfsr(profile.coeffs, bits[:l_val], len(bits))
    return regen == bits

