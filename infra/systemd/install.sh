#!/usr/bin/env bash
# Installs (or refreshes) the CoinePro HQ systemd units and enables the timers.
# Units run as user Hub; they call scripts inside /home/Hub/CoinePro-Hub.
set -euo pipefail

UNIT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UNITS=(coinepro-hq-backup.service coinepro-hq-backup.timer
  coinepro-hq-openbao-unseal.service coinepro-hq-openbao-unseal.timer
  coinepro-hq-container-metrics.service coinepro-hq-container-metrics.timer
  coinepro-hq-backup-hourly.service coinepro-hq-backup-hourly.timer
  coinepro-hq-restore-weekly.service coinepro-hq-restore-weekly.timer
  coinepro-hq-mcp-index.service coinepro-hq-mcp-index.timer coinepro-hq-mcp-index.path
  coinepro-hq-substitutes.service coinepro-hq-substitutes.timer
  coinepro-hq-tts.service coinepro-hq-tts.timer
  coinepro-hq-media.service coinepro-hq-media.timer
  coinepro-hq-stt.service coinepro-hq-stt.path
  coinepro-hq-disk-hygiene.service coinepro-hq-disk-hygiene.timer
  coinepro-hq-disk-guard.service coinepro-hq-disk-guard.timer
  coinepro-hq-trial-copy.service coinepro-hq-trial-copy.timer
  coinepro-hq-hubops.service coinepro-hq-hubops.timer
  dotcoin-site-sync.service dotcoin-site-sync.timer
  hub-views-snap.service hub-views-snap.timer)

# node-exporter's textfile directory (container metrics without a Docker socket).
sudo install -d -o Hub -g Hub -m 0755 /var/lib/coinepro-hq /var/lib/coinepro-hq/textfile
# /run/hq: the lock the one-shots share (the hourly backup, the TTS pass, prompt 12 §4;
# the render pass, prompt 13 §2.3; on-demand stt, prompt 18) and stt's demand file.
sudo install -m 0644 "$UNIT_DIR/coinepro-hq-oneshot.conf" /etc/tmpfiles.d/coinepro-hq-oneshot.conf
sudo systemd-tmpfiles --create /etc/tmpfiles.d/coinepro-hq-oneshot.conf
for unit in "${UNITS[@]}"; do
  sudo install -m 0644 "$UNIT_DIR/$unit" "/etc/systemd/system/$unit"
done
sudo systemd-analyze verify "${UNITS[@]/#//etc/systemd/system/}"
sudo systemctl daemon-reload
sudo systemctl enable --now coinepro-hq-backup.timer coinepro-hq-openbao-unseal.timer \
  coinepro-hq-container-metrics.timer coinepro-hq-backup-hourly.timer coinepro-hq-restore-weekly.timer \
  coinepro-hq-substitutes.timer
# 2026-10-29: the weekly disk clean-up of test and build leftovers.
sudo systemctl enable --now coinepro-hq-disk-hygiene.timer
# 2026-11-20: the disk guard: posted videos and finished workshop folders leave the disk (filled twice in two days).
sudo systemctl enable --now coinepro-hq-disk-guard.timer
# 2026-11-26: each Instagram reel's Trial Reel copy, made on the host (x264 needs more than the worker holds).
sudo systemctl enable --now coinepro-hq-trial-copy.timer
# 2026-11-17: DotCoin.me's daily lessons to the site (automations/sites/dotcoin/sync.py).
sudo systemctl enable --now dotcoin-site-sync.timer
# 2026-12-08: the growth scout's reel views at a fixed age (~3 h / ~24 h), hourly.
sudo systemctl enable --now hub-views-snap.timer
# Prompt 12 §14.6: CodeCortex's index (does nothing while HQ_MCP is off).
sudo systemctl enable --now coinepro-hq-mcp-index.timer coinepro-hq-mcp-index.path
# coinepro-hq-tts.timer is installed, not enabled: `make tts-on` enables it (opt-in).
# coinepro-hq-media.timer likewise: `make media-on` enables it (prompt 13 §2.3, opt-in).
# coinepro-hq-stt.path likewise: `make stt-on` enables it (prompt 18, on-demand stt).
# ⟨1.20⟩ coinepro-hq-hubops.timer likewise: `make hubops-install` enables it (contract §38).
systemctl list-timers 'coinepro-hq-*' 'dotcoin-*' --no-pager
