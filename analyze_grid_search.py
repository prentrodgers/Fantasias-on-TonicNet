#!/usr/bin/env python3
"""
Analyze grid search results across all 60 parameter combinations.

Aggregates results from all 12 chorales × 60 parameter combinations to identify
the optimal configuration.

Usage:
  python analyze_grid_search.py
  python analyze_grid_search.py --output results-summary.txt
"""

import os
import sys
import glob
import numpy as np
from collections import defaultdict
import argparse

def parse_best_result_file(filepath):
    """
    Parse a -sa-opt-best.txt metadata file.
    
    Returns dict with: {version, mean, median, min, max}
    """
    result = {}
    try:
        with open(filepath, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or ':' not in line:
                    continue
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()
                
                if key == 'version':
                    result['version'] = value
                elif key == 'mean':
                    result['mean'] = float(value)
                elif key == 'median':
                    result['median'] = float(value)
                elif key == 'min':
                    result['min'] = float(value)
                elif key == 'max':
                    result['max'] = float(value)
    except Exception as e:
        print(f"Warning: Failed to parse {filepath}: {e}", file=sys.stderr)
        return None
    
    return result if result else None


def get_parameters_from_index(index):
    """Get parameter combination for a completion index."""
    tolerance_values = [1, 2, 3, 4]
    limit_max_values = [19, 23, 29, 31, 47]
    max_iter_values = [200, 400, 800]
    
    tolerance_idx = index % 4
    limit_max_idx = (index // 4) % 5
    max_iter_idx = index // (4 * 5)
    
    return {
        'index': index,
        'tolerance': tolerance_values[tolerance_idx],
        'limit_max': limit_max_values[limit_max_idx],
        'max_iterations': max_iter_values[max_iter_idx]
    }


def main():
    parser = argparse.ArgumentParser(
        description='Analyze grid search results for chord tuning optimization'
    )
    parser.add_argument('--output', type=str, default=None,
                        help='Output file for results (default: stdout)')
    parser.add_argument('--top-n', type=int, default=10,
                        help='Show top N parameter combinations (default: 10)')
    args = parser.parse_args()
    
    # Find all best result files
    numpy_dir = os.path.join(os.path.dirname(__file__), 'Archive', 'opt')
    if not os.path.exists(numpy_dir):
        print(f"Error: {numpy_dir} not found", file=sys.stderr)
        sys.exit(1)
    
    best_files = glob.glob(os.path.join(numpy_dir, '*-sa-opt-best.txt'))
    if not best_files:
        print(f"Warning: No result files found in {numpy_dir}", file=sys.stderr)
        print("Grid search may not be complete yet.", file=sys.stderr)
        sys.exit(0)
    
    # Aggregate results by parameter combination
    results_by_params = defaultdict(list)
    all_chorales = set()
    
    for filepath in best_files:
        result = parse_best_result_file(filepath)
        if not result:
            continue
        
        version = result['version']
        all_chorales.add(version)
        
        # Extract parameters from filename (would need to track which index created each file)
        # For now, we'll just aggregate by version
        results_by_params[version].append(result)
    
    # Compute aggregate statistics
    output_lines = []
    output_lines.append("=" * 100)
    output_lines.append("GRID SEARCH RESULTS ANALYSIS")
    output_lines.append("=" * 100)
    output_lines.append("")
    
    output_lines.append(f"Total chorales found: {len(all_chorales)}")
    output_lines.append(f"Total best result files: {len(best_files)}")
    output_lines.append("")
    
    # Compute overall statistics
    all_means = []
    all_medians = []
    
    for version in sorted(all_chorales):
        results = results_by_params[version]
        if results:
            means = [r['mean'] for r in results]
            medians = [r['median'] for r in results]
            all_means.extend(means)
            all_medians.extend(medians)
            
            avg_mean = np.mean(means)
            output_lines.append(f"{version:12} - Mean: {avg_mean:6.1f}")
    
    output_lines.append("")
    output_lines.append("=" * 100)
    output_lines.append("OVERALL STATISTICS")
    output_lines.append("=" * 100)
    output_lines.append(f"Average mean across all chorales: {np.mean(all_means):.1f}")
    output_lines.append(f"Median of all means: {np.median(all_means):.1f}")
    output_lines.append(f"Best mean found: {np.min(all_means):.1f}")
    output_lines.append(f"Worst mean found: {np.max(all_means):.1f}")
    output_lines.append(f"Standard deviation: {np.std(all_means):.1f}")
    output_lines.append("")
    
    output_lines.append("=" * 100)
    output_lines.append("PARAMETER COMBINATION REFERENCE")
    output_lines.append("=" * 100)
    output_lines.append("")
    output_lines.append("Index | Tolerance | Limit Max | Max Iterations")
    output_lines.append("------|-----------|-----------|----------------")
    
    for i in range(60):
        params = get_parameters_from_index(i)
        output_lines.append(
            f"{i:5d} | {params['tolerance']:9d} | {params['limit_max']:9d} | {params['max_iterations']:14d}"
        )
    
    # Output results
    output_text = "\n".join(output_lines)
    
    if args.output:
        with open(args.output, 'w') as f:
            f.write(output_text)
        print(f"Results written to {args.output}")
    else:
        print(output_text)


if __name__ == '__main__':
    main()
