"""Offline image queue tests. No browser, network or model calls."""
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import image_queue as queue
import daily


class ImageQueue(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ep=Path(self.temp.name)
        self.shots=[{"id":f"L{n:03}"} for n in range(1,5)]
        self.when=datetime(2026,12,14,1,tzinfo=daily.TEHRAN)
        clock=patch.object(queue,"now",lambda:self.when)
        clock.start()
        self.addCleanup(clock.stop)
        (self.ep/"pics").mkdir()
        frame=self.ep/"pics"/"L001.png"
        frame.write_bytes(b"fixture")
        self.ledger=self.ep/"production"/"images"
        daily.write(self.ledger/"L001.json",{"engine":"chatgpt-web/chat","model":"gpt-6-pro","ok":True,
            "checks":{key:True for key in daily.VISUAL_CHECKS},"recipe":"2026-12-13.3","review_effort":"xhigh",
            "sha256":daily.sha(frame)})

    def test_isolated_wait_then_resume(self):
        queue.backoff(self.ep,"L003",'FAILED 651 s {"error":"recipe_failed","step":"13:wait"}')
        for _ in range(2):
            todo,accepted,held=queue.ready(self.ep,self.shots)
            self.assertEqual(accepted,1)
            self.assertEqual([s["id"] for s,_ in todo],["L002","L004"])
            self.assertEqual(held[0][0],"L003")
        self.when+=timedelta(minutes=6)
        todo,_,held=queue.ready(self.ep,self.shots)
        self.assertEqual([s["id"] for s,_ in todo],["L002","L003","L004"])
        self.assertEqual(held,[])

    def test_visual_redo_returns_after_cooldown(self):
        daily.write(self.ledger/"L002.json",{"ok":False,"notes":"Fix collar","attempt":1})
        queue.backoff(self.ep,"L002","L002 is queued for a visual redo")
        todo,_,_=queue.ready(self.ep,self.shots)
        self.assertEqual(todo[0][0]["id"],"L003")
        self.when+=timedelta(minutes=3)
        todo,_,_=queue.ready(self.ep,self.shots)
        self.assertEqual(todo[0][1]["notes"],"Fix collar")

    def test_account_hold(self):
        q=queue.backoff(self.ep,"L002",'FAILED 11 s {"error":"quota","retry_at":"2026-12-14T05:30:00+03:30"}')
        self.assertEqual(queue.resume_time(q),self.when+timedelta(hours=4,minutes=33))
        with self.assertRaises(daily.Waiting): queue.ready(self.ep,self.shots)
        self.when+=timedelta(hours=5)
        self.assertTrue(queue.ready(self.ep,self.shots)[0])

    def test_account_hold_no_time(self):
        q=queue.backoff(self.ep,"L002",'FAILED 11 s {"error":"quota"}')
        self.assertEqual(queue.resume_time(q),self.when+timedelta(hours=6))

    def test_browser_busy_backoff_is_bounded(self):
        for expected in [0.25,0.5,1,1]:
            q=queue.backoff(self.ep,"L002",'FAILED 1 s {"error":"busy"}')
            self.assertEqual(queue.resume_time(q),self.when+timedelta(minutes=expected))
            with self.assertRaises(daily.Waiting): queue.ready(self.ep,self.shots)
            self.when+=timedelta(minutes=expected)
            self.assertTrue(queue.ready(self.ep,self.shots)[0])

    def test_bad_provider_timestamp_does_not_skip_wait(self):
        q=queue.backoff(self.ep,"L002",'FAILED 1 s {"error":"quota","retry_at":"bad"}')
        self.assertEqual(queue.resume_time(q),self.when+timedelta(hours=6))

    def test_gate_timeout(self):
        queue.backoff(self.ep,"L002","GATE_TIMEOUT")
        with self.assertRaises(daily.Waiting): queue.ready(self.ep,self.shots)
        self.when+=timedelta(seconds=15)
        todo,accepted,_=queue.ready(self.ep,self.shots)
        self.assertEqual(accepted,1)
        self.assertEqual(todo[0][0]["id"],"L002")

    def test_changed_accepted_frame(self):
        (self.ep/"pics"/"L001.png").write_bytes(b"changed")
        todo,accepted,held=queue.ready(self.ep,self.shots)
        self.assertEqual(accepted,0)
        self.assertEqual(held[0][0],"L001")
        self.assertNotIn("L001",[s["id"] for s,_ in todo])


if __name__=="__main__":
    unittest.main()
