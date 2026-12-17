"""Offline release regression tests. No network, Studio, generated images or credentials."""
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import daily


class TestRelease(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.ep=self.root/"episodes"/"ep02-long"
        self.final=self.ep/"final"
        self.final.mkdir(parents=True)
        self.noon=datetime(2026,12,16,12,tzinfo=daily.TEHRAN)
        self.now=self.noon
        for key,value in (("ROOT",self.root),("STATE",self.root/"state"),("now",lambda:self.now)):
            scope=patch.object(daily,key,value)
            scope.start()
            self.addCleanup(scope.stop)
        self.studio=patch.object(daily.subprocess,"run")
        self.launch=self.studio.start()
        self.addCleanup(self.studio.stop)
        self.movie=self.final/"ep02-long.mp4"
        self.movie.write_bytes(b"approved only")
        self.digest=daily.sha(self.movie)
        daily.write(self.final/"release.json",{"noon_date":self.noon.date().isoformat(),
                    "noon_tehran":self.noon.isoformat(),"reel_tehran":daily.evening(self.noon.date()).isoformat()})
        daily.write(self.final/"youtube_long.json", {"title":"Original"})
        daily.write(self.final/"long-receipt.json",{"sha256":self.digest,
                    "meta_sha256":daily.sha(self.final/"youtube_long.json")})
        daily.write(self.final/"reel-receipt.json",{"sha256":"teaser","source_sha256":self.digest})
        daily.write(self.final/"published.json",{"youtube_id":"short","sha256":"teaser"})

    def test_incomplete(self):
        daily.write(self.final/"published.json",{})
        with self.assertRaises(daily.Waiting): daily.deadline()
        self.launch.assert_not_called()

    def test_midnight_keeps_progress(self):
        ep=self.root/"episodes"/"ep03-long"
        image_dir=ep/"production"/"images"
        daily.write(image_dir/"L001.json",{"engine":"chatgpt-web/chat","ok":True,
                    "recipe":"2026-12-13.3","model":"gpt-6-pro",
                    "review_effort":"xhigh","checks":{key:True for key in daily.VISUAL_CHECKS}})
        (ep/"pics").mkdir()
        (ep/"pics"/"L001.png").write_bytes(b"fixture")
        self.now=self.noon-timedelta(days=1)
        daily.progress(ep)
        first=daily.read(ep/"production"/"capacity.json")
        self.now=self.noon-timedelta(hours=11)
        daily.progress(ep)
        second=daily.read(ep/"production"/"capacity.json")
        self.assertEqual(second["first_evening"],first["first_evening"])
        self.assertEqual(second["approved"],1)
        self.assertEqual(second["state"],"delayed")
        self.launch.assert_not_called()

    def test_chat_only(self):
        r={"engine":"chatgpt-web/chat","ok":True,"recipe":"2026-12-13.3","model":"gpt-6-pro",
           "review_effort":"xhigh","checks":{key:True for key in daily.VISUAL_CHECKS}}
        self.assertTrue(daily.approved_chat(r))
        for invalid in ({"engine":"work"},{"model":"other"},{"review_effort":"high"},{"checks":{}},
                        {"model":"gpt-6-2-instant"}):
            self.assertFalse(daily.approved_chat({**r,**invalid}))
        self.assertTrue(daily.approved_chat({**r,"model":"gpt-6-2-instant","fallback":"pro_message_limit"}))

    def test_wrong_slot(self):
        self.now+=timedelta(minutes=1)
        with self.assertRaises(daily.Waiting): daily.deadline()
        self.launch.assert_not_called()
        daily.reconcile(self.ep)
        self.assertEqual(daily.read(self.final/"release.json")["noon_date"],"2026-12-17")

    def test_metadata(self):
        daily.write(self.final/"youtube_long.json",{"title":"Unexpected"})
        with self.assertRaises(daily.Waiting): daily.deadline()
        self.launch.assert_not_called()

    def test_ambiguous_never_reuploads(self):
        out=self.final/"studio-long"
        daily.write(out/"attachment.json",{"sha256":self.digest})
        daily.write(out/"result_verify_public.json",{"public":False})
        with self.assertRaises(daily.Waiting): daily.deadline()
        self.assertEqual(self.launch.call_args.args[0][2],"verify_public")
        self.assertFalse((self.final/"long-published.json").exists())
        daily.write(out/"result_verify_public.json",{"public":True,"video_id":"test"})
        daily.deadline()
        self.assertEqual(self.launch.call_args.args[0][2],"verify_public")
        daily.deadline()
        self.assertEqual(self.launch.call_count,2)

    def test_upload_and_no_duplicate(self):
        def simulate(args, **kw):
            self.assertEqual(args[2],"upload_public")
            self.assertEqual(args[-1],"long")
            self.assertEqual(int(args[5]),int(self.noon.timestamp()))
            daily.write(self.final/"studio-long"/"attachment.json",{"sha256":self.digest})
            daily.write(self.final/"studio-long"/"result_upload_public.json",{"public":True,"video_id":"test"})
        self.launch.side_effect=simulate
        self.now-=timedelta(seconds=90)
        daily.deadline()
        self.now=self.noon
        daily.deadline()
        self.launch.assert_called_once()
        self.assertTrue(daily.read(self.final/"long-published.json")["public"])


if __name__=="__main__":
    unittest.main()
