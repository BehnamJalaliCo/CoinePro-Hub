"""No external calls. Simulate the shared Chat gate and concurrent reviews."""
from concurrent.futures import Future
from contextlib import ExitStack
from datetime import timedelta
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, call
import daily
import director
import image_queue
import production


def module(path):
    spec=importlib.util.spec_from_file_location(path.stem,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tools=Path(__file__).resolve().parents[1]
sheet=module(tools/"sheetjob.py")
finish=module(tools/"long"/"finish_episode.py")
FREE=dict(blocking=False,paced=False,active=0,busy_recent=0,held=False,lock=None)


class Gate(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        self.directory=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(sheet.Path,"home",return_value=self.directory))
        self.reserve=stack.enter_context(patch.object(sheet,"reserve",return_value=True))

    def test_bounded_wait_and_no_pair_cutting_in(self):
        stamp=self.directory/"stamp"
        for flag in [dict(held=True),dict(held=None),dict(lock='paused'),dict(paced=True),
                     dict(busy_recent=1),dict(blocking=True)]:
            self.assertFalse(sheet.book(dict(FREE,**flag),False,600,stamp))
        waiting=dict(FREE,active=11)
        self.assertFalse(sheet.book(waiting,False,74,stamp))
        self.assertFalse(sheet.book(waiting,True,900,stamp))
        self.reserve.assert_not_called()
        self.reserve.return_value=False
        self.assertFalse(sheet.book(waiting,False,120,stamp))
        self.assertFalse(stamp.exists())
        self.reserve.return_value=True
        self.assertTrue(sheet.book(waiting,False,120,stamp))
        self.reserve.assert_called_with(True)
        self.assertFalse(sheet.book(waiting,False,150,stamp))
        with patch.object(sheet.time,'time',return_value=stamp.stat().st_mtime+481):
            self.assertTrue(sheet.book(waiting,False,150,stamp))

    def test_provider_error_wins_over_free_text(self):
        self.assertEqual(image_queue.details('FAILED 2 s {"error":"quota","step":"preview"}'),("quota",None))

    def test_fallback_must_match_model(self):
        self.assertEqual(sheet.check_fallback("gpt-6-pro",None),{})
        self.assertEqual(sheet.check_fallback("gpt-6-2-instant","pro_model_unavailable"),
                         {"fallback":"pro_model_unavailable"})
        for pair in [("gpt-6-pro","pro_message_limit"),("gpt-6-2-instant",None),
                     ("gpt-6-2-instant","timeout")]:
            with self.assertRaises(SystemExit):
                sheet.check_fallback(*pair)

    def test_pair_order_follows_shot_number(self):
        for ext,second in [("png","png"),("jpg","webp")]:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d)
                files=[root/("image."+ext),root/("image-2."+second)]
                files[1].touch()
                with self.assertRaises(daily.Waiting):
                    production.ordered_pair(root)
                files[0].touch()
                self.assertEqual(production.ordered_pair(root),files)

    def test_idle_takes_no_sleep(self):
        with patch.object(sheet,"gate",return_value=FREE), patch.object(sheet.time,"sleep") as pause:
            self.assertEqual(sheet.await_turn(False)["waits"],{})
            pause.assert_not_called()

    def test_release_and_owner_holds(self):
        checks=[dict(FREE,**change) for change in
                [dict(active=2),dict(lock="hold"),dict(held=True),dict(held=None),dict(busy_recent=1)]]
        with patch.object(sheet,"gate",side_effect=checks+[FREE]), patch.object(sheet.time,"sleep") as pause:
            self.assertEqual(sheet.await_turn(False)["waits"],dict(central=3,collision=10,control=90))
            self.assertEqual(pause.call_args_list,[call(t) for t in (3,30,30,30,10)])

    def test_pair_defers_if_page_waiting(self):
        with patch.object(sheet,"gate",return_value=dict(FREE,active=1)):
            self.assertIsNone(sheet.await_turn(True))

    def test_no_proceed_on_missing_control(self):
        with patch.object(sheet,"gate",return_value={"active":0}):
            with self.assertRaises(KeyError):
                sheet.await_turn(False)

    def test_busy_with_provider_reset(self):
        with tempfile.TemporaryDirectory() as d:
            t=daily.now()
            reset=t+timedelta(minutes=13)
            msg='FAILED 0 s {"error":"busy","retry_at":"'+reset.isoformat()+'"}'
            row=image_queue.backoff(Path(d),"L003",msg,t)
            self.assertEqual(image_queue.resume_time(row),reset+timedelta(minutes=3))

    def test_keep_public_cut_despite_changed_kit(self):
        with tempfile.TemporaryDirectory() as d, patch.object(finish,"check_inputs") as check:
            root=Path(d)
            daily.write(root/"final/long-published.json",{"public":True})
            with self.assertRaises(ValueError):
                finish.build(root,False)
            (root/"final/ep01-long.mp4").write_bytes(b"released")
            finish.build(root,False)
            check.assert_not_called()


