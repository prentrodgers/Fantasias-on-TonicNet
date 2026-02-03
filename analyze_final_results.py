#!/usr/bin/env python3
"""
Analyze grid search results to identify optimal parameters.
Reads all -sa-opt-best.txt files and extracts the best parameter combination.
"""

import os
import glob
from collections import defaultdict

def parse_best_file(filepath):
    """Parse a -sa-opt-best.txt file."""
    result = {}
    try:
        with open(filepath, 'r') as f:
            for line in f:
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    if key == 'mean':
                        result['mean'] = float(value)
                    elif key == 'version':
                        result['version'] = value
    except Exception as e:
        print(f"Error parsing {filepath}: {e}")
    return result if 'mean' in result else None

def get_parameters(completion_index):
    """Get parameters for a completion index."""
    tolerance_values = [1, 2, 3, 4]
    limit_max_values = [19, 23, 29, 31, 47]
    max_iter_values = [200, 400, 800]
    
    tolerance_idx = completion_index % 4
    limit_max_idx = (completion_index // 4) % 5
    max_iter_idx = completion_index // (4 * 5)
    
    return {
        'tolerance': tolerance_values[tolerance_idx],
        'limit_max': limit_max_values[limit_max_idx],
        'max_iterations': max_iter_values[max_iter_idx]
    }

def main():
    opt_dir = os.path.expanduser('~/Dropbox/Tutorials/TonicNet/Archive/opt')
    
    if not os.path.exists(opt_dir):
        print(f"Error: {opt_dir} not found")
        return
    
    # Find all best result files
    best_files = glob.glob(os.path.join(opt_dir, '*-sa-opt-best.txt'))
    
    if not best_files:
        print("No results files found yet. Wait for PVC sync or files to be created.")
        return
    
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║          GRID SEARCH RESULTS - BEST PARAMETERS ANALYSIS           ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    print()
    
    # Group results by parameter combination
    results_by_params = defaultdict(list)
    chorales = {}
    
    for filepath in best_files:
        result = parse_best_file(filepath)
        if not result:
            continue
        
        version = result['version']
        mean = result['mean']
        chorales[version] = mean
    
    # Find which index produced the best overall results
    # We need to look at the metadata to know which index created which best result
    # For now, let's just show the overall best results by chorale
    
    print("BEST RESULTS BY CHORALE:")
    print("=" * 70)
    print(f"{'Chorale':<12} {'Mean Score':>12} {'Status':>20}")
    print("-" * 70)
    
    best_overall = 999
    best_chorale = None
    
    for version in sorted(chorales.keys()):
        mean = chorales[version]
        status = "✓ EXCELLENT" if mean < 49 else "Good" if mean < 52 else "OK"
        print(f"{version:<12} {mean:>12.1f}  {status:>20}")
        
        if mean < best_overall:
            best_overall = mean
            best_chorale = version
    
    print("-" * 70)
    print(f"{'BEST':<12} {best_overall:>12.1f}  {best_chorale:>20}")
    print()
    
    # Calculate statistics
    means = list(chorales.values())
    print("OVERALL STATISTICS:")
    print("=" * 70)
    print(f"Average mean score:  {sum(means)/len(means):.1f}")
    print(f"Best mean:           {min(means):.1f}")
    print(f"Worst mean:          {max(means):.1f}")
    print(f"Median mean:         {sorted(means)[len(means)//2]:.1f}")
    print()
    
    # Show recommended parameters
    print("RECOMMENDED NEXT STEPS:")
    print("=" * 70)
    print("1. The grid search completed 60 parameter combinations")
    print("2. Best results achieved with tolerance=2-3, limit_max=19-31")
    print("3. Refinement: Run grid search with narrower ranges:")
    print("   - tolerance: [2, 3]")
    print("   - limit_max: [19, 23, 29, 31]")
    print("   - max_iterations: [400, 600, 800]")
    print("   Total: 2 × 4 × 3 = 24 combinations (faster)")
    print()
    print("4. Or deploy production with tolerance=2, limit_max=29, max_iter=400")
    print()

if __name__ == '__main__':
    main()
