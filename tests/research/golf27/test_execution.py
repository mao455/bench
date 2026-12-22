import contextlib, json, os, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from b2d.lab import core
from b2d.lab.golf27 import state, stop_policy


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
        from b2d.lab.golf27 import review
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);study=root/'study';lab=root/'lab'
            source=root/'evidence.json';core.write(source,dict(observation='fixture'))
            candidate=root/'research/work/candidate';candidate.mkdir(parents=True)
            plan=dict(method='support',mechanism_key='support',evidence_source='evidence.json',evidence_sha256=core.sha(source),
                slots=[dict(arm='B',layout_offset=0)],chosen_plan='support',
                candidates=dict(B=dict(path='research/work/candidate',sha256=state.candidate_hash(candidate),parameters=dict(grasp_index=0))),
                abandon_if=dict(observable='load',possible_values=['absent'],alternative_method='entry',alternative_mechanism_key='entry'))
            core.write(study/'plans/plan.json',plan)
            now=time.time()
            receipt=dict(max_runs=2,max_policy_steps=2380,max_wall_seconds=3600,per_run_seconds=900,started_at=now,deadline=now+3600)
            core.write(study/'authorization.json',receipt)
            binding=dict(parameters=dict(grasp_index=0),entry='controller.py')
            original_write=core.write
            def interrupted(path,value):
                original_write(path,value)
                if Path(path).parent.name=='batches':raise OSError('interruption after batch')
            with contextlib.ExitStack() as stack:
                for module,name,value in ((state,'SP',study),(stop_policy,'SP',study),(state,'LEGACY_SP',study),(state,'PROJECT',root),(state,'LAB',lab),(core,'LAB',lab)):
                    stack.enter_context(patch.object(module,name,value))
                stack.enter_context(patch.object(review,'SP',study))
                stack.enter_context(patch('b2d.lab.golf27.current.mark'))
                stack.enter_context(patch.object(state,'authorization',return_value=receipt))
                stack.enter_context(patch.object(state,'verify_tools',return_value={}))
                stack.enter_context(patch.object(state,'verify_card'))
                stack.enter_context(patch.object(state,'snapshot',return_value=root/'snapshot'))
                stack.enter_context(patch.object(state,'verify_snapshot',return_value=dict(binding=binding)))
                missing=dict(plan);missing.pop('chosen_plan')
                core.write(study/'plans/missing.json',missing)
                with self.assertRaises(core.LabError):state.register_plan(study/'plans/missing.json')
                self.assertFalse((study/'batches').exists())
                with patch.object(state,'write',side_effect=interrupted):
                    with self.assertRaises(OSError):state.register_plan(study/'plans/plan.json')
                self.assertEqual(state.budget()['reserved_runs'],1)
                self.assertEqual(state.next_numbers(),(2,2))
                core.write(study/'plans/other.json',dict(plan,chosen_plan='different'))
                with self.assertRaisesRegex(core.LabError,'existing batch'):state.register_plan(study/'plans/other.json')
                def after_reservation(path,value):
                    if Path(path).parent.name=='cards':raise OSError('interruption after reservation')
                    original_write(path,value)
                with patch.object(state,'write',side_effect=after_reservation):
                    with self.assertRaises(OSError):state.register_plan(study/'plans/plan.json')
                first=state.register_plan(study/'plans/plan.json')
                second=state.register_plan(study/'plans/plan.json')
                self.assertEqual(first,second)
                self.assertEqual(state.budget()['reserved_steps'],1190)
                with core.registry() as connection:
                    self.assertEqual(connection.execute('select count(*) from samples').fetchone()[0],1)
                self.assertEqual(len(core.lines(lab/'events.jsonl')),1)
            self.assertEqual(len(core.lines(study/'experiments.jsonl')),1)

    def test_mode_conflict_and_foreign_module_fail_before_loading(self):
        from b2d.lab import service, runner
        with self.assertRaises(core.LabError):runner.run_plan(candidate=Path('candidate'),train='train')
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(core.LabError,'development-tree'):service.verify_service_location(directory)

    def test_diagnostic_replay_is_new_charge_with_immutable_authorized_source(self):
        from b2d.lab.golf27 import review
        with tempfile.TemporaryDirectory() as directory,contextlib.ExitStack() as stack:
            root=Path(directory);lab=root/'lab';legacy=lab/'studies/golf27';study=legacy/'sessions/current'
            for module,name,value in ((state,'PROJECT',root),(state,'LAB',lab),(core,'LAB',lab),(state,'SP',study),
                (state,'LEGACY_SP',legacy),(state,'SESSION_ID','current'),(stop_policy,'SP',study),(review,'SP',study)):
                stack.enter_context(patch.object(module,name,value))
            snapshot=lab/'artifacts/original';core.write(snapshot/'policy.json',dict(legal=True))
            files={'policy.json':core.sha(snapshot/'policy.json')};source_hash=core.digest(files)
            core.write(snapshot/'snapshot.json',dict(id=source_hash,files=files))
            old=dict(id='G080',study='golf27',split='paired',episodes=[1601],authorization_id='old',run_id='original',snapshot=str(snapshot),source_hash=source_hash)
            path=legacy/'sessions/old/cards/G080.json';core.write(path,old)
            core.append(legacy/'sessions/old/experiments.jsonl',old)
            core.reserve('golf27','27','paired',[1601],'B','original','original')
            core.write(lab/'runs/original/manifest.json',dict(study='golf27',task='27',source_hash=source_hash,plan=dict(channel='full',expected_seeds=[202701600])))
            reference=dict(path=str(path.relative_to(root)),sha256=core.sha(path))
            receipt=dict(max_runs=2,max_policy_steps=2380,max_wall_seconds=3600,per_run_seconds=900,started_at=time.time(),deadline=time.time()+3600,diagnostic_sources=[reference])
            core.write(study/'authorization.json',receipt)
            stack.enter_context(patch.object(state,'authorization',return_value=receipt))
            self.assertEqual(state.diagnostic_source(reference)[0],old)
            with self.assertRaises(core.LabError):state.diagnostic_source(dict(reference,sha256='changed'))
            original_hash=core.sha(path)
            core.write(path,dict(old,episodes=[2001]))
            with self.assertRaisesRegex(core.LabError,'card changed'):state.diagnostic_source(reference)
            core.write(path,old);self.assertEqual(core.sha(path),original_hash)
            candidate=root/'research/work/current';candidate.mkdir(parents=True)
            evidence=root/'evidence.json';core.write(evidence,dict(observation='diagnostic'))
            plan=dict(chosen_plan='test entry',mechanism_key='entry',evidence_source='evidence.json',evidence_sha256=core.sha(evidence),
                slots=[dict(arm='B',layout_offset=0,diagnostic_source=reference)],candidates=dict(B=dict(path='research/work/current',sha256=state.candidate_hash(candidate))),
                abandon_if=dict(observable='arrival',possible_values=['absent'],alternative_method='view',alternative_mechanism_key='view'))
            plan_path=study/'plans/replay.json';core.write(plan_path,plan)
            stack.enter_context(patch.object(state,'verify_tools',return_value={}))
            stack.enter_context(patch.object(state,'snapshot',return_value=snapshot))
            stack.enter_context(patch.object(state,'verify_card'))
            original_verify=core.verify_snapshot
            stack.enter_context(patch.object(state,'verify_snapshot',side_effect=lambda path:dict(original_verify(path),binding=dict(parameters={},entry='policy.py'))))
            stack.enter_context(patch('b2d.lab.golf27.current.mark'))
            stack.enter_context(patch.object(state,'next_layout',side_effect=AssertionError('fresh layout allocator used')))
            original_write=core.write
            def interrupted(destination,value):
                original_write(destination,value)
                if Path(destination).parent.name=='batches':raise OSError('after reservation boundary')
            with patch.object(state,'write',side_effect=interrupted):
                with self.assertRaises(OSError):state.register_plan(plan_path)
            self.assertEqual(state.budget()['reserved_steps'],1190)
            first=state.register_plan(plan_path)
            self.assertEqual(first,state.register_plan(plan_path))
            card=first['cards'][0]
            self.assertEqual(card['parent'],'original');self.assertEqual(card['evaluation_scope'],'diagnostic_replay')
            with core.registry() as connection:
                rows=connection.execute('select run from samples order by rowid').fetchall()
            self.assertEqual(rows,[('original',),(card['run_id'],)])
            self.assertEqual(core.sha(path),original_hash)

    def test_resume_repairs_score_audit_and_review_history_once(self):
        from b2d.lab.golf27 import auto, review, audit, segment_analysis, runner
        for interruption in ('score','review','audit_error'):
            with self.subTest(interruption=interruption),tempfile.TemporaryDirectory() as directory,contextlib.ExitStack() as stack:
                root=Path(directory);study=root/'study';lab=root/'lab';study.mkdir();lab.mkdir()
                card=dict(id='G001',study='golf27',batch='G001',arm='B',run_id='fixture',episodes=[1601],binding={'fixture':True},source_hash='source',parameters=dict(grasp_index=0))
                score=dict(card_id=card['id'],run_id=card['run_id'],episode=1601,native=None)
                record=dict(card=card['id'],run=card['run_id'],layout=1601,score=score,status='truncated')
                batch=dict(id='G001',cards=[card],plan=dict(mechanism_key='support',target_arm='B'))
                core.write(study/'cards/G001.json',card);core.write(study/'batches/G001.json',batch)
                core.append(study/'experiments.jsonl',card);core.append(study/'results.jsonl',score)
                def audit_fixture(row):
                    if interruption=='audit_error':raise ValueError('missing evidence')
                    core.write(study/'records/golf27_G001.json',record)
                    return record
                for module in (auto,review,state,audit,segment_analysis,runner):
                    stack.enter_context(patch.object(module,'SP',study))
                    if hasattr(module,'LAB'):stack.enter_context(patch.object(module,'LAB',lab))
                    if hasattr(module,'PROJECT'):stack.enter_context(patch.object(module,'PROJECT',root))
                stack.enter_context(patch('b2d.lab.golf27.current.mark'))
                stack.enter_context(patch.object(auto,'mark'))
                stack.enter_context(patch.object(auto,'authorization'))
                stack.enter_context(patch.object(auto,'budget',return_value={}))
                stack.enter_context(patch.object(auto,'constrain',return_value=dict(remaining_wall_s=0,per_run_seconds=900)))
                stack.enter_context(patch.object(auto,'worker_free',return_value=True))
                stack.enter_context(patch.object(auto,'live_pids',return_value=[]))
                stack.enter_context(patch.object(review,'live_pids',return_value=[]))
                audit_call=stack.enter_context(patch.object(audit,'audit_record',side_effect=audit_fixture))
                dispatch=stack.enter_context(patch.object(runner,'execute',side_effect=AssertionError('dispatch forbidden')))
                if interruption=='review':
                    with patch.object(state,'record_history',side_effect=OSError('after review write')):
                        with self.assertRaises(OSError):review.harvest(card['id'])
                    review_hash=core.sha(study/'batch_reviews/G001.json')
                score_hash=core.sha(study/'results.jsonl')
                for repeat in range(2):auto.resume()
                dispatch.assert_not_called();self.assertEqual(audit_call.call_count,1)
                self.assertEqual(core.sha(study/'results.jsonl'),score_hash)
                self.assertEqual(len(list((study/'auto_history').glob('*.json'))),1)
                self.assertEqual(core.read(study/'batch_reviews/G001.json')['next_experiment']['action'],'resolve_unknown_offline')
                if interruption=='review':self.assertEqual(core.sha(study/'batch_reviews/G001.json'),review_hash)
                if interruption=='audit_error':self.assertEqual(core.read(study/'records/golf27_G001.json')['status'],'audit_error')
                history_hash=core.sha(study/'auto_history/G001.json')
                core.write(study/'records/golf27_G001.json',dict(record,run='different'))
                with self.assertRaises(core.LabError):review.harvest(card['id'])
                self.assertEqual(core.sha(study/'auto_history/G001.json'),history_hash)

    def test_predecessor_history_repaired_before_later_dispatch_or_admission(self):
        from b2d.lab.golf27 import auto, review, runner, segment_analysis
        for entrypoint in ('resume','register'):
            with self.subTest(entrypoint=entrypoint),tempfile.TemporaryDirectory() as directory,contextlib.ExitStack() as stack:
                root=Path(directory);study=root/'study';lab=root/'lab';study.mkdir();lab.mkdir()
                first=dict(id='G001',study='golf27',batch='G001',arm='B',run_id='first',episodes=[1601],binding={'fixture':True},source_hash='source',parameters=dict(grasp_index=0))
                second=dict(first,id='G002',batch='G002',run_id='second',episodes=[1602])
                for module in (auto,review,state,segment_analysis,runner):
                    stack.enter_context(patch.object(module,'SP',study))
                    if hasattr(module,'LAB'):stack.enter_context(patch.object(module,'LAB',lab))
                    if hasattr(module,'PROJECT'):stack.enter_context(patch.object(module,'PROJECT',root))
                stack.enter_context(patch('b2d.lab.golf27.current.mark'))
                stack.enter_context(patch.object(auto,'mark'))
                stack.enter_context(patch.object(state,'authorization'))
                stack.enter_context(patch.object(state,'verify_tools',return_value={}))
                stack.enter_context(patch.object(auto,'authorization'))
                stack.enter_context(patch.object(auto,'budget',return_value={}))
                stack.enter_context(patch.object(auto,'constrain',return_value=dict(remaining_wall_s=2000,per_run_seconds=900)))
                stack.enter_context(patch.object(auto,'worker_free',return_value=True))
                stack.enter_context(patch.object(auto,'live_pids',return_value=[]))
                for card in (first,second):
                    core.write(study/f"cards/{card['id']}.json",card)
                    core.write(study/f"batches/{card['batch']}.json",dict(id=card['batch'],cards=[card],plan=dict(mechanism_key='support')))
                    core.append(study/'experiments.jsonl',card)
                score=dict(card_id='G001',run_id='first',episode=1601,native=None)
                core.append(study/'results.jsonl',score)
                core.write(study/'records/golf27_G001.json',dict(card='G001',run='first',status='audit_error',score=score))
                with patch.object(state,'record_history',side_effect=OSError('after review')):
                    with self.assertRaises(OSError):review.update_batch('G001')
                def dispatched(cid):
                    self.assertTrue((study/'auto_history/G001.json').exists())
                    self.assertEqual(cid,'G002')
                    value=dict(card_id=cid,run_id='second',episode=1602,native=None)
                    core.append(study/'results.jsonl',value)
                    core.write(study/'records/golf27_G002.json',dict(card=cid,run='second',status='audit_error',score=value))
                dispatch=stack.enter_context(patch.object(runner,'execute',side_effect=dispatched))
                if entrypoint=='resume':
                    for repeat in range(2):auto.resume()
                    self.assertEqual(dispatch.call_count,1)
                else:
                    source=root/'evidence.json';core.write(source,{})
                    plan=dict(chosen_plan='support',mechanism_key='support',evidence_source='evidence.json',evidence_sha256=core.sha(source),
                        slots=[dict(arm='B',layout_offset=0)],candidates=dict(B=dict(path='research/work/candidate',sha256='fixture')),
                        abandon_if=dict(observable='load',possible_values=['absent'],alternative_method='entry',alternative_mechanism_key='entry'))
                    core.write(study/'plans/new.json',plan)
                    for repeat in range(2):
                        with self.assertRaisesRegex(core.LabError,'existing batch'):state.register_plan(study/'plans/new.json')
                    dispatch.assert_not_called()
                self.assertTrue((study/'auto_history/G001.json').exists())
                history=core.read(study/'auto_history/G001.json');history['entry']['batch']='conflict'
                core.write(study/'auto_history/G001.json',history)
                with self.assertRaisesRegex(core.LabError,'History changed'):review.repair_missing_history()
                self.assertEqual(core.read(study/'auto_history/G001.json'),history)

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
                second=core.snapshot(root/candidate_relative,dict(grasp_index=1,grasp_objective='support'))
                self.assertNotEqual(first.name,second.name)
                self.assertEqual(core.verify_snapshot(first)['files'],core.verify_snapshot(second)['files'])
                limit=len(core.read(root/candidate_relative/'mesh_nominal_grasps.json')['plans'])
                _,_,bound=core.candidate_spec(root/candidate_relative,dict(grasp_index=2,grasp_objective='support'))
                self.assertEqual(bound['grasp_index'],2)
                for parameters in (dict(grasp_index=-1),dict(grasp_index=True),dict(grasp_index=limit),dict(grasp_objective='unknown'),dict(unknown=1)):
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
