"""Offline: synthetic later episode, no network, image generator, TTS or publishing."""
from copy import deepcopy
from pathlib import Path
import tempfile
import json
from unittest import TestCase
from unittest.mock import patch

import daily
import director
import production
import reel
import supervision
import register


def specimen(number):
    spec=dict(cast=["ZERO","EVA"],set="Kitchen, olive shadows, shirt and robe.",
              goal="Eva hears an unspoken answer.",bed="fridge",score="silence",foley="click")
    marks=dict(turn="Eva notices the empty chair.",axis="Keep the chair at right.",
               wardrobe=dict(ZERO="Black tee only", EVA="Blue house robe"),keyframes=[1,4,19])
    frames=[dict(visible=["ZERO"],detail=[],portrait=[],still=f"Beat {i} medium. Zero watching the table and doorway.",
                 move="hold",why="Hold the anxious eyeline.",match=None,fx=None) for i in range(1,21)]
    frames[1].update(visible=[],detail=["EVA"],still="Macro insert of Eva's thumb at the table edge.",fx="click")
    frames[3].update(visible=[],portrait=["MAX"],still="Max in a photograph inside a phone screen.")
    frames[4]["match"]=1
    lines=[dict(beat=i,who=("ZERO" if i%2 else "EVA"),fa="اون صدای چی بود؟",en="What was that?",
                style="Soft") for i in range(2,12)]
    return spec,dict(number=number,direction=marks,shots=frames,lines=lines)


