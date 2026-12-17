"""Layout and common-prefix audit; mismatches never upgraded to causal evidence."""
from b2d.lab.core import *
from .state import SP
from .report import build,events,split_events
import h5py,numpy as np,csv

def compare(a,b,fork_a=None,fork_b=None):
    ra=LAB/'runs'/a['run'];rb=LAB/'runs'/b['run'];ep=a['episode']
    row=dict(episode=ep,split=a['split'],A=a['version'],B=b['version'],run_A=a['run'],run_B=b['run'],Q1_result='unknown',layout_settings_match=None,fork_A=fork_a,fork_B=fork_b,prefix_samples=0,qmax_rad=None,commandmax_rad=None,prefix_comparable=None,scope='missing evidence; individual attempts retained',missing_evidence='')
    required=[ra/'manifest.json',rb/'manifest.json',ra/'audit/summary.json',rb/'audit/summary.json']
    missing=[str(p.relative_to(LAB)) for p in required if not p.exists()]
    if missing:row['missing_evidence']=';'.join(missing);return row
    ma,mb,sa,sb=map(read,required)
    aa=next((e for e in sa['episodes'] if e['episode']==ep),None);bb=next((e for e in sb['episodes'] if e['episode']==ep),None)
    if aa is None or bb is None:row['missing_evidence']='episode missing in audit summary';return row
    same=all(ma['plan'].get(k)==mb['plan'].get(k) for k in ('policy_steps','channel','namespace')) and a['split']==b['split'] and a['episode']==b['episode'] and aa['layout_fingerprint']==bb['layout_fingerprint']
    row['layout_settings_match']=bool(same)
    fa=next((ra/'recordings').rglob(f'episode_{ep:06d}.hdf5'),None);fb=next((rb/'recordings').rglob(f'episode_{ep:06d}.hdf5'),None)
    if fa is None or fb is None:row['missing_evidence']='original recording absent';return row
    n=1 if fork_a is None or fork_b is None else max(1,min(fork_a,fork_b))
    with h5py.File(fa) as x,h5py.File(fb) as y:
        available=min(len(x['robot/qpos']),len(y['robot/qpos']),len(x['action/commanded']),len(y['action/commanded']))
        if available<n:row['missing_evidence']='recording shorter than prospective prefix';return row
        q=float(np.max(abs(x['robot/qpos'][:n]-y['robot/qpos'][:n])));u=float(np.max(abs(x['action/commanded'][:n]-y['action/commanded'][:n])))
    known=a['Q1'] in ('pass','fail') and b['Q1'] in ('pass','fail');result='unknown' if not known else ('both_pass' if a['Q1']==b['Q1']=='pass' else 'both_fail' if a['Q1']==b['Q1']=='fail' else 'A_only' if a['Q1']=='pass' else 'B_only')
    comparable=None if fork_a is None or fork_b is None else bool(same and q<=.03 and u<=.03 and abs(fork_a-fork_b)<=2)
    row.update(Q1_result=result,prefix_samples=n,qmax_rad=q,commandmax_rad=u,prefix_comparable=comparable,scope='layout engineering comparison; causal only when shared trigger/history verified')
    return row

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
