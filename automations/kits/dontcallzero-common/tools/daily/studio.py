"""Public YouTube Studio upload of verified DontCallZero episodes and Shorts."""
import asyncio
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from hq_egress.browser_web import Webd, Proxy

STAGE = os.environ.get("STAGE", "look")
OUT = Path("/out")
CID = "UC0BNoFURWhgqemsPBBK2F2Q"
NAME = "don't call zero"
STUDIO = f"https://studio.youtube.com/channel/{CID}"
KIND = os.environ.get("DCZ_MEDIA", "short")
if KIND not in ("long","short"):
    raise SystemExit("Unknown release type")
TAB = "upload" if KIND=="long" else "short"
CONTENT = f"{STUDIO}/videos/{TAB}?hl=en"
VIDEO = Path("/x/video.mp4")
META = json.loads(os.environ["STUDIO_METADATA"])
REAUTH_TXT = ("Verify it's you", "Verify that it's you", "Confirm it's you", "تأیید کنید که خودتان", "تایید کنید که خودتان")


def safe(u):
    p = urlsplit(u)
    return f"{p.scheme}://{p.netloc}{p.path}"


async def text(page, sel=None):
    try:
        if sel:
            return (await page.locator(sel).first.inner_text(timeout=5000))[:8000]
        return await page.evaluate("() => document.body ? document.body.innerText.slice(0, 10000) : ''")
    except Exception:
        return ""


def write(path, data):
    # Create a new group-readable receipt in the existing setgid Studio directory.
    # Never inherit the browser profile's private mask or alter an existing file.
    temporary = path.with_suffix(f".{time.time_ns()}.tmp")
    previous = os.umask(0o027)
    try:
        with temporary.open("x") as handle:
            json.dump(data, handle, ensure_ascii=False)
    finally:
        os.umask(previous)
    temporary.replace(path)


async def shot(page, name, full=False):
    print("STEP", name, safe(page.url), flush=True)


async def reauth(page):
    u = page.url
    if "accounts.google.com" in u and any(k in u for k in ("challenge", "signin", "ServiceLogin", "speedbump")):
        return True
    t = await text(page)
    return any(k in t for k in REAUTH_TXT)


class Stop(Exception):
    pass


async def check(page, name):
    if await reauth(page):
        print("REAUTH at", name, safe(page.url), flush=True)
        raise Stop()


async def go(page, url, name, wait=10000):
    await page.goto(url, wait_until="domcontentloaded", timeout=90_000)
    await page.wait_for_timeout(wait)
    await shot(page, name)
    await check(page, name)


async def studio_channel(page) -> dict:
    ent = (await text(page, "ytcp-navigation-drawer #entity-name")).strip()
    t = (await text(page)).lower()
    return {"entity": ent, "url_has_cid": CID in page.url,
            "is_dcz": NAME in ent.lower().replace("’", "'"), "manager": "you're a manager" in t.replace("’", "'"),
            "dotcoin_seen": "dot coin" in ent.lower()}


async def click_any(page, sels, timeout=8000):
    for s in sels:
        try:
            loc = page.locator(s).first
            await loc.scroll_into_view_if_needed(timeout=timeout)
            await loc.click(timeout=timeout)
            return s
        except Exception:
            continue
    return ""


async def radio_checked(page, name):
    try:
        return await page.locator(f"tp-yt-paper-radio-button[name='{name}']").first.get_attribute("aria-checked", timeout=3000)
    except Exception:
        return None


async def set_altered_yes(page) -> str:
    for nm in ("VIDEO_HAS_ALTERED_CONTENT_YES",):
        if await page.locator(f"tp-yt-paper-radio-button[name='{nm}']").count():
            await click_any(page, [f"tp-yt-paper-radio-button[name='{nm}']"])
            await page.wait_for_timeout(800)
            return nm if await radio_checked(page, nm) == "true" else ""
    # by its section's text
    for sec in ("ytkc-altered-content-select", "#altered-content", ":is(div,section,ytcp-form-checkbox,ytcp-video-metadata-editor-advanced *):has-text('Altered content')"):
        loc = page.locator(sec).locator("tp-yt-paper-radio-button").filter(has_text=re.compile(r"^\s*Yes", re.I))
        try:
            if await loc.count():
                await loc.first.scroll_into_view_if_needed(timeout=5000)
                await loc.first.click(timeout=5000)
                await page.wait_for_timeout(800)
                if await loc.first.get_attribute("aria-checked") == "true":
                    return "text:" + sec
        except Exception:
            continue
    return ""


