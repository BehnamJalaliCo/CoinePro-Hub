#!/usr/bin/env bash
# The owner's sign-in window (prompt 12 §9.1.5, contract §21.13), inside the
# browser-login image: a virtual display (Xvfb), x11vnc on its loopback with a
# one-time password, noVNC (websockify) on 6080 for the relay, and the
# account's persistent profile in a visible Chromium through egress's sign-in
# listener. Everything stops after HQ_WEB_LOGIN_SECONDS (at most 900) or when
# the owner closes the browser. The hub never sees what the owner types; the
# one-time VNC password is printed to the owner's own terminal only.
# Prompt 14.1 §1.1: the image's own Chromium binary, started directly - no
# Playwright, no CDP, no --remote-debugging-*, no --enable-automation - so
# navigator.webdriver is false and Google lets the owner sign in. The same
# sandbox (Chromium's own, under the container's seccomp) as before.
# Usage (only through `make <x>-web-login`): web-login.sh chatgpt-web|gemini-web|deepseek-web|aistudio-web|pinterest-web|youtube-web|youtube-bj|youtube-mtc
# `web-login.sh --flags <account>` prints the command line (the bench and tests).
set -euo pipefail
print_only=false
if [[ "${1:-}" == "--flags" ]]; then print_only=true; shift; fi
account="${1:-}"
case "$account" in
  chatgpt-web) url="https://chatgpt.com/" ;;
  gemini-web) url="https://gemini.google.com/app" ;;
  deepseek-web) url="https://chat.deepseek.com/" ;;
  aistudio-web) url="https://aistudio.google.com/" ;;
  pinterest-web) url="https://www.pinterest.com/" ;;
  youtube-web) url="https://studio.youtube.com/" ;;
  youtube-bj) url="https://studio.youtube.com/" ;;
  youtube-mtc) url="https://studio.youtube.com/" ;;
  *) echo "usage: $0 chatgpt-web|gemini-web|deepseek-web|aistudio-web|pinterest-web|youtube-web|youtube-bj|youtube-mtc" >&2; exit 2 ;;
esac
chrome=""
for c in /ms-playwright/chromium-*/chrome-linux*/chrome; do
  if [[ -x "$c" ]]; then chrome="$c"; break; fi
done
# The sign-in window's JS heap: ChatGPT's app needs more than the read tool's 192.
heap="${BROWSER_LOGIN_JS_HEAP_MB:-512}"
[[ "$heap" =~ ^[0-9]+$ ]] || heap=512
flags=(
  "--user-data-dir=${BROWSER_WEB_PROFILES:-/profiles}/$account"
  "--proxy-server=${BROWSER_WEB_LOGIN_PROXY:-http://egress:3133}"
  --no-first-run --no-default-browser-check --disable-dev-shm-usage
  --disable-gpu --disable-quic --disable-sync --allow-browser-signin=false
  --disable-background-networking
  --force-webrtc-ip-handling-policy=disable_non_proxied_udp
  "--js-flags=--max-old-space-size=$heap" "--window-size=1280,900"
)
if $print_only; then
  printf '%s\n' "${chrome:-chrome}" "${flags[@]}" "$url"
  exit 0
fi
[[ -n "$chrome" && -x "$chrome" ]] || { echo "error: no Chromium in this image" >&2; exit 1; }
profile="${BROWSER_WEB_PROFILES:-/profiles}/$account"
mkdir -p "$profile"
chmod 700 "$profile"
# A window or job that died leaves Chromium's profile lock behind (it names the
# dead container), and Chromium then refuses the profile: a black window. A
# lock older than 20 minutes is stale (a job or a window lasts at most 15).
find "$profile" -maxdepth 1 -name 'Singleton*' -mmin +20 -exec rm -f {} + 2>/dev/null || true
seconds="${HQ_WEB_LOGIN_SECONDS:-900}"
if [[ ! "$seconds" =~ ^[0-9]+$ ]] || ((seconds > 900 || seconds < 60)); then seconds=900; fi
umask 077
export DISPLAY=:99 HOME=/tmp
work="$(mktemp -d)"
pids=()
# ⟨2026-11-21⟩ the profile's open mark (browser_web.OPEN_MARK): while it is in the future, the
# hub's own browser treats this window's Chromium lock as live and answers its jobs «busy». Without
# it the hub took the lock as a dead container's, removed it and opened the SAME profile beside the
# owner's window (bjtech uploads every 10 minutes): «Something went wrong when opening your
# profile», and Google dropped the owner's fresh sign-in (youtube-bj, gemini-web, 11-21).
mark="$profile/.hq-open-until"
echo "$(( $(date +%s) + seconds + 60 ))" >"$mark"
stop() {
  for p in "${pids[@]}"; do kill "$p" 2>/dev/null || true; done
  rm -f "$mark"
  rm -rf "$work"
}
trap stop EXIT
Xvfb :99 -screen 0 1280x900x24 -nolisten tcp -noreset >/dev/null 2>&1 &
pids+=($!)
pass="$(head -c 18 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 12)"
x11vnc -storepasswd "$pass" "$work/vnc.pass" >/dev/null 2>&1
x11vnc -display :99 -localhost -rfbport 5900 -rfbauth "$work/vnc.pass" -forever -shared \
  -quiet -noxdamage >/dev/null 2>&1 &
pids+=($!)
websockify --web /usr/share/novnc 6080 127.0.0.1:5900 >/dev/null 2>&1 &
pids+=($!)
echo "The sign-in window for $account is open for at most $((seconds / 60)) minutes."
echo "In your own terminal: ssh -L 6080:127.0.0.1:6080 <you>@<the hub>"
echo "Then open http://127.0.0.1:6080/vnc.html  (one-time password: $pass)"
echo "Sign in, then close the browser window. Nothing you type reaches the hub."
unset pass
# ⟨2026-11-27⟩ the window is now the SAME Playwright launch the jobs use (browser_web login): a
# Google session minted in the plain Chromium above died on the jobs' first use (gemini-web 11-21
# and 11-27 14:19Z: .google.com SID gone in seconds, «expired»), while one minted through
# browser_web login on 11-27 14:25Z held and drew. Google's accounts only (ChatGPT/DeepSeek/Pinterest
# keep the plain window of 14.1 §1); HQ_WEB_LOGIN_RAW=1 keeps the plain window for any account.
google=false
case "$account" in gemini-web | aistudio-web | youtube-web | youtube-bj | youtube-mtc) google=true ;; esac
if [[ "${HQ_WEB_LOGIN_RAW:-0}" == "1" ]] || ! $google; then
  timeout "$seconds" "$chrome" "${flags[@]}" "$url" >/dev/null 2>&1 || true
else
  timeout "$seconds" python3 -m hq_egress.browser_web login "$account" >/dev/null 2>&1 || true
fi
echo "The sign-in window is closed."
