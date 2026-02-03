#!/bin/bash
# Quick-start guide for Chord Tuning Optimization

cat << 'EOF'
╔════════════════════════════════════════════════════════════════════════════╗
║           CHORD TUNING OPTIMIZATION - SIMULATED ANNEALING                  ║
║                        Quick Start Guide                                   ║
╚════════════════════════════════════════════════════════════════════════════╝

## Files Created

1. optimize_chords_sa.py
   └─ Main optimization script (450 lines, production-ready)

2. k8s-optimize-chords-job.yaml
   └─ Kubernetes CronJob configuration (runs every 6 hours)

3. OPTIMIZE_README.md
   └─ Full documentation (parameters, troubleshooting, examples)

4. CONVERSION_SUMMARY.md
   └─ Technical details of notebook→script conversion

5. test_optimize_single.py
   └─ Test script for single chorale (bwv262)

═══════════════════════════════════════════════════════════════════════════════

## Quick Start (Local)

### Test without modifying files (DRY-RUN):

  $ python optimize_chords_sa.py --dry-run
  
  Output:
  ✓ Processes all 12 chorales
  ✗ No files are modified
  ✓ Shows what would be saved
  ✓ Takes ~20 minutes

### Actually save best results:

  $ python optimize_chords_sa.py
  
  Output:
  ✓ Processes all 12 chorales  
  ✓ Saves improvements to Archive/opt/*-sa-opt-best.npy
  ✓ Saves metadata to *-best.txt
  ✗ Overwrites previous if better
  ✓ Takes ~20 minutes

### Verbose mode (for debugging):

  $ python optimize_chords_sa.py --verbose
  
  Output:
  ✓ Full logging to optimize_chords_sa.log
  ✓ Shows every chord processed
  ✓ Helpful for troubleshooting

═══════════════════════════════════════════════════════════════════════════════

## Kubernetes Deployment

### One-time setup:

  $ kubectl apply -f k8s-optimize-chords-job.yaml

### Monitor:

  $ kubectl get cronjobs                    # List scheduled jobs
  $ kubectl get jobs                        # Current jobs
  $ kubectl logs -f job/optimize-test-run   # Follow logs

### Run immediately (don't wait 6 hours):

  $ kubectl create job --from=cronjob/optimize-chords-sa test-run-$(date +%s)

### View schedule:

  $ kubectl describe cronjob optimize-chords-sa

### Change schedule (edit YAML and reapply):

  # Edit k8s-optimize-chords-job.yaml
  # Change: schedule: "0 */6 * * *"  to  "0 */2 * * *"  (every 2 hours)
  $ kubectl apply -f k8s-optimize-chords-job.yaml

═══════════════════════════════════════════════════════════════════════════════

## Monitor Results

### Check latest scores:

  $ tail -20 Archive/opt/*-sa-opt-best.txt

### See improvement history:

  $ for f in Archive/opt/*-sa-opt-best.txt; do
      echo "=== $(basename $f) ==="
      head -5 "$f"
    done

### Track best mean across all runs:

  $ grep "mean:" optimize_chords_sa.log | tail -20

═══════════════════════════════════════════════════════════════════════════════

## What Happens Each Run

1. Load 12 Bach chorales from Archive/opt/
2. Apply SA optimization to each chord
3. Compare new scores to previous best
4. If improvement found:
   - Copy to {chorale}-sa-opt-best.npy
   - Update metadata in {chorale}-sa-opt-best.txt
   - Log: "✓ {chorale}: NEW BEST (improvement of X.X)"
5. If no improvement:
   - Keep previous best
   - Log: "  {chorale}: No improvement (score X was Y)"

═══════════════════════════════════════════════════════════════════════════════

## Tuning Parameters

Current settings (validated):
  - Temperature: 52.0
  - Cooling rate: 0.9
  - Max iterations: 160
  - Tolerance: 4 cents

To adjust:
  Edit optimize_chords_sa.py, line ~400:
  
  sa_params = {
      'tolerance': 4,                   # ← Edit here
      'limit_max': 19,
      'initial_temperature': 52.0,      # ← Or here
      'cooling_rate': 0.9,              # ← Or here
      'max_iterations': 160             # ← Or here
  }

Restart Kubernetes job to apply:
  $ kubectl delete cronjob optimize-chords-sa
  $ kubectl apply -f k8s-optimize-chords-job.yaml

═══════════════════════════════════════════════════════════════════════════════

## Expected Performance

### Single Run:
  Average mean score across 12 chorales: ~53.6
  Best performers: bwv262, bwv263, bwv264 (≈49.2)
  Worst: bwv261 (≈58.0)
  Time: ~20 minutes
  
### After Multiple Runs:
  Should see gradual improvement as better solutions are found
  Some stochastic variation (not every run improves every chorale)
  Kubernetes CronJob (every 6 hours) = 4 runs/day

═══════════════════════════════════════════════════════════════════════════════

## Next Steps

1. ✓ Test locally with dry-run
2. ✓ Run once locally to verify
3. ✓ Deploy to Kubernetes
4. ✓ Monitor logs for first 24 hours
5. ✓ Check results after 1 week of runs
6. Optional: Integrate with horizontal_transpose.py pipeline

═══════════════════════════════════════════════════════════════════════════════

## Troubleshooting

### Script fails: "Module not found"
  Check: /home/prent/Dropbox/Tutorials/Diamond_Music/diamond_music_utils.py
  Check: /home/prent/Dropbox/Tutorials/TonicNet/adaptive_tuning_util.py

### Script hangs
  Normal - SA optimization is slow (20 minutes for all 12 chorales)
  Or: Check log file for errors: tail -f optimize_chords_sa.log

### No improvements found
  Expected - optimization is stochastic, some runs won't improve
  Keep running - Kubernetes CronJob will keep trying

### Kubernetes job not running
  Check: kubectl get cronjobs
  Check: kubectl describe cronjob optimize-chords-sa
  Check: kubectl get events

═══════════════════════════════════════════════════════════════════════════════

## Documentation

Full details in:
  - OPTIMIZE_README.md (500+ lines)
  - CONVERSION_SUMMARY.md (technical details)
  - optimize_chords_sa.py (code comments)
  - k8s-optimize-chords-job.yaml (inline docs)

═══════════════════════════════════════════════════════════════════════════════

Questions? See OPTIMIZE_README.md for comprehensive guide.

EOF
