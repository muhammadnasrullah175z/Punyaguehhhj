#!/usr/bin/env bash
# Mark a chunk as rendered (frames are on this runner's disk and are uploaded when the job ends).
set -uo pipefail
for i in 1 2 3 4 5; do git push -q origin "$(git rev-parse HEAD):refs/tags/q/${QUEUE_ID}/d/$1" 2>/dev/null && exit 0; sleep 2; done
echo "could not mark chunk $1 done" >&2
