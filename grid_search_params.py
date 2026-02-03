#!/usr/bin/env python3
"""
Grid search parameter mapping for Kubernetes indexed jobs.

Maps JOB_COMPLETION_INDEX to a specific parameter combination from the grid.

Grid specification:
  tolerance: [1, 2, 3, 4]
  limit_max: [19, 23, 29, 31, 47]
  max_iterations: [200, 400, 800]
  cooling_rate: 0.9 (fixed)
  initial_temperature: 52.0 (fixed)

Total combinations: 4 × 5 × 3 = 60

Usage:
  python grid_search_params.py 0
  python grid_search_params.py 15
  python grid_search_params.py 59
"""

import sys

def get_parameters(completion_index):
    """
    Get parameter combination for a given completion index.
    
    Refined grid search (24 combinations):
      tolerance: [2, 3]
      limit_max: [19, 23, 29, 31]
      max_iterations: [400, 600, 800]
    
    Args:
        completion_index: Integer from 0 to 23
        
    Returns:
        Dict with parameter values
    """
    tolerance_values = [2, 3]
    limit_max_values = [19, 23, 29, 31]
    max_iter_values = [400, 600, 800]
    
    # Calculate indices from completion_index
    tolerance_idx = completion_index % 2
    limit_max_idx = (completion_index // 2) % 4
    max_iter_idx = completion_index // (2 * 4)
    
    # Get values
    tolerance = tolerance_values[tolerance_idx]
    limit_max = limit_max_values[limit_max_idx]
    max_iterations = max_iter_values[max_iter_idx]
    
    return {
        'tolerance': tolerance,
        'limit_max': limit_max,
        'max_iterations': max_iterations,
        'initial_temperature': 52.0,
        'cooling_rate': 0.9
    }


def format_as_args(params):
    """Format parameters as command-line arguments."""
    args = [
        f"--tolerance {params['tolerance']}",
        f"--limit-max {params['limit_max']}",
        f"--initial-temperature {params['initial_temperature']}",
        f"--cooling-rate {params['cooling_rate']}",
        f"--max-iterations {params['max_iterations']}"
    ]
    return ' '.join(args)


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: grid_search_params.py <completion_index>")
        print("Example: grid_search_params.py 0")
        sys.exit(1)
    
    try:
        completion_index = int(sys.argv[1])
    except ValueError:
        print(f"Error: completion_index must be an integer, got '{sys.argv[1]}'")
        sys.exit(1)
    
    if completion_index < 0 or completion_index >= 24:
        print(f"Error: completion_index must be between 0 and 23, got {completion_index}")
        sys.exit(1)
    
    params = get_parameters(completion_index)
    
    # Output format: just the arguments
    print(format_as_args(params))


if __name__ == '__main__':
    main()
