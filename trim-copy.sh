#! /bin/bash
# set -v
export SFDIR="/home/prent/Music/sflib"
# $1 ball9 
# $2 40o9_q05_r08_f1.00_c0538_a0.09_w0.28_d11:01_t100 
# $3 . 
# $4 /home/prent/Dropbox/Uploads 
echo 'here are the values used in trim.sh'
echo $SFDIR
echo $@
ls -lth $SFDIR/ball*.wav 
csound -U sndinfo $SFDIR/"$1".wav
csound "$3"/"$1"c.csd 
sox $SFDIR/"$1"a-c.wav -p reverse | sox -p -p silence 1 .01 .01 | sox -p -p reverse | sox -p -p silence 1 0.01 0.01 | sox -p $SFDIR/"$1"-t"$2".wav # trim the silence at the start and the end. Why two -p's?
sox $SFDIR/"$1"-t"$2".wav -C640 $SFDIR/"$1"-t"$2".mp3 # convert to mp3
csound -U sndinfo $SFDIR/"$1"-t"$2".wav
mv $SFDIR/"$1"-t"$2".mp3 $4