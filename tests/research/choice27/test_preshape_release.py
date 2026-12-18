import importlib.util
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from b2d.lab.choice27.state import CANDIDATES

class ReleaseGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory=CANDIDATES/'distal_preshape_v8'
        sys.path.insert(0,str(directory))
        spec=importlib.util.spec_from_file_location('tested_preshape',directory/'preshape.py')
        cls.module=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.module)
        sys.path.pop(0)

    def exercise(self, valid):
        names=[f'right_finger{k}_joint{j}' for k in range(2,6) for j in [1,3,4]]+[f'arm{i}' for i in range(6)]
        raw=np.full(len(names),.5);nominal=raw.copy();last=raw-.01
        for k in range(2,6):raw[names.index(f'right_finger{k}_joint1')]=1.
        recorded=[]
        p=SimpleNamespace(layout=SimpleNamespace(names=names,groups={'right_arm':names[-6:]}),t=501,
                          routes=SimpleNamespace(geometry=object()),last_target=last,
                          event=lambda *args,**kwargs:recorded.append((args,kwargs)))
        shape=self.module.Preshape();shape.started=True;shape.releasing=True;shape.initial=1.;shape.peak=1.5;shape.closed_seen=True
        with patch.object(self.module,'cavity',return_value=np.zeros(3)),patch.object(self.module,'checked',return_value=(valid,[],3)) as guard:
            result=shape.step(p,SimpleNamespace(q=last),nominal,raw)
        self.assertEqual(guard.call_count,1)
        return shape,result,nominal,recorded

    def test_last_release_step_still_checks_path(self):
        shape,result,nominal,events=self.exercise(False)
        self.assertFalse(shape.finished)
        np.testing.assert_array_equal(result,nominal)
        self.assertFalse(any(e[0][0]=='choice27_preshape_finished' for e in events))

    def test_checked_release_can_finish(self):
        shape,_,_,events=self.exercise(True)
        self.assertTrue(shape.finished)
        self.assertTrue(any(e[0][0]=='choice27_preshape_finished' for e in events))

if __name__=='__main__':unittest.main()
