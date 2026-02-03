#!/usr/bin/env python3
"""
Chord Tuning Optimization using Simulated Annealing

Continuously optimizes Bach chorale tunings using simulated annealing to find
better just intonation ratios while preserving pitch classes. 

Run repeatedly as a Kubernetes job to continuously seek better results across all chorales.
Saves only the best performing files, overwriting previous versions.

Optimal parameters (validated):
  - Initial temperature: 52.0
  - Cooling rate: 0.9
  - Max iterations: 160

Usage:
  python optimize_chords_sa.py [--dry-run] [--verbose]
  
  --dry-run    : Show what would be done without modifying files
  --verbose    : Enable detailed logging output
"""

import logging
import os
import sys
import numpy as np
from math import exp
from itertools import permutations
import argparse
from pathlib import Path


def setup_paths():
    """Configure Python path for required modules."""
    user = 'prent'
    base_dir = os.path.join('/home', user, 'Dropbox')
    diamond_dir = os.path.join(base_dir, 'Tutorials', 'Diamond_Music')
    tonicnet_dir = os.path.join(base_dir, "Tutorials", "TonicNet")
    numpy_dir = os.path.join(base_dir, 'Tutorials', 'TonicNet', 'Archive', 'opt')
    
    # Use /tmp for logs when running in Kubernetes container
    log_dir = '/tmp' if os.getenv('KUBERNETES_SERVICE_HOST') else tonicnet_dir
    
    for directory in [diamond_dir, tonicnet_dir]:
        abs_dir = os.path.abspath(directory)
        if abs_dir not in sys.path:
            sys.path.insert(0, abs_dir)
    
    return {
        'base_dir': base_dir,
        'diamond_dir': diamond_dir,
        'tonicnet_dir': tonicnet_dir,
        'numpy_dir': numpy_dir,
        'log_dir': log_dir
    }


def setup_logger(log_file, verbose=False):
    """Setup logging configuration."""
    root = logging.getLogger()
    root.handlers.clear()
    
    level = logging.DEBUG if verbose else logging.WARNING
    root.setLevel(level)
    
    # File handler
    fh = logging.FileHandler(log_file, mode='w')
    fh.setLevel(level)
    
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%d'
    )
    fh.setFormatter(formatter)
    root.addHandler(fh)
    
    # Console handler for important messages
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(levelname)s: %(message)s')
    ch.setFormatter(console_formatter)
    root.addHandler(ch)


def find_cent_value_prev_target(pitch_class_target, pitch_class_chord_prev, 
                                 cent_value_chord_prev, chord_num):
    """Find cent value in previous chord for target pitch class."""
    if pitch_class_target in pitch_class_chord_prev:
        cent_value_target = np.unique(
            cent_value_chord_prev[np.where(pitch_class_chord_prev == pitch_class_target)]
        )[0]
        logging.debug(f'chord#{chord_num}: found pitch class {pitch_class_target}')
    else:
        logging.debug(f'chord#{chord_num}: pitch class {pitch_class_target} not found in prev')
        cent_value_target = None
    return cent_value_target


