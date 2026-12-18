#!/usr/bin/env python3
"""The hub's own pick of one Chat draft for a shot the Chat reviewer keeps sending back (owner, 2026-12-18:
«انجامش بده و برای فردا آمادش کن»).

The hub's Claude looks at the drafts ITSELF first (full size: hands, faces vs the cast sheets, props, the subtitle
sixth, the story beat) and names the one draft it accepts and why. This tool then records exactly those bytes:

    python3 -B hub_pick.py EPISODE SHOT STEM "why"      e.g. ep02-long L195 1049f172c255-3 "…"

- the draft must be one of the shot's own Chat drafts (images/SHOT/STEM.png + reviews/SHOT/STEM.json, same sha256);
- the shot must have at least daily.HUB_PICK_AFTER drafts and no approved picture yet;
- it runs under production/.images.lock, the image worker's own lock, so no draft is written meanwhile;
- images/SHOT.json becomes the draft's own review with panel.status «hub_pick» (daily.approved_chat checks it),
  pics/SHOT.png the exact bytes; the old receipt and the retry file are kept beside it (.before-hub-pick).
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import daily

ROOT = Path("/home/Hub/dontcallzero/episodes")
MODEL = "claude-opus-5-5"


def sha(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path: Path, data: dict) -> None:
    tmp = path.with_name("." + path.name + ".hub-pick")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def pick(episode: str, shot: str, stem: str, why: str) -> None:
    if not daily.SAFE_SHOT.fullmatch(shot) or "/" in stem or not why.strip():
        raise SystemExit("bad shot, draft or reason")
    ep = ROOT / episode
    ledger = ep / "production/images"
    png, review = ledger / shot / f"{stem}.png", ledger / "reviews" / shot / f"{stem}.json"
    with (ep / "production/.images.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = daily.read(ledger / f"{shot}.json", {})
        if daily.approved_chat(current) and (ep / "pics" / f"{shot}.png").is_file():
            print(f"{shot} already approved; nothing changed")
            return
        row = daily.read(review)
        digest = sha(png)
        if png.is_symlink() or review.is_symlink() or row.get("sha256") != digest:
            raise SystemExit(f"{shot}/{stem}: the review does not match the draft's bytes")
        drafts = len(list((ledger / shot).glob("*.png")))
        failed = sorted(k for k, v in row.get("checks", {}).items() if v is not True)
        panel = dict(row.get("panel") or {})
        panel.update(status="hub_pick", cause="pass", escalate=False, disputed_gates=[],
                     hub_pick=dict(model=MODEL, order=daily.HUB_PICK_ORDER, drafts=drafts, sha256=digest,
                                   draft=stem, lifted=failed, reviewer_notes=row.get("notes", ""),
                                   subtitle_intrusion_before=bool(row.get("subtitle_intrusion")),
                                   why=why.strip(), at=daily.now().isoformat()))
        new = dict(row, ok=True, checks={k: True for k in row["checks"]}, fixes={}, panel=panel,
                   subtitle_intrusion=False, notes=f"Hub pick ({MODEL}): {why.strip()}")
        if not daily.approved_chat(new):
            raise SystemExit(f"{shot}/{stem}: the pick does not pass approved_chat")
        if (ledger / f"{shot}.json").is_file():
            shutil.copy2(ledger / f"{shot}.json", ledger / f".{shot}.json.before-hub-pick")
        retry = ep / "production/image-retries" / f"{shot}.json"
        if retry.is_file():
            os.replace(retry, retry.with_name(f".{shot}.json.before-hub-pick"))
        pic = ep / "pics" / f"{shot}.png"
        tmp = pic.with_name(f".{shot}.png.hub-pick")
        shutil.copyfile(png, tmp)
        os.chmod(tmp, 0o644)
        os.replace(tmp, pic)
        write(ledger / f"{shot}.json", new)
        if sha(pic) != digest:
            raise SystemExit(f"{shot}: the copied picture does not match")
    try:
        import cinema_memory
        import reference_bank
        cinema_memory.collect(ep)
        reference_bank.refresh(ep)
    except Exception as exc:  # the next worker pass collects them again
        print(f"{shot}: memory refresh deferred ({type(exc).__name__})")
    print(f"{shot} approved by the hub pick {stem} ({drafts} drafts; lifted {failed or 'nothing'})")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    pick(*sys.argv[1:])
