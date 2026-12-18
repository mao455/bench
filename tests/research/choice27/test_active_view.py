import numpy as np
from types import SimpleNamespace
from b2d.lab.choice27.active_view import confirm, BoxRecorder, envelope


def test_same_cached_observation_never_becomes_three():
    history=[]
    for tick in range(101,116):
        history,out=confirm(history,dict(center=[.4,.3,.02],observed_tick=101),tick,100,[{'current':True}])
        assert not out['accepted']
    assert len(history)==1


def test_pre_motion_and_future_observations_rejected():
    for source in [99,100,102]:
        history,out=confirm([],dict(center=[.4,.3,.02],observed_tick=source),101,100,[{'current':True}])
        assert not history and not out['accepted']


def test_distinct_current_observations_require_current_wrist_and_spread():
    history=[]
    for tick in [105,110,115]:
        history,out=confirm(history,dict(center=[.4,.3,.02],observed_tick=tick),tick,100,[])
    assert not out['accepted']
    _,out=confirm(history,None,115,100,[{'current':True}]);assert out['accepted']
    history=[]
    for tick,x in [(105,.4),(110,.45),(115,.5)]:
        history,out=confirm(history,dict(center=[x,.3,.02],observed_tick=tick),tick,100,[{'current':True}])
    assert not out['accepted'] and out['spread_m']>.015


def test_box_proxy_preserves_identity_call_count_and_reset():
    d=dict(center=np.array([.6,.1,.08]), dimensions_m=[.2,.3],rim_above_support_m=.08)
    result=(d,{'source':'RGB'});calls=[]
    raw=SimpleNamespace(box=lambda *args:(calls.append(args) or result))
    p=SimpleNamespace(t=2,event=lambda *args,**kwargs:None,box_anchor=np.array([.6,.1,.08]))
    proxy=BoxRecorder(raw,p);p.stereo_box=proxy
    for t in [2,3,4]:
        p.t=t;assert proxy.box('left','right') is result
    assert len(calls)==3 and envelope(p)['source_tick']==3
    assert np.allclose(envelope(p)['size_m'],[.38,.38,.16])
    reset=BoxRecorder(proxy,p);assert reset.original is raw and reset.samples==[]
