"""Check saved native action/camera evidence without rerunning physics."""
import json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
reports=[]
for status_file in sorted((ROOT/'runs').glob('*/status.json')):
 run=status_file.parent
 if not (run/'commands.json').exists():continue
 status=json.loads(status_file.read_text())
 if status['state']!='completed':continue
 layout=json.loads((run/'audit/layout.json').read_text())
 rows=[json.loads(x) for x in (run/'audit/action_trace.jsonl').read_text().splitlines()]
 raw=np.asarray([r['raw_action'] for r in rows],np.float32);full=np.asarray([r['full_target'] for r in rows],np.float32)
 predicted=np.zeros_like(full);predicted[:,layout['active_indices']]=raw
 for dest,source,mult,offset in layout['mimic_rules']:predicted[:,dest]=predicted[:,source]*mult+offset
 error=float(np.abs(predicted-full).max())
 assert error<1e-6,(run,error)
 assert [r['physics_step'] for r in rows]==list(range(len(rows)))
 camera=[json.loads(x) for x in (run/'audit/camera_trace.jsonl').read_text().splitlines()]
 required=['cam_overhead','cam_stereo_left','cam_stereo_right','cam_wrist_left','cam_wrist_right']
 missing={c:sum(c not in r['source_frames'] or not r['source_frames'][c]['present'] for r in camera) for c in required}
 black={c:sum(bool(r['source_frames'].get(c,{}).get('black',True)) for r in camera) for c in required}
 assert not any(missing.values()),(run,missing)
 assert not any(black.values()),(run,black)
 q=np.asarray([r['qpos_post_step'] for r in rows])
 report={'run':str(run),'physics_steps':len(rows),'camera_samples':len(camera),'model_queries':rows[-1]['policy_queries'],'final_queue_length':rows[-1]['queued_actions'],'expansion_target_max_error':error,'action_change_max':float(np.ptp(raw,axis=0).max()),'measured_joint_change_max':float(np.ptp(q,axis=0).max()),'missing_frames':missing,'black_frames':black,'passed':True}
 reports.append(report)
assert len(reports)==7,len(reports)
out=ROOT/'runs/setup_20261214/native_trace_verification.json';out.write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps([{'run':Path(x['run']).name,'steps':x['physics_steps'],'queries':x['model_queries'],'expand_error':x['expansion_target_max_error'],'action_change':x['action_change_max']} for x in reports],indent=2))
