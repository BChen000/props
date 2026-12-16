#!/bin/bash
# Streams the endless marble void to YouTube and stops after 11 hours.
#
# 1. Put this file and marble_void_loop.mp4 in the same folder.
# 2. In Terminal:  cd <that folder>  then  bash void_stream.sh
# 3. Paste the stream key when it asks (a scheduled stream with Auto-start ON and Auto-stop ON).
# Keep the Terminal window open and the Mac plugged in with the lid open. Ctrl+C stops it early.

# name   video file             sound (- = the video's own)   key
STREAMS="
void     marble_void_loop.mp4   -                             paste-key-here
"
HOURS=11

DURATION=${DURATION:-$((HOURS * 3600))}
URL=${URL:-rtmp://a.rtmp.youtube.com/live2}

cd "$(dirname "$0")" || exit 1
names=(); videos=(); sounds=(); keys=()
while read -r n v s k; do
  [ -z "$n" ] && continue
  names+=("$n"); videos+=("$v"); sounds+=("$s"); keys+=("$k")
done <<EOF
$STREAMS
EOF
N=${#names[@]}

i=0
while [ $i -lt $N ]; do
  for f in "${videos[$i]}" "${sounds[$i]}"; do
    [ "$f" = "-" ] && continue
    [ -f "$f" ] || { echo "Missing $f in $(pwd). If the download was renamed, change it back to the exact name."; exit 1; }
  done
  i=$((i + 1))
done

i=0
while [ $i -lt $N ]; do
  case "${keys[$i]}" in
    *paste*|"") read -r -p "Stream key for ${names[$i]} (${videos[$i]}): " k; keys[$i]=$(printf %s "$k" | tr -d '[:space:]');;
  esac
  case "${keys[$i]}" in *paste*|"") echo "A stream key is missing. Run bash void_stream.sh again and paste it."; exit 1;; esac
  j=0
  while [ $j -lt $i ]; do
    if [ "${keys[$j]}" = "${keys[$i]}" ]; then
      echo "Each stream needs its own key (Live Control Room -> key dropdown -> Create new stream key)."; exit 1
    fi
    j=$((j + 1))
  done
  i=$((i + 1))
done

END=$(( $(date +%s) + DURATION ))
clock() { date -r "$1" +%H:%M 2>/dev/null || date -d "@$1" +%H:%M; }

stream() {  # name key video sound
  local name=$1 key=$2 video=$3 sound=$4 left
  while true; do
    left=$(( END - $(date +%s) ))
    [ "$left" -le 20 ] && break
    if [ "$sound" != "-" ]; then
      ffmpeg -nostdin -hide_banner -loglevel error -re -stream_loop -1 -i "$video" -stream_loop -1 -i "$sound" \
        -map 0:v -map 1:a -c:v copy -c:a aac -b:a 128k -ar 44100 -t "$left" -f flv "$URL/$key"
    else
      ffmpeg -nostdin -hide_banner -loglevel error -re -stream_loop -1 -i "$video" \
        -map 0:v -map 0:a -c:v copy -c:a aac -b:a 128k -ar 44100 -t "$left" -f flv "$URL/$key"
    fi
    left=$(( END - $(date +%s) ))
    [ "$left" -le 20 ] && break
    echo "$(date +%H:%M:%S) $name: connection dropped, reconnecting in 5 s"
    sleep 5
  done
  echo "$(date +%H:%M:%S) $name: done"
}

trap 'trap - INT TERM; echo; echo "Stopping..."; kill 0; exit 130' INT TERM
caffeinate -i -w $$ 2>/dev/null &
awake=$!

pids=()
i=0
while [ $i -lt $N ]; do
  stream "${names[$i]}" "${keys[$i]}" "${videos[$i]}" "${sounds[$i]}" &
  pids+=($!)
  i=$((i + 1))
done

echo "Streaming since $(clock "$(date +%s)"). It stops by itself at $(clock "$END")."
echo "Keep this window open. Ctrl+C stops it early."
wait "${pids[@]}"   # only the streams: a bare wait also waits for caffeinate, which waits for this script, so it never returns
kill "$awake" 2>/dev/null
echo "Finished at $(clock "$(date +%s)")."
