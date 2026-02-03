#!/bin/bash
# Extract and summarize improvements from grid search job logs

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║           GRID SEARCH IMPROVEMENTS SUMMARY                    ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Get all improvement lines with chorale and scores
echo "Improvements found:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
kubectl logs -l app=optimize-chords-sa-grid --tail=100 --all-containers=true 2>/dev/null | \
  grep -E "(✓|Improved|mean|NEW BEST)" | \
  grep -v "Starting\|Optimization complete" | \
  sort

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Improvement count by chorale:"
kubectl logs -l app=optimize-chords-sa-grid --tail=100 --all-containers=true 2>/dev/null | \
  grep "✓" | \
  grep -oE "bwv[0-9]+" | \
  sort | uniq -c | sort -rn

echo ""
echo "Job Status:"
kubectl get job optimize-chords-sa-grid
