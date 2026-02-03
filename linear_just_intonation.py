#!/usr/bin/env python3
"""Linear-system Just Intonation tuner inspired by Chew & Francois (2017).

This script builds a system of linear equations per chord whose solutions are
cent-values (log-frequencies) that best satisfy interval constraints drawn
from the tonality diamond (up to the 17-limit by default).  The approach
follows the spirit of "Metrical Harmonic Fields for Just Intonation" and the
reference implementation at https://gitlab.com/tp3/JustIntonation, but is
adapted to the chorale data used in this repository.

Given a chorale name (e.g. bwv257), the script loads the archived cent and
MIDI arrays, solves each chord independently, and writes the tuned chorale to
`Archive/linear-ji/<version>-cents.npy`.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from typing import Sequence

import numpy as np

import adaptive_tuning_util as atu
import diamond_music_utils as dmu  # noqa: F401 (build_tonal_diamond uses it internally)


@dataclass
class LinearJITuningConfig:
    version: str
    tolerance_cents: int = 6
    limit_max: int = 17
    anchor_weight: float = 0.5
    output_subdir: str = "Archive/linear-ji"
    save_intermediate: bool = False


def _fraction_to_cents(ratio: Fraction) -> float:
    """Convert an exact ratio to cents."""
    return float(1200.0 * np.log2(float(ratio)))


_JI_INTERVAL_TARGETS = {
    0: Fraction(1, 1),   # unison
    1: Fraction(16, 15), # diatonic semitone
    2: Fraction(9, 8),   # whole tone
    3: Fraction(6, 5),   # minor third
    4: Fraction(5, 4),   # major third
    5: Fraction(4, 3),   # perfect fourth
    6: Fraction(7, 5),   # tritone (septimal)
    7: Fraction(3, 2),   # perfect fifth
    8: Fraction(8, 5),   # minor sixth
    9: Fraction(5, 3),   # major sixth
    10: Fraction(9, 5),  # minor seventh
    11: Fraction(15, 8), # major seventh
}

_JI_INTERVAL_CENTS = {pc: _fraction_to_cents(ratio) for pc, ratio in _JI_INTERVAL_TARGETS.items()}


def _build_interval_lookup(limit_max: int) -> np.ndarray:
    """Return tonal diamond array [ratio, cents, complexity]."""
    tonal_diamond = atu.build_tonal_diamond(limit_max)
    logging.info(
        "Loaded tonal diamond with %s intervals up to the %d-limit",
        tonal_diamond.shape[0],
        limit_max,
    )
    return tonal_diamond


def _desired_interval_cents(
    pc_a: int,
    pc_b: int,
    tonal_diamond: np.ndarray,
    tolerance_cents: int,
) -> float:
    """Pick the closest diamond interval to the just target for this pitch-class gap."""
    pc_diff = (pc_b - pc_a) % 12
    target_cents = _JI_INTERVAL_CENTS.get(pc_diff, pc_diff * 100)
    idx = atu.best_ratio_index(target_cents, tolerance_cents, tonal_diamond)
    return tonal_diamond[idx, 1]


def _solve_chord_linear_system(
    midi_chord: np.ndarray,
    tonal_diamond: np.ndarray,
    tolerance_cents: int,
    anchor_weight: float,
) -> np.ndarray:
    """Solve for cent values of a single chord via least squares."""
    n = len(midi_chord)
    base_cents = (midi_chord % 12) * 100
    pcs = midi_chord % 12
    constraints = []
    targets = []

    for i, j in combinations(range(n), 2):
        row = np.zeros(n)
        row[i] = -1.0
        row[j] = 1.0
        interval_cents = _desired_interval_cents(pcs[i], pcs[j], tonal_diamond, tolerance_cents)
        constraints.append(row)
        targets.append(interval_cents)

    for voice in range(n):
        row = np.zeros(n)
        row[voice] = anchor_weight
        constraints.append(row)
        targets.append(anchor_weight * base_cents[voice])

    constraints = np.vstack(constraints)
    targets = np.asarray(targets)
    solution, *_ = np.linalg.lstsq(constraints, targets, rcond=None)
    solution = (solution + 1200.0) % 1200.0
    solution = atu.force_pitch_class_match(solution, midi_chord)
    return solution


def tune_chorale(config: LinearJITuningConfig) -> np.ndarray:
    numpy_dir = os.path.join(os.path.expanduser("~"), "Dropbox", "Tutorials", "TonicNet")
    archive_dir = os.path.join(numpy_dir, "Archive")
    tonal_diamond = _build_interval_lookup(config.limit_max)

    local_numpy_dir = os.path.join(archive_dir, f"tolerance-{config.tolerance_cents//100 or 1}")
    chorale_in_cents, top_notes, chorale, root, mode, keys = atu.load_chorale_in_cents(
        config.version,
        local_numpy_dir,
    )
    logging.info(
        "Loaded chorale %s (%s %s) with %d chords",
        config.version,
        keys[root],
        mode,
        chorale.shape[1],
    )

    tuned_chords = []
    for chord_idx, midi_chord in enumerate(chorale.T):
        tuned = _solve_chord_linear_system(
            midi_chord,
            tonal_diamond,
            config.tolerance_cents,
            config.anchor_weight,
        )
        tuned_chords.append(tuned)
        if chord_idx % 25 == 0:
            logging.info(
                "Chord %d tuned pcs=%s cents=%s",
                chord_idx,
                midi_chord % 12,
                np.round(tuned, 1),
            )

    tuned_chords = np.asarray(tuned_chords)
    tuned_chords = np.mod(tuned_chords, 1200.0)  # keep cents within a single octave
    mismatches = _count_pitch_class_mismatches(tuned_chords, chorale)
    if mismatches:
        logging.warning("Detected %d pitch-class mismatches in tuned chorale", mismatches)
    else:
        logging.info("All tuned chords match original pitch classes.")

    output_dir = os.path.join(numpy_dir, config.output_subdir)
    os.makedirs(output_dir, exist_ok=True)
    anchor_tag = f"a{config.anchor_weight}"
    output_path = os.path.join(output_dir, f"{config.version}-{anchor_tag}-t{config.tolerance_cents}-cents.npy")
    np.save(output_path, tuned_chords.T)
    logging.info("Saved tuned chorale to %s", output_path)
    return tuned_chords


def _count_pitch_class_mismatches(tuned_chords: np.ndarray, chorale: np.ndarray) -> int:
    mismatches = 0
    for idx, (cent_values, midi_chord) in enumerate(zip(tuned_chords, chorale.T)):
        pcs = atu.pitch_class_from_cents(cent_values)
        targets = midi_chord % 12
        if not np.array_equal(pcs, targets):
            mismatches += 1
            logging.debug(
                "Mismatch at chord %d: pcs=%s targets=%s cents=%s",
                idx,
                pcs,
                targets,
                np.round(cent_values, 1),
            )
    return mismatches


def parse_args(argv: Sequence[str]) -> LinearJITuningConfig:
    parser = argparse.ArgumentParser(description="Linear-system just intonation tuner")
    parser.add_argument("version", help="Chorale identifier, e.g. bwv257")
    parser.add_argument("--tolerance", type=int, default=6, help="Interval search tolerance in cents")
    parser.add_argument("--limit_max", type=int, default=17, help="Tonality diamond limit (prime limit)")
    parser.add_argument(
        "--anchor_weight",
        type=float,
        default=0.05,
        help="Weight applied to keep each voice near its 12-TET reference" # lower is better sounding
    )
    parser.add_argument(
        "--log_level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level))
    return LinearJITuningConfig(
        version=args.version,
        tolerance_cents=args.tolerance,
        limit_max=args.limit_max,
        anchor_weight=args.anchor_weight,
    )


def main(argv: Sequence[str] | None = None) -> None:
    config = parse_args(argv or sys.argv[1:])
    tune_chorale(config)


if __name__ == "__main__":
    main()
