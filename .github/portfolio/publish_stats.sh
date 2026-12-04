#!/usr/bin/env bash
set -euo pipefail

snapshot=$1
base=$(git rev-parse HEAD)

commit_stats() {
  git commit --only -m "Refresh flutter_true_time statistics" -- index.html
}

commit_stats
if git push origin HEAD:refs/heads/main; then
  exit 0
fi

git fetch --no-tags origin refs/heads/main
if [[ $(git rev-parse FETCH_HEAD) == "$base" ]]; then
  echo "::error::Publishing failed without a change to main. Check the GitHub App's repository access."
  exit 1
fi

echo "Main advanced. Reapplying the validated snapshot to the new tip."
git switch --detach FETCH_HEAD
python3 -B .github/portfolio/refresh_stats.py apply "$snapshot" index.html
if git diff --quiet -- index.html; then
  exit 0
fi
python3 -B .github/portfolio/validate.py
git diff --check -- index.html
commit_stats
git push origin HEAD:refs/heads/main
