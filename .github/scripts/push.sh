#!/usr/bin/env bash
# Step 1.7: commit the given paths and push them to the checked-out branch, with up to 3 tries.
#
#   bash .github/scripts/push.sh "<commit message>" <path> [<path> ...]
#
# Used by every job that pushes to data/: the collector (its own run group, "collect"), the save job, the rebuild job
# and the past-seasons job (the group "collect-data"). The collector and the save job can now run at the same time.
# They write different files, but they push to the same branch, so a push can lose a race: another job pushed first.
# Then the script waits, runs "git pull --rebase" (it puts this run's commit on top of the other job's commit) and
# pushes again. Each try is a pull and a push. After 3 failed tries the step fails: the run turns red.
# A path that does not exist is skipped. No change: no commit, exit 0.
# PUSH_WAIT_SECONDS sets the first wait (default 5; the second wait is twice as long). The tests use 0.
set -uo pipefail

message="$1"
shift
tries=3
wait_seconds="${PUSH_WAIT_SECONDS:-5}"

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for path in "$@"; do
  if [ -e "$path" ]; then
    git add -- "$path" || exit 1
  fi
done
if git diff --cached --quiet; then
  echo "Nothing new to push in: $*."
  exit 0
fi
git commit --quiet -m "$message" || exit 1

for try in $(seq 1 "$tries"); do
  if git pull --rebase --quiet && git push --quiet; then
    echo "Pushed: $message (try $try of $tries)."
    exit 0
  fi
  git rebase --abort >/dev/null 2>&1 || true
  if [ "$try" -lt "$tries" ]; then
    echo "Push try $try of $tries failed: another job pushed first. Waiting $((wait_seconds * try)) s, then pull and try again."
    sleep "$((wait_seconds * try))"
  fi
done
echo "PROBLEM: the push failed $tries times. This run's files were not saved: $message."
exit 1
