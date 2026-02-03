#!/bin/bash
# Usage guide for k8s-optimize-chords-job.yaml (Job-based manifest)

cat << 'EOF'

╔════════════════════════════════════════════════════════════════════════════╗
║         Kubernetes Job for Chord Tuning Optimization                       ║
║                  (Run Manually, Multiple Times)                            ║
╚════════════════════════════════════════════════════════════════════════════╝

This manifest creates a Job (not a CronJob), allowing you to run the 
optimization whenever you want, as many times as you want.

═══════════════════════════════════════════════════════════════════════════════

📋 BASIC USAGE
═══════════════════════════════════════════════════════════════════════════════

Run the job once:
  $ kubectl apply -f k8s-optimize-chords-job.yaml

Check status:
  $ kubectl get jobs
  $ kubectl get pods

View logs:
  $ kubectl logs -f job/optimize-chords-sa

Wait for completion:
  $ kubectl wait --for=condition=complete job/optimize-chords-sa --timeout=2h

Delete job (after completion):
  $ kubectl delete job optimize-chords-sa

═══════════════════════════════════════════════════════════════════════════════

🔄 RUNNING MULTIPLE TIMES
═══════════════════════════════════════════════════════════════════════════════

Run job, wait for completion, run again (repeat 3 times):

  for i in 1 2 3; do
    echo "Run $i: Starting optimization job"
    kubectl apply -f k8s-optimize-chords-job.yaml
    kubectl wait --for=condition=complete job/optimize-chords-sa --timeout=2h
    kubectl logs -f job/optimize-chords-sa
    echo "Run $i: Complete. Cleaning up..."
    kubectl delete job optimize-chords-sa
    echo "Waiting 60 seconds before next run..."
    sleep 60
  done

═══════════════════════════════════════════════════════════════════════════════

📊 MONITORING
═══════════════════════════════════════════════════════════════════════════════

Watch job progress in real-time:
  $ watch -n 1 kubectl get jobs

Monitor pod events:
  $ kubectl get events --sort-by='.lastTimestamp' -w

View full job details:
  $ kubectl describe job optimize-chords-sa

Check job completion:
  $ kubectl get job optimize-chords-sa -o jsonpath='{.status.completionTime}'

═══════════════════════════════════════════════════════════════════════════════

📝 LOG MANAGEMENT
═══════════════════════════════════════════════════════════════════════════════

View job logs:
  $ kubectl logs job/optimize-chords-sa

Follow logs in real-time:
  $ kubectl logs -f job/optimize-chords-sa

Get previous job logs (if pod crashed):
  $ kubectl logs job/optimize-chords-sa --previous

Save logs to file:
  $ kubectl logs job/optimize-chords-sa > optimization_run_$(date +%s).log

═══════════════════════════════════════════════════════════════════════════════

🛠️  CONFIGURATION OPTIONS
═══════════════════════════════════════════════════════════════════════════════

Modify CPU/Memory resources:
  Edit k8s-optimize-chords-job.yaml:
  
  resources:
    requests:
      cpu: "2"              # ← Change requested CPU
      memory: "2Gi"         # ← Change requested memory
    limits:
      cpu: "4"              # ← Change CPU limit
      memory: "6Gi"         # ← Change memory limit

Add command-line arguments:
  Edit the args section in k8s-optimize-chords-job.yaml:
  
  - name: optimize-chords
    ...
    args:
      - |
        ...
        python optimize_chords_sa.py --verbose
        ↑ Add --dry-run or --verbose here

Change image:
  resources:
    image: quay.io/prentrodgers/python-music:0.4  # ← Edit here

═══════════════════════════════════════════════════════════════════════════════

✅ SUCCESS INDICATORS
═══════════════════════════════════════════════════════════════════════════════

Job completed successfully:
  $ kubectl get jobs
  NAME                 COMPLETIONS   DURATION   AGE
  optimize-chords-sa   1/1            20m        2m

Pod status is Completed:
  $ kubectl get pods
  NAME                       READY   STATUS      RESTARTS   AGE
  optimize-chords-sa-xxxxx   0/1     Completed   0          5m

Logs show final summary:
  $ kubectl logs job/optimize-chords-sa | tail -20
  Processing bwv264...
  
  ================================================================================
  SUMMARY
  ================================================================================
  Processed: 12 chorales
  Improved:  X
  Average mean score: XX.X
  Best mean score:    XX.X
  Worst mean score:   XX.X

═══════════════════════════════════════════════════════════════════════════════

⚠️  TROUBLESHOOTING
═══════════════════════════════════════════════════════════════════════════════

Job stuck (not running):
  $ kubectl describe job optimize-chords-sa
  $ kubectl get pods -o wide
  $ kubectl describe pod <pod-name>

Pod failed:
  $ kubectl get pods
  $ kubectl describe pod <pod-name>
  $ kubectl logs <pod-name> --previous

Permission denied errors:
  Check PVC permissions: kubectl get pvc dropbox-pvc
  Verify user/group: id
  Check securityContext in manifest

Missing image error:
  Verify registry credentials: kubectl get secret regcred
  Check image: kubectl describe job optimize-chords-sa

═══════════════════════════════════════════════════════════════════════════════

🚀 PRODUCTION PATTERN
═══════════════════════════════════════════════════════════════════════════════

Continuous optimization loop (run every 6 hours):

  #!/bin/bash
  while true; do
    echo "[$(date)] Starting optimization job..."
    kubectl apply -f k8s-optimize-chords-job.yaml
    
    # Wait for job to complete
    kubectl wait --for=condition=complete job/optimize-chords-sa \
      --timeout=2h || { echo "Job timeout"; break; }
    
    # Get results
    echo "[$(date)] Job completed. Results:"
    kubectl logs job/optimize-chords-sa | tail -20
    
    # Cleanup
    kubectl delete job optimize-chords-sa
    
    # Wait 6 hours before next run
    echo "[$(date)] Waiting 6 hours until next run..."
    sleep 21600
  done

═══════════════════════════════════════════════════════════════════════════════

📌 KEY DIFFERENCES: Job vs CronJob
═══════════════════════════════════════════════════════════════════════════════

Job (this manifest):
  ✓ Run exactly when you want
  ✓ Control frequency manually
  ✓ Simple, straightforward
  ✓ Easy to script/orchestrate
  ✗ Requires manual triggering
  
CronJob (previous manifest):
  ✓ Automatic scheduling
  ✓ Runs on fixed schedule
  ✓ No manual intervention needed
  ✗ Less flexible timing
  ✗ More complex debugging

Choose Job if: You want to run it manually whenever you want
Choose CronJob if: You want automatic scheduling (e.g., every 6 hours)

═══════════════════════════════════════════════════════════════════════════════

📚 USEFUL KUBECTL COMMANDS
═══════════════════════════════════════════════════════════════════════════════

kubectl apply -f file.yaml              Create/update resource
kubectl delete job name                 Delete job
kubectl get jobs                        List jobs
kubectl get pods                        List pods
kubectl logs job/name                   View logs
kubectl describe job name               Details about job
kubectl wait --for=condition=complete   Wait for completion
kubectl get events --sort-by=timestamp  View events

═══════════════════════════════════════════════════════════════════════════════

Questions? See OPTIMIZE_README.md for complete documentation.

EOF
