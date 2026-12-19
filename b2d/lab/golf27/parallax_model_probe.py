"""Prospective alternative geometry on all existing proposal snapshots."""
import sys
from b2d.lab.core import PROJECT,read,write,sha
from .state import SP

def main():
    sys.path.insert(0,str(PROJECT/'research/work/golf27/B/rep1/act_entry_tracking_v1'));root=PROJECT/'research/work/golf27/B/rep1/calibrated_golf_observer_v1';sys.path.insert(0,str(root));from parallax_models import compare
    sources=[SP/'observer_coverage.json',SP/'observer_independent_probe.json'];rows=[]
    spec=SP/'evidence/parallax_model_spec.json';value=dict(sources={p.name:sha(p) for p in sources},function_sha256=sha(root/'parallax_models.py'),primary_pixel_error=1.,sensitivity_pixel_error=2.,prediction='a flat-pattern candidate supports the zero-height alternative; a raised ball separates from it',scope='all28 now development data; no fresh validation claim')
    if spec.exists() and read(spec)!=value:raise ValueError('Model comparison spec changed')
    if not spec.exists():write(spec,value)
    for source in sources:
        for row in read(source)['rows']:
            for index,candidate in enumerate(row['candidates']):
                report=compare(candidate,row['report'],1.);perturbed=compare(candidate,row['report'],2.)
                rows.append(dict(card=row['card'],tick=row['tick'],candidate_index=index,primary=report,perturbed=perturbed,offline_error_m=row['offline_errors_m'][index]))
    for error in [1.,2.]:
        key='primary' if error==1 else 'perturbed';kept=[r for r in rows if r[key]['domain']=='sphere_separated_from_flat'];print('pixel_error',error,'kept',len(kept),'cards',len({r['card'] for r in kept}),'over18mm',[(r['card'],r['tick'],round(r['offline_error_m']*1000,1)) for r in kept if r['offline_error_m']>.018],flush=True)
    for row in rows:
        if row['card']=='G028' and row['tick']==79:print('independent counterexample now development',row,flush=True)
    write(SP/'parallax_model_probe.json',dict(spec_sha256=sha(spec),rows=rows,simulation_calls=0))

if __name__=='__main__':main()
