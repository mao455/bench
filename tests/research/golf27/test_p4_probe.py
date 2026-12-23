from pathlib import Path
import importlib.util
import numpy as np
path=Path(__file__).resolve().parents[3]/'research/work/golf27/B/rep1/mesh_cartesian_v2/limited_probe.py'
spec=importlib.util.spec_from_file_location("probe",path)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
def test_closure_probe():
    groups={1:[0,1,2,3],2:[4,5,6,7],3:[8,9,10,11]}
    goal=np.zeros(20)
    goal[:12]=.24
    hand=goal.copy()
    hand[[0,4]]-=.03
    probe=m.ContactProbe()
    def f(i,q=hand,u=goal,c=.006,a=True):
        return probe.observe(i,q,u,goal,goal*0,groups,c,a)[0]
    assert [f(i) for i in range(5)]==[False]*4+[True]
    assert not f(5,c=None) and not f(6,c=.009) and not f(7,u=hand) and not f(8,a=False)
    assert not f(10)
    assert f(11)==False
    assert not any(f(i,q=goal) for i in range(12,20))
    far=hand.copy()
    far[0]=.15
    assert not any(f(i,q=far)for i in range(20,28))
