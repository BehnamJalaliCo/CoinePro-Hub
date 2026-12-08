#!/usr/bin/env bash
# Mirror the project's characters (sheets + cards, never owner-refs) into the kit's project/ folder, then sync the kit.
set -euo pipefail
K="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$K/project/characters"
rsync -a --delete --exclude 'owner-refs/' --exclude '*.jpg' /home/Hub/dontcallzero/characters/ "$K/project/characters/"
bash "$K/../sync.sh" dontcallzero-common
