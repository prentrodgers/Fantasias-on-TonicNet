#!/bin/bash
# Cron job wrapper for automatic permission fixes
# Runs every 2 minutes on fs4 node
# Log output to file for debugging

LOG_FILE="/home/prent/Dropbox/Tutorials/TonicNet/cron_perms_fix.log"
SCRIPT="/home/prent/Dropbox/Tutorials/TonicNet/auto_fix_perms.sh"

{
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Starting permission fix..."
    bash "$SCRIPT" 2>&1
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Permission fix completed"
    echo ""
} >> "$LOG_FILE" 2>&1