def build_straw_man_chord_simulated_annealing(cent_value_chord, cent_value_chord_prev, chord_num,
                                              tolerance=1, chord_scorer=None,
                                              low_number_ratios=None, tonal_diamond=None,
                                              initial_temperature=52.0, cooling_rate=0.9,
                                              max_iterations=160):
    """
    Build a straw man chord using simulated annealing to escape local minima.
    
    Algorithm:
    1. Start with greedy solution as initial state
    2. Iteratively try alternative ratio choices for random intervals
    3. Accept improvements always
    4. Accept worse solutions with decreasing probability (temperature cooling)
    5. This helps avoid getting stuck in local minima
    
    Args:
        cent_value_chord: Current chord cent values
        cent_value_chord_prev: Previous chord cent values for continuity hints
        chord_num: Chord index for logging
        tolerance: Cent tolerance for ratio selection
        chord_scorer: ChordScorer instance for evaluating chord quality
        low_number_ratios: LowNumberRatioIntervals instance for ratio lookup
        tonal_diamond: Tonal diamond array of ratios
        initial_temperature: Starting temperature for acceptance probability
        cooling_rate: Factor to multiply temperature by each iteration
        max_iterations: Number of SA iterations to perform
        
    Returns:
        Tuple of (optimized_cent_values, changed_count, unchanged_count)
    """
    logging.info(f'chord#{chord_num} Starting SA optimization (tolerance={tolerance})')
    
    import adaptive_tuning_util as atu
    
    rng = np.random.default_rng()
    
    pitch_class_chord_current = atu.pitch_class_from_cents(cent_value_chord)
    pitch_class_chord_prev = atu.pitch_class_from_cents(cent_value_chord_prev)
    chord_size = cent_value_chord.shape[0]
    pitch_class_chord = atu.pitch_class_from_cents(cent_value_chord)
    
    best_cent_value_chord_so_far = cent_value_chord.copy()
    best_cent_value_score = 9999
    changed_cent_value_count = 0
    
    # Initial pass: standard greedy algorithm to get starting state
    current_chord = cent_value_chord.copy()
    for interval_inx in permutations(np.arange(chord_size), 2):
        pitch_class_interval = np.array([pitch_class_chord[interval_inx[0]], 
                                         pitch_class_chord[interval_inx[1]]])
        cent_value_interval = np.array([current_chord[interval_inx[0]], 
                                        current_chord[interval_inx[1]]])
        
        pitch_class_delta, pitch_class_moves, pitch_class_target = atu.pitch_class_interval(
            pitch_class_interval)
        cent_value_delta, cent_value_moves, cent_value_target = atu.cent_value_interval(
            cent_value_interval)
        
        cent_value_target = find_cent_value_prev_target(pitch_class_target, 
                                                        pitch_class_chord_prev,
                                                        cent_value_chord_prev, chord_num)
        indices_to_tonal_diamond, _ = low_number_ratios.select_ratios(cent_value_interval,
                                                                      cent_value_target,
                                                                      tolerance)
        
        if len(indices_to_tonal_diamond) == 0:
            continue
        
        interval_choice = 0
        saved_chord = current_chord.copy()
        current_chord[interval_inx[1]] = (cent_value_interval[0] +
                                          tonal_diamond[indices_to_tonal_diamond[interval_choice]][1] *
                                          cent_value_moves) % 1200
        proposed_score = chord_scorer.score_chord(current_chord, tolerance=tolerance)
        
        if proposed_score >= best_cent_value_score:
            current_chord = saved_chord.copy()
        else:
            changed_cent_value_count += 1
            best_cent_value_chord_so_far = current_chord.copy()
            best_cent_value_score = proposed_score
    
    current_chord = best_cent_value_chord_so_far.copy()
    current_score = best_cent_value_score
    
    # Simulated annealing phase: try to escape local minima
    temperature = initial_temperature
    for iteration in range(max_iterations):
        if temperature < 0.01:
            break
        
        # Pick a random interval to perturb
        interval_inx = (rng.integers(0, chord_size), rng.integers(0, chord_size))
        if interval_inx[0] == interval_inx[1]:
            temperature *= cooling_rate
            continue
        
        pitch_class_interval = np.array([pitch_class_chord[interval_inx[0]],
                                         pitch_class_chord[interval_inx[1]]])
        cent_value_interval = np.array([current_chord[interval_inx[0]],
                                        current_chord[interval_inx[1]]])
        
        pitch_class_delta, pitch_class_moves, pitch_class_target = atu.pitch_class_interval(
            pitch_class_interval)
        cent_value_delta, cent_value_moves, cent_value_target = atu.cent_value_interval(
            cent_value_interval)
        
        cent_value_target = find_cent_value_prev_target(pitch_class_target,
                                                        pitch_class_chord_prev,
                                                        cent_value_chord_prev, chord_num)
        indices_to_tonal_diamond, _ = low_number_ratios.select_ratios(cent_value_interval,
                                                                      cent_value_target,
                                                                      tolerance)
        
        if len(indices_to_tonal_diamond) < 2:
            temperature *= cooling_rate
            continue
        logging.info(f'chord#{chord_num} SA iter#{iteration} temp={temperature:.2f} {indices_to_tonal_diamond = }, {[atu.limit_format(tonal_diamond[i]) for i in indices_to_tonal_diamond] = }')
        # Try a random alternative ratio (not the first one)
        ratio_choice_idx = rng.integers(1, min(5, len(indices_to_tonal_diamond)))
        test_chord = current_chord.copy()
        test_chord[interval_inx[1]] = (cent_value_interval[0] +
                                       tonal_diamond[indices_to_tonal_diamond[ratio_choice_idx]][1] *
                                       cent_value_moves) % 1200
        test_score = chord_scorer.score_chord(test_chord, tolerance=tolerance)
        
        # Accept decision
        if test_score < current_score:
            # Always accept improvement
            current_chord = test_chord.copy()
            current_score = test_score
            
            if test_score < best_cent_value_score:
                best_cent_value_chord_so_far = test_chord.copy()
                best_cent_value_score = test_score
                logging.debug(f'chord#{chord_num} SA: new best {test_score:.1f}')
        else:
            # Accept worse solution with probability based on temperature
            delta_score = test_score - current_score
            acceptance_prob = np.exp(-delta_score / temperature)
            if rng.random() < acceptance_prob:
                current_chord = test_chord.copy()
                current_score = test_score
        
        temperature *= cooling_rate
    
    proposed_cent_value_chord, _ = atu.rearrange_notes(best_cent_value_chord_so_far,
                                                        pitch_class_chord_current)
    
    return proposed_cent_value_chord, changed_cent_value_count, chord_size - changed_cent_value_count


