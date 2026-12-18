"""Episode 2 out as soon as it is ready (owner, 2026-12-18 ~23:30 Tehran: «برای فردا آمادش کن و هر ساعتی ویدیو بلند و
یا ریلز و شورت آماده شد منتشرشون کن»), through the normal verified route, never at night (00:00-08:00 Tehran).

Every minute, under the builder's and the release's own locks:
1. nothing happens until BOTH the long and the 90 s reel are verified (long-receipt.json, reel-receipt.json) and the
   builder has given the episode its release.json;
2. the Short's slot (release.json reel_tehran) is moved to NOW (the minute), the original kept beside it; then
   daily.release_pass sends the reel to Instagram (instagram.py, with its own cover final/reel-cover.jpg) and uploads
   the YouTube Short (studio.sh, DCZ_ASAP_UNTIL lets studio.py accept the minute instead of 21:00);
3. once the Short is public, the long goes up the next minute (daily.publish_long, the same ASAP window).
It ends when the long is verified public, or at END. A unit: dontcallzero-ep02-asap.service (transient).
"""
from datetime import datetime, time as wall_time, timedelta
import fcntl
import os
from pathlib import Path
import subprocess
import time

import daily

EP = Path("/home/Hub/dontcallzero/episodes/ep02-long")
FINAL = EP / "final"
END = datetime(2026, 12, 21, 0, 0, tzinfo=daily.TEHRAN)
OPEN, LAST = wall_time(8, 0), wall_time(23, 24)  # the night rule; a Studio call needs up to 35 minutes


def verified():
    long = daily.read(FINAL/"long-receipt.json", {})
    reel = daily.read(FINAL/"reel-receipt.json", {})
    return bool(long.get("verified_at") and reel.get("verified_at") and
                reel.get("source_sha256") == long.get("sha256") and
                all(daily.pinned(FINAL/name, receipt, key) for name, receipt, key in (
                    ("ep02-long.mp4", long, "sha256"), ("youtube_long.json", long, "meta_sha256"),
                    ("ep02-reel-90s.mp4", reel, "sha256"), ("youtube_short.json", reel, "meta_sha256"),
                    ("instagram-caption.txt", reel, "caption_sha256"))))


def already_public():
    long = daily.read(FINAL/"long-published.json", {})
    return bool(long.get("public") and long.get("youtube_id") and
                long.get("sha256") == daily.read(FINAL/"long-receipt.json", {}).get("sha256"))


def attempt():
    with (daily.STATE/".build.lock").open("a") as build, (daily.STATE/".release.lock").open("a") as release:
        try:
            fcntl.flock(build, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(release, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        if not verified():
            return
        schedule = daily.read(FINAL/"release.json", {})
        if not schedule:
            return  # the ordinary builder assigns the verified episode first
        current = daily.now()
        if not OPEN <= current.time() <= LAST:
            return
        midnight = datetime.combine(current.date() + timedelta(days=1), wall_time(0), daily.TEHRAN)
        os.environ["DCZ_ASAP_UNTIL"] = str(int(min(END, midnight).timestamp()))
        fcntl.flock(build, fcntl.LOCK_UN)
        short = daily.read(FINAL/"published.json", {})
        if not short.get("youtube_id"):
            slot = datetime.fromisoformat(schedule["reel_tehran"])
            attached = (FINAL/"studio/attachment.json").is_file()
            if not attached and (slot > current or slot.date() != current.date() or slot.time() < OPEN):
                now_slot = current.replace(second=0, microsecond=0)
                keep = FINAL/"release-before-owner-asap.json"
                if not keep.exists():
                    daily.write(keep, schedule)
                daily.write(FINAL/"release.json", {**schedule, "reel_tehran": now_slot.isoformat(),
                                                    "owner_asap": "2026-12-18"})
                print("Owner ASAP: the Short's slot is now", now_slot.isoformat(), flush=True)
            daily.release_pass(True, episodes=[EP])
            short = daily.read(FINAL/"published.json", {})
        if not short.get("youtube_id") or already_public():
            return
        if not (FINAL/"studio-long/attachment.json").is_file() and current.time() > LAST:
            return
        slot = (daily.now() + timedelta(seconds=90)).replace(second=0, microsecond=0)
        daily.publish_long(EP, slot)


def main():
    while daily.now() < END:
        if already_public():
            print("Episode 2 verified public", flush=True)
            return
        try:
            attempt()
        except (daily.Waiting, ValueError, OSError, subprocess.SubprocessError) as exc:
            print("ASAP release waiting:", type(exc).__name__, str(exc)[:160], flush=True)
        finally:
            os.environ.pop("DCZ_ASAP_UNTIL", None)
        if already_public():
            print("Episode 2 verified public", flush=True)
            return
        time.sleep(60)
    print("ASAP window elapsed; the ordinary verified schedule remains", flush=True)


if __name__ == "__main__":
    main()
