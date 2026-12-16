"""Install only three opt-in observational hooks; refuse unknown upstream versions."""
import argparse
import subprocess
from pathlib import Path
PIN='ef3bbc61446d3bcd0694ab66641a5e992e59031a'


def main():
    p=argparse.ArgumentParser();p.add_argument('upstream',type=Path);a=p.parse_args();root=a.upstream.resolve()
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()!=PIN:raise RuntimeError('Unreviewed upstream SHA')
    target=root/'run_policy.py';current=target.read_text()
    base=subprocess.check_output(['git','show','HEAD:run_policy.py'],cwd=root,text=True)
    replacements=[
        ('    _record_joint_limit_baseline("post_home")',
         '    if os.environ.get("B2D_AUDIT_DIR"):\n        from b2d.runtime_audit import export_layout\n        export_layout(robot_art, _active_dof_info, robot_key, episode_idx, os.getcwd(), articulation_hold_targets[id(robot_art)])\n\n    _record_joint_limit_baseline("post_home")'),
        ('                frames = _capture_complete_camera_set(camera_rig, sim, physics_dt)\n',
         '                frames = _capture_complete_camera_set(camera_rig, sim, physics_dt)\n                if os.environ.get("B2D_AUDIT_DIR"):\n                    from b2d.runtime_audit import record_cameras\n                    record_cameras(frames, episode_idx, step)\n'),
        ('            _last_step = step\n',
         '            if os.environ.get("B2D_AUDIT_DIR") and _current_action is not None:\n                from b2d.runtime_audit import record_step\n                record_step(episode_idx, step, robot_art, _active_dof_info, _current_action, articulation_hold_targets[id(robot_art)], _policy_query_count, len(_queued_actions))\n            _last_step = step\n')]
    patched=base
    for old,new in replacements:
        if patched.count(old)!=1:raise RuntimeError('Hook context has changed')
        patched=patched.replace(old,new)
    if current not in (base,patched):raise RuntimeError('Preserving unknown local upstream changes')
    target.write_text(patched)
    diff=subprocess.check_output(['git','diff','--','run_policy.py'],cwd=root,text=True)
    path=Path(__file__).resolve().parents[1]/'docs/upstream_audit.patch';path.write_text(diff)
    print(f'Installed read-only hooks; {path}')
if __name__=='__main__':main()
