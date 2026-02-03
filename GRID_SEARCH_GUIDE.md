# Grid Search Parameter Tuning Guide

## Overview

Grid search systematically explores all combinations of key simulated annealing parameters to identify the optimal configuration. The Kubernetes Job manifest has been configured to run 60 indexed completions, each with a unique parameter combination.

## Grid Specification

| Parameter | Values | Count |
|-----------|--------|-------|
| `--tolerance` | 1, 2, 3, 4 | 4 |
| `--limit-max` | 19, 23, 29, 31, 47 | 5 |
| `--max-iterations` | 200, 400, 800 | 3 |
| `--initial-temperature` | 52.0 (fixed) | 1 |
| `--cooling-rate` | 0.9 (fixed) | 1 |

**Total Combinations: 4 × 5 × 3 = 60**

## Parameter Mapping

The `grid_search_params.py` script maps each `JOB_COMPLETION_INDEX` (0-59) to a unique parameter combination.

### Mapping Algorithm

```python
tolerance_idx = index % 4
limit_max_idx = (index // 4) % 5
max_iter_idx = index // (4 * 5)
```

### Example Mappings

| Index | Tolerance | Limit Max | Max Iterations |
|-------|-----------|-----------|----------------|
| 0     | 1         | 19        | 200            |
| 1     | 2         | 19        | 200            |
| 2     | 3         | 19        | 200            |
| 3     | 4         | 19        | 200            |
| 4     | 1         | 23        | 200            |
| 5     | 2         | 23        | 200            |
| ... | ... | ... | ... |
| 20    | 1         | 19        | 400            |
| 21    | 2         | 19        | 400            |
| ... | ... | ... | ... |
| 40    | 1         | 19        | 800            |
| 41    | 2         | 19        | 800            |
| ... | ... | ... | ... |
| 59    | 4         | 47        | 800            |

## Running the Grid Search

### Deploy the Job

```bash
# Delete any previous job
kubectl delete job optimize-chords-sa-grid --ignore-not-found

# Apply the grid search job
kubectl apply -f k8s-optimize-chords-job.yaml
```

### Monitor Progress

```bash
# Check job status
kubectl get job optimize-chords-sa-grid

# Watch pod creation (60 sequential pods)
kubectl get pods -L job-name=optimize-chords-sa-grid -w

# View logs from a specific pod
kubectl logs job/optimize-chords-sa-grid-0
kubectl logs job/optimize-chords-sa-grid-30
kubectl logs job/optimize-chords-sa-grid-59
```

### Estimated Runtime

- Per chorale: ~30-60 seconds (depending on parameter tolerance)
- Per job instance: ~400-700 seconds (12 chorales × 35 seconds average)
- Full grid: **~60 instances × 600 seconds = 10 hours**

With `parallelism: 1` (sequential), expect 10+ hours total completion time.

## Post-Grid-Search Analysis

After all 60 jobs complete, analyze results to identify the best parameter combination:

```bash
# List all generated best versions
ls -la Archive/opt/*-sa-opt-best.txt | sort -k 6,7

# View best results for each chorale
cat Archive/opt/bwv253-sa-opt-best.txt
cat Archive/opt/bwv262-sa-opt-best.txt
# ... etc for all 12 chorales
```

### Metrics to Evaluate

For each parameter combination, examine:
- **Mean score** (average cents deviation across all chords)
- **Convergence rate** (improvement per iteration)
- **Consistency** (standard deviation of per-chorale results)
- **Processing time** (wall clock time per instance)

## Expected Results

Based on initial validation, expect:

- **Best combinations**: Likely with tolerance=2-3 and moderate iterations (400-800)
- **Sweet spot**: Probably `tolerance=2, limit_max=29, max_iterations=400`
- **Improvement over baseline**: 2-5% better mean score

## Re-Refinement

Once grid search completes, you can:

1. **Identify the top 3-5 parameter combinations** by mean score
2. **Narrow the search** around those winners (e.g., ±1 on tolerance, ±10% on iterations)
3. **Run another grid search** with refined ranges
4. **Deploy the optimal parameters** to production

## Manual Testing

To test a specific combination locally before full deployment:

```bash
# Index 30: Should map to tolerance=3, limit_max=29, max_iterations=400
python grid_search_params.py 30
# Output: --tolerance 3 --limit-max 29 --initial-temperature 52.0 --cooling-rate 0.9 --max-iterations 400

# Run the optimization with these parameters
python optimize_chords_sa.py --tolerance 3 --limit-max 29 --max-iterations 400
```

## File Organization

- `grid_search_params.py` - Maps index → parameter combination
- `k8s-optimize-chords-job.yaml` - Kubernetes Job manifest with indexed completions
- `optimize_chords_sa.py` - Core optimization script (parameterized)
- `Archive/opt/` - Output directory with results

## Troubleshooting

### Pod Stuck/Hanging
- Check node connectivity: `kubectl describe node fs4`
- View pod logs: `kubectl logs <pod-name>`
- Delete and rerun: `kubectl delete pod <pod-name>`

### Out of Memory
- Reduce resource limits (decrease `--limit-max` values tested)
- Or increase pod memory: Edit `k8s-optimize-chords-job.yaml` limits

### Parameters Not Being Passed
- Verify `grid_search_params.py` exists: `ls -la grid_search_params.py`
- Test script manually: `python grid_search_params.py 0`
- Check Job logs for errors

## Next Steps

After grid search completes:

1. Collect results from all 60 instances
2. Compare mean scores across parameter combinations
3. Identify top performers
4. Document optimal parameters
5. Update production Job manifest with winning parameters
6. Optional: Run targeted refinement search around winners
