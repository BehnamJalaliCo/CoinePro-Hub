import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from hq_egress import browser_web as browser
from hq_egress import quota


class ImageModelFallbackTest(unittest.TestCase):
    def setUp(self):
        self.job = browser.JobIn(
            account="chatgpt-web",
            prompt="Draw an original landscape illustration.",
            timeout_s=150,
            proxy=browser.Proxy(server="http://egress:3132"),
            recipe={
                "task": "cover",
                "steps": [
                    {"do": "goto", "url": browser._IMAGE_MODEL_URL},
                    {"do": "wait", "selector": "button{image_model_picker}"},
                    {"do": "press", "selector": "body:has(button{image_model_picker}) [contenteditable=true]"},
                ],
            },
        )

    def run_job(self, primary, *, has_output=False, work=False):
        page = unittest.mock.Mock()
        page.is_closed.return_value = False
        page.locator.side_effect = lambda selector: unittest.mock.Mock(
            count=AsyncMock(return_value=int({
                browser._CHAT_IMAGE_OUTPUT: has_output,
                browser._CHAT_IMAGE_WORK: work,
            }.get(selector, True))),
        )
        with patch.object(browser, "run_recipe", new=AsyncMock(side_effect=[primary, {"ok": True}])) as run:
            result = asyncio.run(browser.run_job_recipe(
                page, unittest.mock.Mock(), self.job, frozenset({"chatgpt.com"}), unittest.mock.Mock()
            ))
        return result, [entry.args[2] for entry in run.await_args_list]

    def test_available_pro_stays_primary(self):
        answer, attempts = self.run_job({"ok": True})
        self.assertEqual(len(attempts), 1)
        self.assertEqual(answer["notes"]["image_model_slug"], "gpt-6-pro")

    def test_full_pro_uses_verified_instant(self):
        answer, attempts = self.run_job({
            "ok": False, "error": "quota", "detail": "You've reached your weekly GPT-6 Pro message limit."
        })
        self.assertEqual(len(attempts), 2)
        self.assertEqual(attempts[1].recipe["steps"][0]["url"], "https://chatgpt.com/?model=gpt-6-2-instant")
        self.assertIn("Instant", attempts[1].recipe["steps"][2]["selector"])
        self.assertLessEqual(attempts[1].timeout_s, self.job.timeout_s)
        self.assertEqual(answer["notes"]["image_model_fallback"], "pro_message_limit")

    def test_pro_missing_from_chat_picker_uses_instant(self):
        answer, attempts = self.run_job({"ok": False, "error": "recipe_failed", "step": "1:wait"})
        self.assertEqual(len(attempts), 2)
        self.assertEqual(answer["notes"]["image_model_fallback"], "pro_model_unavailable")

    def test_image_quota_is_preserved(self):
        answer, attempts = self.run_job({
            "ok": False, "error": "quota", "detail": "The image generation limit on GPT-6 Pro was reached."
        })
        self.assertEqual(len(attempts), 1)
        self.assertEqual(answer["error"], "quota")

    def test_other_failures_never_retry_as_instant(self):
        for result, options in [
            ({"ok": False, "error": "expired"}, {}),
            ({"ok": False, "error": "busy"}, {}),
            ({"ok": False, "error": "recipe_failed", "step": "2:press"}, {}),
            ({"ok": False, "error": "recipe_failed", "step": "1:wait"}, {"work": True}),
            ({"ok": False, "error": "recipe_failed", "step": "1:wait"}, {"has_output": True}),
        ]:
            with self.subTest(result=result, options=options):
                answer, attempts = self.run_job(result, **options)
                self.assertEqual(len(attempts), 1)
                self.assertFalse(answer["ok"])

    def test_model_quota_is_recognized_in_persian_and_english(self):
        for message in (
            "به سقف پیام‌های مدل ۶ پرو رسیده‌اید.",
            "You've reached your weekly GPT-6 Pro message limit.",
            "Your GPT-6 Pro allowance is used up.",
        ):
            self.assertTrue(quota.pro_message_limit(message), message)
        for message in (
            "You've hit the Pro plan limit for image generation requests.",
            "The GPT-6 Pro image creation quota has been reached.",
            "به سقف ساخت عکس در مدل پرو رسیده‌اید.",
            "You've reached your usage limit.",
            "GPT-6 Pro is currently available.",
        ):
            self.assertFalse(quota.pro_message_limit(message), message)


