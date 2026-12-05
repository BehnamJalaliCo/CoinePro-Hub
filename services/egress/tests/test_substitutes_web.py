"""The substitute players at egress (prompt 12 §9.1, contract §21.13): the
reviewed recipes, the web job and logout endpoints (against a fake profile
browser), web.browse with a signed-in profile, and the three new listeners
(the runner's CLI hosts, the profile browser's per-job hosts, the owner's
sign-in window)."""

from __future__ import annotations

import asyncio
import base64
import ipaddress
import json
import os
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from pydantic import ValidationError

from hq_egress import recipes as RC
from hq_egress.accounts import Account
from hq_egress.app import State, build_app
from hq_egress.config import Settings
from hq_egress.guard import Guard
from hq_egress.proxy import Buckets, Proxy, covered

LOCAL = ipaddress.ip_network("127.0.0.1/32")
RECIPES = Path(os.environ.get("HQ_EGRESS_RECIPES", "/recipes"))
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
KEY = "sk-ant-" + "api03-" + "C" * 80


def recipes_dir() -> Path:
    if not RECIPES.is_dir():
        pytest.skip("the recipes are mounted by test-env.sh (HQ_EGRESS_RECIPES)")
    return RECIPES


# ---------------------------------------------------------------- recipes --
def test_the_reviewed_recipes_load_and_keep_to_their_own_hosts() -> None:
    got = RC.load(recipes_dir())
    assert sorted(got) == [
        "aistudio-web", "chatgpt-web", "deepseek-web", "gemini-web", "pinterest-web", "youtube-bj",
        "youtube-mtc", "youtube-web",
    ]  # fmt: skip
    # ⟨2026-11-18⟩ @behnamjalali-tech's Studio is youtube-web's steps on its own account and profile
    # (⟨2026-11-18⟩ youtube-web also holds dotcoin.me's Search Console: its gsc_* tasks, and
    # search.google.com moved from its sign-in hosts to its own hosts)
    # (⟨2026-11-30⟩ a community poll and a pinned comment are the account's OWN channel's: an Editor
    # gets no composer on another channel's page)
    yt_tasks = {
        t
        for t in got["youtube-web"].tasks
        if not t.startswith("gsc_") and t not in ("post_poll", "comment_pin")
    }
    assert set(got["youtube-bj"].tasks) == yt_tasks
    assert set(got["youtube-bj"].login_hosts) - {"search.google.com"} == set(
        got["youtube-web"].login_hosts
    )
    # ⟨2026-12-02⟩ Make The Call (@MakeTheCalls, English): youtube-bj's tasks and hosts on its own
    # Google account and profile, every channel route pinned to its own id, English, never Persian
    mtc, bj = got["youtube-mtc"], got["youtube-bj"]
    # (⟨2026-12-02.2⟩ plus the pinned vote question: this account owns its channel, as youtube-web owns DotCoin's)
    assert set(mtc.tasks) == set(bj.tasks) | {"comment_pin"}
    assert (mtc.hosts, mtc.login_hosts) == (bj.hosts, bj.login_hosts)
    text = (recipes_dir() / "youtube-mtc.yaml").read_text()
    assert "UCx5pvetBrJ9lrs0Z_7_F-kg" in mtc.start_url
    assert "UCM6vlhPvok-WkZnTMmqQbRg" not in text and "@behnamjalali-tech" not in text
    assert "@MakeTheCalls/shorts" in text and "'Persian'" not in text and "فارسی" not in text
    for task in mtc.tasks.values():
        for st in task.steps:
            if st.do == "goto" and "/channel/" in (st.url or ""):
                assert "/channel/UCx5pvetBrJ9lrs0Z_7_F-kg" in st.url
    assert "search.google.com" in got["youtube-web"].hosts
    for key, r in got.items():
        assert r.key == key and r.site in r.hosts
        for task in r.tasks.values():
            for st in task.steps:
                assert st.do != "screenshot"  # no step can take a picture of the page
                if st.do == "fill":
                    # ⟨2026-11-13⟩ AI Studio's voice library is searched by the job's voice
                    # (⟨2026-11-17⟩ a long video's tags)
                    assert st.text in ("{prompt}", "{style}", "{voice}", "{description}", "{tags}")
    assert set(got["chatgpt-web"].tasks) == {"text", "image", "cover", "slides"}
    assert set(got["gemini-web"].tasks) == {"text", "image", "video"}
    assert set(got["deepseek-web"].tasks) == {"text"}
    assert "temporary-chat=true" in got["chatgpt-web"].start_url
    # DeepSeek: deep thinking and web search, always on, nothing else.
    ds = got["deepseek-web"]
    assert ds.features == ["deep_thinking", "web_search"]
    toggles = [str(s.selector) for s in ds.tasks["text"].steps if s.do == "click_unless"]
    assert len(toggles) == 2
    assert any("DeepThink" in t for t in toggles) and any("Search" in t for t in toggles)
    # image <= 3 minutes, video <= 10 minutes
    assert got["chatgpt-web"].tasks["image"].timeout_s <= 180
    # ⟨2026-11-14⟩ ChatGPT's page is in Persian: its made image is found by its alt in both
    # languages, taken only once the answer is finished (an image chat, never temporary)
    for task in ("image", "cover"):
        steps = got["chatgpt-web"].tasks[task].steps
        assert steps[0].do == "goto" and "temporary" not in str(steps[0].url)
        last = steps[-1]
        assert last.do == "download_image" and "تصویر تولیدشده" in str(last.selector)
        assert "Generated image" in str(last.selector)
        # (⟨2026-11-21⟩ a cover waits for the picture itself: GPT thinks first with no stop button,
        # so its stop-button wait_gone is optional there)
        assert any(
            (s.do == "wait_gone" and not s.optional) or (task == "cover" and s.do == "wait")
            for s in steps[3:]
        )
    assert got["gemini-web"].tasks["video"].timeout_s <= 600


def _recipe(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "key": "chatgpt-web",
        "version": "2026-10-22.1",
        "site": "chat.test",
        "start_url": "https://chat.test/",
        "hosts": ["chat.test"],
        "expired": {"url_contains": ["/login"]},
        "tasks": {"text": {"timeout_s": 60, "steps": [{"do": "goto", "url": "{start_url}"},
                                                      {"do": "read", "selector": "p"}]}},
    }  # fmt: skip
    base.update(over)
    return base


