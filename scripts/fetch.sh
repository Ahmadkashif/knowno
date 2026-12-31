#!/bin/bash
# Fetch CLINC150 once, about 2.5 MB.
set -e
cd "$(dirname "$0")/.."
mkdir -p data
[ -f data/data_full.json ] || curl -fsSL -A "python-study/1.0" -o data/data_full.json https://raw.githubusercontent.com/clinc/oos-eval/master/data/data_full.json
echo "36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0  data/data_full.json" | sha256sum -c
