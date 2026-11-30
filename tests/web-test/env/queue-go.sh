. /tmp/queue-env.sh; ensure; start=$(date +%s); budget=${1:-480}
while :; do i=$(cat /tmp/queue.idx); line=$(sed -n "$((i+1))p" /tmp/queue.txt); [ -z "$line" ] && { echo QUEUE-DONE | tee -a /tmp/queue.log; break; }
 [ $(( $(date +%s) - start )) -gt $budget ] && { echo "(paused at $i)"; break; }
 echo "[$line]" >> /tmp/queue.log; bash /tmp/queue-item.sh $line >> /tmp/queue.log 2>&1; echo $((i+1)) > /tmp/queue.idx; tail -3 /tmp/queue.log; done
