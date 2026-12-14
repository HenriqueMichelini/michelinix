#!/bin/sh
set -eu

cd "$(dirname "$0")/.."
for script in scripts/*.sh; do
    sh -n "$script"
done
python3 -B -m scripts.repo_lint "$@"
python3 -B -m unittest discover -s tests -v
