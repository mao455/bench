"""Layout and common-prefix audit; mismatches never upgraded to causal evidence."""
from b2d.lab.core import *
from .state import SP
from .report import build,events,split_events
import h5py,numpy as np,csv

def compare(a,b,fork_a=None,fork_b=None):
    ra=LAB/'runs'/a['run'];rb=LAB/'runs'/b['run'];ma=read(ra/'manifest.json');mb=read(rb/'manifest.json');ep=a['episode']
    same=all(ma['plan'].get(k)==mb['plan'].get(k) for k in ('policy_steps','channel','namespace')) and a['split']==b['split'] and a['episode']==b['episode']
    aa=next(e for e in read(ra/'audit/summary.json')['episodes'] if e['episode']==ep);bb=next(e for e in read(rb/'audit/summary.json')['episodes'] if e['episode']==ep)
    same=same and aa['layout_fingerprint']==bb['layout_fingerprint']
    n=1 if fork_a is None or fork_b is None else max(1,min(fork_a,fork_b))
    with h5py.File(next((ra/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as x,h5py.File(next((rb/'recordings').rglob(f'episode_{ep:06d}.hdf5'))) as y:
        q=float(np.max(abs(x['robot/qpos'][:n]-y['robot/qpos'][:n])));u=float(np.max(abs(x['action/commanded'][:n]-y['action/commanded'][:n])))
    known=a['Q1'] in ('pass','fail') and b['Q1'] in ('pass','fail');result='unknown' if not known else ('both_pass' if a['Q1']==b['Q1']=='pass' else 'both_fail' if a['Q1']==b['Q1']=='fail' else 'A_only' if a['Q1']=='pass' else 'B_only')
    comparable=None if fork_a is None or fork_b is None else bool(same and q<=.03 and u<=.03 and abs(fork_a-fork_b)<=2)
    return dict(episode=ep,split=a['split'],A=a['version'],B=b['version'],run_A=a['run'],run_B=b['run'],Q1_result=result,layout_settings_match=bool(same),fork_A=fork_a,fork_B=fork_b,prefix_samples=n,qmax_rad=q,commandmax_rad=u,prefix_comparable=comparable,scope='layout engineering comparison; causal only when shared trigger/history verified')

def main():
    rows=build();pairs=[]
    for i,a in enumerate(rows):
        for b in rows[i+1:]:
            if (a['split'],a['episode'])!=(b['split'],b['episode']) or a['run']==b['run']:continue
            forks=[None,None]
            if {a['version'],b['version']}=={'independent_v4','slowcarry_v5'}:
                for j,r in enumerate((a,b)):
                    ev=events(LAB/'runs'/r['run']);forks[j]=next((v['tick'] for v in ev if v.get('next_mode')=='test_lift'),None)
            pairs.append(compare(a,b,*forks))
    write(SP/'pairs.json',pairs)
    if pairs:
        with (SP/'pairs.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=pairs[0]);w.writeheader();w.writerows(pairs)
    print(json.dumps(pairs,ensure_ascii=False))
if __name__=='__main__':main()
