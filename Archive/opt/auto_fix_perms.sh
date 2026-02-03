#!/bin/bash
# Auto-fix permissions on root-owned files created by Kubernetes grid search
# Run this periodically on fs4 (e.g., every 5 minutes) to keep permissions in sync with Dropbox

TARGET_DIR="/home/prent/Dropbox/Tutorials/TonicNet/Archive/opt"
LOGFILE="/tmp/pvc_permission_fixes.log"

if [ ! -d "$TARGET_DIR" ]; then
    echo "[$(date)] Error: Directory not found: $TARGET_DIR" | tee -a "$LOGFILE"
    exit 1
fi

# Count root-owned files before
ROOT_FILES_BEFORE=$(find "$TARGET_DIR" -user root -type f 2>/dev/null | wc -l)

if [ "$ROOT_FILES_BEFORE" -gt 0 ]; then
    echo "[$(date)] Found $ROOT_FILES_BEFORE root-owned files. Fixing permissions..." | tee -a "$LOGFILE"
    
    # Fix ownership
    find "$TARGET_DIR" -user root -type f -exec sudo chown prent:prent {} \; 2>/dev/null
    
    # Fix permissions
    find "$TARGET_DIR" -user prent -type f -exec sudo chmod 644 {} \; 2>/dev/null
    
    # Verify
    ROOT_FILES_AFTER=$(find "$TARGET_DIR" -user root -type f 2>/dev/null | wc -l)
    echo "[$(date)] Fixed. Root files remaining: $ROOT_FILES_AFTER" | tee -a "$LOGFILE"
else
    echo "[$(date)] No root-owned files found. All good!" >> "$LOGFILE"
fi
