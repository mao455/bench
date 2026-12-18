"""Additional 60Hz diagnostics; historical J400/Jfull scoring stays unchanged."""
import sys,numpy as np
from b2d.lab.core import LAB,read,write,lines
from .signals import SP,blocks

def audit(run,ep):
 layout=read(run/f'audit/layout_episode_{ep:06d}.json');trace=lines(run/'audit/action_trace.jsonl')
 if not trace:return dict(status='unknown',reason='physical_step_trace_missing',historical_scores_unchanged=True)
 q=np.array([r['qpos_post_step'] for r in trace]);command=np.array([r['full_target'] for r in trace]);ex=np.maximum(np.maximum(np.asarray(layout['lower'])-q,q-np.asarray(layout['upper'])),0);rows=[]
 for j,name in enumerate(layout['active_joint_names']):
  spans=blocks(ex[:,j]>1e-4);diagnostic=blocks(ex[:,j]>.005)
  if not spans:continue
  peak=int(np.argmax(ex[:,j]));rows.append(dict(joint=name,first_step=spans[0][0],peak_step=peak,peak_excess_rad=float(ex[peak,j]),peak_q_rad=float(q[peak,j]),command_rad=float(command[peak,j]),lower_rad=layout['lower'][j],upper_rad=layout['upper'][j],outside_spans=spans,diagnostic_spans=diagnostic,total_outside_seconds=sum(b-a for a,b in spans)/60))
 result=dict(status='fail' if rows else 'pass_on_available_steps',steps=len(q),max_excess_rad=float(ex.max()),joints=rows,historical_scores_unchanged=True,scope='additional measured60Hz poststep evidence; 1e-4 numerical conformance and0.005 diagnostic bands separate')
 write(SP/'physics60'/f'{run.name}_{ep}.json',result);return result
if __name__=='__main__':
 for cid in sys.argv[1:]:
  c=read(SP/'cards'/f'{cid}.json');result=audit(LAB/'runs'/c['run_id'],c['episodes'][0]);print(cid,{k:v for k,v in result.items() if k!='joints'})
