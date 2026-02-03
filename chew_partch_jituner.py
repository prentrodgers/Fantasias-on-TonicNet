#!/usr/bin/env python3
"""Context-aware just-intonation tuner inspired by Chew & Francois (2017).

This module re-implements the metrical-harmonic-field linear solver from the
paper while adding the option to substitute Harry Partch's One-Footed Bride
interval priorities (through 15-limit ratios) for the preferred targets. Each
chord is solved via weighted least squares that balances:
  * interval targets drawn from the tonality diamond,
  * light anchor forces that keep individual voices near their 12-TET seeds,
  * inter-chord continuity that resists large jumps between consecutive chords.

Usage example:
    python chew_partch_jituner.py bwv261 --tolerance 4 --limit-max 31 \
        --anchor-weights 0.05,0.0,0.0,0.05 --use-partch --passes 2

Outputs tuned cent arrays in Archive/chew-ji by default.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from typing import Dict, Iterable, Sequence, Tuple

import numpy as np

import adaptive_tuning_util as atu


@dataclass
class ChewPartchConfig:
    version: str
    tolerance_cents: int = 4
    limit_max: int = 31
    anchor_weights: Tuple[float, float, float, float] = (0.05, 0.02, 0.02, 0.05)
    interval_weight_scale: float = 1.0
    continuity_weight: float = 0.1
    passes: int = 1
    use_partch: bool = False
    output_subdir: str = "Archive/chew-ji"
    log_level: str = "INFO"


BASE_INTERVAL_RATIOS: Dict[int, Fraction] = {
    0: Fraction(1, 1),  # unison
    1: Fraction(16, 15),
    2: Fraction(9, 8),
    3: Fraction(6, 5),
    4: Fraction(5, 4),
    5: Fraction(4, 3),
    6: Fraction(7, 5),
    7: Fraction(3, 2),
    8: Fraction(8, 5),
    9: Fraction(5, 3),
    10: Fraction(9, 5),
    11: Fraction(15, 8),
}

PARTCH_ONE_FOOTED_BRIDE: Dict[int, Tuple[Fraction, ...]] = {
    # These ratios follow Partch's "interval power" ordering through the 15-limit.
    0: (Fraction(1, 1),),
    1: (Fraction(17, 16), Fraction(16, 15)),
    2: (Fraction(9, 8), Fraction(10, 9)),
    3: (Fraction(6, 5), Fraction(7, 6)),
    4: (Fraction(5, 4), Fraction(9, 7)),
    5: (Fraction(4, 3), Fraction(11, 8)),
    6: (Fraction(7, 5), Fraction(45, 32)),
    7: (Fraction(3, 2), Fraction(14, 9)),
    8: (Fraction(8, 5), Fraction(13, 8)),
    9: (Fraction(5, 3), Fraction(12, 7)),
    10: (Fraction(9, 5), Fraction(14, 8)),
    11: (Fraction(15, 8), Fraction(17, 9)),
}

# Interval weights roughly mirror the Chew & Francois consonance scale.
INTERVAL_WEIGHT_TABLE = {
    0: 0.4,
    1: 0.6,
    2: 0.7,
    3: 0.9,
    4: 0.9,
    5: 1.1,
    6: 0.6,
    7: 1.2,
    8: 0.8,
    9: 0.8,
    10: 0.6,
    11: 0.6,
}


def ratio_to_cents(ratio: Fraction) -> float:
    return float(1200.0 * np.log2(ratio.numerator / ratio.denominator))


def build_interval_lookup(limit_max: int) -> np.ndarray:
    tonal_diamond = atu.build_tonal_diamond(limit_max)
    logging.info(
        "Loaded tonal diamond with %d entries up to the %d-limit",
        tonal_diamond.shape[0],
        limit_max,
    )
    return tonal_diamond


def build_preference_table(use_partch: bool) -> Dict[int, float]:
    """Return desired cents per pitch-class gap, optionally using Partch ratios."""
    result: Dict[int, float] = {}
    for pc, ratio in BASE_INTERVAL_RATIOS.items():
        result[pc] = ratio_to_cents(ratio)
    if use_partch:
        for pc, ratio_candidates in PARTCH_ONE_FOOTED_BRIDE.items():
            chosen = ratio_candidates[0]
            result[pc] = ratio_to_cents(chosen)
    return result


def select_interval_target(
    pc_a: int,
    pc_b: int,
    tonal_diamond: np.ndarray,
    tolerance_cents: int,
    preference_table: Dict[int, float],
) -> float:
    pc_diff = (pc_b - pc_a) % 12
    target_cents = preference_table.get(pc_diff, pc_diff * 100)
    idx = atu.best_ratio_index(target_cents, tolerance_cents, tonal_diamond)
    return tonal_diamond[idx, 1]


def solve_chord(
    midi_chord: np.ndarray,
    tonal_diamond: np.ndarray,
    tolerance_cents: int,
    anchor_weights: Tuple[float, ...],
    interval_weight_scale: float,
    continuity_weight: float,
    preference_table: Dict[int, float],
    prev_solution: np.ndarray | None,
) -> np.ndarray:
    n = len(midi_chord)
    pcs = midi_chord % 12
    constraints: list[np.ndarray] = []
    targets: list[float] = []
    weights: list[float] = []

    # Interval constraints with context weights.
    for i, j in combinations(range(n), 2):
        row = np.zeros(n)
        row[i] = -1.0
        row[j] = 1.0
        interval_target = select_interval_target(
            pcs[i], pcs[j], tonal_diamond, tolerance_cents, preference_table
        )
        constraints.append(row)
        targets.append(interval_target)
        pc_gap = abs(int(pcs[j] - pcs[i])) % 12
        interval_weight = INTERVAL_WEIGHT_TABLE.get(pc_gap, 0.5) * interval_weight_scale
        weights.append(interval_weight)

    # Voice anchors help keep soprano/bass stable without locking alto/tenor.
    base_cents = (midi_chord % 12) * 100.0
    for voice_idx in range(n):
        weight = anchor_weights[min(voice_idx, len(anchor_weights) - 1)]
        if weight <= 0:
            continue
        row = np.zeros(n)
        row[voice_idx] = 1.0
        constraints.append(row)
        targets.append(base_cents[voice_idx])
        weights.append(weight)

    # Continuity encourages smooth motion relative to prior chord solution.
    if prev_solution is not None and prev_solution.shape[0] == n and continuity_weight > 0:
        for voice_idx in range(n):
            row = np.zeros(n)
            row[voice_idx] = 1.0
            constraints.append(row)
            targets.append(prev_solution[voice_idx])
            weights.append(continuity_weight)

    A = np.vstack(constraints)
    b = np.asarray(targets)
    w = np.sqrt(np.asarray(weights)[:, None])
    weighted_A = A * w
    weighted_b = b * np.sqrt(np.asarray(weights))

    solution, *_ = np.linalg.lstsq(weighted_A, weighted_b, rcond=None)
    solution = np.mod(solution, 1200.0)
    solution = atu.force_pitch_class_match(solution, midi_chord)
    return solution


def tune_chorale(config: ChewPartchConfig) -> np.ndarray:
    base_dir = os.path.join(os.path.expanduser("~"), "Dropbox", "Tutorials", "TonicNet")
    archive_dir = os.path.join(base_dir, "Archive")
    tonal_diamond = build_interval_lookup(config.limit_max)
    preference_table = build_preference_table(config.use_partch)

    chorale_path = os.path.join(archive_dir, "tolerance-1")
    chorale_in_cents, top_notes, chorale, root, mode, keys = atu.load_chorale_in_cents(
        config.version,
        chorale_path,
    )
    logging.info(
        "Loaded %s (%s %s) with %d chords",
        config.version,
        keys[root],
        mode,
        chorale.shape[1],
    )

    tuned_pass = None
    for pass_idx in range(config.passes):
        logging.info("Starting tuning pass %d/%d", pass_idx + 1, config.passes)
        tuned_chords = []
        prev_solution = None
        for chord_idx, midi_chord in enumerate(chorale.T):
            tuned = solve_chord(
                midi_chord,
                tonal_diamond,
                config.tolerance_cents,
                config.anchor_weights,
                config.interval_weight_scale,
                config.continuity_weight,
                preference_table,
                prev_solution if tuned_pass is None else tuned_pass[chord_idx],
            )
            tuned_chords.append(tuned)
            prev_solution = tuned
            if chord_idx % 25 == 0:
                logging.debug("Chord %d pcs=%s cents=%s", chord_idx, midi_chord % 12, np.round(tuned, 2))
        tuned_pass = np.asarray(tuned_chords)

    tuned_pass = np.mod(tuned_pass, 1200.0)

    mismatches = 0
    for idx, (cent_values, midi_chord) in enumerate(zip(tuned_pass, chorale.T)):
        if not np.array_equal(atu.pitch_class_from_cents(cent_values), midi_chord % 12):
            mismatches += 1
            logging.warning("Pitch-class mismatch at chord %d", idx)
    logging.info("Pitch-class mismatches: %d", mismatches)

    output_dir = os.path.join(base_dir, config.output_subdir)
    os.makedirs(output_dir, exist_ok=True)
    partch_tag = "p" if config.use_partch else "std"
    anchor_tag = "-".join(f"{w:.2f}" for w in config.anchor_weights)
    output_path = os.path.join(
        output_dir,
        f"{config.version}-{partch_tag}-t{config.tolerance_cents}-lim{config.limit_max}-a{anchor_tag}.npy",
    )
    np.save(output_path, tuned_pass.T)
    logging.info("Saved tuned chorale to %s", output_path)
    return tuned_pass


def parse_anchor_weights(arg: str) -> Tuple[float, float, float, float]:
    parts = [float(x.strip()) for x in arg.split(",") if x.strip()]
    if len(parts) not in (2, 4):
        raise argparse.ArgumentTypeError("anchor weights must have 2 or 4 comma-separated values")
    if len(parts) == 2:
        return (parts[0], parts[1], parts[1], parts[0])
    return tuple(parts)  # type: ignore[return-value]


def parse_args(argv: Sequence[str]) -> ChewPartchConfig:
    parser = argparse.ArgumentParser(description="Chew & Partch inspired JI tuner")
    parser.add_argument("version", help="Chorale identifier, e.g. bwv261")
    parser.add_argument("--tolerance", type=int, default=4, help="Interval search tolerance in cents")
    parser.add_argument("--limit-max", type=int, default=31, help="Tonality diamond limit")
    parser.add_argument(
        "--anchor-weights",
        type=parse_anchor_weights,
        default="0.05,0.02,0.02,0.05",
        help="Comma-separated anchor weights (2 or 4 values)",
    )
    parser.add_argument(
        "--interval-weight-scale",
        type=float,
        default=1.0,
        help="Scale applied to the Chew interval weight table",
    )
    parser.add_argument(
        "--continuity-weight",
        type=float,
        default=0.1,
        help="Weight that enforces smooth motion across consecutive chords",
    )
    parser.add_argument("--passes", type=int, default=1, help="Sequential refinement passes")
    parser.add_argument("--use-partch", action="store_true", help="Substitute Partch interval priorities")
    parser.add_argument(
        "--output-subdir",
        default="Archive/chew-ji",
        help="Directory (relative to project root) for tuned .npy files",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level))
    return ChewPartchConfig(
        version=args.version,
        tolerance_cents=args.tolerance,
        limit_max=args.limit_max,
        anchor_weights=args.anchor_weights,
        interval_weight_scale=args.interval_weight_scale,
        continuity_weight=args.continuity_weight,
        passes=args.passes,
        use_partch=args.use_partch,
        output_subdir=args.output_subdir,
        log_level=args.log_level,
    )


def main(argv: Sequence[str] | None = None) -> None:
    config = parse_args(argv or sys.argv[1:])
    tune_chorale(config)


if __name__ == "__main__":
    main()
