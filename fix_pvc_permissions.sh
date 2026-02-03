#!/bin/bash
# Fix permissions on files created by Kubernetes containers (owned by root)
# This allows Dropbox to sync them from fs4

TARGET_DIR="/home/prent/Dropbox/Tutorials/TonicNet/Archive/opt"
USER="prent"
GROUP="prent"

if [ ! -d "$TARGET_DIR" ]; then
    echo "Error: Directory not found: $TARGET_DIR"
    exit 1
fi

echo "Fixing permissions on newly created files in $TARGET_DIR..."
echo "Looking for root-owned files..."

# Find all root-owned files and change ownership
CHANGED=0
find "$TARGET_DIR" -user root -type f 2>/dev/null | while read file; do
    echo "  Changing: $file"
    sudo chown "$USER:$GROUP" "$file"
    sudo chmod 644 "$file"
    CHANGED=$((CHANGED + 1))
done

echo ""
echo "✓ Permission fix complete. Files should now sync via Dropbox."
echo ""
echo "Current ownership in $TARGET_DIR:"
ls -lh "$TARGET_DIR" | tail -5
