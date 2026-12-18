"""Freeze first400, unchanged normal command and actual earlier-view fork."""
import hashlib
import h5py,numpy as np
from PIL import Image
from b2d.lab.core import PROJECT,LAB,read,write,sha
from .state import SP,CANDIDATES,candidate_hash
from .identity_cutoff import equivalent


def build():
    checks=[]
    for name in ['wrist_view_v23r','rotation_view_v24']:
        prefix=[]
        for cid in ['C053','C065','C069']:
            path=SP/f'{name}_{cid}_active_view_prefix';ref=SP/f'active_view_v22_{cid}_{"active_view_prefix" if cid=="C069" else "actual_policy"}';a=np.load(path.with_suffix('.npz'))['actions'];b=np.load(ref.with_suffix('.npz'))['actions'][:400];ad=read(path.with_suffix('.json'));bd=read(ref.with_suffix('.json'));assert len(a)==400 and a.shape==b.shape and np.array_equal(a,b);assert ad['states'][:400]==bd['states'][:400]
            prefix.append(dict(card=cid,commands_exact=True,states_exact=True,ACT_calls=ad['states'][399]['act_queries'],recorded_candidate_hash=ad['candidate_hash'],source_sha256=ad['source_sha256']))
        command=read(SP/f'{name}_C109_rotation_view_proof.json');normal=read(SP/f'{name}_C065_active_view_proof.json');assert command['candidate_hash']==candidate_hash(CANDIDATES/name);assert command['cutoff_verified'];assert normal['normal_path'] and normal['first_command_error_to_live_rad']<1e-6
        if name=='wrist_view_v23r':assert command['command_difference_rad']<1e-6 and command['done']
        else:assert command['command_difference_rad']>1e-4 and command['phase']=='view_move' and not command['done']
        changed=[str(p.relative_to(CANDIDATES/name)) for p in (CANDIDATES/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts and (not (CANDIDATES/'wrist_view_v23'/p.relative_to(CANDIDATES/name)).exists() or sha(p)!=sha(CANDIDATES/'wrist_view_v23'/p.relative_to(CANDIDATES/name)))];assert set(changed)=={'geometric_capture.py','rotation_view_mode.py','candidate.yaml','PROVENANCE.md'}
        r=dict(candidate_hash=candidate_hash(CANDIDATES/name),legal_inputs_only=True,actual_offline_command_divergence=command['actual_offline_command_divergence'],first400_behavior_changed=False,prefix=prefix,first_fork=command['first_fork'],command_difference_rad=command['command_difference_rad'],normal_C065_preserved=True,changed_files=changed,prediction_source_sha256=sha(PROJECT/'b2d/lab/choice27/rotation_view.py'),scope='Real Policy.act first400, actual frozen-parent numerical command at rotation arrival and unchanged normal align command. Does not claim counterfactual physical outcome.');write(SP/f'{name}_rotation_view_divergence.json',r);checks.append(r)
    # Reconstruct the only image-derived predictor dependency, initial box,
    # from its exact saved current stereo RGB rather than trusting its numbers.
    import sys
    sys.path.insert(0,str(CANDIDATES/'rotation_view_v24'));from stereo_surface import StereoSurface
    c=read(SP/'cards/C109.json');root=LAB/'runs'/c['run_id'];e=next(x for x in read(SP/'rotation_view_v24_C109_rotation_view_proof.json')['events'] if x['skill_event']=='choice27_rotation_view_prediction');count=0
    for sample in e['box_envelope']['observations']:
        rgb={}
        for name,d in sample['raw_RGB'].items():
            im=np.asarray(Image.open(root/'audit'/d['artifact']).convert('RGB'));assert hashlib.sha256(im.tobytes()).hexdigest()==d['sha256'];rgb[name]=im
        pred,_=StereoSurface().box(rgb['cam_stereo_left'],rgb['cam_stereo_right']);assert equivalent(dict(center_m=pred['center'].tolist(),dimensions_m=pred['dimensions_m'],rim_m=pred['rim_above_support_m']),sample);assert sample['tick']<e['input_cutoff_tick'];count+=1
    with h5py.File(next((root/'recordings').rglob('*.hdf5'))) as f:assert np.array_equal(f['robot/qpos'][e['input_cutoff_tick']],e['q_measured']) and np.array_equal(f['action/commanded'][e['input_cutoff_tick']-1],e['previous_target'])
    write(SP/'S023_raw_input_proof.json',dict(status='verified',box_sources_reconstructed=count,actual_q_and_previous_command=True,future_invariance=True,source_tick=e['input_cutoff_tick'],candidate_hash=checks[-1]['candidate_hash']));return checks
if __name__=='__main__':
    for r in build():print(r['candidate_hash'],r['first_fork'],r['command_difference_rad'])
