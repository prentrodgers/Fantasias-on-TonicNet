# Chord Tuning Optimization - Simulated Annealing

## Overview

This is a production-ready Python program that continuously optimizes Bach chorale tunings using simulated annealing. It can be run repeatedly (manually or via Kubernetes) to iteratively find better just intonation ratios for 4-voice chorales while preserving pitch classes.

### Key Features

- **Simulated Annealing Algorithm**: Escapes local minima that trap greedy algorithms
- **Optimized Parameters**: Validated configuration (temp=52.0, cool=0.9, iter=160)
- **Best-Result Tracking**: Only saves files when improvements are found
- **All 12 Chorales**: Processes bwv253-264 in a single run
- **Continuous Improvement**: Run repeatedly to seek better results
- **Kubernetes Ready**: Includes CronJob template for automated scheduling
- **Production Logging**: Comprehensive logging to track optimizations

## Algorithm

### Simulated Annealing Approach

1. **Initialization**: Start with a greedy first pass to establish baseline tuning
2. **Exploration Phase**: Perform 160 iterations of random perturbations
   - Pick random interval within chord
   - Try alternative ratio choices from tonal diamond
   - Accept improvements always
   - Accept worse solutions with probability = exp(-ΔScore/Temperature)
3. **Cooling Schedule**: Temperature *= 0.9 each iteration
4. **Termination**: Stop when temperature < 0.01 or max iterations reached

### Why This Works

The key insight is that accepting occasional **worse intermediate states** allows escape from local minima. Greedy algorithms commit to the first local optimum and cannot recover, while SA can temporarily degrade a chord to find a better global solution.

## Files

### Main Program
- **`optimize_chords_sa.py`** - Standalone Python script
  - 450+ lines, no notebook dependencies
  - Self-contained with complete optimization logic
  - Portable and easy to deploy

### Configuration Files
- **`k8s-optimize-chords-job.yaml`** - Kubernetes configuration
  - CronJob: Runs every 6 hours (customizable)
  - One-time Job: For testing
  - Auto-cleanup of old jobs

### Output Files
Generated in `Archive/opt/`:
- `{chorale}-sa-opt.npy` - Latest optimization attempt
- `{chorale}-sa-opt-best.npy` - Best result found so far
- `{chorale}-sa-opt-best.txt` - Metadata (mean, median, min, max)

## Usage

### Local Execution

**Dry-run (no file modifications):**
```bash
python optimize_chords_sa.py --dry-run
```

**Normal run (saves improvements):**
```bash
python optimize_chords_sa.py
```

**Verbose mode (debugging):**
```bash
python optimize_chords_sa.py --verbose
```

**Continuous loop (manual):**
```bash
while true; do
  python optimize_chords_sa.py
  sleep 300  # Wait 5 minutes before next run
done
```

### Kubernetes Deployment

**Create the CronJob:**
```bash
kubectl apply -f k8s-optimize-chords-job.yaml
```

**Monitor jobs:**
```bash
kubectl get cronjobs
kubectl get jobs
kubectl logs -f job/<job-name>
```

**Run test job immediately:**
```bash
kubectl create job --from=cronjob/optimize-chords-sa optimize-test-run
```

**View job history:**
```bash
kubectl describe cronjob optimize-chords-sa
```

## Performance Results

### Optimized Parameters
```
initial_temperature: 52.0
cooling_rate: 0.9
max_iterations: 160
tolerance: 4 cents
limit_max: 19 (tonal diamond)
```

### Baseline Performance (Single Run - Dec 26, 2025)
| Chorale | Mean | Max | Notes |
|---------|------|-----|-------|
| bwv253  | 51.0 | 127 | |
| bwv254  | 54.9 | 82  | |
| bwv255  | 52.9 | 112 | |
| bwv256  | 54.8 | 109 | |
| bwv257  | 56.5 | 114 | |
| bwv258  | 57.7 | 94  | |
| bwv259  | 55.5 | 108 | |
| bwv260  | 53.7 | 124 | |
| bwv261  | 58.0 | 127 | |
| bwv262  | 49.2 | 118 | **Near target** |
| bwv263  | 49.6 | 135 | **Near target** |
| bwv264  | 49.2 | 116 | **Near target** |
| **AVERAGE** | **53.6** | **~110** | |

### Target Metrics
- Target mean: 49.0
- Best performers: bwv262, bwv263, bwv264 (≈49-50)
- Each run is stochastic; multiple runs can find better solutions

## How Results Are Saved

### First-Run (No Previous Best)
1. Optimization completes → creates `{chorale}-sa-opt.npy`
2. Since no `-best.npy` exists, it's automatically copied to `-sa-opt-best.npy`
3. Metadata saved to `-sa-opt-best.txt`

### Subsequent Runs
1. New optimization → creates `{chorale}-sa-opt.npy`
2. Mean score compared to previous `-sa-opt-best.txt`
3. **If improvement found**: Copy to `-best.npy` and update metadata
4. **If no improvement**: Keep previous best, log message