async def set_category(page) -> str:
    if not await click_any(page, ["#category ytcp-text-dropdown-trigger", "#category-container ytcp-text-dropdown-trigger",
                                  "ytcp-form-select#category ytcp-dropdown-trigger"]):
        return ""
    await page.wait_for_timeout(1500)
    got = await click_any(page, ["tp-yt-paper-item[test-id='CREATOR_VIDEO_CATEGORY_FILM']",
                                 "tp-yt-paper-item:visible:has-text('Film & Animation')",
                                 "tp-yt-paper-item:visible:has-text('Film & animation')"])
    if not got:
        await page.keyboard.press("Escape")
    await page.wait_for_timeout(1000)
    return (await text(page, "#category")).strip().replace("\n", " ")[:80]


async def fill_tags(page) -> str:
    box = "#tags-container #text-input, #tags-container input"
    try:
        await page.locator(box).first.scroll_into_view_if_needed(timeout=8000)
        await page.locator(box).first.click(timeout=8000)
        await page.locator(box).first.press_sequentially(",".join(META["tags"]) + ",", delay=15, timeout=60000)
        await page.locator(box).first.press("Enter", timeout=5000)
    except Exception as e:
        return f"ERR {type(e).__name__}"
    await page.wait_for_timeout(1000)
    return (await text(page, "#tags-container")).replace("\n", " | ")[:600]


def allowed_window(starting=False):
    release_at = int(os.environ.get("UPLOAD_START_EPOCH", "0") or "0")
    zone = ZoneInfo("Asia/Tehran")
    current = datetime.now(zone)
    slot = datetime.fromtimestamp(release_at, zone)
    evening_end = int(os.environ.get("DCZ_LONG_EVENING_END", "0") or "0")
    asap = int(os.environ.get("DCZ_ASAP_UNTIL", "0") or "0")
    if asap:
        # ⟨2026-12-18 hub⟩ owner: «هر ساعتی ویدیو بلند و یا ریلز و شورت آماده شد منتشرشون کن»: a verified
        # episode goes out as soon as it is ready (publish_asap.py), between 08:00 and 24:00 Tehran (the night rule).
        if not (8 <= slot.hour <= 23 and slot <= current and current.date() == slot.date()
                and current < datetime.fromtimestamp(asap, zone)):
            return False
        return KIND=="short" or (current-slot).total_seconds() < (60 if starting else 2100)
    if KIND=="long" and evening_end:
        end = datetime.fromtimestamp(evening_end, zone)
        if (slot.date().isoformat() != "2026-12-18" or not 21 <= slot.hour <= 23
                or end.date().isoformat() != "2026-12-19" or (end.hour,end.minute,end.second)!=(0,0,0)
                or not slot <= current < end):
            return False
        return (current-slot).total_seconds() < (60 if starting else 2100)
    if (slot.hour,slot.minute,slot.second) != (12 if KIND=="long" else 21,0,0):
        return False
    if current < slot or current.date() != slot.date():
        return False
    return KIND=="short" or (current-slot).total_seconds() < (60 if starting else 2100)