def process_chorale(version, numpy_dir, output_dir=None, tolerance=4, limit_max=19,
                    initial_temperature=52.0, cooling_rate=0.9, max_iterations=160,
                    dry_run=False):
    """
    Process a single chorale with SA optimization.
    
    Args:
        version: Chorale version (e.g., 'bwv253')
        numpy_dir: Directory containing chorale numpy files
        output_dir: Directory to write output files (defaults to numpy_dir)
        tolerance: Cent tolerance for ratio selection
        limit_max: Tonal diamond limit
        initial_temperature: SA initial temperature
        cooling_rate: SA cooling rate
        max_iterations: SA max iterations
        dry_run: If True, don't save files
        
    Returns:
        Dict with results: {mean, max, min, median, path}
    """
    if output_dir is None:
        output_dir = numpy_dir
    import adaptive_tuning_util as atu
    
    logging.info(f"Processing {version}...")
    
    # Load chorale data
    try:
        cent_value_chorale, _, chorale, _, _, _ = atu.load_chorale_in_cents(
            version, numpy_dir, werck_top_notes=False, twelve_tet=True)
    except Exception as e:
        logging.error(f"Failed to load {version}: {e}")
        return None
    
    # Setup optimization tools
    tonal_diamond = atu.build_tonal_diamond(limit_max)[:-1]
    chord_scorer = atu.ChordScorer(tonal_diamond)
    low_number_ratios = atu.LowNumberRatioIntervals(tonal_diamond)
    
    # Process all chords
    sa_cent_value_chorale = np.zeros_like(chorale.T, dtype=float)
    sa_scores = np.zeros(chorale.T.shape[0])
    
    cent_value_chord_prev = np.zeros(4)
    prev_midi_chord = np.zeros(4, dtype=int)
    
    for chord_num in range(cent_value_chorale.shape[1]):
        initial_cent_value_chord = cent_value_chorale[:, chord_num].copy()
        initial_midi_chord = chorale[:, chord_num]
        
        if not np.array_equal(prev_midi_chord, initial_midi_chord):
            initial_pitch_class_chord = initial_midi_chord % 12
            initial_pitch_class_chord_compressed, pitch_class_inverse = atu.perturb(
                initial_pitch_class_chord, spread=0)
            initial_cent_value_chord_compressed, cent_value_inverse = atu.perturb(
                initial_cent_value_chord, spread=0)
            
            tuned_cent_value_chord_compressed, _, _ = build_straw_man_chord_simulated_annealing(
                initial_cent_value_chord_compressed, cent_value_chord_prev, chord_num,
                tolerance=tolerance, chord_scorer=chord_scorer,
                low_number_ratios=low_number_ratios, tonal_diamond=tonal_diamond,
                initial_temperature=initial_temperature, cooling_rate=cooling_rate,
                max_iterations=max_iterations)
            
            tuned_cent_value_chord = tuned_cent_value_chord_compressed[cent_value_inverse]
            prev_midi_chord = initial_midi_chord.copy()
            cent_value_chord_prev = tuned_cent_value_chord.copy()
        
        sa_cent_value_chorale[chord_num] = cent_value_chord_prev.copy()
        sa_scores[chord_num] = chord_scorer.score_chord(cent_value_chord_prev,
                                                        tolerance=tolerance)
    
    # Compute statistics
    mean_score = np.mean(sa_scores)
    max_score = np.max(sa_scores)
    min_score = np.min(sa_scores)
    median_score = np.median(sa_scores)
    
    # Save results to output_dir (which may be /tmp in Kubernetes)
    output_file = os.path.join(output_dir, f'{version}-sa-opt.npy')
    
    if not dry_run:
        np.save(output_file, sa_cent_value_chorale.T)
        logging.info(f"{version}: Saved to {output_file}")
    else:
        logging.info(f"{version}: Would save to {output_file} (dry-run mode)")
    
    return {
        'version': version,
        'mean': mean_score,
        'max': max_score,
        'min': min_score,
        'median': median_score,
        'path': output_file,
        'shape': sa_cent_value_chorale.T.shape
    }