class PickerRefresh(unittest.IsolatedAsyncioTestCase):
    async def test_transient_pro_then_medium(self):
        page = unittest.mock.Mock()
        page.wait_for_timeout = AsyncMock()
        visible = AsyncMock(side_effect=[True, True] + [False] * 9)
        def loc(selector):
            return unittest.mock.Mock(
                first=unittest.mock.Mock(is_visible=visible),
                count=AsyncMock(return_value=int(selector != browser._CHAT_IMAGE_WORK)))
        page.locator.side_effect = loc
        with self.assertRaises(browser.StepFailed):
            await browser._stable_model(page, 'pro', 25000)
        visible.side_effect = [True] * 5
        await browser._stable_model(page, 'pro', 25000)

    async def test_guarded_late_model_loss(self):
        page = unittest.mock.Mock()
        page.wait_for_timeout = AsyncMock()
        page.is_closed.return_value = False
        steps = [{'do': op, 'selector': 'pro'} for op in ('wait','wait','read','fill','press','wait')]
        for present in (False, True):
            page.locator.side_effect = lambda s: unittest.mock.Mock(count=AsyncMock(
                return_value=int(present if s == 'pro' else s != browser._CHAT_IMAGE_WORK)))
            for step in ('1:wait','2:read','3:fill','4:press','5:wait'):
                why = await browser._image_pro_unavailable(
                    page, {'error':'recipe_failed', 'step':step}, 0, steps)
                self.assertEqual(why, 'pro_model_unavailable' if not present and int(step[0]) < 4 else None)
        steps[2]['do']='attach'
        self.assertFalse(browser._safe_selection_failure(steps, 0, '3:fill'))

class DczDirectTest(unittest.TestCase):
    def call(self,result,limit=1,task='slides',style='dcz-chat-instant-v1'):
        helper = ImageModelFallbackTest()
        helper.setUp()
        helper.job=helper.job.model_copy(update={"style":style,"limit":limit,"reload":True,
                                             "recipe":{**helper.job.recipe,"task":task}})
        return helper.run_job(result)
    def test_scoped_verified(self):
        for label,mode in [('Instant','Chat'),('فوری','چت'),('Instant','ChatGPT'),(' Instant ',' Chat ')]:
            for n in (1,2):
                out,attempts=self.call({"ok":True,"notes":{"image_model":label,"image_mode":mode}},n)
                self.assertEqual(len(attempts),1)
                job=attempts[0]
                self.assertTrue(job.reload)
                self.assertEqual(job.timeout_s,150)
                self.assertTrue(job.recipe["steps"][0]["url"].endswith("=gpt-6-2-instant"))
                self.assertIn("Instant",job.recipe["steps"][1]["selector"])
                self.assertEqual(out["notes"]["image_model_slug"],"gpt-6-2-instant")
                self.assertNotIn("image_model_fallback",out["notes"])
                self.assertEqual(out["notes"]["image_model_policy"],"dcz-chat-instant-v1")
    def test_reject_wrong_or_missing_mode(self):
        for label,mode in [('6 Pro','Chat'),('Instant','Work'),('','Chat')]:
            result,attempts=self.call({"ok":True,"notes":{"image_model":label,"image_mode":mode}})
            self.assertFalse(result['ok'])
            self.assertEqual(len(attempts),1)
    def test_no_retry_or_downgrade(self):
        for failure in ("quota","recipe_failed","expired","timeout"):
            result,attempts=self.call({"ok":False,"error":failure})
            self.assertFalse(result['ok'])
            self.assertEqual(len(attempts),1)
    def test_other_images_unaffected(self):
        for task,style in [('slides',None),('cover','dcz-chat-instant-v1'),('image','dcz-chat-instant-v1')]:
            out,attempts=self.call({"ok":True},task=task,style=style)
            self.assertEqual(out["notes"]["image_model_slug"],"gpt-6-pro")
            self.assertEqual(len(attempts),1)
    def test_unexpected_count(self):
        out,tried=self.call({'ok':True},3)
        self.assertFalse(out["ok"])
        self.assertFalse(tried)
    def test_require_available_references_only_on_private_step_copy(self):
        helper=ImageModelFallbackTest()
        helper.setUp()
        attach={"do":"attach","selector":"input[type=file]","optional":True}
        helper.job=helper.job.model_copy(update={"style":"dcz-chat-instant-v1","limit":1,
            "files":[{"name":"test.jpg","b64":"AA=="}],
            "recipe":{**helper.job.recipe,"task":"slides","steps":helper.job.recipe["steps"]+[attach]}})
        _,attempts=helper.run_job({"ok":False,"error":"recipe_failed"})
        self.assertEqual(len(attempts),1)
        self.assertFalse(attempts[0].recipe["steps"][-1]["optional"])
        self.assertTrue(attach["optional"])

class DczSubmitTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from unittest.mock import Mock
        self.t=0
        self.sent=[]
        self.flags={}
        self.page=Mock()
        self.page.url="https://chatgpt.com/"
        async def advance(wait):
            self.t+=wait/1000
        self.page.wait_for_timeout=advance
        def choose(s):
            loc=Mock()
            loc.first=loc
            async def count():
                return int(bool(self.flags.get(s,False)))
            loc.count=count
            loc.is_visible=AsyncMock(return_value=True)
            async def ready(**kw):
                return self.t>=4
            loc.is_enabled=ready
            loc.inner_text=AsyncMock(return_value='synthetic still')
            async def fire(*args,**kw):
                self.sent.append((s,self.t))
                if self.flags.get('conversation'):
                    self.page.url='https://chatgpt.com/c/offline-example'
                if self.flags.get('clear'):
                    loc.inner_text=AsyncMock(return_value='')
                if self.flags.get('ack'):
                    self.flags[browser._DCZ_USER]=1
            loc.click=loc.press=fire
            return loc
        self.page.locator=choose
    async def submit(self):
        clock=patch.object(browser,'time')
        t=clock.start()
        t.monotonic=lambda:self.t
        try:
            return await browser._dcz_submit(self.page,'editor',60000)
        finally:
            clock.stop()
    async def test_waits_until_attachments_ready(self):
        self.flags={browser._DCZ_SEND:1,'ack':True}
        self.assertEqual(await self.submit(),'button_turn')
        self.assertEqual(len(self.sent),1)
        self.assertGreater(self.sent[0][1],4)
    async def test_keyboard_once_no_automatic_resend(self):
        with self.assertRaisesRegex(browser.StepFailed,'not acknowledged'):
            await self.submit()
        self.assertEqual(len(self.sent),1)
        self.assertEqual(self.sent[0][0],'editor')
    async def test_click_at_most_once(self):
        self.flags={browser._DCZ_SEND:1}
        with self.assertRaisesRegex(browser.StepFailed,'not acknowledged'):
            await self.submit()
        self.assertEqual(len(self.sent),1)
    async def test_stale_turn_and_work_never_submitted(self):
        for marker in (browser._DCZ_USER,browser._DCZ_BUSY,browser._CHAT_IMAGE_OUTPUT,browser._CHAT_IMAGE_WORK):
            self.flags={marker:1}
            with self.assertRaises(browser.StepFailed):
                await self.submit()
            self.assertFalse(self.sent)

    async def test_no_role_marker_when_conversation_has_started(self):
        self.flags={browser._DCZ_SEND:1,'conversation':True}
        self.assertEqual(await self.submit(),'button_conversation')
        self.assertEqual(len(self.sent),1)

    async def test_composer_cleared_keeps_waiting_for_real_output(self):
        self.flags={'clear':True}
        self.assertEqual(await self.submit(),'keyboard_cleared')
        self.assertEqual(len(self.sent),1)
