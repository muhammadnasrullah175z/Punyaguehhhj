#!/usr/bin/env bash
# Shared work queue on git tags. Prints "CHUNK_ID f,f,f" for a freshly claimed chunk, or nothing when the queue
# is empty or this worker's time budget is used up. A tag can only be created once, so two workers can never
# claim the same chunk (the second push is rejected and the worker simply tries another chunk).
#   env: QUEUE_ID  WORKER  DEADLINE(epoch s)  CHUNK(=3)  TOTAL(=1905)  SKIP_QUEUES(space list of earlier queue ids)
set -uo pipefail
CHUNK=${CHUNK:-3}; TOTAL=${TOTAL:-1905}; NCH=$(( (TOTAL + CHUNK - 1) / CHUNK ))
[ "$(date +%s)" -ge "${DEADLINE:-9999999999}" ] && exit 0
SHA=$(git rev-parse HEAD)
for attempt in $(seq 1 40); do
  REFS=$(git ls-remote --tags origin "refs/tags/q/${QUEUE_ID}/c/*") || { echo "ls-remote failed" >&2; sleep 5; continue; }
  for q in ${SKIP_QUEUES:-}; do REFS="$REFS
$(git ls-remote --tags origin "refs/tags/q/${q}/d/*")"; done
  TAKEN=$(echo "$REFS" | grep -oE '/[0-9]{4}$' | tr -d / | sort -u)
  FREE=$(comm -23 <(for i in $(seq 0 $((NCH - 1))); do printf '%04d\n' $i; done) <(echo "$TAKEN" | grep . | sort))
  [ -z "$FREE" ] && exit 0
  # spread workers over the first free chunks to avoid colliding on the same tag
  NFREE=$(echo "$FREE" | wc -l); PICK=$(( (WORKER + attempt * 7) % (NFREE < 20 ? NFREE : 20) + 1 ))
  C=$(echo "$FREE" | sed -n "${PICK}p")
  if git push -q origin "${SHA}:refs/tags/q/${QUEUE_ID}/c/${C}" 2>/dev/null; then
    I=$((10#$C)); S=$(( I * CHUNK + 1 )); E=$(( S + CHUNK - 1 )); [ $E -gt $TOTAL ] && E=$TOTAL
    echo "$C $(seq -s, $S $E)"; exit 0
  fi
  sleep $(( (RANDOM % 3) + 1 ))
done
echo "claim failed after retries" >&2
