#!/usr/bin/sh -x
# usage: sh k-Music.sh dropbox-d-85f59b4748-j4l2b x2 # <-- change the last letter and number to represent the current album. 
# Purpose: upload the latest album to Dropbox on the host system
export TARGET_POD="$1"
export SOURCE_ALBUM=/home/prent/Music/sflib/ball9-t??$2_*.wav
echo Live pod: $TARGET_POD
echo Names of files: "$SOURCE_ALBUM"
kubectl exec "$TARGET_POD" -n default -- sh -c "tar -cf archive.tar $SOURCE_ALBUM"
kubectl cp "$TARGET_POD:archive.tar" ~/archive.tar 
tar -vxf ~/archive.tar -C /
kubectl exec "$TARGET_POD" -n default -- sh -c "rm archive.tar"