async def upload_public(page, res):
    if not (META.get("channel_id") == CID and META.get("made_for_kids") is False
            and META.get("ai_use") is True and 0 < len(META.get("title", "")) <= 100):
        raise SystemExit("The approved episode metadata does not match the authorized channel and disclosures")
    await look(page, res)
    if res["episode_present"]:
        await verify_row(page, res)
        raise Stop("A video with this title already exists. The upload was skipped.")
    if (OUT / "attachment.json").is_file():
        raise Stop("A previous attachment needs reconciliation")
    await page.goto(f"https://studio.youtube.com/channel/{CID}/videos/upload?d=ud&hl=en", wait_until="domcontentloaded", timeout=90_000)
    await page.wait_for_selector("ytcp-uploads-file-picker input[type=file], input[type=file]", state="attached", timeout=60_000)
    await page.wait_for_timeout(3000)
    await shot(page, "u2_dialog")
    ch2 = await studio_channel(page)
    res["channel_at_dialog"] = ch2
    if not (ch2["is_dcz"] and CID in page.url):
        raise SystemExit("upload dialog not on @dontcallzero: stopped")
    expected = os.environ["REEL_SHA256"]
    with VIDEO.open("rb") as handle:
        actual = hashlib.file_digest(handle, "sha256").hexdigest()
    if expected != actual:
        raise Stop("The mounted video differs from the verified handoff")
    wait = int(os.environ["UPLOAD_START_EPOCH"]) - time.time()
    if KIND=="long" and 0 < wait <= 120:
        await asyncio.sleep(wait)
    if not allowed_window(starting=True):
        raise Stop("Outside the authorized Tehran upload window")
    write(OUT / "attachment.json", {"sha256": actual, "attached_after": datetime.now(ZoneInfo("Asia/Tehran")).isoformat()})
    await page.locator("ytcp-uploads-file-picker input[type=file]").first.set_input_files(VIDEO, timeout=120_000)
    await page.wait_for_selector("#title-textarea #textbox", timeout=180_000)
    await page.wait_for_timeout(3000)
    title = page.locator("#title-textarea #textbox").first
    await title.click()
    await title.fill(META["title"])
    desc = page.locator("#description-textarea #textbox").first
    await desc.click()
    await desc.fill(META["description"])
    await page.wait_for_timeout(1500)
    res["title_box"] = (await title.inner_text()).strip()
    dtxt = (await desc.inner_text()).strip()
    res["desc_ok"] = dtxt.replace("\r", "").split() == META["description"].split()
    res["desc_lines"] = len([l for l in dtxt.splitlines()])
    await click_any(page, ["tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']"], timeout=30000)
    await page.wait_for_timeout(1000)
    res["not_for_kids"] = await radio_checked(page, "VIDEO_MADE_FOR_KIDS_NOT_MFK")
    await click_any(page, ["ytcp-uploads-details #toggle-button", "ytcp-video-metadata-editor #toggle-button", "#toggle-button"])
    await page.wait_for_timeout(2500)
    res["altered"] = await set_altered_yes(page)
    res["tags_box"] = await fill_tags(page)
    res["category"] = await set_category(page)
    await shot(page, "u3_details")
    ok = (res["not_for_kids"] == "true" and bool(res["altered"])
          and res["title_box"] == META["title"] and res["desc_ok"])
    if not ok:
        raise SystemExit("Studio did not confirm the requested title, description and disclosures")
    vis = "PUBLIC"
    res["visibility_chosen"] = vis
    for i in range(3):
        await page.locator("#next-button").first.click(timeout=30000)
        await page.wait_for_timeout(2500)
        await shot(page, f"u4_next{i + 1}")
    await page.wait_for_selector(f"tp-yt-paper-radio-button[name='{vis}']", timeout=30000)
    await page.locator(f"tp-yt-paper-radio-button[name='{vis}']").first.click()
    await page.wait_for_timeout(1500)
    res["vis_checked"] = await radio_checked(page, vis)
    if res["vis_checked"] != "true":
        raise SystemExit("Studio did not confirm Public visibility")
    await shot(page, "u5_visibility")
    # the whole file must be sent before Done (a closed page ends the upload)
    t0 = time.monotonic()
    last = ""
    while time.monotonic() - t0 < 1500:
        prog = (await text(page, "ytcp-video-upload-progress")).strip().replace("\n", " ")[:120]
        if prog != last:
            print("STEP progress", int(time.monotonic() - t0), prog, flush=True)
            last = prog
        ended = await page.locator("ytcp-video-upload-progress[upload-progress-ended]").count()
        if ended or re.search(r"(?i)upload complete|checks complete|processing (hd|sd)|finished processing", prog):
            break
        await page.wait_for_timeout(5000)
    res["progress_end"] = last
    res["upload_s"] = int(time.monotonic() - t0)
    await shot(page, "u6_uploaded")
    if not ended and not re.search(r"(?i)upload complete|checks complete|processing|finished", last):
        raise SystemExit("Studio did not confirm that the upload finished")
    if not allowed_window():
        raise Stop("Upload finished outside the authorized window")
    await page.locator("#done-button").first.click(timeout=30000)
    await page.wait_for_timeout(3000)
    if allowed_window() and re.search(r"we.re still checking your content", await text(page), re.I):
        res["confirmed_public"] = bool(await click_any(page, [
            "ytcp-button:has-text('Publish anyway'):visible",
            "button:has-text('Publish anyway'):visible",
        ], timeout=5000))
    try:
        await page.wait_for_selector("ytcp-video-share-dialog, ytcp-uploads-still-processing-dialog", state="attached", timeout=120_000)
    except Exception:
        pass
    await page.wait_for_timeout(3000)
    await shot(page, "u7_public")
    res["disclosure_complete"] = ok
    await verify_public(page, res)


