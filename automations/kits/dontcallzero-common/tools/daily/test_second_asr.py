import unittest

from second_asr import agrees, eligible


class SecondPass(unittest.TestCase):
    def setUp(self):
        self.line = "این همه فقط واسه یه ماهه؟"
        self.pair = dict(solo=self.line, context="نگاه کن. این همه فقط واسه یه ماهه؟ آبش جداست.")
        self.stats = dict(speaker_ok=True, bursts=[], edge=0, len=2)
        self.initial = dict(heard="این هم فرق بسیه موهه؟", sim=0.61)

    def test_exact_twice(self):
        self.assertTrue(agrees(self.line, self.pair))
        self.assertTrue(eligible(self.stats,self.initial))

    def test_no_prompted_inference(self):
        for key in ("solo","context"):
            self.assertFalse(agrees(self.line, self.pair | {key:"این همه واسه یه ماهه؟"}))
        self.assertFalse(agrees(self.line, self.pair | {"context":self.pair["context"]+" "+self.line}))
        self.assertFalse(agrees("آبش جداست",dict(solo="آبش جداست", context="آبش جداست")))

    def test_keep_acoustic_and_speaker_failures(self):
        for bad in (dict(bursts=[1.94]),dict(edge=.04),dict(len=9),dict(speaker_ok=False)):
            self.assertFalse(eligible(self.stats | bad, self.initial))
        self.assertFalse(eligible(self.stats, dict(heard="", sim=0)))