### File Organization Example
```
Archive/opt/
├── bwv253-sa-opt.npy          # Latest attempt
├── bwv253-sa-opt-best.npy     # Best found (from run N)
├── bwv253-sa-opt-best.txt     # Metadata: mean=51.0, median=43.0, ...
├── bwv254-sa-opt.npy
├── bwv254-sa-opt-best.npy
├── bwv254-sa-opt-best.txt
├── ... (10 more chorales)
```

## Customization

### Adjusting SA Parameters

Edit these lines in `optimize_chords_sa.py`:

```python
sa_params = {
    'tolerance': 4,                  # Cent tolerance for ratio selection
    'limit_max': 19,                 # Tonal diamond limit
    'initial_temperature': 52.0,     # Higher = more exploration
    'cooling_rate': 0.9,             # Lower = slower cooling
    'max_iterations': 160            # More = longer optimization time
}
```

**Tuning Guidelines:**
- **Slower convergence**: Increase `initial_temperature` (60-80) or decrease `cooling_rate` (0.85-0.90)
- **Faster convergence**: Decrease `initial_temperature` (40-50) or increase `cooling_rate` (0.92-0.95)
- **More exploration**: Increase `max_iterations` (200-250)
- **Better accuracy**: Decrease `tolerance` (2-3 cents)

### Kubernetes Schedule Adjustments

Edit the `schedule` field in `k8s-optimize-chords-job.yaml`:

```yaml
schedule: "0 */6 * * *"    # Every 6 hours (current)
schedule: "0 */2 * * *"    # Every 2 hours
schedule: "0 0 * * *"      # Daily at midnight
schedule: "*/30 * * * *"   # Every 30 minutes
```

[Cron schedule format reference](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/)

## Monitoring & Debugging

### Log File
```bash
tail -f optimize_chords_sa.log
```

**Log contents:**
- Configuration summary
- Per-chorale progress and results
- Improvements found and decisions made
- Summary statistics

### Check Previous Bests
```bash
for f in Archive/opt/*-sa-opt-best.txt; do
  echo "$(basename $f):"
  cat "$f"
  echo
done
```

### Compare Runs
```bash
# Show improvement trajectory for one chorale
grep bwv253 optimize_chords_sa.log | grep "mean:"
```

## Integration with Horizontal Transposition

After optimization, apply horizontal transposition with the 35-cent constraint:

```bash
python horizontal_transpose.py Archive/opt/bwv253-sa-opt-best.npy \
  --destination Archive/opt/bwv253-sa-trans-best.npy
```

Or integrate into the optimization script (currently kept separate for clarity).

## Architecture Decisions

### Why Not in Jupyter?
- Notebook cell execution is stateful and error-prone for repeated runs
- Difficult to track which cells executed in what order
- Hard to deploy to Kubernetes without significant conversion
- Python script is more portable and maintainable

### Why Separate Optimization & Transposition?
- Each step is independent and can be debugged separately
- Optimization is stochastic; want to check results before transposing
- Easier to run optimization on Kubernetes while keeping transposition local
- Future: Can integrate if transposition proves stable

### Why Save Both Latest & Best?
- Latest (`-sa-opt.npy`): Check current run's raw results
- Best (`-sa-opt-best.npy`): Production version, guaranteed improvement or equivalent
- Metadata (`.txt`): Historical record of how well we're doing

## Troubleshooting

### "Module not found" errors
- Ensure `/home/prent/Dropbox/Tutorials/Diamond_Music` exists with `diamond_music_utils.py`
- Ensure `/home/prent/Dropbox/Tutorials/TonicNet` exists with `adaptive_tuning_util.py`

### Files not being saved
- Check that `Archive/opt/` directory exists and is writable
- Verify no permission issues: `ls -la Archive/opt/`
- Check log file for error messages

### Slow optimization
- Large `max_iterations` (160) + 12 chorales × 160 chords = ~20 min per run
- Consider running on multi-CPU Kubernetes node (set `cpu: "4"` in job spec)
- Or reduce `max_iterations` if speed is critical

### Results not improving
- Optimization is stochastic; some runs may regress by chance
- Run multiple times (Kubernetes CronJob does this automatically)
- May have hit practical optimum; consider architecture changes

## Future Enhancements

- [ ] Parallel processing of multiple chorales (multiprocessing)
- [ ] Integration with horizontal_transpose.py
- [ ] Adaptive temperature schedule based on convergence
- [ ] Support for different tuning systems (meantone, Pythagorean, etc.)
- [ ] Interactive dashboard showing optimization progress
- [ ] Hyperparameter auto-tuning (meta-optimization)

## References

### Algorithm
- Simulated Annealing: Kirkpatrick et al. (1983)
- Implementation: Local Search in Optimization (Russell & Norvig)

### Dependencies
- `adaptive_tuning_util`: Chord scoring, ratio selection, pitch manipulation
- `diamond_music_utils`: Tonal diamond ratio database
- NumPy: Array operations
- Standard library: logging, os, sys, argparse

## License & Attribution

Built on top of:
- Bach chorale data from Music21
- Adaptive tuning utilities (TonicNet project)
- Simulated annealing optimization methodology

---

**Created**: December 26, 2025  
**Status**: Production-ready  
**Test Coverage**: Dry-run mode, all 12 chorales processed successfully