def load_previous_results(numpy_dir, chorale_list):
    """Load previous optimization scores to identify best versions."""
    previous_results = {}
    
    for version in chorale_list:
        score_file = os.path.join(numpy_dir, f'{version}-sa-opt-best.npy')
        meta_file = os.path.join(numpy_dir, f'{version}-sa-opt-best.txt')
        
        if os.path.exists(meta_file):
            try:
                with open(meta_file, 'r') as f:
                    lines = f.readlines()
                    for line in lines:
                        if 'mean:' in line:
                            mean_score = float(line.split('mean:')[1].split()[0])
                            previous_results[version] = {
                                'mean': mean_score,
                                'path': score_file
                            }
                            break
            except Exception as e:
                logging.warning(f"Failed to read {meta_file}: {e}")
    
    return previous_results


def save_best_result(result, numpy_dir, previous_results):
    """Save result if it's better than previous best."""
    version = result['version']
    current_mean = result['mean']
    
    is_better = False
    comparison_msg = ""
    
    if version not in previous_results:
        is_better = True
        comparison_msg = "first run"
    else:
        previous_mean = previous_results[version]['mean']
        improvement = previous_mean - current_mean
        if improvement > 0:
            is_better = True
            comparison_msg = f"improvement of {improvement:.1f} (was {previous_mean:.1f})"
        else:
            comparison_msg = f"worse by {-improvement:.1f} (was {previous_mean:.1f})"
    
    if is_better:
        # Save best version
        src_file = result['path']
        best_file = src_file.replace('-sa-opt.npy', '-sa-opt-best.npy')
        meta_file = src_file.replace('-sa-opt.npy', '-sa-opt-best.txt')
        
        try:
            import shutil
            shutil.copy2(src_file, best_file)
            
            # Save metadata
            with open(meta_file, 'w') as f:
                f.write(f"version: {version}\n")
                f.write(f"mean: {current_mean:.1f}\n")
                f.write(f"median: {result['median']:.1f}\n")
                f.write(f"min: {result['min']:.1f}\n")
                f.write(f"max: {result['max']:.1f}\n")
            
            logging.info(f"✓ {version}: NEW BEST ({comparison_msg})")
            return True
        except Exception as e:
            logging.error(f"Failed to save best for {version}: {e}")
            return False
    else:
        logging.info(f"  {version}: No improvement ({comparison_msg})")
        return False


