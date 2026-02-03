#!/usr/bin/env python3
"""
grid_search_sa.py

Grid search for optimize_chords_sa_v2.py parameters.
Tests combinations of: rolls, max_no_improve, limit_max, tolerance
Goal: Minimize score while reducing execution time where possible.

Usage:
    python grid_search_sa.py --chorale bwv261
    python grid_search_sa.py --chorale bwv261 --quick  # Fast exploration
    python grid_search_sa.py --chorale bwv261 --full   # Comprehensive search
"""

import subprocess
import time
import re
import argparse
import csv
import os
from datetime import datetime
from itertools import product


def run_optimization(chorale, rolls, max_no_improve, limit_max, tolerance):
    """Run optimize_chords_sa_v2.py with given parameters and capture results."""
    cmd = [
        'python', 'optimize_chords_sa_v2.py',
        '--chorale', chorale,
        '--dry-run',
        '--rolls', str(rolls),
        '--max_no_improve', str(max_no_improve),
        '--limit_max', str(limit_max),
        '--tolerance', str(tolerance),
    ]
    
    start_time = time.time()
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        elapsed = time.time() - start_time
        
        # Parse output for scores
        output = result.stdout + result.stderr
        
        # Look for summary line like: "bwv261       mean:   67.5  max:  172.0  median:   60.0  min:   33.0"
        score_match = re.search(
            r'mean:\s*([\d.]+)\s+max:\s*([\d.]+)\s+median:\s*([\d.]+)\s+min:\s*([\d.]+)',
            output
        )
        
        if score_match:
            return {
                'success': True,
                'mean': float(score_match.group(1)),
                'max': float(score_match.group(2)),
                'median': float(score_match.group(3)),
                'min': float(score_match.group(4)),
                'elapsed': elapsed,
                'output': output
            }
        else:
            return {
                'success': False,
                'error': 'Could not parse scores from output',
                'elapsed': elapsed,
                'output': output
            }
    except subprocess.TimeoutExpired:
        return {
            'success': False,
            'error': 'Timeout (300s)',
            'elapsed': 300.0,
            'output': ''
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'elapsed': time.time() - start_time,
            'output': ''
        }


