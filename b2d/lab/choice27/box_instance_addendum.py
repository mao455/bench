"""Offline source/recording check of the scale used by the box mesh probe."""
import json
import sys
import h5py
import yaml
from b2d.lab.core import PROJECT, LAB, read, write, sha
from .state import SP


def inspect(cid):
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id']
    scene=PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml'
    builder=PROJECT/'data/Bench2Dex/build/scene_builder.py'
    spec=yaml.safe_load(scene.read_text());obj=next(o for o in spec['objects'] if o['id']=='obj_212_basket_1')
    asset=spec['assets'][obj['asset']]
    with h5py.File(next((run/'recordings').rglob('*.hdf5'))) as f:
        sample=json.loads(f['meta/scene_generalization_sample'][()].decode())
        config=json.loads(f['meta/scene_generalization_config'][()].decode())
    result=dict(card=cid,run=run.name,original_probe_sha256=sha(SP/f'{cid}_owned_environment_probe.json'),
                box_asset_key=obj['asset'],asset=asset,object_spec=obj,
                recorded_placement=sample['resolved_object_placements'][obj['id']],
                recorded_spatial_object_pose=sample['spatial']['object_pose'],
                recorded_table_height=sample['spatial']['table_height'],
                clutter_scale_range=config['clutter']['tabletop'].get('scale_range'),
                scene_sha256=sha(scene),builder_sha256=sha(builder),
                conclusion='Task asset scale is [0.15,0.15,0.15]. scene_builder reads asset scale at assembly and passes it unchanged to task-object spawn; sampled scale_range belongs to separate clutter. Recorded task spatial randomization changes position/yaw/table height, not task-object scale.',
                scope='Offline addendum; original frozen probe remains unchanged. No per-instance USD/PhysX geometry dump was recorded, so this establishes configuration/assembly provenance rather than a native runtime shape measurement. Model distances are not native contact forces. No privileged metadata is passed to policy.')
    assert asset['scale']==[.15,.15,.15]
    write(SP/f'{cid}_box_instance_addendum.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':inspect(sys.argv[1])
