"""Offline audit of command-rate/tracking intersection at real ownership changes."""
import json,sys
import h5py,numpy as np
from b2d.control import JointLayout
from b2d.lab.core import LAB,read,write,sha
from b2d.lab.reach27.geometry import events
from .state import SP


def audit(cid):
    card=read(SP/'cards'/f'{cid}.json');root=LAB/'runs'/card['run_id'];ep=card['episodes'][0]
    ev=events(root,ep);layout=JointLayout.from_dict(read(root/f'audit/layout_episode_{ep:06d}.json'))
    ai=[layout.names.index(n) for n in layout.groups['right_arm']]
    source=next((root/'recordings').rglob('*.hdf5'))
    with h5py.File(source) as f:q=f['robot/qpos'][:];command=f['action/commanded'][:]
    rows=[]
    for event in ev:
        if event['skill_event']!='choice27_supported_takeover':continue
        t=event['tick'];error=abs(command[t-1,ai]-q[t,ai]);j=ai[int(np.argmax(error))]
        exit_event=next((e for e in ev if e['skill_event']=='choice27_capture_exit' and e['tick']>=t),None)
        independent=next((e for e in ev if e['skill_event']=='choice27_independent_command' and e['tick']==t),{})
        rows.append(dict(tick=t,joint=layout.names[j],previous_target=float(command[t-1,j]),measured_q=float(q[t,j]),
            previous_error_rad=float(error.max()),minimum_possible_error_with_004_step=float(max(error.max()-.04,0)),
            tracking_threshold_rad=.08,intersection_nonempty_necessary_condition=bool(error.max()<=.12),
            actual_command_change_rad=float(np.max(abs(command[t]-command[t-1]))),
            exit_tick=None if exit_event is None else exit_event['tick'],exit_reason=None if exit_event is None else exit_event['reason'],
            misleading_logged_tracking_rad=independent.get('tracking_rad'),logged_tracking_field_measures='hand-shape error, not right-arm following error',
            subsequent_actual=[dict(tick=k,q=float(q[k,j]),previous_target=float(command[k-1,j]),issued_target=float(command[k,j]),error=float(abs(command[k-1,j]-q[k,j]))) for k in range(t,min(t+6,len(q)))]))
    out=dict(card=cid,run_id=root.name,rows=rows,source_sha256=sha(source),
        scope='Offline legal q/issued-command analysis. max(|q-u_prev|-.04,0) is a lower bound for any next target satisfying the original rate cap. A nonempty interval is necessary, not sufficient for path, IK or grasp success. No online code or protection changed.')
    write(SP/f'{cid}_takeover_tracking_audit.json',out);return out

if __name__=='__main__':
    for cid in sys.argv[1:]:print(json.dumps(audit(cid),ensure_ascii=False))