def main():
    parser = argparse.ArgumentParser(description='Grid search for SA tuning parameters')
    parser.add_argument('--chorale', type=str, default='bwv261', help='Chorale to optimize')
    parser.add_argument('--quick', action='store_true', help='Quick exploration (fewer combinations)')
    parser.add_argument('--full', action='store_true', help='Full comprehensive search')
    parser.add_argument('--output', type=str, default=None, help='Output CSV file')
    args = parser.parse_args()
    
    # Define parameter grids
    if args.quick:
        # Quick exploration: fewer combinations
        param_grid = {
            'rolls': [4, 6, 8],
            'max_no_improve': [30, 50],
            'limit_max': [23, 29],  # Prime numbers
            'tolerance': [1, 2],
        }
    elif args.full:
        # Full comprehensive search
        param_grid = {
            'rolls': [3, 4, 5, 6, 7, 8],
            'max_no_improve': [25, 35, 50, 75],
            'limit_max': [23, 29, 31],  # Prime numbers between 23-31
            'tolerance': [1, 2, 3, 4],
        }
    else:
        # Default: balanced exploration based on log analysis
        # - Rolls: 5-8 matter for ~20% of chords (see log analysis)
        # - Most converge around 50-100 iterations, so max_no_improve 30-50 is reasonable
        # - Higher limit_max gives more ratio options but may slow things down
        param_grid = {
            'rolls': [4, 6, 8],
            'max_no_improve': [30, 40, 50],
            'limit_max': [23, 29, 31],  # Prime numbers
            'tolerance': [1, 2, 3],
        }
    
    # Generate all combinations
    param_names = list(param_grid.keys())
    param_values = list(param_grid.values())
    combinations = list(product(*param_values))
    
    total_combinations = len(combinations)
    
    print("=" * 80)
    print(f"GRID SEARCH FOR OPTIMIZE_CHORDS_SA_V2 - {args.chorale}")
    print("=" * 80)
    print(f"Parameter grid:")
    for name, values in param_grid.items():
        print(f"  {name}: {values}")
    print(f"\nTotal combinations: {total_combinations}")
    print(f"Estimated time: {total_combinations * 30:.0f} - {total_combinations * 90:.0f} seconds")
    print("=" * 80)
    print()
    
    # Set up output file
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = args.output or f'grid_search_{args.chorale}_{timestamp}.csv'
    
    results = []
    best_result = None
    best_mean = float('inf')
    
    with open(output_file, 'w', newline='') as csvfile:
        fieldnames = ['rolls', 'max_no_improve', 'limit_max', 'tolerance', 
                      'mean', 'max', 'median', 'min', 'elapsed', 'success']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for i, combo in enumerate(combinations, 1):
            params = dict(zip(param_names, combo))
            rolls = params['rolls']
            max_no_improve = params['max_no_improve']
            limit_max = params['limit_max']
            tolerance = params['tolerance']
            
            print(f"[{i}/{total_combinations}] rolls={rolls}, max_no_improve={max_no_improve}, "
                  f"limit_max={limit_max}, tolerance={tolerance} ... ", end='', flush=True)
            
            result = run_optimization(args.chorale, rolls, max_no_improve, limit_max, tolerance)
            
            if result['success']:
                row = {
                    'rolls': rolls,
                    'max_no_improve': max_no_improve,
                    'limit_max': limit_max,
                    'tolerance': tolerance,
                    'mean': result['mean'],
                    'max': result['max'],
                    'median': result['median'],
                    'min': result['min'],
                    'elapsed': f"{result['elapsed']:.1f}",
                    'success': True
                }
                writer.writerow(row)
                csvfile.flush()
                
                print(f"mean={result['mean']:.1f}, elapsed={result['elapsed']:.1f}s")
                
                # Track best result
                if result['mean'] < best_mean:
                    best_mean = result['mean']
                    best_result = {**params, **result}
                
                results.append({**params, **result})
            else:
                row = {
                    'rolls': rolls,
                    'max_no_improve': max_no_improve,
                    'limit_max': limit_max,
                    'tolerance': tolerance,
                    'mean': '',
                    'max': '',
                    'median': '',
                    'min': '',
                    'elapsed': f"{result['elapsed']:.1f}",
                    'success': False
                }
                writer.writerow(row)
                csvfile.flush()
                print(f"FAILED: {result.get('error', 'Unknown error')}")
    
    print()
    print("=" * 80)
    print("GRID SEARCH COMPLETE")
    print("=" * 80)
    print(f"Results saved to: {output_file}")
    print()
    
    if best_result:
        print("BEST CONFIGURATION:")
        print(f"  rolls={best_result['rolls']}, max_no_improve={best_result['max_no_improve']}, "
              f"limit_max={best_result['limit_max']}, tolerance={best_result['tolerance']}")
        print(f"  mean={best_result['mean']:.1f}, max={best_result['max']:.1f}, "
              f"median={best_result['median']:.1f}, min={best_result['min']:.1f}")
        print(f"  elapsed={best_result['elapsed']:.1f}s")
        print()
        print("RECOMMENDED COMMAND:")
        print(f"  python optimize_chords_sa_v2.py --chorale {args.chorale} --dry-run "
              f"--rolls {best_result['rolls']} --max_no_improve {best_result['max_no_improve']} "
              f"--limit_max {best_result['limit_max']} --tolerance {best_result['tolerance']}")
    
    # Also show time-efficient alternatives
    if results:
        # Sort by mean score, then by time
        sorted_by_score = sorted([r for r in results if r['success']], 
                                  key=lambda x: (x['mean'], x['elapsed']))
        
        # Find fastest that's within 5% of best score
        if sorted_by_score:
            best_score = sorted_by_score[0]['mean']
            threshold = best_score * 1.05  # Within 5%
            
            fast_good = sorted([r for r in sorted_by_score if r['mean'] <= threshold],
                              key=lambda x: x['elapsed'])
            
            if fast_good and fast_good[0] != best_result:
                print()
                print("FASTEST WITHIN 5% OF BEST SCORE:")
                r = fast_good[0]
                print(f"  rolls={r['rolls']}, max_no_improve={r['max_no_improve']}, "
                      f"limit_max={r['limit_max']}, tolerance={r['tolerance']}")
                print(f"  mean={r['mean']:.1f}, elapsed={r['elapsed']:.1f}s")


if __name__ == '__main__':
    main()
