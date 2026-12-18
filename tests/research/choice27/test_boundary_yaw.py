import numpy as np
from b2d.lab.choice27.boundary_yaw_plan import crossing_angle,plan


def test_boundary_preserves_clearance_between_coarse_samples():
    angles=np.deg2rad([-30,-60,-90,-120,-150])
    def projection(a):return -100*np.cos(a)-10*np.sin(a)
    root=crossing_angle(angles,projection)
    assert root is not None and np.deg2rad(-120)<root<np.deg2rad(-90)
    assert abs(projection(root)-40.0001)<1e-8


def test_existing_route_and_other_gates_are_preserved_without_geometry_calls():
    from types import SimpleNamespace
    p=SimpleNamespace(t=411)
    original={'selected':{'valid':'already chosen'},'reason':'first_feasible_outward_yaw'}
    assert plan(p,None,None,None,None,None,original,25)['reason']=='preserve_original_selected_route'
    original={'selected':None,'reason':'missing_legal_box_hypothesis'}
    assert plan(p,None,None,None,None,None,original,25)['reason']=='original_gate_not_search_exhaustion'