class DirectorTests(TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.ep=self.root/"episodes"/"ep03-long"
        self.prod=self.ep/"production"
        self.prod.mkdir(parents=True)
        for key in ["ZERO","EVA","MAX"]:
            path=self.root/"characters"/director.sheet(key)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b"fixture")
            (path.parent/"card.md").write_text("fictional character")
        self.lib={"ZERO","EVA","MAX"}
        self.spec,self.scene=specimen(1)
        self.plan={"episode":3,"scenes":[self.spec]*15,"hook_fa":"یک صندلی خالی","vote_fa":"صبر یا اقدام؟","case_fa":"یک هشدار","title_fa":"پنجره"}

    def test_future_full_episode(self):
        all_shots=[]
        scenes=[]
        for number in range(1,16):
            spec,s=specimen(number)
            scenes.append(s)
            all_shots.extend(production.layout(self.ep,self.plan,number,s))
        daily.write(self.prod/"screenplay.json",dict(outline=self.plan,scenes=scenes,shots=all_shots))
        self.assertEqual(len(director.season_boards(self.ep)),15)
        self.assertEqual(len({s["id"] for s in all_shots}),300)
        self.assertEqual(all_shots[1]["references"],["EVA/sheet-v1.png"])
        self.assertEqual(all_shots[3]["references"],["MAX/sheet-v2.png"])
        brief=director.resolve(self.ep,all_shots[1],{})
        body=(self.ep/brief["prompt"]).read_text()
        self.assertIn("Blue house robe",body)
        self.assertNotIn("without people or body parts",body)
        self.assertNotIn("USB",body)
        self.assertEqual(director.resolve(self.ep,all_shots[1],{}),brief)

    def test_script_editor_returns_one_bad_scene_to_writer(self):
        def answer(cwd,prompt,**kwargs):
            if "Independent story editor" in prompt:
                self.passes+=1
                return dict(ok=self.passes>1,fix="Keep the ring on the same hand",
                            carry="Eva saw the chair.",recall="An empty chair")
            return deepcopy(self.scene)
        self.passes=0
        with patch.object(production,"ROOT",self.root),patch.object(production,"codex",answer):
            result=production.write_scene(self.ep,self.plan,1)
        self.assertEqual(self.passes,2)
        self.assertEqual(result["editorial"]["recall"],"An empty chair")

    def test_preflight_invalid(self):
        for bad in ({"match":3},{"fx":"bad"},{"detail":["OTHER"]},
                    {"visible":[],"detail":[],"still":"Close on Eva's thumb."},{"portrait":["UNKNOWN"]}):
            s=deepcopy(self.scene)
            s["shots"][1].update(bad)
            with self.assertRaises(ValueError):
                director.validate(s,self.spec,self.lib)
        self.scene["direction"]["wardrobe"].pop("ZERO")
        with self.assertRaises(ValueError):
            director.validate(self.scene,self.spec,self.lib)

    def test_original_and_directed_checks(self):
        row={"ok":True,"model":"gpt-6-pro","engine":"chatgpt-web/chat","recipe":"2026-12-13.3",
             "review_effort":"xhigh","checks":dict.fromkeys(daily.VISUAL_CHECKS,True)}
        self.assertTrue(daily.approved_chat(row))
        row["direction"]="1"*64
        self.assertFalse(daily.approved_chat(row))
        row["checks"].update(dict.fromkeys(director.CHECKS,True))
        self.assertTrue(daily.approved_chat(row))
        row["checks"]["scene_wardrobe"]=False
        self.assertFalse(daily.approved_chat(row))

    def test_no_photos_or_future_frame(self):
        with self.assertRaises(ValueError):
            daily.refs_for({"references":["ZERO/owner-refs/real.png"]})
        with self.assertRaises(daily.Waiting):
            director.anchors_for(self.ep,{"id":"L002","anchors":{"L003":"wrong"}})

    def test_changed_boards_block(self):
        director.ensure(self.ep,3,self.scene,self.spec)
        self.scene["shots"][0]["why"]="Something else."
        with self.assertRaises(daily.Waiting):
            director.ensure(self.ep,3,self.scene,self.spec)

    def test_episode_two_cast_inserts(self):
        spec,scene=specimen(1)
        scene.pop("direction")
        for frame in scene["shots"]:
            frame["visible"]=[]
        board=director.board(2,scene,spec,self.lib)
        self.assertEqual(board["panels"][5]["detail"],["EVA"])
        self.assertEqual(board["panels"][12]["detail"],["EVA","ZERO"])
        self.assertEqual(board["panels"][9]["fx"],"phone_buzz")
        scene["number"]=15
        last=director.board(2,scene,spec,self.lib)["panels"][-1]
        self.assertEqual(last["portrait"],["MAX"])
        self.assertEqual(last["detail"],["EVA"])
        self.assertEqual(last["fx"],"shutter")

    def test_portrait_crop_requires_review_and_safe_subtitles(self):
        label="L034"
        t={"beats":[{"pic":label,"dp":{"z":[1,1]},"t0":0,"t1":3}],
           "overlays":[],"subs":[dict(id=label,t0=.1,t1=2.9)]}
        clips=[{"in_frame":0}]*3
        review=self.prod/"images"/(label+".json")
        idx=self.ep/"edit"/"overlays"/"index.json"
        daily.write(idx,{"sub_L034":{"y":930}})
        for x in (None,0,900,"500",True):
            daily.write(review,dict(direction="done",portrait_x=x))
            self.assertFalse(reel.portrait_options(self.ep,self.ep/"edit",t,clips))
        daily.write(review,dict(direction="done",portrait_x=520))
        self.assertEqual(reel.portrait_options(self.ep,self.ep/"edit",t,clips)[0]["sub"],[.1,2.9])
        daily.write(idx,{"sub_L034":{"y":820}})
        self.assertFalse(reel.portrait_options(self.ep,self.ep/"edit",t,clips))

    def test_generic_end_card_and_dialogue(self):
        b=[dict(pic=f"L{i+1:03d}",beat=i+1,scene=i//20+1,t0=i*3,t1=i*3+3) for i in range(300)]
        clips=[dict(in_frame=i*90,out_frame=i*90+90,purpose="build") for i in range(30)]
        clips[0]["purpose"]="hook"
        clips[-1]["purpose"]="cliffhanger"
        plan={"shots":[{"id":v["pic"]} for v in b],"reel":{"clips":clips}}
        t=dict(beats=b,voices=[dict(id="L002",s0=3.1,s1=5.1)],subs=[dict(id="L002",t0=3,t1=5.3)],
               story_end=900,t_end=909,clips=clips,effects=[],overlays=[dict(id=x,t0=900.4) for x in ("card","endscreen")])
        daily.write(self.ep/"edit"/"recordings.json",{"L002":{}})
        daily.write(self.ep/"edit"/"timeline.json",t)
        self.assertEqual(daily.timeline_for(self.ep,plan)[0],909*30)
        self.assertTrue(supervision.check_edit(self.ep,t,plan)["protected_reveal"])
        bad=deepcopy(t)
        bad["overlays"][0]["t0"]=893
        with self.assertRaises(daily.Waiting):
            supervision.check_edit(self.ep,bad,plan)
        t["subs"][0]["t1"]=4
        with self.assertRaises(daily.Waiting):
            supervision.check_edit(self.ep,t,plan)

    def test_only_confirmed_past_can_enter_register(self):
        spec,scene=specimen(1)
        plan={**self.plan,"episode":3}
        play={"outline":plan,"scenes":[scene]}
        daily.write(self.prod/"screenplay.json",play)
        register.save(self.ep,play,[director.board(3,scene,spec,self.lib)])
        later=self.ep.parent/"ep04-long"
        with self.assertRaises(daily.Waiting):
            register.prior_season(later)
        for n in (2,3):
            ep=later.parent/f"ep{n:02d}-long"
            document=ep/"production/screenplay.json"
            daily.write(document,play)
            prev=daily.read(self.prod/"director/register.json")
            prev.update(episode=n,script=daily.sha(document))
            daily.write(ep/"production/director/register.json",prev)
            daily.write(ep/"production/episode.json",{"script_sha256":daily.sha(document)})
            daily.write(ep/"final/long-receipt.json",{"sha256":"approved-movie"})
            daily.write(ep/"final/long-published.json",{"public":True,"sha256":"approved-movie"})
        self.assertEqual(len(register.prior_season(later)),2)
        daily.write(self.prod/"screenplay.json",{"changed":True})
        with self.assertRaises(daily.Waiting):
            register.prior_season(later)

    def test_rejected_outline_has_writer_feedback(self):
        with self.assertRaises(daily.Waiting):
            register.evaluate(self.ep,self.plan,{},lambda *args:
                              dict(ok=False,fix="Resolve clue on desk",payoff="not yet"))
        self.assertEqual(daily.read(self.prod/"director/outline-finding.json")["fix"],"Resolve clue on desk")

    def test_directed_approval_is_reused_and_pinned(self):
        board=director.ensure(self.ep,3,self.scene,self.spec)
        name="L002"
        shot=dict(id=name,scene=1,move="hold",prompt="production/prompts/L002.txt",
                  references=["EVA/sheet-v1.png"])
        revised=director.resolve(self.ep,shot,{})
        with patch.object(daily,"ROOT",self.root):
            files=[self.ep/revised["prompt"],*daily.refs_for(revised,self.ep)]
            checksum=daily.hashlib.sha256("".join(daily.sha(f)for f in files).encode()).hexdigest()
            candidate=self.prod/"images"/name/(checksum[:12]+"-1.png")
            candidate.parent.mkdir(parents=True)
            candidate.write_bytes(b"offline approved candidate")
            daily.write(candidate.with_suffix(".json"),dict(model="gpt-6-pro",recipe="2026-12-13.3"))
            fake=dict(ok=True,checks=dict.fromkeys((*daily.VISUAL_CHECKS,*director.CHECKS),True),
                      notes="ok",attempt=1,review_effort="xhigh")
            with patch.object(daily,"review_image",return_value=fake),patch.object(daily.subprocess,"run") as call:
                daily.render_image(self.ep,shot)
                daily.render_image(self.ep,shot)
                call.assert_not_called()
                path=self.prod/"images"/"L002.json"
                self.assertTrue(daily.approved_chat(daily.read(path)))
                self.assertTrue((self.prod/"images"/"reviews"/"L002"/(candidate.stem+".json")).is_file())
                files[0].write_text("different shot after approval")
                with self.assertRaises(daily.Waiting):
                    daily.render_image(self.ep,shot)

    def test_cross_cut_rejection_cannot_be_ignored(self):
        data=director.ensure(self.ep,3,self.scene,self.spec)
        pics=self.ep/"pics"
        pics.mkdir()
        for i in data["keyframes"]:
            name=f"L{i:03d}"
            (pics/(name+".png")).write_bytes(b"test frame")
            daily.write(self.prod/"images"/(name+".json"),
                        dict(ok=True,engine="chatgpt-web/chat",model="gpt-6-pro",recipe="2026-12-13.3",
                             review_effort="xhigh",checks=dict.fromkeys(daily.VISUAL_CHECKS,True),
                             sha256=daily.sha(pics/(name+".png"))))
        with patch.object(supervision.subprocess,"run") as proc:
            proc.return_value.stdout=json.dumps(dict(approved=False,problems=["L004: wrong person"],memory="On a screen"))
            for _ in range(2):
                with self.assertRaises(daily.Waiting):
                    supervision.review_scene(self.ep,data)
            self.assertEqual(proc.call_count,1)
            note=self.prod/"director/reviews/S01.json"
            daily.write(note.with_suffix(".recheck.json"),dict(reviewed_at=daily.read(note)["reviewed_at"]))
            proc.return_value.stdout=json.dumps(dict(approved=True,problems=[],memory="Photo on the screen"))
            supervision.review_scene(self.ep,data)
            supervision.review_scene(self.ep,data)
            self.assertEqual(proc.call_count,2)

    def test_order_and_anchoring(self):
        shots=production.layout(self.ep,self.plan,1,self.scene)
        queue=[(s,{}) for s in shots[1:]]
        ordered=director.shooting_order(self.ep,queue)
        self.assertEqual(ordered[0][0]["id"],"L004")
        self.assertEqual(ordered[-1][0]["scene"],1)
        self.assertEqual(len(ordered),len(queue))
        self.assertEqual(director.shooting_order(self.ep,[]),[])

    def test_mentions_are_private_and_separate_from_voting(self):
        import sys,types,re
        def read_comments(vid):
            return [
             {"author_channel":"viewer_one","text":"الیس"},
             {"author_channel":"viewer_one","text":"بند زرد گوشی و صدای زنگ"},
             {"author_channel":"viewer_one","text":"گری"},
             {"author_channel":"viewer_two","text":"I liked the yellow strap"},
             {"author_channel":daily.CID,"text":"تلفن تاشو"},
             {"author_channel":"","text":"B"}]
        yt=types.SimpleNamespace(norm=lambda s:" ".join(re.sub(r"[^\w\s]"," ",s.lower()).split()),read_comments=read_comments)
        with patch.dict(sys.modules,{"yt_comments":yt}),patch.object(sys,"path",list(sys.path)):
            got=production.ballot(self.ep.parent/"ep02-long")
            self.assertEqual(got["counts"],{"A":1,"B":0})
            self.assertEqual(got["choice"],"A")
            notes=got["motif_mentions"]
            self.assertEqual(notes["distinct_commenters"],2)
            self.assertEqual(notes["counts"]["yellow_strap"],2)
            self.assertEqual(notes["counts"]["phone_sound"],1)
            self.assertEqual(notes["counts"]["flip_phone"],0)
            self.assertNotIn("viewer_one",json.dumps(got))
            self.assertNotIn("I liked",json.dumps(got))
            yt.read_comments=lambda v:[]
            empty=production.ballot(self.ep.parent/"ep02-long")
            self.assertIsNone(empty["choice"])
            self.assertIsNone(empty["motif_mentions"]["counts"])

    def test_premiere_needs_both_local_and_public_evidence(self):
        f=self.ep.parent/"ep01-long/final"
        daily.write(f/"long-published.json",{"public":True,"youtube_id":"pilot"})
        daily.write(f/"studio-long/result_verify_public.json",
                    {"public":True,"video_id":"another","channel_confirmed":True})
        with patch.object(register,"pinned",return_value=True):
            with self.assertRaises(daily.Waiting):register.premiere(self.ep)
            daily.write(f/"studio-long/result_verify_public.json",
                        {"public":True,"video_id":"pilot","channel_confirmed":True})
            self.assertEqual(register.premiere(self.ep)["episode"],1)
        with self.assertRaises(daily.Waiting):register.premiere(self.ep)

    def test_art_feedback_targets_failed_checks_and_keeps_native_size(self):
        notes=daily.correction(dict(checks=dict(continuity=True,composition=False,lighting=False),
            fixes=dict(composition="Align fingertips beyond the hinge.",lighting="Use silver dawn light. Minimum 1920 × 1080.")))
        self.assertIn("beyond the hinge",notes)
        self.assertIn("silver dawn",notes)
        self.assertNotIn("1920",notes)
        self.assertNotIn("continuity",notes)
        self.assertFalse(daily.correction({"checks":{"props":True}}))

    def test_refinement_never_changes_approved_images(self):
        with self.assertRaises(daily.Waiting):
            production.refine(self.ep,{"id":"L002","directed":True},{"ok":True},staging_note="A revised composition")
