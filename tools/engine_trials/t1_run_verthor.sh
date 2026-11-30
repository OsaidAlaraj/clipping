#!/bin/bash
# Runs KazKozDev/auto-vertical-reframe (verthor) on the 4 Joey windows; logs wall time per run. Needs trial-venv + ffmpeg.exe in .data/r2/models
R=/l/Projects/Clipping/.data/r2; cd $R/models
export TEMP='L:\Projects\Clipping\.data\r2\tmp' TMP='L:\Projects\Clipping\.data\r2\tmp' TORCH_HOME='L:\Projects\Clipping\.data\r2\cache\torch' YOLO_CONFIG_DIR='L:\Projects\Clipping\.data\r2\cache\yolo'
export PATH="$PWD:$PATH"
for job in "B sports" "C sports" "D sports" "D talking_head" "A talking_head" "B talking_head"; do
  set -- $job; s=$(date +%s)
  /l/Projects/Clipping/.data/trial-venv/Scripts/python.exe -m verthor $R/work/win/win_$1.mp4 $R/work/out/$1_$2.mp4 --preset $2 2>&1 | grep Summary | cut -c1-400
  echo "$1 $2 wall_s=$(( $(date +%s)-s ))"
done
