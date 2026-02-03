#!/bin/bash
# Quick reference for deploying and monitoring the grid search

set -e

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║  Grid Search Deployment & Monitoring                          ║"
echo "║  60 Parameter Combinations (4 × 5 × 3)                        ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Configuration
NAMESPACE="default"
JOB_NAME="optimize-chords-sa-grid"
MANIFEST="/home/prent/Dropbox/Tutorials/TonicNet/k8s-optimize-chords-job.yaml"

echo "📋 PRE-FLIGHT CHECKS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Check files exist
if [ ! -f "$MANIFEST" ]; then
    echo "❌ Manifest not found: $MANIFEST"
    exit 1
fi
echo "✓ Manifest exists"

if [ ! -f "/home/prent/Dropbox/Tutorials/TonicNet/grid_search_params.py" ]; then
    echo "❌ Grid search script not found"
    exit 1
fi
echo "✓ Grid search script exists"

if [ ! -f "/home/prent/Dropbox/Tutorials/TonicNet/optimize_chords_sa.py" ]; then
    echo "❌ Optimization script not found"
    exit 1
fi
echo "✓ Optimization script exists"

# Test parameter script
echo ""
echo "Testing parameter mapping:"
echo "  Index 0:  $(python3 /home/prent/Dropbox/Tutorials/TonicNet/grid_search_params.py 0)"
echo "  Index 30: $(python3 /home/prent/Dropbox/Tutorials/TonicNet/grid_search_params.py 30)"
echo "  Index 59: $(python3 /home/prent/Dropbox/Tutorials/TonicNet/grid_search_params.py 59)"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 DEPLOYMENT COMMANDS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "1. Delete any previous job:"
echo "   kubectl delete job $JOB_NAME --ignore-not-found"
echo ""
echo "2. Deploy the grid search job:"
echo "   kubectl apply -f $MANIFEST"
echo ""
echo "3. Monitor job status:"
echo "   kubectl get job $JOB_NAME -w"
echo ""
echo "4. Watch pod creation (60 sequential pods):"
echo "   kubectl get pods -l job-name=$JOB_NAME --sort-by=.metadata.creationTimestamp"
echo ""
echo "5. View logs from a specific pod:"
echo "   kubectl logs $JOB_NAME-0    # First combination"
echo "   kubectl logs $JOB_NAME-30   # Middle combination"
echo "   kubectl logs $JOB_NAME-59   # Last combination"
echo ""
echo "6. Follow a pod in real-time:"
echo "   kubectl logs -f $JOB_NAME-0"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "⏱️  ESTIMATED RUNTIME"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "  Per chorale:     ~30-60 seconds"
echo "  Per job instance: ~400-700 seconds (12 chorales)"
echo "  Full grid search: ~60 instances × 600 seconds = 10 hours"
echo ""
echo "  With parallelism=1 (sequential), expect 10+ hours total."
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 POST-SEARCH ANALYSIS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "After all jobs complete:"
echo ""
echo "1. Check completion:"
echo "   kubectl get job $JOB_NAME"
echo ""
echo "2. Verify files were written:"
echo "   ls -la Archive/opt/*-sa-opt-best.txt | wc -l"
echo ""
echo "3. View best results for each chorale:"
echo "   for f in Archive/opt/bwv*-sa-opt-best.txt; do"
echo "     echo \"--- $(basename $f) ---\""
echo "     cat \$f"
echo "   done"
echo ""
echo "4. Run analysis script:"
echo "   python3 analyze_grid_search.py"
echo "   python3 analyze_grid_search.py --output grid-results.txt"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎯 NEXT STEPS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "1. Identify top 3-5 parameter combinations by mean score"
echo "2. Document optimal configuration"
echo "3. Optional: Run targeted refinement search around winners"
echo "4. Deploy optimal parameters to production"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ Grid search infrastructure is ready!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
