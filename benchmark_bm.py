"""
Benchmark: compare bitset BM against original BM for correctness and speed.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

repo_root = Path(__file__).resolve().parent
sys.path.insert(0, str(repo_root))

from scheme2_solver.bm import berlekamp_massey_profile, validate_profile
from scheme2_solver.sequence_io import load_all_sequences, load_json
from bitset_bm import (
    BitsetBMProfile,
    berlekamp_massey_bitset,
    validate_profile_bitset,
    bitseq_from_list,
)


def compare_profiles(
    name: str, ref, bitset: BitsetBMProfile
) -> list[str]:
    errors: list[str] = []
    if ref.lc != bitset.lc:
        errors.append(f"{name}: LC mismatch {ref.lc} vs {bitset.lc}")
    if ref.coeffs != bitset.coeffs:
        errors.append(f"{name}: coeffs mismatch")
    if ref.jumps != bitset.jumps:
        errors.append(f"{name}: jumps mismatch {ref.jumps} vs {bitset.jumps}")
    if ref.discrepancies != bitset.discrepancies:
        errors.append(f"{name}: discrepancies mismatch")
    if len(bitset.coeffs) != bitset.lc + 1:
        errors.append(f"{name}: coeffs length != lc+1")
    return errors


def main() -> None:
    input_dir = repo_root / "赛题一附件"
    seq_map = load_all_sequences(input_dir)

    print("=" * 60)
    print("1. Correctness: original sequences")
    print("=" * 60)
    all_ok = True
    for name, bits in sorted(seq_map.items()):
        ref = berlekamp_massey_profile(bits)
        bsb = berlekamp_massey_bitset(bits)
        errs = compare_profiles(name, ref, bsb)
        if errs:
            all_ok = False
            for e in errs:
                print(f"  FAIL {e}")
        else:
            print(f"  OK   {name}: LC={ref.lc}")

    # Also verify approx sequences from final_results
    print()
    print("=" * 60)
    print("2. Correctness: approx sequences (final_results)")
    print("=" * 60)
    final_json = repo_root / "final_results" / "final_results.json"
    if final_json.exists():
        data = load_json(final_json)
        for row in data["solutions"]:
            name = row["name"]
            approx = row["approx_sequence"]
            ref = berlekamp_massey_profile(approx)
            bsb = berlekamp_massey_bitset(approx)
            errs = compare_profiles(name + "_approx", ref, bsb)
            if errs:
                all_ok = False
                for e in errs:
                    print(f"  FAIL {e}")
            else:
                valid_ref = validate_profile(approx, ref)
                valid_bsb = validate_profile_bitset(approx, bsb)
                if valid_ref != valid_bsb:
                    all_ok = False
                    print(f"  FAIL {name}: validate_profile mismatch")
                else:
                    print(f"  OK   {name}_approx: LC={ref.lc}, valid={valid_ref}")
    else:
        print("  (no final_results.json, skipping)")

    if not all_ok:
        print("\nCORRECTNESS CHECK FAILED — fix before proceeding")
        return

    # Speed benchmark
    print()
    print("=" * 60)
    print("3. Speed benchmark")
    print("=" * 60)

    all_seqs = []
    for bits in seq_map.values():
        all_seqs.append(bits)
    if final_json.exists():
        for row in data["solutions"]:
            all_seqs.append(row["approx_sequence"])

    n_warmup = 20
    n_trials = 200

    for impl_name, fn in [("original", berlekamp_massey_profile), ("bitset", berlekamp_massey_bitset)]:
        # warmup
        for _ in range(n_warmup):
            for bits in all_seqs:
                fn(bits)

        t0 = time.perf_counter()
        for _ in range(n_trials):
            for bits in all_seqs:
                fn(bits)
        elapsed = time.perf_counter() - t0
        n_calls = n_trials * len(all_seqs)
        avg_us = (elapsed / n_calls) * 1_000_000
        print(f"  {impl_name:10s}: {n_calls} calls, {elapsed:.3f}s total, {avg_us:.1f} us/call")

    print()
    print("All checks passed.")


if __name__ == "__main__":
    main()