@pytest.mark.parametrize(
    "bad",
    [
        {"start_url": "https://elsewhere.test/"},
        {"hosts": ["other.test"]},
        {"hosts": ["chat.test", "10.0.0.1"]},
        {
            "tasks": {
                "text": {"timeout_s": 60, "steps": [{"do": "fill", "selector": "x", "text": "hi"}]}
            }
        },
        {"tasks": {"image": {"timeout_s": 900, "steps": [{"do": "pause"}]}}},
        {"tasks": {"text": {"timeout_s": 60, "steps": [{"do": "screenshot"}]}}},
        {"tasks": {"text": {"timeout_s": 60, "steps": [{"do": "click"}]}}},
        {"version": "v1"},
        {"extra": 1},
    ],
)
def test_a_recipe_that_breaks_a_rule_is_refused(bad: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        RC.Recipe.model_validate(_recipe(**bad))


def test_a_recipe_file_must_be_named_for_its_key(tmp_path: Path) -> None:
    import yaml

    (tmp_path / "gemini-web.yaml").write_text(yaml.safe_dump(_recipe()))
    with pytest.raises(ValueError, match="its key"):
        RC.load(tmp_path)
    assert RC.load(tmp_path / "none") == {}


def test_a_job_gets_only_its_tasks_steps() -> None:
    r = RC.Recipe.model_validate(_recipe())
    job = r.for_job("text")
    assert job["hosts"] == ["chat.test"] and job["task"] == "text"
    assert job["steps"][0] == {
        "do": "goto", "url": "{start_url}", "optional": False, "links": False, "typed": False,
        "quota": False,
    }  # fmt: skip


def test_only_a_videos_upload_runs_without_interception() -> None:
    """⟨2026-11-18⟩ a video's upload (a Short's `upload` and a long video's `upload_long`, youtube-bj
    and DotCoin's youtube-web): no request interception (browser_web.ProxyRelay); every other task
    keeps it, and a capture step (which needs it) refuses `intercept: false`."""
    got = RC.load(recipes_dir())
    uploads = ("upload", "upload_long")
    for account in ("youtube-bj", "youtube-mtc", "youtube-web"):
        yt = got[account]
        assert all(yt.for_job(t)["intercept"] is False for t in uploads), account
    yt = got["youtube-web"]
    assert all(yt.for_job(t)["intercept"] for t in yt.tasks if t not in uploads)
    # (⟨2026-11-21⟩ youtube-bj runs EVERY task behind the relay: its Chrome stopped answering the
    # proxy's 407; youtube-mtc, its clone, the same)
    for account in ("youtube-bj", "youtube-mtc"):
        assert all(got[account].for_job(t)["intercept"] is False for t in got[account].tasks)
    others = [r for k, r in got.items() if k not in ("youtube-bj", "youtube-mtc", "youtube-web")]
    assert all(r.for_job(t)["intercept"] for r in others for t in r.tasks)
    r = RC.Recipe.model_validate(_recipe())
    assert r.for_job("text")["intercept"] is True
    bad = {"timeout_s": 60, "intercept": False, "steps": [
        {"do": "capture", "selector": "#dl", "url": "https://chat.test/export/"}]}  # fmt: skip
    with pytest.raises(ValueError, match="capture step needs interception"):
        RC.Task.model_validate(bad)


# ------------------------------------------------------- the web endpoint --
class FakeWeb:
    """The profile browser (browser-web), as egress sees it."""

    def __init__(self) -> None:
        self.answer: Any = {"ok": True, "text_md": "answer", "file": None}
        self.sent: list[dict[str, Any]] = []
        self.down = False
        self.hold: asyncio.Event | None = None

    async def handle(self, request: httpx.Request) -> httpx.Response:
        if self.down:
            raise httpx.ConnectError("no browser-web")
        body = json.loads(request.content)
        self.sent.append({"path": request.url.path, **body})
        if self.hold is not None:
            await self.hold.wait()
        if request.url.path == "/v1/logout":
            return httpx.Response(200, json={"ok": True})
        return httpx.Response(200, json=self.answer)


@pytest.fixture
async def web(tmp_path: Path) -> AsyncIterator[tuple[httpx.AsyncClient, FakeWeb, State]]:
    import yaml

    (tmp_path / "chatgpt-web.yaml").write_text(
        yaml.safe_dump(
            _recipe(
                tasks={
                    "text": {
                        "timeout_s": 60,
                        "steps": [
                            {"do": "goto", "url": "{start_url}"},
                            {"do": "read", "selector": "p"},
                        ],
                    },
                    "image": {
                        "timeout_s": 120,
                        "steps": [
                            {"do": "goto", "url": "{start_url}"},
                            {"do": "download_image", "selector": "img"},
                        ],
                    },
                }
            )
        )
    )
    fake = FakeWeb()
    settings = Settings(api_clients=(LOCAL,), recipes_dir=str(tmp_path))

    async def resolve(host: str, port: int) -> list[str]:
        return ["93.184.216.34"]

    state = State(
        settings,
        Guard(hub_hosts=frozenset({"hq.coinepro.com"}), resolver=resolve),
        Buckets(),
        internal=httpx.AsyncClient(transport=httpx.MockTransport(fake.handle)),
    )
    transport = httpx.ASGITransport(app=build_app(state), client=("127.0.0.1", 5555))
    async with httpx.AsyncClient(transport=transport, base_url="http://egress") as c:
        yield c, fake, state


async def test_a_changed_recipe_is_read_at_the_next_job(web: Any) -> None:
    """⟨2026-11-14⟩ chatgpt-web 2026-11-13.1 never ran: egress read the recipes only at its
    start. A changed file is read at the next job; a broken one keeps the last good set."""
    import os

    import yaml

    c, _fake, state = web
    path = Path(state.settings.recipes_dir) / "chatgpt-web.yaml"
    assert state.recipes["chatgpt-web"].version == "2026-10-22.1"
    data = yaml.safe_load(path.read_text())
    data["version"] = "2026-11-14.1"
    path.write_text(yaml.safe_dump(data))
    os.utime(path, ns=(1, 1))  # (the same second as the first write: the stamp still differs)
    r = (await c.post("/v1/substitutes/web", json={"account": "chatgpt-web", "task": "text",
                                                   "prompt": "q", "timeout_s": 300})).json()  # fmt: skip
    assert r["ok"] is True and r["recipe_version"] == "2026-11-14.1"
    path.write_text("key: chatgpt-web\nversion: [broken\n")
    assert state.recipes["chatgpt-web"].version == "2026-11-14.1"


async def test_a_text_job_runs_its_recipe_in_the_profile_browser(web: Any) -> None:
    c, fake, state = web
    r = (await c.post("/v1/substitutes/web", json={"account": "chatgpt-web", "task": "text",
                                                   "prompt": f"q {KEY}", "timeout_s": 300})).json()  # fmt: skip
    assert r == {"ok": True, "text_md": "answer", "file": None, "recipe_version": "2026-10-22.1"}
    sent = fake.sent[-1]
    assert sent["path"] == "/v1/job" and sent["account"] == "chatgpt-web"
    assert sent["recipe"]["task"] == "text" and sent["recipe"]["hosts"] == ["chat.test"]
    assert KEY not in sent["prompt"]  # masked again here, whatever came
    assert sent["timeout_s"] == 60  # the recipe's own cap below the asked 300
    assert sent["proxy"]["server"] == "http://egress:3132"
    # the job's proxy login was a bucket for the site's own hosts only, gone after
    assert state.buckets.get(sent["proxy"]["username"]) is None


async def test_an_image_comes_back_as_the_original_typed_by_content(web: Any) -> None:
    c, fake, _ = web
    fake.answer = {"ok": True, "file": {"name": "x.jpg", "b64": base64.b64encode(PNG).decode()}}
    r = (await c.post("/v1/substitutes/web", json={"account": "chatgpt-web", "task": "image",
                                                   "prompt": "a calm sea, no text"})).json()  # fmt: skip
    assert r["ok"] is True and r["file"]["mime"] == "image/png"  # by content, not by name
    assert base64.b64decode(r["file"]["b64"]) == PNG
    fake.answer = {
        "ok": True,
        "file": {"name": "x.png", "b64": base64.b64encode(b"<html>").decode()},
    }
    r = (await c.post("/v1/substitutes/web", json={"account": "chatgpt-web", "task": "image",
                                                   "prompt": "p"})).json()  # fmt: skip
    assert (r["ok"], r["error"]) == (False, "recipe_failed")


async def test_expired_failed_and_off_come_back_as_they_are(web: Any) -> None:
    c, fake, _ = web
    body = {"account": "chatgpt-web", "task": "text", "prompt": "p"}
    fake.answer = {"ok": False, "error": "expired", "detail": "login page", "step": "0:goto"}
    r = (await c.post("/v1/substitutes/web", json=body)).json()
    assert (r["ok"], r["error"], r["step"]) == (False, "expired", "0:goto")
    fake.answer = {
        "ok": False,
        "error": "recipe_failed",
        "detail": "step 3 failed",
        "step": "3:click",
    }
    r = (await c.post("/v1/substitutes/web", json=body)).json()
    assert (r["error"], r["step"], r["recipe_version"]) == (
        "recipe_failed",
        "3:click",
        "2026-10-22.1",
    )
    fake.answer = {"ok": False, "error": "something-new"}
    assert (await c.post("/v1/substitutes/web", json=body)).json()["error"] == "recipe_failed"
    fake.down = True
    r = (await c.post("/v1/substitutes/web", json=body)).json()
    assert (r["ok"], r["error"]) == (False, "off")
    r = (await c.post("/v1/substitutes/web", json={**body, "task": "video"})).json()
    assert r["error"] == "recipe_failed"  # the recipe has no video task
    r = (await c.post("/v1/substitutes/web", json={**body, "account": "gemini-web"})).json()
    assert r["error"] == "off"  # no recipe mounted for it here
    bad = await c.post("/v1/substitutes/web", json={**body, "account": "evil-web"})
    assert bad.status_code == 422


async def test_files_never_go_to_a_task_that_cannot_attach_them(web: Any) -> None:
    c, fake, _ = web
    body = {"account": "chatgpt-web", "task": "image", "prompt": "Animate the attached image",
            "files": [{"name": "a.png", "b64": base64.b64encode(PNG).decode()}]}  # fmt: skip
    r = (await c.post("/v1/substitutes/web", json=body)).json()
    assert (r["ok"], r["error"], r["step"]) == (False, "unsupported", "attach")
    assert fake.sent == []  # the job never ran without its files


def test_the_youtube_recipe_reads_or_uploads_one_public_short() -> None:
    """⟨2026-11-17⟩ YouTube Studio: two reads, and one upload that types only the job's title and
    description, attaches its video, marks it not made for kids and makes it Public."""
    yt = RC.load(recipes_dir())["youtube-web"]
    assert set(yt.tasks) == {
        "channel", "titles", "upload", "public", "upload_long", "features", "videos", "details",
        "subtitles", "thumbnail", "gsc_28d", "gsc_7d", "gsc_pages", "gsc_sitemap", "gsc_inspect",
        "gsc_request", "related", "playlist_new", "playlist_add", "post_poll", "comment_pin",
    }  # fmt: skip
    for name in ("channel", "titles"):
        assert {s.do for s in yt.tasks[name].steps} <= {"goto", "wait", "pause", "read", "click"}
    up = yt.tasks["upload"].steps
    assert [s.text for s in up if s.do == "fill"] == ["{prompt}", "{description}"]
    assert sum(s.do == "attach" for s in up) == 1
    sels = " ".join(str(s.selector) for s in up if s.do == "click")
    # the visibility is the job's own (PUBLIC or UNLISTED); never Private
    assert (
        "VIDEO_MADE_FOR_KIDS_NOT_MFK" in sels and "{visibility}" in sels and "PRIVATE" not in sels
    )
    pub = yt.tasks["public"].steps
    assert "{video_id}" in str(pub[0].url) and any("PUBLIC" in str(s.selector) for s in pub)
    assert up[-1].do == "read"


async def test_an_upload_carries_its_description_and_its_own_file_cap(
    web: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import dataclasses

    import yaml

    c, fake, state = web
    steps = [{"do": "goto", "url": "{start_url}"}, {"do": "attach", "selector": "input"},
             {"do": "fill", "selector": "#d", "text": "{description}"},
             {"do": "read", "selector": "a"}]  # fmt: skip
    rec = _recipe(key="youtube-web", tasks={"upload": {"timeout_s": 600, "steps": steps}})
    (Path(state.settings.recipes_dir) / "youtube-web.yaml").write_text(yaml.safe_dump(rec))
    video = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64
    body = {"account": "youtube-web", "task": "upload", "prompt": "عنوان #Shorts",
            "description": "خط اول\nمقاله: https://dotcoin.me/learn/blockchain/",
            "files": [{"name": "short.mp4", "b64": base64.b64encode(video).decode()}]}  # fmt: skip
    r = (await c.post("/v1/substitutes/web", json=body)).json()
    assert r["ok"] is True
    sent = fake.sent[-1]
    assert sent["description"] == body["description"] and sent["prompt"] == body["prompt"]
    assert sent["visibility"] is None and sent["video_id"] is None
    r = (await c.post("/v1/substitutes/web", json={**body, "visibility": "unlisted",
                                                   "video_id": "abcDEF12_-x"})).json()  # fmt: skip
    assert r["ok"] is True and fake.sent[-1]["visibility"] == "unlisted"
    assert fake.sent[-1]["video_id"] == "abcDEF12_-x"
    for bad in ({"visibility": "private"}, {"video_id": "../x"}):
        assert (await c.post("/v1/substitutes/web", json={**body, **bad})).status_code == 422
    assert sent["max_file_bytes"] == RC.TASK_FILE_BYTES["upload"] > state.settings.web_file_bytes
    # over the upload's own cap: refused before the browser
    state.settings = dataclasses.replace(state.settings, web_file_bytes=1)
    monkeypatch.setitem(RC.TASK_FILE_BYTES, "upload", 10)
    n = len(fake.sent)
    big = base64.b64encode(b"\x00" * 30).decode()
    r = (await c.post("/v1/substitutes/web", json={**body, "files": [
        {"name": "short.mp4", "b64": big}]})).json()  # fmt: skip
    assert (r["ok"], r["error"], r["step"]) == (False, "unsupported", "attach")
    assert len(fake.sent) == n


def test_the_search_console_tasks_read_and_only_type_the_jobs_url() -> None:
    """⟨2026-11-18⟩ dotcoin.me's Search Console in the same profile: the two reports are captured
    (never a download), the reads only read, and the only typing is the job's prompt (the URL to
    inspect, or the sitemap's path); every page is on search.google.com, now one of the hosts."""
    yt = RC.load(recipes_dir())["youtube-web"]
    assert "search.google.com" in yt.hosts
    for name in ("gsc_28d", "gsc_7d"):
        steps = yt.tasks[name].steps
        assert steps[-1].do == "capture" and "/search-console/export/" in str(steps[-1].url)
        assert not any(s.do in ("download", "fill") for s in steps) and name in RC.ZIP_TASKS
    for name in ("gsc_pages", "gsc_sitemap", "gsc_inspect", "gsc_request"):
        steps = yt.tasks[name].steps
        assert {s.text for s in steps if s.do == "fill"} <= {"{prompt}"}
        assert steps[-1].do == "read"
        assert all("search.google.com" in str(s.url) for s in steps if s.do == "goto")
    assert any(
        "Request indexing" in str(s.selector)
        for s in yt.tasks["gsc_request"].steps
        if s.do == "click"
    )
    assert not any("Request indexing" in str(s.selector) for s in yt.tasks["gsc_inspect"].steps)


@pytest.mark.parametrize(
    "bad",
    [
        {"do": "capture", "selector": "#x"},
        {"do": "capture", "selector": "#x", "url": "http://chat.test/export/"},
        {"do": "capture", "url": "https://chat.test/export/"},
    ],
)
def test_a_capture_names_an_https_url_and_a_selector(bad: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        RC.Recipe.model_validate(_recipe(tasks={"text": {"timeout_s": 60, "steps": [bad]}}))
    with pytest.raises(ValidationError):  # (on another host than the recipe's own)
        RC.Recipe.model_validate(_recipe(tasks={"text": {"timeout_s": 60, "steps": [
            {"do": "capture", "selector": "#x", "url": "https://other.test/export/"}]}}))  # fmt: skip


def test_a_report_export_is_a_small_zip_of_csv_files_only() -> None:
    import io
    import zipfile

    from hq_egress.substitutes_web import _job_answer, csv_zip

    def z(**members: bytes) -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as f:
            for k, v in members.items():
                f.writestr(k, v)
        return buf.getvalue()

    good = z(**{"Queries.csv": b"Top queries,Clicks\n", "Search appearance.csv": b"a,b\n"})
    assert csv_zip(good)
    assert not csv_zip(z(**{"../x.csv": b"1"})) and not csv_zip(z(**{"run.sh": b"1"}))
    assert not csv_zip(z(**{"big.csv": b"0" * (21 * 1024 * 1024)})) and not csv_zip(PNG)
    ans = {"ok": True, "text_md": None,
           "file": {"name": "export.zip", "b64": base64.b64encode(good).decode()}}  # fmt: skip
    r = json.loads(bytes(_job_answer(ans, "v", 10_000_000, task="gsc_28d").body))
    assert r["ok"] is True and r["file"]["mime"] == "application/zip"
    # a zip is never an answer of another task, and a picture never a report's
    r = json.loads(bytes(_job_answer(ans, "v", 10_000_000, task="image").body))
    assert r["ok"] is False
    png = {**ans, "file": {"name": "x.png", "b64": base64.b64encode(PNG).decode()}}
    r = json.loads(bytes(_job_answer(png, "v", 10_000_000, task="gsc_7d").body))
    assert r["ok"] is False and "CSV export" in r["detail"]


def test_the_youtube_recipe_uploads_a_long_video_from_the_spool() -> None:
    """⟨2026-11-17⟩ A long video: its file 0 into the upload dialog, its thumbnail (file 1, optional:
    a channel without custom thumbnails still uploads) into the details step, the job's title,
    description and tags only, not made for kids, the job's visibility (never Private), the whole
    file sent before the dialog closes, and its link read. `features` and `videos` only read; the
    duplicate check never falls back to the page's body."""
    yt = RC.load(recipes_dir())["youtube-web"]
    long = yt.tasks["upload_long"]
    assert (
        long.timeout_s <= RC.TASK_CAP_S["upload_long"]
        and RC.TASK_FILE_BYTES["upload_long"] >= 1 << 30
    )
    steps = long.steps
    attach = [s for s in steps if s.do == "attach"]
    assert [(s.file, s.optional) for s in attach] == [(0, False), (1, True)]
    assert [s.text for s in steps if s.do == "fill"] == ["{prompt}", "{description}", "{tags}"]
    assert next(s for s in steps if s.text == "{tags}").typed
    sels = " ".join(str(s.selector) for s in steps if s.do in ("click", "wait"))
    assert "VIDEO_MADE_FOR_KIDS_NOT_MFK" in sels and "{visibility}" in sels
    assert "PRIVATE" not in sels and "PUBLIC" not in sels  # the job's own visibility only
    i_sent = next(i for i, s in enumerate(steps) if s.do == "wait_sent")
    i_done = next(i for i, s in enumerate(steps) if "#done-button" in str(s.selector))
    assert i_sent < i_done and not steps[i_sent].optional
    assert str(steps[i_sent].url).startswith("https://upload.youtube.com")
    assert any(s.do == "read" and s.note == "thumbnail" for s in steps)
    assert steps[-1].do == "read"
    for name in ("features", "videos"):
        assert {s.do for s in yt.tasks[name].steps} <= {"goto", "wait", "pause", "read"}
    assert all(not s.alt for s in yt.tasks["videos"].steps if s.do == "read")
    # ⟨2026-11-17.6⟩ an uploaded video's tags and language, and its subtitle file: by its id only
    det, sub = yt.tasks["details"].steps, yt.tasks["subtitles"].steps
    assert "{video_id}" in str(det[0].url) and "{video_id}" in str(sub[0].url)
    assert [s.text for s in det if s.do == "fill"] == ["{tags}"]
    assert [s.file for s in sub if s.do == "attach"] == [0]
    assert det[-1].do == "read" and sub[-1].do == "read"
    thumb = yt.tasks["thumbnail"].steps
    assert "{video_id}" in str(thumb[0].url) and [s.file for s in thumb if s.do == "attach"] == [0]
    assert thumb[-1].do == "read"


@pytest.mark.parametrize(
    "step",
    [
        {"do": "click", "selector": "x", "file": 1},  # file: attach only
        {"do": "attach", "selector": "x", "file": 10},
        {"do": "click", "selector": "x", "note": "n"},  # note: read and wait_sent only
        {"do": "read", "selector": "x", "note": "Bad Name"},
        {"do": "read", "selector": "x", "typed": True},  # typed: fill only
        {"do": "wait_sent"},  # needs a url
        {"do": "wait_sent", "url": "http://upload.test/"},
    ],
)
def test_the_long_upload_steps_keep_their_rules(step: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        RC.RStep.model_validate(step)


def test_wait_sent_names_one_of_the_sites_own_hosts() -> None:
    def steps(url: str) -> dict[str, Any]:
        return {"tasks": {"upload_long": {"timeout_s": 60, "steps": [
            {"do": "goto", "url": "{start_url}"}, {"do": "wait_sent", "url": url},
            {"do": "read", "selector": "a"}]}}}  # fmt: skip

    assert RC.Recipe.model_validate(_recipe(**steps("https://up.chat.test/x")))
    with pytest.raises(ValidationError):
        RC.Recipe.model_validate(_recipe(**steps("https://elsewhere.test/")))


async def test_a_long_upload_names_its_spooled_files_and_its_tags(
    web: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """⟨2026-11-17⟩ A long video never travels in the body: the job names files already in the
    profile browser's spool (plain names only), its cap is the task's own, its bucket carries each
    file, and its answer's notes, skipped steps and (failed) partial text come back masked."""
    import yaml

    c, fake, state = web
    steps = [{"do": "goto", "url": "{start_url}"},
             {"do": "attach", "selector": "input", "file": 0},
             {"do": "attach", "selector": "#thumb", "file": 1, "optional": True},
             {"do": "fill", "selector": "#t", "text": "{tags}", "typed": True},
             {"do": "read", "selector": "a"}]  # fmt: skip
    rec = _recipe(key="youtube-web", tasks={
        "upload_long": {"timeout_s": 1500, "steps": steps},
        "titles": {"timeout_s": 60, "steps": [{"do": "goto", "url": "{start_url}"},
                                              {"do": "read", "selector": "p"}]}})  # fmt: skip
    (Path(state.settings.recipes_dir) / "youtube-web.yaml").write_text(yaml.safe_dump(rec))
    opened: list[int] = []
    real_open = state.buckets.open

    def spy(tool: str, cls: str, left: int, *args: Any, **kw: Any) -> tuple[str, str]:
        opened.append(left)
        return real_open(tool, cls, left, *args, **kw)

    monkeypatch.setattr(state.buckets, "open", spy)
    fake.answer = {"ok": True, "text_md": "https://youtu.be/abcDEF12_-x", "file": None,
                   "notes": {"thumbnail": f"Uploaded {KEY}", "sent": "sent: 9 requests",
                             "Bad Key": "x"},
                   "skipped": ["7:attach"]}  # fmt: skip
    body = {"account": "youtube-web", "task": "upload_long", "prompt": "عنوان", "timeout_s": 1500,
            "description": "00:00 شروع", "tags": "بیت‌کوین, بلاکچین,", "visibility": "unlisted",
            "spooled": ["intro-lesson.mp4", "intro-lesson-thumb.jpg"]}  # fmt: skip
    r = (await c.post("/v1/substitutes/web", json=body)).json()
    assert r["ok"] is True and r["text_md"] == "https://youtu.be/abcDEF12_-x"
    assert r["notes"]["sent"] == "sent: 9 requests" and KEY not in r["notes"]["thumbnail"]
    assert "Bad Key" not in r["notes"] and r["skipped"] == ["7:attach"]
    sent = fake.sent[-1]
    assert sent["spooled"] == body["spooled"] and sent["tags"] == body["tags"]
    assert sent["files"] == [] and sent["timeout_s"] == 1500
    assert sent["max_file_bytes"] == RC.TASK_FILE_BYTES["upload_long"]
    assert opened[-1] >= 2 * RC.TASK_FILE_BYTES["upload_long"]  # each spooled file, at most its cap
    # a job without spooled files or tags sends neither (an older profile browser refuses them)
    await c.post("/v1/substitutes/web", json={"account": "youtube-web", "task": "titles",
                                              "prompt": "read"})  # fmt: skip
    assert "spooled" not in fake.sent[-1] and "tags" not in fake.sent[-1]
    # a name is a plain name of the spool, never a path
    for bad in ("../x.mp4", "a/b.mp4", ".hidden", "", "x" * 121, "/etc/passwd"):
        got = await c.post("/v1/substitutes/web", json={**body, "spooled": [bad]})
        assert got.status_code == 422, bad
    too_many = await c.post("/v1/substitutes/web", json={**body, "spooled": ["v.mp4"] * 11})
    assert too_many.status_code == 422
    files = [{"name": "a.png", "b64": base64.b64encode(PNG).decode()}] * 5
    n = len(fake.sent)
    r = (await c.post("/v1/substitutes/web", json={**body, "files": files,
                                                   "spooled": ["v.mp4"] * 6})).json()  # fmt: skip
    assert (r["ok"], r["error"]) == (False, "unsupported") and len(fake.sent) == n
    # a task that cannot attach never gets spooled files
    r = (await c.post("/v1/substitutes/web", json={"account": "youtube-web", "task": "titles",
                                                   "prompt": "x", "spooled": ["v.mp4"]})).json()  # fmt: skip
    assert (r["ok"], r["error"]) == (False, "unsupported") and len(fake.sent) == n
    # a failed upload says how far it got: the link it had read, masked
    fake.answer = {"ok": False, "error": "recipe_failed", "detail": "no done button",
                   "step": "31:click", "partial": f"https://youtu.be/abcDEF12_-x {KEY}",
                   "skipped": ["9:read"]}  # fmt: skip
    r = (await c.post("/v1/substitutes/web", json=body)).json()
    assert (r["ok"], r["step"], r["skipped"]) == (False, "31:click", ["9:read"])
    assert r["partial"].startswith("https://youtu.be/abcDEF12_-x") and KEY not in r["partial"]


async def test_a_long_question_is_taken_up_to_the_hubs_own_cap(web: Any) -> None:
    from hq_egress import substitutes_web as SW

    c, fake, _ = web
    long = "س" * 60_000
    r = (await c.post("/v1/substitutes/web", json={"account": "chatgpt-web", "task": "text",
                                                   "prompt": long})).json()  # fmt: skip
    assert r["ok"] is True and len(fake.sent[-1]["prompt"]) == 60_000
    too_long = await c.post("/v1/substitutes/web", json={"account": "chatgpt-web", "task": "text",
                                                         "prompt": "x" * (SW.PROMPT_CHARS + 1)})  # fmt: skip
    assert too_long.status_code == 422


async def test_one_job_per_account_at_a_time(web: Any) -> None:
    c, fake, _ = web
    fake.hold = asyncio.Event()
    body = {"account": "chatgpt-web", "task": "text", "prompt": "p"}
    first = asyncio.create_task(c.post("/v1/substitutes/web", json=body))
    for _ in range(50):
        await asyncio.sleep(0.01)
        if fake.sent:
            break
    second = (await c.post("/v1/substitutes/web", json=body)).json()
    assert (second["ok"], second["error"]) == (False, "busy")
    fake.hold.set()
    assert (await first).json()["ok"] is True


async def test_logout_wipes_the_profile_or_says_off(web: Any) -> None:
    c, fake, _ = web
    r = (await c.post("/v1/substitutes/web/logout", json={"account": "chatgpt-web"})).json()
    assert r == {"ok": True}
    assert fake.sent[-1] == {"path": "/v1/logout", "account": "chatgpt-web"}
    fake.down = True
    r = (await c.post("/v1/substitutes/web/logout", json={"account": "chatgpt-web"})).json()
    assert r == {"ok": False, "error": "off"}


# ------------------------------------------- web.browse with a profile --
def _ctx() -> dict[str, Any]:
    return {"company": "HQ", "actor": "HQ-SRE", "run_id": "r1", "cls": "A0", "max_bytes": 100_000}


PROFILE = {"key": "chatgpt-web", "site": "chatgpt.com", "browse": {"kind": "profile"}}


def test_a_profile_account_carries_no_secret() -> None:
    a = Account.model_validate(PROFILE)
    assert a.is_profile and a.secret is None and a.secrets() == []
    assert a.headers_for("chatgpt.com", {}) == {}
    with pytest.raises(ValidationError):
        Account.model_validate({**PROFILE, "secret": "x" * 10})
    with pytest.raises(ValidationError):
        Account.model_validate({**PROFILE, "browse": {"kind": "profile", "login_url": "https://x"}})
    with pytest.raises(ValidationError):
        Account.model_validate({"key": "k1", "site": "a.test"})  # any other needs its secret


async def test_web_browse_with_a_profile_stays_on_its_sites_own_hosts(web: Any) -> None:
    c, fake, _ = web
    fake.answer = {"steps": [{"i": 0, "do": "goto", "ok": True}], "final_url": "https://chat.test/",
                   "files": [], "blocked": None}  # fmt: skip
    body = {
        "ctx": _ctx(),
        "account": PROFILE,
        "steps": [{"do": "goto", "url": "https://chat.test/c"}],
    }
    r = (await c.post("/v1/browse", json=body)).json()
    assert r["outcome"] == "ok", r
    sent = fake.sent[-1]
    assert sent["path"] == "/v1/run" and sent["profile"] == "chatgpt-web"
    assert (
        sent["allowed_hosts"] == ["chat.test"] and sent["proxy"]["server"] == "http://egress:3132"
    )
    for url in ("https://gemini.google.com/app", "http://chat.test/", "https://evil.test/"):
        r = (
            await c.post("/v1/browse", json={**body, "steps": [{"do": "goto", "url": url}]})
        ).json()
        assert (r["outcome"], r["code"]) == ("blocked", "host_not_allowed"), url
    other = {**PROFILE, "key": "deepseek-web"}  # no recipe here: refused
    r = (await c.post("/v1/browse", json={**body, "account": other})).json()
    assert (r["outcome"], r["code"]) == ("blocked", "policy_denied")
    fake.down = True
    r = (await c.post("/v1/browse", json=body)).json()
    assert (r["outcome"], r["code"]) == ("error", "browser_unavailable")


# -------------------------------------------------------- the listeners --
class Up:
    def __init__(self) -> None:
        self.server: asyncio.Server | None = None
        self.port = 0

    async def start(self) -> None:
        async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
            await writer.drain()
            writer.close()

        self.server = await asyncio.start_server(handle, "127.0.0.1", 0)
        self.port = self.server.sockets[0].getsockname()[1]


async def _raw(port: int, data: bytes) -> bytes:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(data)
    await writer.drain()
    out = await asyncio.wait_for(reader.read(65536), timeout=5)
    writer.close()
    return out


def _guard(up: Up, hosts: tuple[str, ...]) -> Guard:
    async def resolve(host: str, port: int) -> list[str]:
        if host.endswith(".local-only"):
            return ["10.0.0.9"]
        return ["127.0.0.1"]

    return Guard(
        hub_hosts=frozenset({"hq.coinepro.com"}),
        resolver=resolve,
        allow=(LOCAL,),
        extra_ports={h: frozenset({up.port}) for h in hosts},
    )


async def test_the_runners_listener_reaches_only_its_clis_hosts() -> None:
    up = Up()
    await up.start()
    hosts = ("chatgpt.com", "ab.chatgpt.com", "api.openai.com", "oauth2.googleapis.com")
    p = Proxy(_guard(up, hosts), Buckets(), mode="substitutes", clients=(LOCAL,),
              allowed_hosts=Settings().substitutes_hosts, allowed_ports=(up.port,))  # fmt: skip
    server = await p.serve("127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    for ok in ("chatgpt.com", "ab.chatgpt.com", "oauth2.googleapis.com"):
        out = await _raw(port, f"CONNECT {ok}:{up.port} HTTP/1.1\r\n\r\n".encode())
        assert out.startswith(b"HTTP/1.1 200"), ok
    # an API key's host, the internet at large, a neighbour, plain HTTP: never
    for target in (f"api.openai.com:{up.port}", "example.com:443", "10.10.1.1:443"):
        out = await _raw(port, f"CONNECT {target} HTTP/1.1\r\n\r\n".encode())
        assert out.startswith(b"HTTP/1.1 403") and b"host_not_allowed" in out, target
    out = await _raw(port, b"GET http://chatgpt.com/ HTTP/1.1\r\nHost: chatgpt.com\r\n\r\n")
    assert b"connect_only" in out
    server.close()
    assert up.server is not None
    up.server.close()


async def test_the_profile_listener_holds_a_job_to_its_sites_hosts() -> None:
    up = Up()
    await up.start()
    buckets = Buckets()
    hosts = ("chatgpt.com", "cdn.oaistatic.com", "gemini.google.com")
    p = Proxy(_guard(up, hosts), buckets, mode="profile", clients=(LOCAL,))
    server = await p.serve("127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    key, secret = buckets.open("substitute.web", "A2", 1_000_000,
                               hosts=frozenset({"chatgpt.com", "oaistatic.com"}))  # fmt: skip
    auth = base64.b64encode(f"{key}:{secret}".encode()).decode()
    head = f"Proxy-Authorization: Basic {auth}\r\n"
    out = await _raw(port, f"CONNECT cdn.oaistatic.com:{up.port} HTTP/1.1\r\n{head}\r\n".encode())
    assert out.startswith(b"HTTP/1.1 200")
    out = await _raw(port, f"CONNECT gemini.google.com:{up.port} HTTP/1.1\r\n{head}\r\n".encode())
    assert out.startswith(b"HTTP/1.1 403") and b"host_not_allowed" in out
    out = await _raw(port, f"CONNECT chatgpt.com:{up.port} HTTP/1.1\r\n\r\n".encode())
    assert out.startswith(b"HTTP/1.1 407")  # no job's credential, no way out
    (blocked,) = [e for e in buckets.drain(key) if e.blocked_reason]
    assert (blocked.host, blocked.blocked_reason) == ("gemini.google.com", "host_not_allowed")
    server.close()
    assert up.server is not None
    up.server.close()


def test_the_sign_in_window_reaches_the_recipes_hosts_with_subdomains() -> None:
    got = RC.load(recipes_dir())
    hosts = frozenset().union(*(r.sign_in_hosts() for r in got.values()))
    assert covered("auth.openai.com", hosts) and covered("accounts.google.com", hosts)
    assert not covered("example.com", hosts) and not covered("evilchatgpt.com", hosts)


def test_a_recipe_failure_carries_one_screenshot_and_nothing_else_does() -> None:
    """⟨1.10⟩ §28.4: the page as the failed step left it (a JPEG or PNG ≤ 2 MB,
    checked by content), only with recipe_failed; `reload` reaches the job."""
    import base64
    import json as _json

    from hq_egress import substitutes_web as SW

    jpeg = base64.b64encode(b"\xff\xd8\xff\xe0" + b"\x00" * 64).decode()
    got = {"ok": False, "error": "recipe_failed", "detail": "no box", "step": "2:fill",
           "screenshot": {"mime": "image/jpeg", "b64": jpeg}}  # fmt: skip
    body = _json.loads(SW._job_answer(got, "3", 1000).body)
    assert body["screenshot"]["mime"] == "image/jpeg" and body["step"] == "2:fill"
    timeout = _json.loads(SW._job_answer({**got, "error": "timeout"}, "3", 1000).body)
    assert "screenshot" not in timeout
    fake = {
        **got,
        "screenshot": {"mime": "image/jpeg", "b64": base64.b64encode(b"<html>").decode()},
    }
    assert "screenshot" not in _json.loads(SW._job_answer(fake, "3", 1000).body)
    assert SW.WebIn(account="gemini-web", task="text", prompt="x", reload=True).reload is True


def test_a_usage_limit_comes_back_as_quota_with_its_reset_time() -> None:
    """⟨2026-12-05⟩ ChatGPT's own daily image limit: `quota` with `retry_at` (UTC ISO, or null when the
    page named no time or something unreadable), never a screenshot (not a broken recipe)."""
    import json as _json

    from hq_egress import substitutes_web as SW

    got = {"ok": False, "error": "quota", "detail": "the site's usage limit: resets in 46 minutes",
           "step": "7:wait", "retry_at": "2026-12-05T17:37:00+03:30",
           "screenshot": {"mime": "image/jpeg", "b64": "AAAA"}}  # fmt: skip
    body = _json.loads(SW._job_answer(got, "2026-12-05.1", 1000).body)
    assert (body["ok"], body["error"], body["step"]) == (False, "quota", "7:wait")
    assert body["retry_at"] == "2026-12-05T14:07:00+00:00"
    assert "screenshot" not in body
    for bad in (None, "", "tomorrow", "2026-12-05T14:07:00", 5, "x" * 50):
        body = _json.loads(SW._job_answer({**got, "retry_at": bad}, "1", 1000).body)
        assert body["error"] == "quota" and body["retry_at"] is None
    # a recipe failure carries no retry_at
    assert "retry_at" not in _json.loads(
        SW._job_answer({**got, "error": "recipe_failed"}, "1", 1000).body
    )


def test_chatgpts_picture_waits_watch_for_its_usage_limit() -> None:
    """⟨2026-12-05⟩ the reviewed chatgpt-web recipe names where its usage limit is said, and every picture
    task's wait for the first picture watches for it; its text task does not."""
    r = RC.load(recipes_dir())["chatgpt-web"]
    assert r.quota is not None and "[data-message-author-role=assistant]" in r.quota.selectors
    for task in ("image", "cover", "slides"):
        job = r.for_job(task)
        assert job["quota"] == r.quota.model_dump()
        watched = [s for s in job["steps"] if s.get("quota")]
        assert len(watched) == 1 and watched[0]["do"] == "wait", task
        assert "img[alt^='Generated image']" in watched[0]["selector"]
    assert not any(s.get("quota") for s in r.for_job("text")["steps"])
    with pytest.raises(ValidationError, match="quota is for wait only"):
        RC.RStep.model_validate({"do": "click", "selector": "x", "quota": True})
    steps = [{"do": "goto", "url": "{start_url}"}, {"do": "wait", "selector": "img", "quota": True}]
    with pytest.raises(ValidationError, match="does not name"):
        RC.Recipe.model_validate(_recipe(tasks={"image": {"timeout_s": 60, "steps": steps}}))
    ok = RC.Recipe.model_validate(
        _recipe(
            quota={"selectors": ["div.markdown"]},
            tasks={"image": {"timeout_s": 60, "steps": steps}},
        )
    )
    assert ok.for_job("image")["quota"] == {"selectors": ["div.markdown"]}
    assert "quota" not in RC.Recipe.model_validate(_recipe()).for_job("text")


def test_every_gemini_label_selector_takes_both_languages() -> None:
    """Audit 2026-11-11: the gemini-web profile is fa-IR, yet the video task
    waited for the English-only «Download video» label, so every video job
    failed at its wait step after the quota was spent. Each aria-label
    selector in every Gemini task names the English and the Persian label."""
    tasks = RC.load(recipes_dir())["gemini-web"].tasks
    labelled = 0
    for name, task in tasks.items():
        for s in task.steps:
            sel = str(s.selector or "")
            if "aria-label" not in sel:
                continue
            labelled += 1
            labels = [p for p in sel.split(",") if "aria-label" in p]
            assert any(any("؀" <= ch <= "ۿ" for ch in p) for p in labels), (name, sel)
            assert any(p.isascii() for p in labels), (name, sel)
    video = [s for s in tasks["video"].steps if s.do in ("wait", "download")]
    assert any("دانلود" in str(s.selector) for s in video if s.do == "download")
    assert labelled >= 4


def test_chatgpts_text_task_stands_on_the_pages_structure_not_on_one_language() -> None:
    """⟨20.1⟩ GPT's text runs on chatgpt-web now (the lesson of 19.3: the page
    is fa-IR): the prompt is sent with Enter (no label), every label kept sits
    next to a structural selector and in both languages, and the answer is read
    by structure first, by its Persian or English heading only after."""
    steps = RC.load(recipes_dir())["chatgpt-web"].tasks["text"].steps
    dos = [s.do for s in steps]
    assert "press" in dos and dos.index("press") < dos.index("read")
    for s in steps:
        sel = str(s.selector or "")
        if s.do == "click":
            assert "aria-label" not in sel and "has-text" not in sel, sel  # no label to click
        if "aria-label" in sel:
            assert "data-testid=" in sel, sel  # a label only beside a testid
            labels = [p for p in sel.split(",") if "aria-label" in p]
            assert any(any("؀" <= ch <= "ۿ" for ch in p) for p in labels), sel
            assert any(p.isascii() for p in labels), sel
    read = steps[-1]
    assert (
        read.do == "read" and "xpath" not in str(read.selector) and "markdown" in str(read.selector)
    )
    assert read.alt and "ChatGPT گفت:" in read.alt[0] and "ChatGPT said:" in read.alt[0]


def test_alt_is_for_read_only() -> None:
    with pytest.raises(ValidationError):
        RC.RStep.model_validate({"do": "click", "selector": "a", "alt": ["b"]})
    with pytest.raises(ValidationError):
        RC.RStep.model_validate({"do": "read", "selector": "a", "alt": [""]})
    s = RC.RStep.model_validate({"do": "read", "selector": "a", "alt": ["b"]})
    assert s.model_dump(exclude_none=True)["alt"] == ["b"]
    assert "alt" not in RC.RStep.model_validate({"do": "read", "selector": "a"}).model_dump(
        exclude_none=True
    )


# ----------------------------------------------- prompt 22: production lines --
def test_the_lines_recipes_are_read_only_or_type_only_what_the_job_gives() -> None:
    got = RC.load(recipes_dir())
    ai, pin = got["aistudio-web"], got["pinterest-web"]
    assert set(ai.tasks) == {"tts"} and set(pin.tasks) == {"search"}
    assert ai.tasks["tts"].timeout_s <= RC.TASK_CAP_S["tts"]
    steps = ai.tasks["tts"].steps
    # ⟨2026-11-13⟩ the 2026-11 page: the voice searched by name and its card clicked
    assert any(s.do == "fill" and s.text == "{voice}" for s in steps)
    assert any(s.do == "click" and "{voice}" in (s.selector or "") for s in steps)
    assert steps[-1].do == "download_media" and steps[-1].selector == "audio"
    assert any(s.do == "fill" and s.text == "{style}" for s in steps)
    # Pinterest is read only: it searches and collects, it never clicks a pin or a button
    assert {s.do for s in pin.tasks["search"].steps} <= {
        "goto", "wait", "fill", "press", "pause", "collect",
    }  # fmt: skip
    assert pin.tasks["search"].steps[-1].do == "collect"
    # the cover task attaches the folder's files and brings an image back
    cover = got["chatgpt-web"].tasks["cover"].steps
    assert any(s.do == "attach" for s in cover) and cover[-1].do == "download_image"
    for r in (ai, pin):
        assert r.site in r.hosts and not any(h[0].isdigit() for h in r.hosts)


@pytest.mark.parametrize(
    "step",
    [
        {"do": "select", "selector": "x", "text": "Puck"},
        {"do": "select", "selector": "x"},
        {"do": "fill", "selector": "x", "text": "{secret}"},
        {"do": "attach"},
        {"do": "collect"},
    ],
)
def test_the_new_steps_keep_their_rules(step: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        RC.RStep.model_validate(step)
    assert (
        RC.RStep.model_validate({"do": "select", "selector": "x", "text": "{voice}"}).do == "select"
    )


def test_a_job_carries_the_voice_the_style_the_limit_and_the_files() -> None:
    from hq_egress import substitutes_web as SW

    a = SW.WebIn(
        account="aistudio-web", task="tts", prompt="سلام", voice="Puck", style="calm", limit=5,
        files=[SW.JobFile(name="a.png", b64="AAAA")],
    )  # fmt: skip
    assert a.voice == "Puck" and a.limit == 5 and a.files[0].name == "a.png"
    with pytest.raises(ValidationError):
        SW.WebIn(account="aistudio-web", task="tts", prompt="x", limit=99)
    with pytest.raises(ValidationError):
        SW.WebIn(account="nowhere-web", task="tts", prompt="x")  # type: ignore[arg-type]


def test_an_audio_download_is_typed_by_content() -> None:
    from hq_egress import substitutes_web as SW

    assert SW.sniff(b"RIFF\x24\x00\x00\x00WAVEfmt ") == "audio/wav"
    assert SW.sniff(b"ID3\x04\x00\x00\x00\x00\x00\x00abc") == "audio/mpeg"
    assert SW.sniff(b"OggS\x00\x02" + b"\x00" * 10) == "audio/ogg"
    assert SW.sniff(b"<html>not audio</html>") is None


def test_a_selector_names_the_jobs_voice_and_style_quoted() -> None:
    """⟨2026-11-13⟩ AI Studio's 2026-11 page: a speaker card and a style preset picked by name."""
    pytest.importorskip("playwright")  # browser_web needs it (services/scripts/browser-test.sh)
    from hq_egress import browser_web as BW
    from hq_egress.browser_web import JobIn, Proxy

    def job(voice: str | None, style: str | None) -> JobIn:
        return JobIn(account="aistudio-web", recipe={}, prompt="x", timeout_s=10,
                     proxy=Proxy(server="http://p:1"), voice=voice, style=style)  # fmt: skip

    card = {"do": "click", "selector": "button[aria-label='{voice}']"}
    assert BW._selector(card, job("Cruz", None)) == "button[aria-label='Cruz']"
    preset = {"do": "click", "selector": "x:has-text('{style}')", "optional": True}
    assert BW._selector(preset, job("Cruz", "it's")) == "x:has-text('it\\'s')"
    with pytest.raises(BW.StepFailed):
        BW._selector(card, job("Cruz'] , *[x", None))  # not a plain name
    with pytest.raises(BW.StepFailed):
        BW._selector(preset, job("Cruz", ""))  # no style: the optional step is skipped
    assert BW._selector({"do": "click", "selector": "#run"}, job(None, None)) == "#run"
