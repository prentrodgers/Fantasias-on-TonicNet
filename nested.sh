#!/bin/bash
# turn off turbo state
# echo "1" | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo
# outer=('bwv260' 'bwv261' 'bwv262' 'bwv263' 'bwv264' )
# outer=('bwv256' 'bwv258' )
outer=('bwv253' 'bwv254' 'bwv255' 'bwv256' 'bwv257' 'bwv258' 'bwv259' 'bwv260' 'bwv261' 'bwv262' 'bwv263' 'bwv264' )
# outer=( 'bwv261' )
# inner=(1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 ) # any fewer and you miss a few better chordss. 
inner=(1 2 3 4 5 )
# inner=(1 2)
rm /home/prent/Dropbox/Tutorials/TonicNet/printed.txt
rm /home/prent/all-tune-midi.log
for i in ${outer[@]}
do
    for j in ${inner[@]}
    do
      echo outer is $i out of ${outer[@]} inner is $j out of ${inner[@]}
      python3 tune-midi.py $i --save_chorale_in_cents True --tolerance 1 --num_cores 1.0 --spread 5 --limit_max 17 --max_gap 30 >> printed.txt
      cat /home/prent/tune-midi.log >> /home/prent/all-tune-midi.log
      # ls -lth /home/prent/*tune-midi.log
      #   sleep 10
    done
done
# turn turbo back on 
# echo "0" | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo 
# 