"""Method-owned final commands and ensuing measured motion, distinct from parent."""
import numpy as np
from b2d.lab.core import LAB,lines
from b2d.lab.reach27.geometry import events
from .state import SP
from .ownership_review import segment_telemetry
from .decisions import sustained_first


def telemetry(c,r):
    run=LAB/'runs'/c['run_id'];ev=events(run,c['episodes'][0]);layers=lines(run/'audit/attempt27_layers.jsonl');by={e['tick']:e for e in layers};owned=segment_telemetry(ev,layers);first=owned['first_command_tick'];fault=r.get('joint60_data',{}).get('first_formal');motion=None;joints=[];series=SP/'series'/f'golf27_{c["id"]}.npz'
    if first is not None and series.exists():
        event=next(e for e in ev if e['skill_event']=='mesh27_control' and e['tick']==first and e.get('parent_command') is not None);delta=np.array(event['candidate_command'])-event['parent_command'];idx=np.flatnonzero(abs(delta)>1e-7);joints=[by[first]['names'][i] for i in idx];q=np.load(series)['q60'];start=3*first
        if len(idx) and start<len(q):
            response=(q[start:,idx]-np.array(by[first]['q'])[idx])*np.sign(delta[idx]);onset=sustained_first((response>.03).any(1),3);motion=None if onset is None else start+onset
    return dict(**owned,first_failure=fault,lead_physics_steps=None if first is None or fault is None else fault['physics_step']-3*first,motion_onset_step=motion,motion_before_first_fault=None if fault is None else motion is not None and motion+6<=fault['physics_step'],changed_joints=joints,predictions=owned['domain_status'],domain_events=sum(owned['domain_status'].values()),post_guard_declines=sum(e.get('status')=='aborted' for e in ev if e['skill_event']=='mesh27_control'),changed_commands_kind='verified first counterfactual command lower bound; subsequent ownership recorded separately',motion_scope='within-run directional response, not same-state causal A/B dynamics')