def title_row(page):
    title = re.compile(r"^\s*" + re.escape(META["title"]) + r"\s*$")
    return page.locator("ytcp-video-row").filter(has=page.locator("#video-title", has_text=title))


async def look(page, res):
    await go(page, f"{STUDIO}?hl=en", "l1_channel", wait=10000)
    channel = await studio_channel(page)
    if not channel["is_dcz"] or not channel["url_has_cid"]:
        raise Stop("Studio did not open the authorized channel")
    await go(page, CONTENT, "l2_content", wait=5500)
    await page.wait_for_selector("ytcp-video-section-content, ytcp-video-list", timeout=25000)
    if f"/channel/{CID}/videos/{TAB}" not in urlsplit(page.url).path:
        raise Stop("Studio did not open the expected content tab")
    res["episode_present"] = bool(await title_row(page).count())
    res["channel_confirmed"] = True


async def verify_row(page, res):
    row = title_row(page)
    if await row.count() != 1:
        res["status"] = "Waiting for a unique match in Studio"
        return
    video_row = await row.inner_text()
    href = await row.locator("#video-title").first.get_attribute("href") or ""
    id_match = re.search(r"/video/([a-zA-Z0-9_-]{11})/", href)
    res["public"] = bool(re.search(r"(?im)^\s*public\s*$", video_row))
    if id_match and res["public"]:
        res["short_id" if KIND=="short" else "video_id"] = id_match[1]
    else:
        res["status"] = "Waiting for Studio to confirm public visibility"
    await shot(page, "verify_"+KIND)


async def verify_public(page, res):
    await look(page, res)
    await verify_row(page, res)


async def main():
    d = Webd(profiles=Path("/profiles"))
    await d.start()
    ctx = await d.open("youtube-web", Proxy(server=os.environ.get("BROWSER_WEB_LOGIN_PROXY", "http://egress:3133")),
                       headless=False, hold_s=1800)
    res = {"stage": STAGE}
    try:
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.set_viewport_size({"width": 1280, "height": 900})
        cdp = await ctx.new_cdp_session(page)
        await cdp.send("Emulation.setTimezoneOverride", {"timezoneId": "Asia/Tehran"})
        await {"look": look, "upload_public": upload_public, "verify_public": verify_public}[STAGE](page, res)
    except (Stop, SystemExit) as exc:
        res["status"] = str(exc) or "Studio requires sign-in"
    except Exception as exc:
        res["status"] = f"Studio check failed ({type(exc).__name__})"
    finally:
        print("RESULT", json.dumps(res, ensure_ascii=False), flush=True)
        write(OUT / f"result_{STAGE}.json", res)
        await d.close(ctx, "youtube-web")
        await d.stop()


asyncio.run(main())
