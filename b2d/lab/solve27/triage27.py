"""Offline only. Usage: python -B triage27.py UPSTREAM EPISODE.hdf5"""
import json, sys
from pathlib import Path
import h5py, numpy as np, yaml

def triage(up, recording):
    up = Path(up).resolve()
    sys.path.insert(0, str(up))
    from success import condition_evaluator as ce, state_utils as su
    for module in (ce, su):
        if not Path(module.__file__).resolve().is_relative_to(up):
            raise ValueError("wrong upstream module")
    cfg = yaml.safe_load((up/"scenes/27_ball_box_loading.yaml").read_text())
    check = lambda node, state: ce.evaluate_condition_tree(node, state, {"dt": .05})
    first = lambda x: next((i for i, v in enumerate(x) if v), None)
    events = []
    with h5py.File(recording, "r") as f:
        n = int(f["meta/frame_count"][()])
        def read(obj, key, d):
            a = f[f"objects/{obj}/{key}"][:]
            if n < 1 or a.shape != (n, d) or not np.isfinite(a).all():
                raise ValueError(f"bad {obj} {key}")
            if d == 7 and (abs(np.linalg.norm(a[:, 3:], axis=1)-1) > .005).any():
                raise ValueError("invalid xyzw")
            return a
        for stage in cfg["metrics"]["stages"]:
            cond = stage["success_condition"]
            zone = next(v for v in cond["conditions"] if v["type"] == "object_in_container_zone")
            a, b = zone["object"], zone["container"]
            p, box = read(a, "pose_world", 7), read(b, "pose_world", 7)
            vel = read(a, "lin_vel_world", 3)
            xyz, inside, good = [], [], []
            for op, cp, v in zip(p, box, vel):
                s = {a:dict(pose_world=op, lin_vel_world=v), b:dict(pose_world=cp)}
                xyz.append(su.quat_rotate_vector(op, zone["object_center_offset"]))
                inside.append(bool(check(zone, s)))
                good.append(bool(check(cond, s)))
            dz = np.asarray(xyz)[:, 2] - xyz[0][2]
            windows = [all(good[t:t+10]) for t in range(n-9)]
            events.append(dict(stage=stage["id"], peak_dz_mm=round(float(dz.max())*1000, 2),
                peak_tick=int(dz.argmax()), first_above_20mm=first(dz >= .02),
                first_inside=first(inside), first_stable_start=first(windows),
                exits=[t for t in range(1,n) if inside[t-1] and not inside[t]],
                last_10_good=all(good[-10:]) if n >= 10 else None))
    return dict(file=str(recording), n=n, frames="pre-action, 20 Hz, zero-based",
                events=events, source="recorded states only, no native score")
if __name__ == "__main__":
    try:
        data = triage(*sys.argv[1:])
    except Exception as exc:
        data = dict(status="unknown", reason=repr(exc))
    print(json.dumps(data, ensure_ascii=False, allow_nan=False))
    if data.get("status") == "unknown":
        sys.exit(2)
