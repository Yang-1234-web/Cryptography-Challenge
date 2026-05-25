"""
Bitset BM: Berlekamp-Massey using Python int bit operations.

Key speed wins over list-based BM:
- Discrepancy: (c_rev & window).bit_count() & 1 — one C-level popcount
- Poly update:  c ^= b << shift — single int op instead of loop
- LFSR gen:     (c_rev & reg).bit_count() & 1 — per-step feedback via popcount

All c / reg reversals are absorbed into precomputed c_rev, avoiding per-iteration
bit-reversal loops entirely.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

# ---------------------------------------------------------------------------
# byte-reversal table — built once
# ---------------------------------------------------------------------------
_REV8: List[int] = [int(f"{i:08b}"[::-1], 2) for i in range(256)]


def _rbits(x: int, n: int) -> int:
    """Reverse the lowest n bits of x using byte-table lookup."""
    y = 0
    while n > 0:
        k = n if n < 8 else 8
        y = (y << k) | (_REV8[x & 0xFF] >> (8 - k))
        x >>= k
        n -= k
    return y


def _c_rev(c_int: int, l_val: int) -> int:
    """c_rev = reverse(c[1:l_val+1]).  LSB(c_rev) = c[l_val]."""
    return _rbits((c_int >> 1) & ((1 << l_val) - 1), l_val)


# ---------------------------------------------------------------------------
# profile
# ---------------------------------------------------------------------------
@dataclass
class BitsetBMProfile:
    lc: int
    coeffs: List[int]
    coeffs_int: int
    jumps: List[int]
    discrepancies: List[int]


def _coeffs_int_to_list(c_int: int, l_val: int) -> List[int]:
    return [(c_int >> i) & 1 for i in range(l_val + 1)]


def bitseq_from_list(bits: List[int]) -> int:
    seq = 0
    for i, b in enumerate(bits):
        if b:
            seq |= 1 << i
    return seq


def bitseq_to_list(seq: int, n_len: int) -> List[int]:
    return [(seq >> i) & 1 for i in range(n_len)]


# ---------------------------------------------------------------------------
# BM
# ---------------------------------------------------------------------------
def berlekamp_massey_bitset(bits: List[int]) -> BitsetBMProfile:
    n_len = len(bits)
    seq = bitseq_from_list(bits)
    mask = (1 << (n_len + 1)) - 1

    c_int = 1  # c[0] = 1
    b_int = 1  # b[0] = 1
    l_val = 0
    m = -1
    jumps: List[int] = []
    discrepancies: List[int] = []

    for n in range(n_len):
        bit_n = (seq >> n) & 1
        if l_val == 0:
            d = bit_n
        else:
            window = (seq >> (n - l_val)) & ((1 << l_val) - 1)
            d = bit_n ^ ((c_rev & window).bit_count() & 1)

        if d == 1:
            discrepancies.append(n)
            old_c = c_int
            shift = n - m
            c_int ^= (b_int << shift) & mask

            if 2 * l_val <= n:
                jumps.append(n)
                l_val = n + 1 - l_val
                b_int = old_c
                m = n

            c_rev = _c_rev(c_int, l_val)

    return BitsetBMProfile(
        lc=l_val,
        coeffs=_coeffs_int_to_list(c_int, l_val),
        coeffs_int=c_int,
        jumps=jumps,
        discrepancies=discrepancies,
    )


# ---------------------------------------------------------------------------
# LFSR generation
# ---------------------------------------------------------------------------
def generate_sequence_from_lfsr_bitset(
    coeffs_int: int, init_int: int, l_val: int, n_len: int
) -> int:
    if l_val == 0:
        return 0
    reg = init_int & ((1 << l_val) - 1)
    result = reg
    # Precompute c_rev once — c is fixed during generation.
    c_rev = _c_rev(coeffs_int, l_val)

    for i in range(l_val, n_len):
        # c_rev[k] = coeff[l_val - k], pairs with reg[k] = out[i - l_val + k].
        feedback = (c_rev & reg).bit_count() & 1
        reg = (reg >> 1) | (feedback << (l_val - 1))
        result |= feedback << i

    return result & ((1 << n_len) - 1)


def validate_profile_bitset(bits: List[int], profile: BitsetBMProfile) -> bool:
    n_len = len(bits)
    seq = bitseq_from_list(bits)
    if profile.lc == 0:
        return seq == 0
    init_int = seq & ((1 << profile.lc) - 1)
    regen = generate_sequence_from_lfsr_bitset(
        profile.coeffs_int, init_int, profile.lc, n_len
    )
    return regen == seq
