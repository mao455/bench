"""A single optional-preshape ablation; every inherited hard protection is retained."""
import numpy as np

def choose(layout,geometry,measured,last,nominal,shaped,enabled=True):
    # No privileged state, object label, episode, future frame, contact or evaluation input.
    nominal=np.asarray(nominal);shaped=np.asarray(shaped);last=np.asarray(last);measured=np.asarray(measured)
    report=dict(arrived=bool(enabled),changed=False,decision='retain_parent',extra_ACT_calls=0)
    if not enabled:return shaped.copy(),report
    allowed={layout.names.index(f'right_finger{k}_joint{j}') for k in range(2,6) for j in [3,4]}
    changed=set(np.flatnonzero(abs(nominal-shaped)>1e-7).tolist())
    if not changed:return shaped.copy(),dict(report,decision='already_equal')
    if not changed<=allowed:return shaped.copy(),dict(report,decision='unexpected_non_distal_change')
    limits=np.full(len(nominal),.08)
    for group in ['left_arm','right_arm']:
        for name in layout.groups[group]:limits[layout.names.index(name)]=.04
    valid=np.isfinite(nominal).all() and np.all(nominal>=layout.lower) and np.all(nominal<=layout.upper) and np.all(abs(nominal-last)<=limits+2e-6)
    if not valid:return shaped.copy(),dict(report,decision='nominal_bound_or_slew_rejected')
    # The frozen production path checker is passed explicitly by the caller below.
    return nominal.copy(),dict(report,changed=True,decision='ablate_optional_distal_shape_after_inherited_bounds',requires_path_check=True)


def boundary(p,obs,nominal,shaped,enabled=True):
    from tracking_guard import checked
    candidate,report=choose(p.layout,p.routes.geometry,obs.q,p.last_target,nominal,shaped,enabled)
    if report['changed']:
        valid,bad,samples=checked(p.routes.geometry,p.layout.names,np.asarray(obs.q),candidate)
        report.update(path_valid=valid,path_samples=samples,blocking_pairs=bad)
        if not valid:candidate=np.asarray(shaped).copy();report.update(changed=False,decision='retain_parent_path_protection')
    return candidate,report
