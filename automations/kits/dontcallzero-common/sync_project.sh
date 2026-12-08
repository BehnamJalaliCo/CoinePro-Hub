#!/usr/bin/env bash
# Mirror the project's characters (sheets + cards, never owner-refs) into the kit's project/ folder, then sync the kit.
set -euo pipefail
K="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$K/project/characters"
rsync -a --delete --exclude 'owner-refs/' --exclude '*.jpg' /home/Hub/dontcallzero/characters/ "$K/project/characters/"
# the sound bible (text only; the demo audio stays in the project home)
mkdir -p "$K/project/sound"
cp /home/Hub/dontcallzero/sound/SOUND_BIBLE.md "$K/project/sound/SOUND_BIBLE.md"
bash "$K/../sync.sh" dontcallzero-common
