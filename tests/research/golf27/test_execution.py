import json, os, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab import core
from b2d.lab.golf27 import state


class Execution(unittest.TestCase):
    def test_timeline_marker_uses_temporary_root_and_clock(self):
        from b2d.lab.golf27 import current
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            with patch.object(current,'SP',root),patch.object(current.time,'time',return_value=123.0):
                current.mark('registered',card='fixture')
            self.assertEqual(core.lines(root/'timeline.jsonl'),[dict(event='registered',time=123.0,card='fixture')])

    def test_old_authorization_rejected_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            core.write(root/'authorization.json',dict(study='golf27',authorization_id='old',simulation_authorized=True,user_authorization='fixture'))
            before=core.sha(root/'authorization.json')
            with patch.object(state,'SP',root),patch.object(state,'SESSION_ID','old'):
                with self.assertRaisesRegex(PermissionError,'historical'):state.authorization()
            self.assertEqual(core.sha(root/'authorization.json'),before)
            self.assertEqual(len(list(root.iterdir())),1)

    def test_failed_reserved_slots_and_original_clock_remain_charged(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);now=time.time()
            receipt=dict(study='golf27',authorization_id='fixture',simulation_authorized=True,user_authorization='temporary fixture',execution_version=core.read(core.PROJECT/'configs/research/framework.lock.json')['version'],protocol_sha256=core.sha(core.PROTOCOL),max_runs=2,max_policy_steps=2380,max_wall_seconds=3600,per_run_seconds=900,workers=1,split='paired',training=0,started_at=now-1800,deadline=now+1800)
            core.write(root/'authorization.json',receipt)
            core.write(root/'batches/G001.json',dict(authorization_sha256=core.sha(root/'authorization.json'),cards=[dict(state='failed'),dict(state='canceled')]))
            with patch.object(state,'SP',root),patch.object(state,'SESSION_ID','fixture'):
                with self.assertRaises(PermissionError):state.budget(1)
                first=state.start_clock();second=state.start_clock()
                self.assertEqual(first['deadline'],second['deadline']);self.assertEqual(second['reserved_steps'],2380)

    def test_framework_missing_or_drift_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(core,'PROJECT',Path(directory)):
            with self.assertRaises(core.LabError):core.verify_framework()

    def test_card_binding_and_batch_mismatch_reject_before_launch(self):
        from b2d.lab.golf27 import runner
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            card=dict(id='G999',study='golf27',authorization_id='fixture',batch='G999',
                snapshot=str(root/'snapshot'),source_hash='sealed',binding=dict(parameters={'grasp_index':0},entry='policy.py',framework_sha256='framework'),
                parameters={'grasp_index':0},entry='policy.py',tools=dict(sha256='framework'),authorization_sha256='receipt')
            manifest=dict(schema=2,id='sealed',binding=card['binding'])
            with patch.object(state,'SESSION_ID','fixture'),patch.object(state,'verify_snapshot',return_value=manifest):
                state.verify_card(card)
                for changed in (dict(parameters={'grasp_index':1}),dict(entry='../escape.py'),dict(authorization_id='old')):
                    with self.assertRaises(core.LabError):state.verify_card(dict(card,**changed))
            core.write(root/'cards/G999.json',card);core.write(root/'batches/G999.json',dict(cards=[]))
            with patch.object(runner,'SP',root),patch.object(runner,'verify_tools'),patch.object(runner,'verify_card'),patch.object(runner,'budget',return_value={}),patch.object(runner,'constrain',return_value=dict(authorization_sha256='receipt')),patch.object(runner,'_launch') as launch:
                with self.assertRaisesRegex(core.LabError,'outside frozen batch'):runner.execute('G999')
            launch.assert_not_called()

    def test_interrupted_temporary_registration_resumes_without_new_sample(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);study=root/'study';lab=root/'lab'
            source=root/'evidence.json';core.write(source,dict(observation='fixture'))
            plan=dict(method='support',mechanism_key='support',evidence_source='evidence.json',evidence_sha256=core.sha(source),
                slots=[dict(arm='B',layout_offset=0)],chosen_plan={},abandon_if=dict(observable='load',possible_values=['absent'],alternative_method='entry',alternative_mechanism_key='entry'))
            core.write(study/'plans/plan.json',plan)
            card=dict(id='G999',study='golf27',run_id='temporary_run',episodes=[1601],candidate_hash='frozen')
            batch=dict(id='G999',cards=[card],plan_sha256=core.sha(study/'plans/plan.json'),authorization_sha256='receipt')
            core.write(study/'batches/G999.json',batch)
            original_write=core.write
            def interrupted(path,value):
                if Path(path).parent.name=='cards':raise OSError('interruption after reservation')
                return original_write(path,value)
            with patch.object(state,'SP',study),patch.object(state,'PROJECT',root),patch.object(core,'LAB',lab),patch.object(state,'authorization'),patch.object(state,'verify_tools'),patch.object(state,'verify_card'),patch.object(state,'budget',return_value=dict(authorization_sha256='receipt')):
                with patch.object(state,'write',side_effect=interrupted):
                    with self.assertRaises(OSError):state.register_plan(study/'plans/plan.json')
                state.register_plan(study/'plans/plan.json')
                state.register_plan(study/'plans/plan.json')
                with core.registry() as connection:
                    self.assertEqual(connection.execute('select count(*) from samples').fetchone()[0],1)
            self.assertEqual(len(core.lines(study/'experiments.jsonl')),1)

    def test_mode_conflict_and_foreign_module_fail_before_loading(self):
        from b2d.lab import service, runner
        with self.assertRaises(core.LabError):runner.run_plan(candidate=Path('candidate'),train='train')
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(core.LabError,'development-tree'):service.verify_service_location(directory)

    def test_one_source_two_parameter_inputs_and_frozen_loader(self):
        original=core.PROJECT
        candidate_relative='research/work/golf27/B/rep1/mesh_cartesian_v2'
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'development';root.mkdir()
            for name in (*core.FRAMEWORK_FILES,'configs/research/framework.lock.json'):
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original/name,target)
            shutil.copytree(original/candidate_relative,root/candidate_relative,ignore=shutil.ignore_patterns('__pycache__'))
            model=original/'data/dex2bench_dataset/Robots_p/ur5+wuji'
            shutil.copytree(model,root/'data/dex2bench_dataset/Robots_p/ur5+wuji')
            with patch.object(core,'PROJECT',root),patch.object(core,'PROTOCOL',root/'configs/research/protocol.yaml'),patch.object(core,'LAB',Path(directory)/'lab'),patch.object(core,'register') as register,patch.object(core.subprocess,'check_output',return_value='fixture-commit'):
                first=core.snapshot(root/candidate_relative,dict(grasp_index=0))
                second=core.snapshot(root/candidate_relative,dict(grasp_index=1))
                self.assertNotEqual(first.name,second.name)
                self.assertEqual(core.verify_snapshot(first)['files'],core.verify_snapshot(second)['files'])
                for parameters in (dict(grasp_index=-1),dict(grasp_index=True),dict(grasp_index=2),dict(unknown=1)):
                    with self.assertRaises(core.LabError):core.candidate_spec(root/candidate_relative,parameters)
                (root/candidate_relative/'controller.py').write_text('raise RuntimeError("changed development tree")')
                core.verify_snapshot(first)
            script="""import json, sys
from b2d.lab.service import load_candidate, verify_service_location
from b2d.lab.golf27.service import GolfSession
from b2d.lab.act_adapter import OfficialACT
from b2d.control import JointLayout
from unittest.mock import patch
from pathlib import Path
import numpy as np
root=Path.cwd()
verify_service_location(root)
manifest=json.loads((root/'snapshot.json').read_text())
with patch.object(OfficialACT,'__init__',side_effect=AssertionError('ACT loaded')):
    policy,source=load_candidate(root,manifest['binding']['candidate'],manifest['binding']['parameters'],manifest['id'])
assert policy.parameters==manifest['binding']['parameters']
policy.layout=JointLayout.from_dict(json.load(sys.stdin))
session=GolfSession(policy)
session.dispatch({'command':'reset'})
packet=dict(joint_action=dict(qpos=policy.layout.initial_target.copy()),language='Move balls in order.',
    observation={name:dict(rgb=np.zeros((480,640,3),np.uint8)) for name in ('cam_overhead','cam_wrist_left','cam_wrist_right','cam_stereo_left','cam_stereo_right')})
action=session.dispatch(dict(command='get_action_chunk',observation=packet))
assert action.shape==(1,len(policy.layout.names))
print(json.dumps(dict(parameters=policy.parameters,modules=len(source['loaded_modules']),rpc_shape=list(action.shape))))
"""
            layout=(original/'runs/lab/runs/20261219_225549_0bc53569/audit/layout_episode_001967.json').read_text()
            for snapshot in (first,second):
                environment=dict(os.environ,PYTHONPATH=str(snapshot),PYTHONDONTWRITEBYTECODE='1')
                result=subprocess.run([sys.executable,'-B','-c',script],cwd=snapshot,env=environment,input=layout,capture_output=True,text=True,check=True)
                self.assertGreater(json.loads(result.stdout)['modules'],20)
            binding=dict(core.verify_snapshot(first)['binding'],parameters=dict(grasp_index=1))
            with self.assertRaises(core.LabError):core.verify_snapshot(first,binding=binding)
            entry=first/candidate_relative/'controller.py';entry.chmod(0o644);entry.write_text('changed')
            with self.assertRaises(core.LabError):core.verify_snapshot(first)

    def test_snapshot_path_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);files={'../escape.py':'bad'}
            core.write(root/'snapshot.json',dict(files=files,id=core.digest(files)))
            with self.assertRaises(core.LabError):core.verify_snapshot(root)

    def test_cross_ledger_layouts_and_partial_intent_are_not_reused(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            core.write(root/'studies/old/batches/G001.json',dict(cards=[dict(split='paired',episodes=[1601,1602])]))
            with patch.object(state,'LAB',root):self.assertEqual(state.next_layout(2),[1603,1604])
