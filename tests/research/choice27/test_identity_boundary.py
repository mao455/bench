import numpy as np
from b2d.lab.choice27.identity_boundary import comparison,proposals


def test_ambiguous_identity_is_not_success_certificate():
    old={'center':[0.,0.,0.]};new={'center':[.2,0.,0.]}
    r=comparison(old,new)
    assert r['condition']=='disagree' and r['center_difference_mm']==200.
    assert not r['identity_certified'] and r['G_forecast'] is None
    assert comparison(dict(old,future_score=True,future_object=[99]*3),new)==r
    assert comparison(old,{'center':[.001,0.,0.]})['condition']=='agree'


def test_missing_observation_preserves_uncertainty():
    assert comparison(None,None)['condition']=='both_missing'
    assert comparison({'center':[0,0,0]},None)['condition']=='old_only'
    assert comparison(None,{'center':[0,0,0]})['condition']=='shape_only'
    assert proposals(np.full((480,640,3),150,dtype=np.uint8))==[]
