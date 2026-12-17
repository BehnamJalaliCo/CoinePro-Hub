from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import balance
import probe


class Routing(unittest.TestCase):
    def setUp(self):
        self.ids = list(balance.HOSTS)
        self.hub,self.second,self.third,self.fourth = self.ids
        self.jobs = [dict(hostname=self.hub,work_ref=f'W-{i:06}',kit=f'kit-{i}',kind='reel') for i in range(7)]
        self.caps = {n:dict(company_id=1,busy=9 if n==self.hub else 0,
                            slots=2 if n==self.hub else 1) for n in self.ids}
        self.live = {n:dict(clear=[j['work_ref'] for j in self.jobs],new=[j['work_ref'] for j in self.jobs],
                            running=0,free=4000,disk=9000,pressure=0.1,
                            kits={j['kit']:'same' for j in self.jobs}) for n in self.ids}

    def plan(self,budget=15000):
        return balance.plan(self.jobs,self.caps,self.live,budget)

    def test_seven_queued_three_idle(self):
        moved=self.plan()
        self.assertEqual(self.jobs[:3],[j for j,d in moved])
        self.assertEqual(set(self.ids[1:]),{d for j,d in moved})

    def test_stale_kit_alternate_assignments(self):
        self.live[self.fourth]['kits']['kit-0']='old'
        for i in (1,2):
            self.live[self.third]['kits'][f'kit-{i}']='old'
        self.assertEqual(self.plan()[0][1],self.third)

    def test_source_has_one_extra(self):
        self.caps[self.hub]['busy']=3
        self.assertEqual(len(self.plan()),1)
        self.caps[self.hub]['busy']=2
        self.assertEqual(self.plan(),[])

    def test_busy_or_unhealthy(self):
        self.live[self.second]['running']=1
        self.live[self.third]['pressure']=25
        self.live[self.fourth]['free']=1900
        self.assertEqual(self.plan(),[])
        self.live[self.fourth]['free']=4000
        self.live[self.fourth]['disk']=3000
        self.assertEqual(self.plan(),[])

    def test_capacity_reserved_and_matching_holding(self):
        self.caps[self.second]['company_id']=2
        self.caps[self.third]['busy']=1
        self.live[self.fourth]={}
        self.assertEqual(self.plan(),[])

    def test_prepared_or_sent_work_and_existing_destination(self):
        self.live[self.hub]['clear'].pop(0)
        self.live[self.second]['new']=[]
        self.assertEqual([j for j,d in self.plan()],self.jobs[1:3])

    def test_budget_and_priority(self):
        self.assertEqual(self.plan(1800),[])
        self.jobs[2]['kind']='stories'
        self.jobs[1]['kind']='tg_post'
        self.assertEqual([j for j,d in self.plan(4200)],self.jobs[1:3])

    def test_recover_capacity_in_opposite_direction(self):
        self.caps[self.hub]['busy']=1
        self.caps[self.second]['busy']=3
        self.live[self.third]['running']=1
        self.live[self.fourth]['running']=1
        self.jobs[0]['hostname']=self.second
        self.assertEqual(self.plan(),[(self.jobs[0],self.hub)])

    def test_probe_rejects_nonempty_and_symlink(self):
        with tempfile.TemporaryDirectory() as loc, patch.object(probe,'HOME',Path(loc)):
            parent=Path(loc)/'hq-workspace'
            parent.mkdir()
            ref='W-000001'
            self.assertTrue(probe.empty(ref,{}))
            self.assertFalse(probe.empty(ref,{ref:{'sent':{}}}))
            self.assertFalse(probe.empty(ref,{ref:{'closed_at':'old'}}))
            (parent/ref).symlink_to(parent)
            self.assertFalse(probe.empty(ref,{}))
            ref='W-000002'
            (parent/ref).mkdir()
            (parent/ref/'.resume').touch()
            with patch.object(Path,'owner',return_value='studio'):
                self.assertFalse(probe.empty(ref,{}))


if __name__=='__main__':
    unittest.main()
