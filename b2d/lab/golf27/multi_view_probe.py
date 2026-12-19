"""Apply the production cross-view gate before joining any offline labels."""
import sys,numpy as np
from b2d.lab.core import PROJECT,LAB,read,write,sha
from .state import SP

def main():
    root=PROJECT/'research/work/golf27/B/rep1/mesh_capture_v1';sys.path.insert(0,str(root));from multi_view_gate import select
    stereo_path=SP/'action_calibrated_v2_probe.json';wrist_path=SP/'wrist_support_probe.json';stereo=read(stereo_path)['rows'];wrist={(r['card'],r['tick']):r for r in read(wrist_path)['rows'] if 'tick' in r};spec=SP/'evidence/multi_view_spec.json';value=dict(stereo_sha256=sha(stereo_path),wrist_sha256=sha(wrist_path),gate_sha256=sha(root/'multi_view_gate.py'),threshold_m=.018,selection='all original140 slots; all current hypotheses, no outcome/error filtering',scope='independent view pixels but shared table/support calibration; not independent error assumptions')
    if spec.exists() and read(spec)!=value:raise ValueError('Cross-view spec drift')
    if not spec.exists():write(spec,value)
    rows=[]
    for s in stereo:
        cid=s['card']
        if 'tick' not in s:rows.append(dict(card=cid,status='not_reached',query_offset=s['query_offset']));continue
        t=s['tick'];w=wrist[(cid,t)];d,report=select(s.get('candidates',[]),w.get('hypotheses',[]),t,t,t);row=dict(card=cid,tick=t,status='observed' if d else 'unknown',detection=d,report=report)
        if d:
            card=read(SP/'cards'/f'{cid}.json');labels=np.load(SP/'signals'/f'{card["run_id"]}_{card["episodes"][0]}.npz');row['offline_error_m']=float(np.linalg.norm(np.array(d['center'])-labels['C'][t,1]));print(cid,t,round(row['offline_error_m']*1000,1),flush=True)
        rows.append(row)
    observed=[r for r in rows if r['status']=='observed'];result=dict(spec_sha256=sha(spec),rows=rows,observed_rows=len(observed),observed_cards=len({r['card'] for r in observed}),over18mm=sum(r['offline_error_m']>.018 for r in observed),simulation_calls=0,scope='development coverage and error check; no independent validation or task success')
    write(SP/'multi_view_probe.json',result);print({k:v for k,v in result.items() if k!='rows'},flush=True)
if __name__=='__main__':main()