def main():
    """Main optimization loop."""
    parser = argparse.ArgumentParser(
        description='Chord tuning optimization using simulated annealing',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('--dry-run', action='store_true',
                        help='Show what would be done without modifying files')
    parser.add_argument('--verbose', action='store_true',
                        help='Enable detailed logging')
    parser.add_argument('--tolerance', type=int, default=4,
                        help='Cent tolerance for ratio selection (default: 4)')
    parser.add_argument('--limit-max', type=int, default=19,
                        help='Tonal diamond limit (default: 19)')
    parser.add_argument('--initial-temperature', type=float, default=52.0,
                        help='SA initial temperature (default: 52.0)')
    parser.add_argument('--cooling-rate', type=float, default=0.9,
                        help='SA cooling rate (default: 0.9)')
    parser.add_argument('--max-iterations', type=int, default=160,
                        help='SA maximum iterations (default: 160)')
    
    args = parser.parse_args()
    
    # Setup
    paths = setup_paths()
    numpy_dir = paths['numpy_dir']
    tonicnet_dir = paths['tonicnet_dir']
    log_dir = paths['log_dir']
    output_dir = numpy_dir
    
    # Verify output directory is accessible and writable
    try:
        os.makedirs(output_dir, exist_ok=True)
        test_file = os.path.join(output_dir, '.write-test')
        with open(test_file, 'w') as f:
            f.write('test')
        os.remove(test_file)
        print(f"✓ Output directory {output_dir} is writable")
    except PermissionError as e:
        print(f"⚠ Warning: Cannot write to {output_dir} (permission denied)", file=sys.stderr)
        print(f"  Falling back to /tmp for this run", file=sys.stderr)
        output_dir = f'/tmp/optimize-chords-sa-{os.getpid()}'
        os.makedirs(output_dir, exist_ok=True)
        print(f"  Using temp directory: {output_dir}")
        logging.warning(f"Falling back to {output_dir} due to permission error on PVC")
    except Exception as e:
        print(f"⚠ Warning: Cannot write to {output_dir}: {e}", file=sys.stderr)
        print(f"  Will attempt to write anyway, but files may not persist", file=sys.stderr)
    
    log_file = os.path.join(log_dir, 'optimize_chords_sa.log')
    setup_logger(log_file, verbose=args.verbose)
    
    logging.info("=" * 80)
    logging.info("CHORD TUNING OPTIMIZATION - SIMULATED ANNEALING")
    logging.info("=" * 80)
    logging.info(f"Mode: {'DRY-RUN' if args.dry_run else 'PRODUCTION'}")
    logging.info(f"Log file: {log_file}")
    logging.info(f"Output directory: {output_dir}")
    
    # Configuration
    chorale_list = ['bwv253', 'bwv254', 'bwv255', 'bwv256', 'bwv257', 'bwv258',
                    'bwv259', 'bwv260', 'bwv261', 'bwv262', 'bwv263', 'bwv264']
    chorale_list = ['bwv253'] # just the first one for testing
    sa_params = {
        'tolerance': args.tolerance,
        'limit_max': args.limit_max,
        'initial_temperature': args.initial_temperature,
        'cooling_rate': args.cooling_rate,
        'max_iterations': args.max_iterations
    }
    
    logging.info(f"Processing {len(chorale_list)} chorales")
    logging.info(f"SA parameters: {sa_params}")
    
    # Load previous best results
    previous_results = load_previous_results(numpy_dir, chorale_list)
    logging.info(f"Previous best results: {len(previous_results)} versions")
    
    # Process all chorales
    print("\n" + "=" * 80)
    print("PROCESSING CHORALES")
    print("=" * 80 + "\n")
    
    results = {}
    improved_count = 0
    
    for version in chorale_list:
        result = process_chorale(version, numpy_dir, output_dir=output_dir, dry_run=args.dry_run, **sa_params)
        
        if result:
            results[version] = result
            
            if not args.dry_run:
                if save_best_result(result, numpy_dir, previous_results):
                    improved_count += 1
            
            print(f"{version:12} mean: {result['mean']:6.1f}  max: {result['max']:6.1f}  "
                  f"median: {result['median']:6.1f}  min: {result['min']:6.1f}")
    
    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    
    if results:
        means = [r['mean'] for r in results.values()]
        print(f"Processed: {len(results)} chorales")
        print(f"Improved:  {improved_count}")
        print(f"Average mean score: {np.mean(means):.1f}")
        print(f"Best mean score:    {np.min(means):.1f}")
        print(f"Worst mean score:   {np.max(means):.1f}")
    
    if not args.dry_run:
        logging.info("=" * 80)
        logging.info("OPTIMIZATION COMPLETE")
        logging.info("=" * 80)
        print(f"\nResults saved to: {numpy_dir}")
        print(f"Best versions tagged with '-best' suffix")
    else:
        print("\nDRY-RUN: No files were modified")


if __name__ == '__main__':
    main()