class Pipeline(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        self.ep=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.shots=[dict(id=f"L{i:03d}",scene=1) for i in range(1,5)]
        self.p=self.ep/"production"
        daily.write(self.p/"scenes/S01-shots.json",self.shots)
        panels=[dict(id=s["id"],match=["L001"] if i==1 else [],keyframe=True)
                for i,s in enumerate(self.shots)]
        daily.write(director.location(self.ep,1),dict(panels=panels))
        for obj,key,value in [(production,"SCENES",1),(production,"SHOTS",4),
                              (daily,"progress",lambda ep:None),
                              (director,"resolve",lambda ep,shot,row:shot),
                              (production,"prefetch_pair",lambda *a:None)]:
            stack.enter_context(patch.object(obj,key,value))

    def approve(self,name):
        f=self.ep/"pics"/(name+".png")
        f.parent.mkdir(exist_ok=True)
        f.write_bytes(b"frame")
        row={"engine":"chatgpt-web/chat","model":"gpt-6-pro","ok":True,"checks":{key:True for key in daily.VISUAL_CHECKS},
             "recipe":"2026-12-13.3","review_effort":"xhigh","sha256":daily.sha(f)}
        daily.write(self.p/"images"/(name+".json"),row)

    def test_no_duplicate_or_early_reference_with_other_cooldown(self):
        image_queue.backoff(self.ep,"L004","visual redo")
        order=[]
        first=Future()
        def render(ep,shot,review_pool):
            name=shot["id"]
            order.append(name)
            if name=="L001":
                # Calling result() before the next request must fail the test, not hang.
                first.result=lambda: self.assertTrue(first.done())
                return first
            if name=="L003":
                self.assertEqual(daily.read(self.p/"images-status.json")["overlap"],{"review":"L001"})
                self.approve("L001")
                first.set_result(None)
                daily.write(image_queue.retry_file(ep,"L004"),{})
            self.approve(name)
            f=Future()
            f.set_result(None)
            return f
        with patch.object(production,"render_image",render):
            production.images(self.ep)
        self.assertEqual(order,["L001","L003","L002","L004"])

    def test_pending_only_no_resubmit(self):
        image_queue.backoff(self.ep,"L002","visual redo")
        jobs,_,held=image_queue.ready(self.ep,self.shots[:2],pending={"L001"})
        self.assertEqual(jobs,[])
        self.assertEqual(len(held),1)

    def test_cached_authentication_invalidated(self):
        self.approve("L001")
        checked={}
        self.assertEqual(image_queue.ready(self.ep,self.shots,verified=checked)[1],1)
        (self.ep/"pics/L001.png").write_bytes(b"other")
        todo,count,held=image_queue.ready(self.ep,self.shots,verified=checked)
        self.assertEqual(count,0)
        self.assertEqual(held,[("L001","check original approval")])

    def test_revision_and_original_stay_exclusive(self):
        daily.write(self.p/"images/L001.json",{"attempt":3,"ok":False})
        revised=[]
        called=[]
        def revise(ep,shot,row):
            revised.append(shot["id"])
        def render(ep,shot,review_pool):
            name=shot["id"]
            called.append(name)
            if name=="L001":
                self.assertEqual(revised,["L001"])
            self.approve(name)
            f=Future()
            f.set_result(None)
            return f
        with patch.object(production,"refine",revise),patch.object(production,"render_image",render):
            production.images(self.ep)
        self.assertEqual(revised,["L001"])
        self.assertCountEqual(called,[s["id"] for s in self.shots])
