"""Source-control evidence, kept distinct from the inherited thumb governor."""
from b2d.lab.core import *
from b2d.lab.reach27.geometry import events
from .state import SP

def telemetry(c,r):
 es=events(LAB/'runs'/c['run_id'],c['episodes'][0]);g=[e for e in es if e['skill_event']=='golf27_source_gate'];changed=[e for e in g if e.get('changed')];proof=None
 if changed:
  import subprocess
  subprocess.run([str(PROJECT/'.envs/policy/bin/python'),'-m','b2d.lab.golf27.source_hypothesis_replay',c['id']],cwd=PROJECT,check=True,stdout=subprocess.DEVNULL)
  proof=read(SP/'replays'/f'{c["id"]}_source_hypotheses.json')
 first=proof.get('first_command') if proof else None;verified=bool(first and proof.get('maximum_child_reconstruction_error_rad') is not None and proof['maximum_child_reconstruction_error_rad']<=1e-6);f=r.get('joint60_data',{}).get('first_formal')
 return dict(arrivals=len(changed),source_domain_checks=len(g),changed_sources=len(changed),changed_commands=1 if verified else 0,changed_commands_kind='verified first issued fork lower bound, not count of all later changed ticks',first_command_tick=first['tick'] if verified else None,first_source_change_tick=changed[0]['tick'] if changed else None,first_failure=f,lead_physics_steps=None if not verified or f is None else f['physics_step']-3*first['tick'],motion_onset_step=None,motion_before_first_fault=None,changed_joints=first['changed_joints'] if verified else [],predictions={'reject_unsupported_precontact_source':len(changed)},domain_events=len(g),post_guard_declines=0,source_command_replay=proof,scope='conditional detector-hypothesis interface replay; actual child prefix checked; no matched A/B dynamics')

def outcome(rows,telem,arms,scores):
 triples=[(r,t,s) for r,t,a,s in zip(rows,telem,arms,scores) if a=='B']
 if any(r.get('joint_event_success') is True for r,t,s in triples):return 'joint_success_observed'
 if not triples or any(r.get('status')!='complete' for r,t,s in triples):return None
 if not any(t.get('changed_sources',0) for r,t,s in triples):return 'source_domain_unreached'
 if not any(t['changed_commands'] for r,t,s in triples):return None
 for r,t,s in triples:
  stage=r.get('stage_exposure',[{}])[0]
  if t['changed_commands'] and r.get('confirmations',[None])[0] is not None and s.get('Q1')=='pass' and s.get('M')=='pass' and stage.get('entered_compliant') is True and stage.get('new_first_violation') is False:return 'entry_repaired_observed'
 return 'source_intervention_did_not_repair_entry'
